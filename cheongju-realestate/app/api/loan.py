"""대출 추천 API (M4). 개인정보 미저장(stateless)."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services import loan
from app.sources.finlife import fetch_loan_products
from app.sources.hf import fetch_policy_products
from app.sources.seomin import fetch_seomin_products

router = APIRouter(prefix="/loan", tags=["loan"])


class LoanInput(BaseModel):
    price: float = Field(..., description="매매가(만원)")
    consent: bool = False                      # 민감정보 동의 여부
    self_capital: float | None = None          # 보유현금(만원)
    annual_income: float | None = None         # 연소득(만원) — 동의 시에만
    existing_annual_payment: float | None = 0  # 기존 부채 연 상환액(만원)
    is_no_house: bool = True
    is_first_time: bool = False
    over_85: bool = False                      # 전용 85㎡ 초과(농특세)
    rate_pct: float | None = None              # 시뮬 금리(%)
    years: int | None = None                   # 기간(년)


@router.get("/rules")
def rules():
    """현재 적용 중인 규제 파라미터/기본값(공시 시점 포함)."""
    return {**loan.LOAN_RULES, "disclaimer": loan.DISCLAIMER}


@router.post("/estimate")
def estimate(body: LoanInput):
    # 정책(HF)·은행(finlife 주담대+전세)·서민금융(서민금융 한눈에) — 실연동 있으면 사용, 없으면 예시 폴백.
    live_policy = fetch_policy_products()
    live_bank = fetch_loan_products(limit=10)
    live_seomin = fetch_seomin_products()
    catalog = (live_policy or loan.POLICY_PRODUCTS) + (live_bank or loan.EXAMPLE_BANK)
    if live_seomin:
        catalog = catalog + live_seomin
    rates_live = bool(live_policy or live_bank or live_seomin)
    return loan.estimate(
        price=body.price, consent=body.consent, self_capital=body.self_capital,
        annual_income=body.annual_income, existing_annual_payment=body.existing_annual_payment,
        is_no_house=body.is_no_house, is_first_time=body.is_first_time,
        over_85=body.over_85,
        rate_pct=body.rate_pct, years=body.years,
        products=catalog, rates_live=rates_live,
    )
