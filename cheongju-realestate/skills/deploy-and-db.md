# DB 전환·배포 (skills)

## DB는 환경변수 하나로 갈린다 (로컬 SQLite ↔ 운영 PostgreSQL)
- `DATABASE_URL` **미설정 → SQLite**(`./cheongju_local.db`). 설치 0, `python run.py` 그대로. **로컬 개발/테스트는 이걸로 충분.**
- `DATABASE_URL` 설정 → 그 DB 사용. `postgres://`·`postgresql://` 는 **자동으로 `postgresql+psycopg://`(psycopg3)로 정규화**되므로 관리형 DB(Neon·Supabase·RDS·Heroku) URL을 그대로 붙여도 됨.
- 코드는 DB 비종속(범용 타입 + JSON). 같은 모델이 두 DB에서 동작.

## '진짜 Postgres'로 점검(설치 없이, 선택)
```
docker compose up -d
export DATABASE_URL=postgresql://cheongju:cheongju@localhost:5432/cheongju
python run.py
docker compose down       # -v 추가 시 데이터까지 삭제
```
일상 개발은 SQLite, **배포 직전 한 번**만 Postgres로 확인하는 흐름을 권장(미세한 방언 차이 점검).

## 스키마 관리: 첫 부팅은 create_all, 이후엔 Alembic
- 첫 실행은 `init_db()`의 `create_all`이 없는 테이블을 자동 생성(SQLite·Postgres 공통). 바로 뜬다.
- **운영에서 스키마를 바꿀 땐 Alembic**으로 안전하게:
  1. (create_all로 이미 만든 DB라면 1회) 베이스라인 표시: `alembic stamp head`
  2. 모델 변경 후 자동생성: `alembic revision --autogenerate -m "설명"`
  3. 적용: `alembic upgrade head`  (롤백: `alembic downgrade -1`)
- `migrations/env.py`가 app 설정의 DB URL + `Base.metadata`를 읽으므로, 로컬(SQLite)·운영(PG) 동일 명령으로 동작(SQLite는 batch 모드 자동).
- 새 모델/컬럼을 추가하면 **반드시 마이그레이션을 생성**할 것(운영 DB는 create_all에 의존하지 말 것).

## 운영 배포 체크(다음 단계들)
- 앱서버: `gunicorn -k uvicorn.workers.UvicornWorker app.main:app -w <코어수>` + 리버스프록시(Nginx)·HTTPS.
- 컨테이너화(Dockerfile) + 환경변수로 시크릿 관리. `run.py`는 개발용.
- 수집 배치 스케줄러(cron/Celery beat)로 증분 적재. 모니터링(헬스체크·로그·Sentry)·백업.

## 관리자 API/스케줄러(운영)
- 관리자 API: `ADMIN_TOKEN` 설정 시 활성. `X-Admin-Token` 헤더 필요.
  - `GET /admin/status` 좌표 커버리지(전체 단지/지오코딩/누락/%).
  - `POST /admin/geocode?limit=0` 지오코딩(백그라운드). `POST /admin/collect?geocode=true` 수집+지오코딩.
  - 브라우저 UI: `GET /admin/ui`(토큰 입력 후 버튼). 토큰은 서버에 저장하지 않음.
  - 동시 실행 방지: in-process 락(409 if 실행중).
- 스케줄러: `python -m scripts.scheduler`(의존성 없는 루프). 웹 워커와 분리된 **단일 프로세스**로만 실행.
  - `.env`: SCHEDULER_INTERVAL_HOURS(기본24), SCHEDULER_RUN_COLLECT. 첫 사이클 즉시 실행 후 주기 반복.
- run.py도 수집 후 자동 지오코딩(AUTO_GEOCODE) 수행 — 개발/단일 인스턴스용.


## 스키마 마이그레이션 (일원화)
- 권위 소스: **Alembic**. env.py 의 `target_metadata = Base.metadata`, URL 은 앱 설정(effective_database_url) 주입.
- 이력: `0001_listings`(listings) → `0002_baseline`(나머지 전체를 Base.metadata 에서 생성, checkfirst=True 멱등).
- 운영 배포 순서: 이미지 빌드 → `python -m scripts.db_upgrade`(=upgrade head) → 앱 롤아웃.
- 기존 create_all DB 편입: `python -m scripts.db_upgrade stamp head` (이력만 head 로 표시, 스키마 변경 없음).
- 이후 변경: 모델 수정 후 `alembic revision --autogenerate -m "..."` → 생성된 DDL 검토 → 커밋 → 배포 시 upgrade head.
- 무중단 원칙: 가능한 한 추가형(additive) 변경(컬럼 추가→코드 배포→정리). 파괴적 변경은 2단계로.
- dev(SQLite)는 create_all + _ensure_columns 로 빠른 시작(스키마는 baseline 과 동일). render_as_batch 로 SQLite ALTER 한계 보완.
