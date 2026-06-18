"""
데이터 모델 (M1 범위: Region / Complex / Transaction).
지침서 5장 데이터 모델을 정규화 가이드로 삼되, '왜곡 없음'을 위해
모든 레코드에 출처(source)·원본보존(raw_payload)·수집시각을 남긴다.

PriceStat / Subscription / News / LoanProduct / LoanRule 등은
해당 마일스톤(M2~M4)에서 추가한다. 여기선 토대만.
"""
from datetime import datetime, date

from sqlalchemy import (
    String, Integer, Float, Date, DateTime, ForeignKey, JSON, Boolean, Index, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Region(Base):
    __tablename__ = "regions"

    lawd_cd: Mapped[str] = mapped_column(String(5), primary_key=True)  # 법정동 앞5자리
    sido: Mapped[str] = mapped_column(String(20), default="충청북도")
    sigungu: Mapped[str] = mapped_column(String(40))                   # 청주시 OO구
    dong: Mapped[str | None] = mapped_column(String(40), nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="region")


class Complex(Base):
    """단지(아파트/오피스텔) 또는 건물 단위. 비아파트는 단지 개념이 약해 nullable 다수."""
    __tablename__ = "complexes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    lawd_cd: Mapped[str] = mapped_column(String(5), ForeignKey("regions.lawd_cd"))
    property_type: Mapped[str] = mapped_column(String(20))  # apartment/officetel/rowhouse/detached
    build_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    households: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (
        Index("ix_complex_region_name_type", "lawd_cd", "name", "property_type"),
    )


class Transaction(Base):
    """
    정규화된 실거래 1건. 유형(아파트/오피스텔/빌라/단독)·거래유형(매매/전월세) 공통 스키마로 흡수.
    유형별 응답 필드 차이는 normalize 단계에서 이 공통 형태로 매핑한다.
    """
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lawd_cd: Mapped[str] = mapped_column(String(5), ForeignKey("regions.lawd_cd"))
    complex_id: Mapped[int | None] = mapped_column(ForeignKey("complexes.id"), nullable=True)

    property_type: Mapped[str] = mapped_column(String(20))   # apartment/officetel/rowhouse/detached
    deal_type: Mapped[str] = mapped_column(String(10))       # trade(매매)/jeonse(전세)/wolse(월세)

    complex_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dong_name: Mapped[str | None] = mapped_column(String(40), nullable=True)  # 법정동명
    exclusive_area: Mapped[float | None] = mapped_column(Float, nullable=True)  # 전용면적 ㎡
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    build_year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    contract_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 계약일
    deal_amount: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 매매가(만원)
    deposit: Mapped[int | None] = mapped_column(Integer, nullable=True)      # 보증금(만원)
    monthly_rent: Mapped[int | None] = mapped_column(Integer, nullable=True) # 월세(만원)

    # --- 출처/무결성 (왜곡 방지) ---
    source: Mapped[str] = mapped_column(String(40))          # 예: MOLIT_APT_TRADE / FIXTURE
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)  # 개발용 모의데이터 표식
    dedup_key: Mapped[str] = mapped_column(String(200), unique=True) # 중복 적재 방지(금액 포함)
    identity_key: Mapped[str | None] = mapped_column(String(220), nullable=True, index=True)  # 계약식별(금액 제외)→정정/해제 매칭
    is_canceled: Mapped[bool] = mapped_column(Boolean, default=False, index=True)  # 해제(취소)분 — 집계 제외
    canceled_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # 해제사유발생일
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # 정정으로 금액 갱신된 시각
    raw_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 원본 보존
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    region: Mapped["Region"] = relationship(back_populates="transactions")

    __table_args__ = (
        Index("ix_tx_region_month", "lawd_cd", "contract_date"),
        Index("ix_tx_type_deal", "property_type", "deal_type"),
        Index("ix_tx_active", "property_type", "is_canceled"),
    )


class Favorite(Base):
    """관심 등록(즐겨찾기). 익명 device_id 기준 — 개인정보 없음(M5)."""
    __tablename__ = "favorites"
    __table_args__ = (Index("ix_fav_device", "device_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), index=True)
    target_type: Mapped[str] = mapped_column(String(20))   # complex | region
    target_id: Mapped[str] = mapped_column(String(200))    # name__lawd__type 등 식별자
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 표시·재진입용(gu/dong/type/lawd_cd)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class UserPref(Base):
    """기기별 개인화 설정(익명 device_id). 단위/내 동네/기본 유형 등 JSON 1행."""
    __tablename__ = "user_prefs"
    device_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class RecentView(Base):
    """최근 본 단지(익명 device_id). 최신순, 기기당 상한 유지."""
    __tablename__ = "recent_views"
    __table_args__ = (Index("ix_recent_device", "device_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), index=True)
    target_id: Mapped[str] = mapped_column(String(200))
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    viewed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SavedSearch(Base):
    """저장된 검색(익명 device_id). 시세 필터(구/유형/거래/평형/정렬) JSON 보관."""
    __tablename__ = "saved_searches"
    __table_args__ = (Index("ix_saved_device", "device_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    filters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Account(Base):
    """개인화 2단계: 소셜 로그인 계정(구조 준비).
    role: user(일반-매수/매도) | agent(중개업자). 향후 매물·거래 기능의 권한 기준."""
    __tablename__ = "accounts"
    __table_args__ = (Index("ix_account_provider", "provider", "provider_uid", unique=True),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(20))          # kakao | naver
    provider_uid: Mapped[str] = mapped_column(String(120))     # 공급자 고유 식별자
    role: Mapped[str] = mapped_column(String(20), default="user")
    nickname: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DeviceLink(Base):
    """기기(device_id) ↔ 계정(account_id) 연결. 로그인 시 익명 데이터를 계정으로 승격."""
    __tablename__ = "device_links"
    device_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[int] = mapped_column(Integer, index=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Listing(Base):
    """등록 매물(UGC) — 사용자/중개업자가 올린 매물. 실거래(Transaction)와 '분리'한다(왜곡 방지).
    「중개대상물의 표시·광고 명시사항 세부기준」(국토부 고시)의 명시 항목을 컬럼으로 담는다.
    실거래가 아님 → is_sample/검증여부와 무관하게 '등록매물'로 표기·노출한다."""
    __tablename__ = "listings"
    __table_args__ = (
        Index("ix_listing_region_deal", "lawd_cd", "deal_type"),
        Index("ix_listing_created", "created_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 등록 주체
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    poster_role: Mapped[str] = mapped_column(String(20), default="user")   # user | agent

    # 매물 기본
    title: Mapped[str] = mapped_column(String(120))
    deal_type: Mapped[str] = mapped_column(String(10))        # trade/jeonse/wolse
    property_type: Mapped[str] = mapped_column(String(20))    # apartment/officetel/rowhouse/detached/oneroom

    # 소재지(명시: 읍·면·동까지. 지번·동·호 표시 의무 아님 → 상세주소는 비공개 가능)
    lawd_cd: Mapped[str] = mapped_column(String(5))
    dong_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    complex_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    address_detail: Mapped[str | None] = mapped_column(String(200), nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    # 면적/구조(명시: 전용/공급면적, 해당층/총층, 방향, 방·욕실 수)
    exclusive_area: Mapped[float | None] = mapped_column(Float, nullable=True)
    supply_area: Mapped[float | None] = mapped_column(Float, nullable=True)
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rooms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    baths: Mapped[int | None] = mapped_column(Integer, nullable=True)
    direction: Mapped[str | None] = mapped_column(String(10), nullable=True)

    # 가격(만원 단위)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)        # 매매가 / 전세보증금
    deposit: Mapped[int | None] = mapped_column(Integer, nullable=True)      # 월세 보증금
    monthly_rent: Mapped[int | None] = mapped_column(Integer, nullable=True) # 월세
    maintenance_fee: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 관리비(만원/월)
    maintenance_items: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 관리비 포함내역

    # 기타 명시(입주가능일, 준공일) + 옵션/설명/사진
    move_in_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    approval_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    options: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    photos: Mapped[list | None] = mapped_column(JSON, nullable=True)  # URL 또는 데이터URL 리스트

    # 중개업체 정보(명시 의무: 사무소 명칭·소재지·연락처·등록번호·중개사 성명)
    agent_office: Mapped[str | None] = mapped_column(String(120), nullable=True)
    agent_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    agent_reg_no: Mapped[str | None] = mapped_column(String(40), nullable=True)
    agent_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    agent_address: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # 메타
    status: Mapped[str] = mapped_column(String(20), default="active")   # active/traded/hidden
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Post(Base):
    """커뮤니티 게시글 — 사용자 소통(부동산 의견/질문/정보/지역소식).
    ⚠️ 실거래·공식정보가 아님(사용자 작성). 가격·전망 등은 개인 의견."""
    __tablename__ = "posts"
    __table_args__ = (
        Index("ix_post_cat_created", "category", "created_at"),
        Index("ix_post_created", "created_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    nickname: Mapped[str | None] = mapped_column(String(40), nullable=True)
    category: Mapped[str] = mapped_column(String(20), default="free")   # free/qa/info/deal/local
    title: Mapped[str] = mapped_column(String(150))
    body: Mapped[str] = mapped_column(String(8000))
    lawd_cd: Mapped[str | None] = mapped_column(String(5), nullable=True)  # 지역 태그(선택)
    complex_name: Mapped[str | None] = mapped_column(String(120), nullable=True)  # @단지 연결(선택)
    property_type: Mapped[str | None] = mapped_column(String(20), nullable=True)  # 단지 유형(연결 시)
    images: Mapped[list | None] = mapped_column(JSON, nullable=True)  # 첨부 이미지 URL 리스트
    views: Mapped[int] = mapped_column(Integer, default=0)
    like_count: Mapped[int] = mapped_column(Integer, default=0)
    comment_count: Mapped[int] = mapped_column(Integer, default=0)
    report_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active")   # active/hidden
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Comment(Base):
    """게시글 댓글."""
    __tablename__ = "comments"
    __table_args__ = (Index("ix_comment_post", "post_id", "created_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    post_id: Mapped[int] = mapped_column(Integer, index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)  # 대댓글(1단계)
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nickname: Mapped[str | None] = mapped_column(String(40), nullable=True)
    body: Mapped[str] = mapped_column(String(2000))
    report_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PostLike(Base):
    """좋아요(중복 방지: post_id+owner). owner = device_id 또는 acct:<id>."""
    __tablename__ = "post_likes"
    __table_args__ = (UniqueConstraint("post_id", "owner", name="uq_post_like"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    post_id: Mapped[int] = mapped_column(Integer, index=True)
    owner: Mapped[str] = mapped_column(String(80), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ReportLog(Base):
    """신고(중복 방지: target+owner). 임계치 도달 시 자동 숨김."""
    __tablename__ = "report_logs"
    __table_args__ = (UniqueConstraint("target_type", "target_id", "owner", name="uq_report"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_type: Mapped[str] = mapped_column(String(10))   # post | comment
    target_id: Mapped[int] = mapped_column(Integer, index=True)
    owner: Mapped[str] = mapped_column(String(80))
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Notification(Base):
    """알림 — 내 글/댓글에 대한 반응(댓글·답글). 수신자 account_id 기준."""
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notif_acct", "account_id", "created_at"),
                      Index("ix_notif_unread", "account_id", "is_read"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(Integer, index=True)   # 수신자
    type: Mapped[str] = mapped_column(String(20))                  # comment | reply
    post_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actor_nickname: Mapped[str | None] = mapped_column(String(40), nullable=True)
    message: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Bookmark(Base):
    """게시글 스크랩(북마크). owner = acct:<id> 또는 device_id."""
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("owner", "post_id", name="uq_bookmark"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner: Mapped[str] = mapped_column(String(80), index=True)
    post_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
