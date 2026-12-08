# HTB-Solver Dashboard (Phase 1 MVP)

레드팀 관제센터 콘셉트의 저장소 시각화 대시보드. 기존 머신/챌린지 폴더(`notes/evidence-index.md`,
`HTB_<name>_Writeup.md`, `README.md` 등)를 읽기 전용으로 파싱해 보여주며, 저장소 파일은 절대 수정하지 않는다.

## 실행

백엔드:

```bash
cd dashboard/backend
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
```

프런트엔드:

```bash
cd dashboard/frontend
npm install
npm run dev
```

브라우저에서 `http://localhost:5173` 접속. 좌측 하단 "SYNC REPO" 버튼으로 저장소 변경사항 재수집.

## 구성

- `backend/app/collector/parser.py` — 대상 폴더 탐지, writeup "종합 판정"/"상태" 파싱, evidence-index.md
  파이프 테이블 파싱. 저장소에 쓰기 없음.
- `backend/dashboard.db` — 파싱 결과 캐시(SQLite). gitignore 처리됨, 언제든 재생성 가능.
- `frontend/` — React + Vite + Tailwind v4. Overview / Targets / Target Detail(Evidence·Write-up 탭) / Evidence 페이지.

## Phase 2 (완료)

- **Operation Map** (`/operation-map`, React Flow) — 단일 머신은 독립 노드, CJ_CTF는
  `PROCESS.md`의 "다단계 체인 작업(A → B → C)" 문장을 파싱해 실제 문서화된 피벗 순서로
  그래프를 그림. `PROCESS.md`가 언급하지 않는 호스트 폴더(예: `13.209.81.83`, 별도 병합된 자료로
  추정)는 추측으로 체인에 끼워 넣지 않고 "문서화된 체인 순서 밖"으로 분리 표시.
- **Timeline** (`/timeline`) — 대상별로 `logs/action-log.md`(행동 단위, Turn/결과/증적ID 포함)가
  있으면 그걸 쓰고, 없으면 `notes/evidence-index.md`의 시각 컬럼으로 대체. 어느 소스를 썼는지와
  원본 시간대(UTC/KST)를 화면에 항상 표시.
- **Analytics** (`/analytics`, ECharts) — 대상 상태 분포, 대상별 증적 건수, 증적 민감도/확인상태
  분포. 전부 저장소 실데이터 집계, 가상 수치 없음.

## Phase 3 — 로그 설계 + 훅 기반 자동 수집 + Dashboard 표시 구현 완료

AI Harness 모니터링용 구조화 로그 포맷을 [`dashboard/harness-log/SPEC.md`](harness-log/SPEC.md)에
설계했다 ([schema.json](harness-log/schema.json), [example.jsonl](harness-log/example.jsonl) 포함,
예시 데이터는 스키마 검증까지 통과함). 핵심 요지:

- 저장 위치: 저장소 루트 `harness-logs/*.jsonl` (머신 폴더 아님 — `dashboard/backend/app/config.py`의
  `EXCLUDE_DIRS`에 이미 반영해 대상 스캐너가 이 폴더를 머신으로 오인하지 않게 해둠).
- 기존 `logs/action-log.md`(대상에 보낸 네트워크 행동)와는 별개 — 이 로그는 "에이전트가 어떻게
  일했는가"(툴 호출 성공/실패, 재시도, 토큰/비용, 정책 차단, 사용자 개입, 검증 상태).
- 토큰/비용 필드는 실제 조회값만 허용, 추정 금지 — AGENTS.md의 결정적 값 보고 게이트를 그대로 적용.
- **수집 파이프라인 구현 완료 (훅 기반, SPEC.md §6)**: [`dashboard/harness-log/hooks/log_event.py`](harness-log/hooks/log_event.py)
  가 프로젝트 `.claude/settings.json`에 등록된 `SessionStart`/`Stop`/`PostToolUse`/
  `PostToolUseFailure`/`PermissionDenied` 훅으로 매 턴 자동 실행되어 `harness-logs/*.jsonl`에
  append한다. 실제 세션에서 라이브 파이어로 검증함(성공/실패 툴 호출 모두). 확인된 사실: 훅 payload에
  `model`/토큰/비용 필드는 없어 항상 `null`로 기록되고, `duration_ms`는 실제로 존재해 실측값을 그대로 기록한다.
- **Dashboard 표시 구현 완료 (SPEC.md §7)**: `backend/app/collector/harness_log.py`가
  `harness-logs/*.jsonl`을 파싱해(스키마 필수 필드 없는 줄은 추측 없이 스킵) `harness_events`
  테이블에 적재 — `/sync` 호출 시 `sync_all()`이 같이 돌림. `/api/harness/sessions`,
  `/api/harness/sessions/{id}`, `/api/harness/analytics` 엔드포인트와 프런트엔드
  `/harness` 페이지(세션 목록 + 툴/이벤트 분포 차트 + 세션 클릭 시 이벤트 타임라인 드로어)가
  실제 로그 데이터로 동작함을 확인. 세션 요약은 `session_end`가 여러 번(세션 재개/압축 경계마다)
  기록될 수 있어 가장 최근 것을 사용하고, 없으면 `outcome: "in_progress"`로 표시할 뿐 지속시간을
  추정하지 않는다. `.claude/launch.json`에 `dashboard-backend` 프리뷰 설정 추가(PATH의 `python`
  사용 — 별도 venv 없이 FastAPI 등 의존성이 전역에 설치돼 있어야 함).

## Phase 4 — 포트폴리오 공개 모드 (마스킹, 구현 완료)

저장소 파일은 절대 수정하지 않고, API 응답을 내보내기 직전에만 정규식으로 치환하는 방식.

- `backend/app/mask.py` — `mask_text()`: IPv4 주소 → `<TARGET_IP>`(단, `127.0.0.1`/
  `169.254.169.254` 등 범용 상수는 제외), 32자리 hex 또는 `HTB{...}`/`flag{...}` →
  `[REDACTED — FLAG]`, `password:`/`비밀번호:`/`token:` 등 라벨 뒤 값, `자격 증명(...)`/
  `계정 정보(...)` 괄호 안 전체, FTP 로그의 `PASS xxx` 줄 → `[REDACTED]`.
- 적용 대상 엔드포인트: `/targets/{id}`, `/targets/{id}/evidence`, `/targets/{id}/writeup`,
  `/evidence`, `/timeline`, `/operation-map`, `/harness/sessions/{id}` — 모두 `?public=true`
  쿼리 파라미터로 토글. 프런트엔드는 매 요청에 자동으로 붙임(아래 참고).
- 프런트엔드: 사이드바의 "공개 모드" 버튼(`localStorage` 저장, 새로고침 후에도 유지) —
  켜면 모든 API 호출에 `public=1`이 자동으로 붙고, 상단에 경고 배너가 뜸.
- **한계(의도적으로 숨기지 않음)**: 정규식 기반 휴리스틱이라 완벽하지 않다 — 예를 들어
  `` `user` / `pass` 자격 증명이... `` 처럼 라벨이 값 "뒤"에 오는 문장은 현재 못 잡는다
  (실제 레포 데이터로 검증해 찾아낸 사례). UI 경고 배너에도 "정규식 기반, 완벽 보장 아님 —
  공개 전 직접 검수 필요"라고 명시함 — AGENTS.md가 요구하는 "확인되지 않은 것을 확인됐다고
  말하지 않는다" 원칙을 이 마스킹 기능 자체에도 적용한 것.

## 알려진 한계 (수정 완료)

- ~~Timeline을 대상 간에 섞어서 보여줄 경우 타임존(UTC vs KST)이...~~ → 실제로는 아직 대상 간
  통합 Timeline 뷰 자체가 없어 발생하지 않는 문제였음. 대상별 보기만 제공하고 각 행에 원본
  타임존(`tz_label`)을 항상 표시하는 현재 구조로 계속 피함. 대상 간 통합 뷰를 나중에 추가한다면
  그때 타임존 정규화가 필요.
- ~~CJ_CTF의 "AWS" 폴더가 Operation Map 노드로 안 잡힘~~ → **수정**: README.md의 "Quick Overview"
  표에서 PROCESS.md 체인(3단계) 밖의 번호 붙은 단계(예: `| **4** | AWS (DynamoDB) | ... |`)를
  추가로 읽어 `kind: "credential-pivot"` 노드로 표시. 네트워크 피벗이 아니라 탈취한 자격증명으로
  진입했다는 걸 레이블에 명시하고(`... (자격증명 재사용 진입)`), 체인의 마지막 노드에서 엣지로
  연결함. (`backend/app/collector/operation_map.py`)

## 상태 판정 로직 주의사항

- 머신 폴더마다 writeup 포맷이 다소 다름(`종합 판정:` vs `**상태:**`). 두 패턴 모두 인식한다.
  **수정**: 셋째 포맷(인식 못하는 판정 표현)을 만났을 때 더 이상 조용히 "작성중"으로 넘어가지
  않고, writeup 안에 "판정" 관련 텍스트가 있는데도 정규식이 못 잡으면 `작성중(판정 미인식)`으로
  구분해 표시함 — UI에서 실패(빨간색) 배지로 눈에 띔. (`backend/app/collector/parser.py`
  `detect_status()`, `frontend/src/components/StatusBadge.tsx`)
- **수정**: CJ_CTF(multi-stage)는 단일 writeup이 없는데, `*riteup*.md` 글롭이 `STAGE3_DETAILED_WRITEUP.md`를
  임의로 집던 문제. `find_writeup()`에서 multi-stage 대상은 글롭보다 README.md를 먼저 확인하도록
  순서를 바꿔 해결. (`backend/app/collector/parser.py`)
