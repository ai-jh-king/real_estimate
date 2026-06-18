"""
FastAPI 진입점 (M1 검증용 최소 API).
지침서 '1 백엔드 / N 프론트': 웹·앱이 공유할 단일 API. 비즈니스 로직은 여기 집중.

M1 엔드포인트:
  GET /health              상태/설정 확인 (키 노출 없이 설정여부만)
  GET /regions             청주 4개 구 + 코드 검증상태
  GET /transactions        정규화된 실거래 조회(필터)
  GET /stats/summary       구별 평균/건수 요약 (집계 예시; 왜곡방지 고지 포함)

⚠️ 모든 응답은 데이터 표본 여부(sample)·출처(source)를 함께 내려 화면이
   '참고용/모의데이터'를 구분 표기할 수 있게 한다.
"""
from __future__ import annotations
from statistics import mean

from pathlib import Path

from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db, init_db
from app.data.region_codes import CHEONGJU_DISTRICTS
from app.models import Transaction
from app.api.dashboard import router as dashboard_router
from app.api.home import router as home_router
from app.api.complex import router as complex_router
from app.api.loan import router as loan_router
from app.api.favorites import router as favorites_router
from app.api.personal import router as personal_router
from app.api.auth import router as auth_router
from app.api.listings import router as listings_router
from app.api.search import router as search_router
from app.api.admin import router as admin_router
from app.api.community import router as community_router, notif_router

app = FastAPI(title="청주 부동산 플랫폼 API", version="0.2.0 (M2)")
WEB_DIR = Path(__file__).parent / "web"

# 개발용 CORS: 웹/앱 프론트가 로컬에서 호출 가능하게 허용.
# 운영에선 allow_origins 를 실제 도메인으로 좁힐 것.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(dashboard_router)
app.include_router(home_router)
app.include_router(complex_router)
app.include_router(loan_router)
app.include_router(favorites_router)
app.include_router(personal_router)
app.include_router(auth_router)
app.include_router(listings_router)
app.include_router(search_router)
app.include_router(admin_router)
app.include_router(community_router)
app.include_router(notif_router)

# 매물 사진 로컬 저장본 정적 서빙(storage_backend=local). s3면 사용 안 함.
try:
    from fastapi.staticfiles import StaticFiles
    _settings = get_settings()
    if _settings.storage_backend == "local":
        import os as _os
        _os.makedirs(_settings.upload_dir, exist_ok=True)
        app.mount(_settings.upload_public_base, StaticFiles(directory=_settings.upload_dir), name="uploads")
except Exception as _e:  # noqa
    pass


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index():
    """백엔드가 UI(index.html)를 직접 서빙 → 별도 프론트 빌드 불필요."""
    return FileResponse(WEB_DIR / "index.html")


@app.get("/config")
def config():
    """프론트가 쓰는 공개 설정만 노출. (네이버 지도 클라이언트 ID는 도메인 제한된 공개 키)"""
    s = get_settings()
    return {
        "naver_map_client_id": s.naver_map_client_id,   # 지도 표시용(공개 가능)
        "map_enabled": bool(s.naver_map_client_id),
    }
DISCLAIMER = "실거래가는 신고 지연·정정·해제가 있을 수 있는 참고용 정보이며 법적 효력이 없습니다. 자료: 국토교통부 실거래가."


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/health")
def health():
    s = get_settings()
    # 키 '값'은 절대 노출하지 않고 설정 여부만 보고.
    return {
        "status": "ok",
        "env": s.app_env,
        "db": "sqlite(local)" if s.effective_database_url.startswith("sqlite") else "configured",
        "keys_configured": {
            "molit": s.molit_enabled,
            "applyhome": bool(s.applyhome_service_key),
            "kakao_map": bool(s.kakao_js_map_key or s.kakao_rest_api_key),
            "finlife": bool(s.finlife_api_key),
            "hf": bool(s.hf_api_key),
        },
        "feature_flags": {
            "ads": s.feature_ads,
            "monetization": s.feature_monetization,
            "curated_insights": s.feature_curated_insights,
        },
    }


@app.get("/regions")
def regions():
    return {
        "disclaimer": "법정동코드는 실제 API 응답으로 검증 필요(verified 필드 확인).",
        "regions": [
            {"code": d.code, "name": f"청주시 {d.name}", "verified": d.verified}
            for d in CHEONGJU_DISTRICTS
        ],
    }


@app.get("/transactions")
def transactions(
    db: Session = Depends(get_db),
    region: str | None = Query(None, description="법정동코드 5자리"),
    property_type: str | None = Query(None, description="apartment/officetel/rowhouse/detached"),
    deal_type: str | None = Query(None, description="trade/jeonse/wolse"),
    limit: int = Query(50, le=500),
):
    stmt = select(Transaction)
    if region:
        stmt = stmt.where(Transaction.lawd_cd == region)
    if property_type:
        stmt = stmt.where(Transaction.property_type == property_type)
    if deal_type:
        stmt = stmt.where(Transaction.deal_type == deal_type)
    stmt = stmt.order_by(Transaction.contract_date.desc()).limit(limit)
    rows = db.scalars(stmt).all()

    any_sample = any(r.is_sample for r in rows)
    return {
        "disclaimer": DISCLAIMER,
        "contains_sample_data": any_sample,
        "count": len(rows),
        "items": [
            {
                "lawd_cd": r.lawd_cd,
                "property_type": r.property_type, "deal_type": r.deal_type,
                "complex_name": r.complex_name, "dong": r.dong_name,
                "exclusive_area": r.exclusive_area, "floor": r.floor,
                "contract_date": r.contract_date.isoformat() if r.contract_date else None,
                "deal_amount": r.deal_amount, "deposit": r.deposit,
                "monthly_rent": r.monthly_rent,
                "source": r.source, "is_sample": r.is_sample,
                # 면적당 단가(만원/㎡) 자동 환산 — 매매가 있을 때만, 없으면 null(지어내지 않음)
                "price_per_m2": round(r.deal_amount / r.exclusive_area, 1)
                if (r.deal_amount and r.exclusive_area) else None,
            }
            for r in rows
        ],
    }


@app.get("/stats/summary")
def stats_summary(db: Session = Depends(get_db),
                  property_type: str = Query("apartment")):
    """구별 매매 평균가·건수 요약(집계 예시). 표본 적으면 평균은 신뢰 낮음을 명시."""
    out = []
    for d in CHEONGJU_DISTRICTS:
        amounts = db.scalars(
            select(Transaction.deal_amount).where(
                Transaction.lawd_cd == d.code,
                Transaction.property_type == property_type,
                Transaction.deal_type == "trade",
                Transaction.deal_amount.isnot(None),
            )
        ).all()
        out.append({
            "region": f"청주시 {d.name}", "code": d.code,
            "trade_count": len(amounts),
            "avg_deal_amount": round(mean(amounts)) if amounts else None,
            "low_sample_warning": len(amounts) < 5,  # 표본 부족 경고
        })
    return {
        "disclaimer": DISCLAIMER + " 평균은 표본 수가 적으면 변동성이 큽니다.",
        "property_type": property_type,
        "by_region": out,
    }
