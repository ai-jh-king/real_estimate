"""단지 상세 API (M3)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import stats
from app.services.poi import nearby

router = APIRouter(prefix="/complex", tags=["complex"])

DISCLAIMER = ("단지 상세는 신고된 실거래 캐시 기반 참고용입니다(신고 지연·정정·해제 가능). "
              "자료: 국토교통부 실거래가.")


@router.get("/detail")
def detail(db: Session = Depends(get_db),
           name: str = Query(...),
           lawd_cd: str = Query(...),
           property_type: str | None = Query(None)):
    res = stats.complex_detail(db, name, lawd_cd, property_type)
    res["disclaimer"] = DISCLAIMER
    # 좌표가 있으면 주변 인프라(카카오) 부가 — 키 없으면 None
    if res.get("found") and res.get("lat") and res.get("lng"):
        res["poi"] = nearby(res["lat"], res["lng"])
    else:
        res["poi"] = None
    return res
