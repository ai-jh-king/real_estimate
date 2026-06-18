"""
중앙 설정 로더.
- 모든 키/비밀은 .env 에서만 읽는다. 코드에 하드코딩 금지 (지침서 9장).
- 규제 파라미터(LTV/DSR)는 여기 두지 않고 별도 설정/DB(LoanRule)로 분리한다.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- 실행 환경 ---
    app_env: str = "local"
    log_level: str = "INFO"

    # --- DB ---
    # 비어 있으면 로컬 SQLite 로 폴백 → 키 없이도 즉시 구동 가능.
    database_url: str = ""

    # --- 공공데이터포털: 국토부 실거래가 ---
    molit_service_key: str = ""

    # --- 청약홈 / 지도 / 뉴스 / 금융 (후속 마일스톤) ---
    applyhome_service_key: str = ""
    applyhome_competition_url: str = ""   # (선택) 청약홈 경쟁률·당첨가점 오픈API 엔드포인트(검증 후 입력 시 실연동)
    kakao_rest_api_key: str = ""
    kakao_js_map_key: str = ""
    naver_map_client_id: str = ""
    naver_map_client_secret: str = ""
    naver_search_client_id: str = ""
    naver_search_client_secret: str = ""
    finlife_api_key: str = ""
    hf_api_key: str = ""
    hf_policy_api_url: str = ""   # (선택) HF 정책대출 금리 오픈API 엔드포인트(검증 후 입력 시 실연동)
    seomin_api_key: str = ""
    seomin_api_url: str = ""   # (선택) 서민금융 '서민금융 한눈에' 오픈API 엔드포인트(검증 후 입력 시 실연동)
    # --- 개인화 2단계: 소셜 로그인(구조만, 키 설정 시 활성화) ---
    kakao_login_rest_key: str = ""        # 카카오 로그인 REST 키(지도 키와 별개 앱일 수 있음)
    naver_login_client_id: str = ""       # 네이버 로그인 Client ID(검색/지도 키와 별개)
    naver_login_client_secret: str = ""
    auth_redirect_base: str = ""          # OAuth 리다이렉트 base URL(배포 도메인)
    jwt_secret: str = ""                   # 세션 토큰 서명키(배포 시 필수 설정)
    session_days: int = 14                 # 세션 유효기간(일)
    auth_dev_login: bool = True            # 개발용 로그인 허용(운영 배포 시 False 권장)
    auto_geocode: bool = True              # 수집 후 단지 좌표 자동 지오코딩(키 있을 때만)
    geocode_seed_limit: int = 0            # 0=제한없음(전체). 쿼터 보호용 상한

    # --- 운영(관리자·스케줄러) ---
    admin_token: str = ""                  # 관리자 API 토큰(미설정 시 관리자 API 비활성)
    scheduler_interval_hours: int = 24     # 독립 스케줄러 수집+지오코딩 주기(시간)
    scheduler_run_collect: bool = True     # 스케줄러가 수집(live)도 수행할지
    # --- 외부 API 응답 캐시 TTL(초). 매 요청 외부호출 방지 + 레이트리밋 보호 ---
    cache_ttl_stats_sec: int = 600        # 시세 집계 캐시(10분, 수집 시 즉시 무효화)
    cache_ttl_loan_sec: int = 21600       # 대출 금리(6시간)
    cache_ttl_news_sec: int = 600         # 뉴스(10분)
    cache_ttl_subs_sec: int = 1800        # 청약/분양(30분)

    # --- 알림 ---
    email_provider: str = ""
    sendgrid_api_key: str = ""
    fcm_server_key: str = ""
    kakao_alimtalk_sender_key: str = ""
    kakao_alimtalk_api_key: str = ""

    # --- 사진 스토리지(매물 이미지) ---
    storage_backend: str = "local"          # local | s3
    upload_dir: str = "app/web/uploads"     # local 저장 경로(정적 서빙)
    upload_public_base: str = "/uploads"    # local 공개 URL base
    upload_max_mb: int = 8
    s3_bucket: str = ""
    s3_region: str = ""
    s3_endpoint_url: str = ""               # MinIO 등 S3 호환 스토리지(선택)
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_public_base_url: str = ""            # CDN/공개 base(있으면 우선 사용)

    # --- 수집 파이프라인 동작값 ---
    molit_rate_limit_per_sec: float = 4.0
    molit_request_timeout: float = 15.0
    collect_months_back: int = 12

    # --- 피처 플래그 (부록 B) ---
    feature_ads: bool = False
    feature_monetization: bool = False
    feature_curated_insights: bool = False

    @property
    def effective_database_url(self) -> str:
        """DATABASE_URL 미설정 시 로컬 SQLite 파일로 폴백.
        설정 시 postgres://·postgresql:// 는 psycopg3 드라이버로 정규화(관리형 DB URL 호환)."""
        if self.database_url:
            return self._normalize_db_url(self.database_url)
        return "sqlite:///./cheongju_local.db"

    @staticmethod
    def _normalize_db_url(url: str) -> str:
        if url.startswith("postgres://"):          # Heroku/일부 제공자 형식
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):         # 드라이버 미지정 → psycopg3 사용
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @property
    def molit_enabled(self) -> bool:
        return bool(self.molit_service_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
