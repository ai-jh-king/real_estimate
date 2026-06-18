"""
대출 추천 계산 (M4 핵심 차별화).

원칙
  - 결과는 공시·정책값 기반 *참고용 추정치*. 금융자문이 아님(화면 고지 필수).
  - 규제 파라미터(LTV/DSR)는 코드 로직에 박지 않고 아래 LOAN_RULES(설정값)로 분리 → 정책 변경 시 값만 수정.
  - 개인정보(소득·부채)는 계산에만 사용하고 저장하지 않음(stateless). 동의 없으면 간이모드(LTV만).
  - 상품표(PRODUCTS)는 finlife/HF 연동 전까지 '예시 공시'이며 is_sample=True 로 표시.

단위: 금액은 모두 '만원'.
"""
from __future__ import annotations

from app.services import costs

# --- 규제 파라미터(정책값·설정) : 청주 = 비규제지역 기준. 변경 시 여기만 수정 -------------
LOAN_RULES = {
    "as_of": "2025-11",                 # 공시/기준 시점(표기용)
    "region": "비규제지역(청주)",
    "ltv": {"기본": 0.70, "생애최초": 0.80},   # 무주택·생애최초 우대
    "dsr": 0.40,                        # 은행권 DSR 한도(연 원리금/연소득)
    "default_rate": 4.0,                # 시뮬 기본 금리(%) — 화면 슬라이더로 조절
    "default_years": 30,
}

# --- 상품표 -----------------------------------------------------------------------------
# 정책대출(디딤돌·보금자리)은 변동이 적어 설정 예시 유지.
# 실연동: app/sources/hf.py (HF 오픈API, data.go.kr 키 재사용). 미연동 시 아래 예시 사용.
# 운영 시에는 HF 공시 금리로 주기적 갱신 권장(공시 기준일 표기).
POLICY_PRODUCTS = [
    {"id": "didimdol", "name": "디딤돌대출", "kind": "정책",
     "rate_min": 2.65, "rate_max": 3.95, "method": "원리금균등",
     "limit": 25000, "req": "무주택·소득요건", "is_sample": True, "as_of": None},
    {"id": "bogeumjari", "name": "보금자리론", "kind": "정책",
     "rate_min": 3.70, "rate_max": 4.00, "method": "원리금균등",
     "limit": 36000, "req": "무주택·주택가격 6억↓", "is_sample": True, "as_of": None},
]
# 은행 상품 — finlife 미연동 시 폴백 예시. 연동되면 실금리로 대체.
EXAMPLE_BANK = [
    {"id": "bank_a", "name": "은행 주택담보대출 A", "kind": "은행",
     "rate_min": 3.90, "rate_max": 5.20, "method": "원리금균등",
     "limit": 50000, "req": "신용·소득 심사", "is_sample": True},
    {"id": "bank_b", "name": "은행 주택담보대출 B", "kind": "은행",
     "rate_min": 4.10, "rate_max": 5.60, "method": "원리금/원금균등",
     "limit": 50000, "req": "신용·소득 심사", "is_sample": True},
]
PRODUCTS = POLICY_PRODUCTS + EXAMPLE_BANK  # 기본(폴백)

DISCLAIMER = ("공시·정책 정보 기반 참고용 추정치입니다. 실제 승인·금리·한도는 개인 신용/소득과 "
              "금융회사 심사로 달라집니다. 본 서비스는 금융자문업이 아니며, 최종 상담은 금융회사·정부 콜센터로 문의하세요.")


def _monthly_rate(rate_pct: float) -> float:
    return rate_pct / 100 / 12


def pmt(principal: float, rate_pct: float, years: int) -> float:
    """원리금균등 월 상환액(만원). principal 만원."""
    i = _monthly_rate(rate_pct)
    n = years * 12
    if principal <= 0:
        return 0.0
    if i == 0:
        return principal / n
    return principal * i / (1 - (1 + i) ** (-n))


def principal_from_payment(monthly_pay: float, rate_pct: float, years: int) -> float:
    """월 상환 가능액 → 원리금균등 기준 대출원금(만원). DSR 한도 역산."""
    i = _monthly_rate(rate_pct)
    n = years * 12
    if monthly_pay <= 0:
        return 0.0
    if i == 0:
        return monthly_pay * n
    return monthly_pay * (1 - (1 + i) ** (-n)) / i


def simulate(principal: float, rate_pct: float, years: int) -> list[dict]:
    """상환방식별 월상환·총이자 시뮬레이션."""
    i = _monthly_rate(rate_pct)
    n = years * 12
    if principal <= 0:
        return []
    # 원리금균등
    m = pmt(principal, rate_pct, years)
    equal_total_int = m * n - principal
    # 원금균등(첫달 최고 → 마지막달 최저), 총이자 = i*P*(n+1)/2
    first = principal / n + principal * i
    last = principal / n + (principal / n) * i
    even_total_int = i * principal * (n + 1) / 2
    # 만기일시(이자만 매월, 원금 만기 일시)
    bullet = principal * i
    return [
        {"method": "원리금균등", "monthly": round(m), "total_interest": round(equal_total_int)},
        {"method": "원금균등", "monthly_first": round(first), "monthly_last": round(last),
         "total_interest": round(even_total_int)},
        {"method": "만기일시", "monthly": round(bullet), "total_interest": round(bullet * n)},
    ]


def estimate(*, price: float, consent: bool,
             self_capital: float | None = None,
             annual_income: float | None = None,
             existing_annual_payment: float | None = 0.0,
             is_no_house: bool = True, is_first_time: bool = False,
             over_85: bool = False,
             rate_pct: float | None = None, years: int | None = None,
             products: list[dict] | None = None, rates_live: bool = False) -> dict:
    """대출 한도/상품/월상환 추정. consent=False 또는 소득 미입력 → 간이모드(LTV만).
    products 미지정 시 기본 예시표 사용(POLICY+EXAMPLE_BANK)."""
    rate_pct = rate_pct if rate_pct is not None else LOAN_RULES["default_rate"]
    years = years if years is not None else LOAN_RULES["default_years"]
    catalog = products if products is not None else PRODUCTS

    ltv_ratio = LOAN_RULES["ltv"]["생애최초"] if is_first_time else LOAN_RULES["ltv"]["기본"]
    ltv_amount = round(price * ltv_ratio)

    simple_mode = (not consent) or (annual_income is None)
    dsr_amount = None
    if not simple_mode:
        max_annual = annual_income * LOAN_RULES["dsr"] - (existing_annual_payment or 0)
        dsr_amount = max(0, round(principal_from_payment(max_annual / 12, rate_pct, years)))

    limit = ltv_amount if simple_mode else min(ltv_amount, dsr_amount)
    binding = "LTV" if (simple_mode or limit == ltv_amount) else "DSR"
    needed_cash = max(0, round(price - limit))

    # 매수 부대비용(취득세 등) + 총 필요현금 = 계약금성 자기자본 + 부대비용
    cost = costs.purchase_costs(price, over_85=over_85,
                                is_first_time=is_first_time, is_no_house=is_no_house)
    total_cash_needed = round(needed_cash + cost["total"])
    total_cash_gap = (None if self_capital is None
                      else max(0, round(total_cash_needed - self_capital)))

    # 상품 추천: 정책대출 우선(자격), 금리 오름차순
    prods = []
    for p in catalog:
        ok = True
        if p["kind"] == "정책" and not is_no_house:
            ok = False  # 정책대출 무주택 요건(간단화)
        prods.append({**p, "eligible": ok})
    prods.sort(key=lambda p: (0 if p["kind"] == "정책" and p["eligible"] else 1, p["rate_min"]))

    return {
        "mode": "simple" if simple_mode else "personalized",
        "as_of": LOAN_RULES["as_of"], "region": LOAN_RULES["region"],
        "rate_pct": rate_pct, "years": years,
        "ltv_ratio": ltv_ratio, "ltv_amount": ltv_amount,
        "dsr_ratio": LOAN_RULES["dsr"], "dsr_amount": dsr_amount,
        "limit": limit, "binding": binding,
        "self_capital": self_capital, "needed_cash": needed_cash,
        "cash_gap": (None if self_capital is None else max(0, round(needed_cash - self_capital))),
        "costs": cost,
        "total_cash_needed": total_cash_needed,
        "total_cash_gap": total_cash_gap,
        "simulations": simulate(limit, rate_pct, years),
        "products": prods,
        "rates_live": rates_live,
        "disclaimer": DISCLAIMER,
        "stored": False,  # 개인정보 미저장(stateless)
    }
