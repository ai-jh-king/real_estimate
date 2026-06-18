# 프런트엔드·UI 컨벤션 (app/web/index.html) — skills

## 구조
- **단일 파일**: `index.html` 하나에 React 18 + Babel(CDN), Pretendard 폰트. 빌드 없음.
- 백엔드 미연결/오프라인이면 **DEMO 폴백**(`DEMO_TX`, `demoBoard()`, `demoRanking()`, `demoDetail()`, `demoHeatmap()`)으로 동작. 폴백 데이터는 항상 `is_sample/모의` 배지.
- API 베이스 `API`. 모든 fetch는 `.catch(()=>폴백)`로 감싼다(앱이 안 깨지게).

## ⚠️ 절대 규칙: 렌더 안에서 컴포넌트 정의 금지
> 예외(허용): 리스트 항목을 인라인으로 그릴 땐 **컴포넌트가 아니라 "JSX를 반환하는 렌더 함수"**(예: `renderCmt(c, reply)`)를 쓴다. 새 컴포넌트 타입이 아니므로 리마운트가 없어 입력 포커스가 유지된다. (커뮤니티 댓글/대댓글이 이 패턴)

- 입력 컴포넌트(예: `LoanField`, `Sel`)를 **부모 함수 안에서 정의하면** 매 렌더마다 새 함수 → React가 언마운트/리마운트 → **입력 포커스가 빠진다**(한 글자마다 끊김).
- 반드시 **모듈 레벨**에 정의하고 props로 값을 받는다. (과거 Loan의 `Field` 내부 정의가 이 버그를 유발 → `LoanField`로 분리해 해결.)

## 상태·동기화
- `device_id`는 `safeStore`(localStorage→메모리 폴백). 개인화는 device 스코프 fetch + **낙관적 업데이트 + best-effort PUT/POST**.
- 단위(㎡/평)는 `UnitCtx` + `useUnit()` + `fmtArea(m2, unit)`. 설정은 `/me/prefs`에 저장(`prefsLoaded` ref로 초기 로드 중 덮어쓰기 방지).
- 탭 전환은 `tab` 상태. 구 클릭 이동은 `goGu(guName)`(→ 시세 탭 + 해당 구 필터).

## 디자인 토큰
- 배경: 은은한 그라데이션(민트→라벤더), 카드는 **반투명+blur(frosted)**.
- 브랜드 `TEAL=#0F766E`(= CSS `--teal`). 헤더는 jade-teal 그라데이션.
- 등락색: 상승 `UP=#C8322A`(▲), 하락 `DOWN=#1E5FC4`(▼). `MUTED/INK` 보조.
- 구 색상 `GU_COLORS`(상당 파랑/서원 주황/흥덕 초록/청원 보라) — 그래프·막대·헤더 공통.

## 넘침·정렬 방지
- 숫자는 `.num{white-space:nowrap}`(금액 줄바꿈 방지). 가격 칸은 `flex:none`.
- 가변 영역은 `minWidth:0` + `overflow:hidden;textOverflow:ellipsis`. 제목 길면 `overflowWrap:anywhere`.
- 한 줄에 몰아넣지 말고 `flexWrap:wrap` 허용. 표는 `overflowX:auto` 래핑, 컬럼 폭 지정.

## 차트(의존성 없는 SVG)
- `DetailLine`(단일선), `MultiLine`(구별 다중선+범례, 빈 달 끊기). 좌표 변환 `X(i)/Y(v)`, y축 3틱.
- 지도: **네이버 지도 v3**(`?ncpKeyId=`, `useNaver` 훅, `navermap_authFailure` 처리). 지오코딩은 **네이버 우선**(+카카오 폴백), 인근 POI(반경 카테고리)는 카카오(네이버 동등 API 없음).

## 검증 루틴(매 수정)
1. babel 스크립트 블록 괄호 균형 `() {} []`.
2. 미정의 `<Capitalized>` 컴포넌트 0개.
3. `outputs/cheongju-ui.html`로 복사 후 재압축.

## 접이식 카드 / 시세 섹션
- `Collapsible({title,right,defaultOpen,children})` — 공통 접기/펼치기 카드(헤더 클릭 토글, ▾ 회전). 새 섹션은 이걸로 감싼다.
- 시세 탭: 거래유형 필터 제거 → **매매/전세/월세 `DealSection` 3개**(각 자체 페이징 5건 + 거래유형별 Histogram bare). 매매만 기본 펼침.
- ⚠️ 상태(페이지·열림)를 가진 섹션 컴포넌트는 **모듈 레벨**에 정의(렌더 내 정의 금지=리마운트).

## 랭킹 묶기/펼치기
- 매매가·평단가 순위는 `rankGroups`로 **같은 단지+면적(반올림㎡) 묶음** → 대표값=중앙값. `RankGroups`는 탭하면 개별 거래(날짜·층·가격) 펼침. 단독(무단지명)은 개별 유지.
- 대장아파트 TOP5는 홈 '구별 매매추이' 위 섹션.

## 전 섹션 접기/펼치기(전체 적용)
- 홈·소식·단지상세·랭킹지도·대출결과·관심/최근 등 **모든 주요 카드 섹션을 `Collapsible`로 통일**(기본 `defaultOpen={true}`). 헤더 클릭 토글.
- `SecTitle`은 더 이상 사용 안 함(정의는 유지). 새 섹션도 `<Collapsible icon title defaultOpen>…</Collapsible>` 패턴 사용.

## 단지 상세 = (아파트 × 면적)
- 상세는 단지 요약(전체 최근가·전세가율·면적타입 수) + **면적별 `AreaSection`**(최근가·중앙값·전저점/전고점·전세가율·평단가·면적 추이·최근거래)로 구성.
- **층별/면적별 평단가 섹션 제거**, 단지 전체 추이·전체 최근거래 제거(면적 단위로 흡수).
- **대출 탭 삭제** → 상세 하단 `대출 계산` 접이식에 통합. `<Loan initialPrice=면적최근가/>`, 면적 칩/‘이 면적으로 대출 계산→’ 버튼으로 매매가 자동 입력(선택 시 key 변경→펼침+재초기화).
- 백엔드 `complex_detail.areas`(=_area_block) 사용. 데모 `demoDetail`도 동일 areas 제공.

## 매물 사진 스토리지 + floating 뒤로
- 사진은 폼에서 `POST /listings/upload`(multipart)로 보내 **외부/로컬 스토리지 URL**을 받아 photos에 저장(원본 base64 미저장). 실패 시 데이터URL 폴백(오프라인 미리보기).
- 스토리지는 `app/services/storage.py`가 설정 `storage_backend`(local|s3)로 분기. local은 `/uploads` 정적 서빙, s3는 boto3(지연 import). 키는 .env.
- `BackBtn`을 **floating pill**(position:fixed, 좌하단, nav 위)로 재정의 → 상세·매물등록·매물상세 전부 일관 적용.
