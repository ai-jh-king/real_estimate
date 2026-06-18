# ROADMAP — 청주 부동산 플랫폼

진행 상황과 남은 작업을 한곳에서 추적합니다. (왜곡 없음 원칙은 전 항목 공통)

## ✅ 완료
- **M1 데이터 파이프라인** — 4개 구 실거래가 8종 수집·정규화·캐싱·dedup, 지역코드 검증, 인코딩/디코딩 키 자동보정·401 진단.
- **M2 시세/지표 + UI**
  - 집계: 평균, 전월/전년 등락, 전세가율, 추이 (표본 없으면 null).
  - **평단가(만원/평) 중앙값**(면적대별), 거래량, **신고가**, 가격변동 랭킹.
  - 랭킹: 매매가순/평단가순/등락/신고가/거래활발구 (셀렉트박스).
  - UI: 하단 3탭(홈 피드 · 랭킹+지도 · 시세), 한 번 실행(`python run.py`).
  - **지도**: 랭킹 단지 위치(카카오맵). 좌표는 `python -m scripts.geocode` 로 캐싱.
  - 시세 검색: 구·유형·거래·**선호 평형대** 필터 + 평단가 열.

## 정보 고도화 (벤치마킹 기반)
- [x] **세금·총비용 계산기**(토스류): 취득세(1~3% 선형·생애최초 감면·농특세)·지방교육세·중개보수(상한)·법무 추정 → 대출과 합산해 **"이 집 총 필요현금"**. 법정요율 설정값 분리, 세무자문 아님 고지.
- [x] **평단가 히트맵 지도**(호갱노노): 단지별 평단가 중앙값을 색 핀으로(네이버 지도). ‘지도’ 탭, 핀 클릭→단지 상세. 좌표 없으면 제외(왜곡 방지).
- [x] **인근 인프라 POI**(호갱노노/직방): 단지 상세에 학교·지하철·마트·병원(카카오 카테고리검색, 거리순). KAKAO_REST_API_KEY 재사용(추가 키 X).
- [ ] 학군 상세(학업성취/배정학교, 학교알리미) — 후속(논쟁 소지로 신중).
- [x] **보유 데이터 분석 보강**: 단지 상세에 전세가율(갭)·전저점 대비·가격대·층별 평단가 추가, 랭킹에 신저가 추가. (키 0)
- [x] 홈 대시보드(전체 추이·구별 매매 랭킹·구별 최신거래+신고가·거래량)·소식 탭 분리·㎡/평 토글·랭킹 평형대 필터.
- [x] 가격 분포 히스토그램(시세 탭, 필터연동·중앙값/사분위·표본부족 처리, `price_distribution`+`/dashboard/distribution`).
- [ ] 전월세 전환율(추가 보강).

## 🔜 남은 작업 (우선순위 제안)

### M3 — 단지 상세 (데이터: 보유 + 지도/POI 키)
- [x] 랭킹/시세 항목 클릭 → 단지 상세: 시세 시계열, 면적별 평단가(중앙값), 전고점 대비, 거래량, 위치 지도, 최근 실거래.
- [ ] 지도에 인근 학교·지하철/버스·마트·병원 POI(네이버/카카오 장소검색). 키 필요.
- [ ] 단지×평형 단위 전세가율(갭).

### M4 — 청약 / 뉴스·정책 / 대출 추천 (외부 API 신규 연동 필요)
- [x] **청약·분양 실연동 커넥터**: 청약홈 API(data.go.kr 15098547) → 청주 공고 필터. 키 있으면 실데이터, 없으면 예시 폴백. (분양가는 주택형별 API 필요 → 후속)
- [x] **뉴스 실연동 커넥터**: 네이버 뉴스 API "청주 부동산"(제목·짧은요약·링크만, 원문 전재 금지). 키 있으면 실데이터, 없으면 예시 폴백.
- [ ] 정책·지원 큐레이션(현재 예시 유지).
- [x] 청약 경쟁률·당첨가점 + 주택형별 분양가/공급세대 보강(SubCard·attach_competition·`APPLYHOME_COMPETITION_URL`).
- [x] **대출 추천(핵심 차별화)**: 동의 화면 → 정보입력 → LTV·DSR min 한도 → 상품비교 → 월상환 시뮬.
      개인정보 미저장(stateless)·간이모드 폴백·금융조언 아님 고지 구현. (상품 금리는 finlife/HF 연동 전 예시)
  - [x] finlife 은행 주택담보대출 **실금리 연동**(공시 기준일 표기). 키 있으면 실시간, 없으면 예시 폴백.
  - [x] 은행 전세자금대출(finlife RENT) 병합 + 서민금융 '한눈에' 커넥터(`SEOMIN_API_URL` 설정 시).
  - [x] 정책대출(디딤돌·보금자리) HF 커넥터(app/sources/hf.py) — 검증된 HF 오픈API URL 설정 시 실연동, 미설정 시 예시. (data.go.kr 키 재사용)

## 개인화 (User Personalization)
- [x] **1단계(기기 기반·키 0)**: 표시 설정(㎡/평·내 동네) 저장, 최근 본 단지, 내 동네 우선 정렬·하이라이트. (`/me/prefs`, `/me/recent`, UserPref/RecentView)
- [~] 2단계: 대출 프로필 저장(기기 로컬·동의) ✅ · 맞춤 추천(관심·내 동네 기반) ✅ · 소셜 로그인(카카오/네이버) **구조 스캐폴드**(키 설정 시 OAuth 구현) · device→account 머지(예정).
- [x] 저장된 검색(시세 필터 저장·적용·삭제). (`/me/searches`, SavedSearch)
- [x] 관심 지역(구) 즐겨찾기 — 구별 랭킹 ★, 홈 '관심 지역' 섹션(클릭→시세). (Favorite target_type=region)

### M5 — 관심/알림 + 앱 패키징
- [x] **관심 단지 즐겨찾기**(키 0): 단지 상세 ★ 토글, 홈 ‘관심 단지’ 목록. 익명 device_id 기준 서버 저장(개인정보 없음), 미리보기는 메모리 폴백.
- [ ] 알림: 이메일 + 푸시 + 카카오 알림톡(채널 키 필요·정보성 한정). 신규 실거래·가격변동·청약 트리거.
- [ ] React Native 앱 패키징, 스토어 등록.

## 부록 — 후행 확장(구조만 준비, 현재 OFF)
- [ ] 수익화/광고 피처 플래그(현 OFF), 추천 결과 `sponsored`/`source` 필드.
- [ ] 장단점 큐레이션 `InsightProvider` 교체형 모듈.
- [ ] 충북 전역/신규 유형 확장은 설정·코드값 추가만으로.

> 진행 방식: M4의 청약/뉴스/대출은 각각 외부 API·동의/개인정보 요건이 커서
> **항목별로 나눠 신중히** 구현합니다(한 번에 묶지 않음). 다음 작업은 협의 후 착수.

## 프로덕션 준비(대규모 서비스)
- [x] 1. 외부호출 캐싱 레이어(TTL·single-flight·negative). `app/core/cache.py`
- [x] 2. PostgreSQL 전환 + Alembic — URL 정규화(psycopg3)·커넥션풀·alembic 스캐폴드·docker-compose. 로컬 SQLite 폴백 유지.
- [ ] 3. 프런트 빌드 파이프라인(Vite) + 정적 배포
- [ ] 4. 컨테이너·프로세스매니저(Gunicorn+Uvicorn)·스케줄러·모니터링·테스트/CI

## 매물(등록 매물 · UGC) — 신규
- `Listing` 모델 + `/listings` API(등록/목록/상세/삭제) + Alembic 0001 + run.py 예시 시드(is_sample).
- 「중개대상물 표시·광고 명시사항」 기준 폼(거래형태·종류·소재지·면적·층·방향·방/욕실·관리비·입주가능일·준공일·가격·사진·중개업체 명시사항).
- 프런트 `매물` 탭: 목록(필터)·등록폼(사진 업로드)·상세(갤러리·전화문의). 실거래와 분리 표기 + 허위매물 고지.
- TODO: 사진 외부 스토리지(S3), 지오코딩 좌표·지도, 신고/검수, 로그인 연동 권한.


## 대중화 우선순위(확정)
P0 핵심 탐색: (1)통합검색 ✅완료 (2)지도 마커 탐색 (3)로그인 시 익명데이터→계정 이관
P1 재방문·신뢰: (4)알림(가격변동·신규매물·청약) (5)허위매물 신고·검수·거래완료 상태 (6)단지 리뷰/Q&A
P2 규모·운영: (7)SEO/PWA·동 드릴다운·공유 딥링크 (8)운영배포(Gunicorn·컨테이너·스케줄러·모니터링·CI)

### P0-1 통합검색 — 완료
- 백엔드 `GET /search?q=` → complexes(실거래 단지명, 대표 최근가)·regions(구+법정동)·listings(등록매물) 그룹.
- 프런트 SearchOverlay(디바운스 220ms) + 헤더 하단 검색박스 트리거. 결과 탭: 지역→구 시세, 단지→단지상세, 매물→매물상세 딥오픈(openId).
- 오프라인/미리보기: demoSearch 폴백(DEMO_TX/GU_NAME/DEMO_LISTINGS).

### P0-2 지도(부분) — 구 단위 마커 추가
- 지오코딩(카카오 키) 전에도 지도가 비지 않도록 **구 단위 집계 마커**(구 대표 좌표=근사 중심점) 추가. `stats.heatmap`가 districts(구별 평단가 중앙값+좌표) 동반 반환.
- 프런트 지도에 '구 단위/단지 단위' 토글(기본 구 단위). 구 핀 클릭→구 시세, 단지 핀(지오코딩 시)→단지 상세.
- 구 좌표는 region_codes.DISTRICT_CENTROIDS(근사, UI에 '구 평균/대표 위치' 명시 — 왜곡 방지). 단지 정밀 좌표는 scripts.geocode.

### P0-3 익명데이터 → 계정 이관 — 완료
- 방식: 스키마 최소 변경. 계정에 연결된 모든 device(DeviceLink)를 **union**해서 관심/최근/저장검색/표시설정을 cross-device로 통합.
- `auth.owner_device_ids(db, device_id, authorization)` 공통 헬퍼 → favorites·personal 읽기/삭제가 device 집합 기준.
- 매물은 로그인 시 `_adopt_device_data`로 익명 device 매물에 account_id 부여(내 매물에 합류).
- 프런트: 개인화 fetch 전반에 authHeader 부착 + account 변경 시 재조회(로그인/로그아웃 즉시 반영).
- 쓰기는 현재 device로, 삭제/조회는 계정 device 집합 기준(언팔도 여러 기기에 반영).

## P1 — 커뮤니티 게시판(부동산 소통) 추가
- 모델: Post/Comment/PostLike/ReportLog(신규 테이블, create_all 자동). 카테고리 자유/질문답변/정보공유/매물상담/지역소식.
- API `/community`: 목록(카테고리·지역·검색·정렬·페이지), 상세(+조회수), 작성/삭제(로그인), 댓글 추가/삭제, 좋아요 토글(중복방지), 신고(중복방지·임계치 자동숨김).
- 프런트 '게시판' 탭(7번째): 카테고리 칩·검색·정렬·더보기, 글 상세(본문·좋아요·신고·댓글), 글쓰기(로그인 게이트). 의견≠공식정보 고지.
- 매물 면적 단위(㎡↔평) 토글 누락 수정(카드/상세 fmtArea 적용), 매물 필터 한 줄 정리.
- 데모 폴백(DEMO_POSTS) + 예시글 시드(sample_posts).

## 게시판 고도화 — 완료
- 이미지 첨부: Post.images(JSON), 업로드는 /listings/upload 재사용(스토리지 추상화). 카드 썸네일·상세 갤러리.
- @단지 연결: Post.complex_name/property_type/lawd_cd. 글쓰기 단지 검색 picker, 상세 ‘단지 시세 보기’→단지 상세.
- 베스트: /community/best(주간 like+comment 상위). 목록 상단 ‘이번 주 베스트’ 섹션.
- 내 활동: /community/mine(내 글·댓글). 게시판 ‘전체글/내 활동’ 탭. 목록 mine 필터.
- 신규 컬럼은 db.session._ensure_columns로 기존 테이블에 안전 추가(SQLite/PG ALTER, idempotent).

## 게시판 — 대댓글·정렬·수정 추가
- 대댓글: Comment.parent_id(1단계 평탄화). 답글 입력, 들여쓰기 표시.
- 댓글 정렬: 등록순/최신순(최상위 기준, 답글은 시간순).
- 글 수정: PUT /community/posts/{id}(작성자). PostForm 수정 겸용(프리필).
- 댓글 수정/삭제: PUT/DELETE /community/comments/{id}(작성자), 인라인 편집.
- 신규 컬럼(comments.parent_id)도 _ensure_columns로 안전 추가.

## 게시판 — 알림·스크랩·작성자 정보 (완료)
- 알림(Notification): 내 글 댓글 / 내 댓글 답글 시 생성(본인·중복 제외). 헤더 🔔+미읽음 배지, 알림 패널(열면 일괄 읽음), 클릭→해당 글. 인덱스(account_id,created_at)/(account_id,is_read). 현재는 폴링(unread_count).
- 스크랩(Bookmark): 글 상세 북마크 토글, 게시판 '스크랩' 탭. owner=acct:<id>|device, uq(owner,post_id). 목록은 스크랩 순서 유지.
- 작성자(AuthorView): 닉네임 클릭→작성자 글/배지/통계(/community/authors/{id}). 배지=글 수 기준(새내기/회원/활발/베테랑).
- 확장성: 신규 테이블 create_all 자동 생성, 인덱스/유니크로 중복·조회 최적화, N+1 회피(작성자/스크랩 단일 쿼리), denormalized message로 알림 조인 불필요.
- 향후: 실시간 알림(SSE/WebSocket/푸시)로 폴링 대체, 알림 타입 확대(좋아요/멘션), 작성자 팔로우.

## 확장성 개선 (6대 구조 항목)
순서: ③원자카운터 → ②시세 사전집계·캐시 → ⑤마이그레이션 일원화 → ⑥실거래 정정/해제 → ④검색 인덱스 → ①프런트 빌드/SEO.
- [완료] ③ 원자적 카운터: 조회수·댓글수·좋아요·신고수를 read-modify-write → SQL `UPDATE ... SET x = coalesce(x,0)±1`(좋아요 감소는 case로 0 하한). 동시 요청 lost-update/행잠금 경합 제거. like_count·report_count는 갱신 후 재조회로 정확값 반환.
- [완료] ② 시세 집계 캐시(데이터 버전 기반): stats 20개 함수에 @stat_cached. 같은 데이터 버전 안에서 집계 1회 계산→이후 캐시 제공(매 요청 전체 스캔+Python median 제거). 키에 data_version 포함, 수집/지오코딩 시 bump_data_version()으로 즉시 무효화. single-flight로 스탬피드 방지, 반환 deepcopy로 변형 안전, TTL 600s 백스톱. 출력 형식·수치 불변. (다음 심화 여지: PriceStat 영구 사전집계 테이블·Redis 공유 캐시·LRU 상한)
- [완료] ⑤ 마이그레이션 일원화: 베이스라인 0002_baseline 추가(Base.metadata 에서 전체 생성, checkfirst 멱등) → alembic 이 권위 소스. scripts/db_upgrade.py(설정 URL 기반 upgrade/stamp/current/history). 운영=alembic upgrade head, dev=create_all(스키마 동일). 기존 create_all DB 도 upgrade head 멱등 안전 / stamp head 로 편입. env.py target_metadata=Base.metadata 로 이후 autogenerate 지원.
- [완료] ⑥ 실거래 정정·해제 반영: 해제여부/해제사유발생일 파싱(is_canceled/canceled_date), identity_key(금액 제외)로 정정·해제 매칭. upsert v2 = 해제표시/정정갱신/멱등skip/신규. 집계·검색에서 isnot(True)로 해제 제외(NULL 안전). backfill_identity_keys로 기존행 매칭 활성화. 변경 시 캐시 버전 bump. 스키마 0003_tx_cancel.
- [예정] ④ 검색 pg_trgm/형태소 인덱스(선두 와일드카드 LIKE 풀스캔 개선).
- [별도 트랙] ① 프런트 Vite/Next 빌드 + SSR/SEO(빌드 환경 필요).
