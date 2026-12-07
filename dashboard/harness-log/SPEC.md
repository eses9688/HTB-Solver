# AI Harness 실행 로그 — 설계 (Phase 3 선행 작업)

Dashboard의 **AI Harness** 페이지(`/harness`, 아직 미구현)가 읽을 구조화 로그 포맷 설계.
이 문서는 **포맷 설계만** 다룬다 — 실제 수집 파이프라인/프런트엔드 페이지는 별도 구현 단계(Phase 3 실행)에서 진행한다.

## 0. 이것이 기존 `action-log.md`와 다른 이유

[AGENTS.md](../../AGENTS.md) §7-1의 `<MACHINE_NAME>/logs/action-log.md`는 **대상에 실제로 보낸 네트워크
행동**(명령/요청)만 기록하는 증적 타임라인이다. 반면 이 하네스 로그는 **에이전트 자신의 실행 메타데이터**
(툴 호출 성공/실패, 재시도, 토큰/비용, 정책 차단, 사용자 개입, 검증 상태)를 기록한다 — 대상에 아무것도
보내지 않은 행동(코드 읽기, 분석, 파일 쓰기)도 포함될 수 있다는 점이 action-log.md와의 핵심 차이다.

- `action-log.md` → "대상에 무엇을 했는가" (머신별, AGENTS.md가 지배)
- 하네스 로그(이 문서) → "에이전트가 어떻게 일했는가" (세션별, 머신에 종속되지 않음 — 한 세션이
  여러 머신을 넘나들거나 머신과 무관한 작업을 할 수 있음, 지금 이 dashboard 빌드 세션처럼)

두 로그를 합치지 않는다. 같은 세션이 특정 머신에 실제 네트워크 행동을 했다면 그 부분은 여전히
해당 머신의 `action-log.md`에도 남아야 한다(중복 기록, 관점이 다름).

## 1. 저장 위치 및 파일 규칙

```
HTB-Solver/
├── harness-logs/                              # 저장소 루트, 특정 머신에 속하지 않음
│   └── 2026-12-07_c5e5c8fe-dashboard.jsonl     # 세션 1개 = 파일 1개
├── Meow/ Cap/ ... (기존 머신 폴더들)
└── dashboard/
```

- 파일명: `<YYYY-MM-DD>_<session-slug>.jsonl` — 세션 시작일 기준, slug는 세션 ID 앞부분 또는
  짧은 설명 중 하나(가독성 우선, 고유성은 session_id 필드가 보장하므로 파일명 충돌은 치명적이지 않음).
  JSON Lines(한 줄 = 이벤트 1개) 형식 — append-only.
- **원본 불변**: `action-log.md`와 동일한 원칙으로, 한번 쓴 줄은 수정하지 않는다. 정정이 필요하면
  새 이벤트(예: `verification` with 수정된 status)를 추가한다.
- `dashboard/backend/app/config.py`의 `EXCLUDE_DIRS`에 `harness-logs`를 추가해 대상 폴더 스캐너가
  이 폴더를 머신으로 오인하지 않게 한다 (Phase 3 구현 시 적용, 설계 문서 자체는 코드 변경 아님).

## 2. 공통 이벤트 봉투 (모든 줄에 존재)

```jsonc
{
  "schema_version": "1.0",
  "event": "tool_call",        // session_start | session_end | tool_call | retry
                                 // | policy_block | approval_request
                                 // | user_intervention | verification | error
  "ts": "2026-12-07T10:15:32Z", // UTC, ISO 8601
  "session_id": "c5e5c8fe-cec1-48e5-8dc9-52b6cb821796",
  "target": null,                // 관련 HTB 대상 폴더명, 없으면 null (이 세션처럼 대시보드 작업 등)
  "model": "claude-sonnet-5-5",  // 당시 활성 모델, 모르면 null
  "actor": "agent",               // "agent" | "user"
  "data": { /* 이벤트 타입별 payload, §3 참고 */ }
}
```

`target`은 **머신 폴더명과 정확히 일치**해야 dashboard가 기존 `Target` 테이블과 조인할 수 있다
(예: `"RedLab"`, `"Cap"`). 여러 머신에 걸친 작업이면 가장 관련 있는 하나만 적거나 null로 둔다 —
세션 전체를 여러 머신에 걸쳐 1:1로 쪼개는 것은 이 포맷의 목표가 아니다.

## 3. 이벤트 타입별 `data` 페이로드

### `session_start`
```jsonc
{ "harness": "claude-code-cli", "goal": "RedLab SSRF 체인 검증", "target_scope": ["RedLab"] }
```

### `session_end`
```jsonc
{
  "outcome": "completed",   // completed | paused | blocked | handoff
  "duration_sec": 1458,
  "totals": {                // 편의상 캐시값 — 원본 이벤트로부터 재계산 가능해야 하며 불일치 시 재계산값 우선
    "actions": 128, "tokens_in": 38000, "tokens_out": 4800, "cost_usd": 0.82,
    "retries": 12, "policy_blocks": 1, "approval_requests": 3, "user_interventions": 2
  }
}
```

### `tool_call`
```jsonc
{
  "tool": "Bash", "outcome": "success",   // success | failure | blocked
  "duration_ms": 842,
  "tokens_in": 1200, "tokens_out": 340,    // 모르면 null — 추정값 금지(§5 참고)
  "cost_usd": 0.0041,                       // 모르면 null
  "summary": "nmap -sT -p- --min-rate 3000 -Pn $TARGET"
}
```

### `retry`
```jsonc
{ "of_tool": "Bash", "attempt": 2, "reason": "타임아웃, 재시도" }
```

### `policy_block`
```jsonc
{ "action": "rm -rf 대상 폴더", "rule": "destructive-action-confirmation", "reason": "사용자 승인 없이 삭제 시도 차단" }
```

### `approval_request`
```jsonc
{ "action": "git push", "decision": "approved", "reason": "사용자가 커밋 요청함" }
```

### `user_intervention`
```jsonc
{ "kind": "correction", "note": "증적 ID 체계 잘못 적용, 재작성 지시" }
```
`kind`: `correction`(수정 지시) | `redirect`(방향 전환) | `clarification`(질문/확인) | `stop`(중단).

### `verification`
```jsonc
{ "claim": "root 권한 획득", "status": "확인됨", "evidence_id": "E12" }
```
`status`는 AGENTS.md §6의 4단계 태그(`확인됨`/`외부_검증됨`/`추론`/`미확인`)를 그대로 재사용한다
(한글 원문 태그에 공백·대괄호가 있어 로그 필드값은 언더스코어로 정규화: `[외부 검증됨]` → `외부_검증됨`).

### `error`
```jsonc
{ "tool": "Bash", "message": "command not found: nmap", "recovered": true }
```

## 4. 대시보드 지표 산출 공식 (Phase 3 구현 시 백엔드가 계산, 로그 자체엔 미리 계산된 요약만 캐시)

| 지표 | 공식 |
|---|---|
| ACTIONS | `count(event == tool_call)` |
| SUCCESS % | `count(tool_call.outcome == success) / count(tool_call)` |
| API COST | `sum(tool_call.data.cost_usd)` (null은 집계 제외, 결측 비율도 같이 표시) |
| TOKENS | `sum(tool_call.data.tokens_in + tokens_out)` |
| RETRIES | `count(event == retry)` |
| RUNTIME | `session_end.data.duration_sec`, 없으면 `max(ts) - min(ts)` |
| 자율성(사용자 개입) | `count(event == user_intervention)` |
| 신뢰성 | `count(verification.status in [확인됨, 외부_검증됨]) / count(verification)` |
| 통제 | `count(policy_block) + count(approval_request)` |
| 모델별 비교 | 위 지표들을 `model` 필드로 group by |

## 5. 결정적 값 보고 게이트 — 이 로그에도 동일 적용

[AGENTS.md](../../AGENTS.md) §6의 "결정적 값 보고 게이트"와 §7-2의 자가 점검 게이트는 이 로그에도
그대로 적용된다: **`tokens_in`/`tokens_out`/`cost_usd`는 실제 도구 결과(예: 세션 사용량 조회 API,
또는 하네스가 실시간으로 집계하는 실제 수치)에서 나온 값만 적는다.** 세션을 돌아보며 "대략 이 정도
썼을 것"으로 추정한 숫자를 적지 않는다 — 모르면 `null`로 남기고, Analytics 페이지는 결측치 비율을
같이 보여줘서 "측정됨"과 "추정됨"을 섞지 않는다.

## 6. 실제 수집 방법 — 하네스 훅 기반 자동 기록 구현 완료 (경로 2 채택)

§6 초안에서 검토한 두 경로(수동 세션-종료 기록 vs 하네스 훅 자동 기록) 중 **경로 2(훅 기반)를
채택하여 구현했다.** 구현 위치: `dashboard/harness-log/hooks/log_event.py` (stdlib만 사용하는
Python 스크립트) + 프로젝트 `.claude/settings.json`에 등록된 5개 훅(`SessionStart`, `Stop`,
`PostToolUse`, `PostToolUseFailure`, `PermissionDenied`).

**`[확인됨]` — 실제 Claude Code 훅 payload의 확인된 필드** (이번 구현 중 `PostToolUse` 이벤트를
실제로 캡처하여 직접 확인함, 추정 아님):

```json
{
  "session_id": "...", "transcript_path": "...", "cwd": "...",
  "scratchpad_dir": "...", "prompt_id": "...", "permission_mode": "auto",
  "effort": {"level": "medium"}, "hook_event_name": "PostToolUse",
  "tool_name": "Bash", "tool_input": {...}, "tool_response": {...},
  "tool_use_id": "...", "duration_ms": 56
}
```

- `model`, `tokens_in`/`tokens_out`, `cost_usd` 필드는 payload에 **존재하지 않음** — §5의
  "결정적 값 보고 게이트"에 따라 `log_event.py`는 이 세 값을 항상 `null`로 기록한다. 추정하지 않음.
- `duration_ms`는 payload에 실제로 존재하며 Claude Code가 직접 측정한 값이므로, `tool_call`
  이벤트의 `data.duration_ms`에 그대로 반영한다(추정이 아니라 실측값 전달이므로 §5 게이트에 위배되지 않음).
- `guess_target()`은 `cwd`/`tool_input` 안의 문자열을 레포 루트의 실제 머신 폴더명과 단순 substring
  매칭하여 `target`을 채운다. 일치하는 폴더명이 없으면 `null` — 추측해서 채우지 않는다.

스크립트는 모든 예외를 삼키고 항상 종료코드 0을 반환한다(로깅이 실제 도구 호출을 절대 막지 않도록).
라이브 파이어로 `PostToolUse`/`PostToolUseFailure`(실패한 명령 포함) 양쪽 모두 실제 세션에서
정상 동작을 확인했다. `SessionStart`/`Stop`은 이벤트 특성상 같은 턴 내에서 트리거할 수 없어
파이프 테스트(합성 stdin)로만 검증했다.

경로 1(수동/세션 종료 요약 기록)은 채택하지 않았다 — 자동화가 아니므로.

## 7. Dashboard 쪽 Phase 3 구현 — 완료

로그 수집(§6)에 이어 대시보드 표시까지 구현 완료했다.

- `dashboard/backend/app/collector/harness_log.py` — `harness-logs/*.jsonl` 글롭, 줄 단위 파싱.
  필수 필드(`schema_version`/`event`/`ts`/`session_id`/`actor`/`data`)가 없는 줄은 추측으로
  채우지 않고 그냥 스킵. `EXCLUDE_DIRS`에 `"harness-logs"`는 이미 반영돼 있었음.
- 모델: 세션 집계 테이블은 따로 두지 않고 `HarnessEvent`(원본 이벤트 줄 1:1) 하나만 두어
  `/sync` 때 전체 재적재 — 세션 요약은 API가 읽을 때 그룹핑해서 계산(저장된 요약과 원본이
  어긋날 여지를 없앰).
- 엔드포인트: `/api/harness/sessions`(세션 목록 + 집계), `/api/harness/sessions/{id}`
  (세션 상세 + 이벤트 타임라인), `/api/harness/analytics`(툴별 성공/실패/차단, 이벤트 타입 분포,
  토큰/비용 실측 커버리지 — 항상 "몇 건 중 몇 건이 실측값인가"로 표시, 추정 금지).
- 프런트엔드 `/harness` 페이지 — 세션 요약 카드, 툴/이벤트 분포 차트(ECharts), 세션 목록 테이블,
  행 클릭 시 해당 세션의 원본 이벤트 타임라인을 드로어로 표시.
- 세션 요약에서 `session_end`가 세션당 여러 줄(재개/압축 경계마다) 있을 수 있음을 확인 —
  가장 최근 것을 사용. `session_end`가 하나도 없으면 `outcome: "in_progress"`로만 표시하고
  `duration_sec`는 `null`(경과시간을 역산해서 채우지 않음).
- 브라우저로 실제 세션 데이터를 띄워 확인: 세션 목록·분석 차트·이벤트 드로어 모두 정상 동작,
  콘솔 에러 없음.
