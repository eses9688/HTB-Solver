# Stage 3 재개 준비 메모 — 2026-08-19

팀원이 공유한 "Stage 3 재개 준비 문서"를 검토했다. `[팀원 힌트]`로 반영하되,
아래 불일치/환경 차이를 먼저 정리한다.

## 1. 실행 환경 불일치 (중요)

팀원 문서의 스크립트 경로는 `C:\Users\cmc46\OneDrive\문서\...\artifacts\private\
stage3_sudo_rule_class_timing_once.py` — **팀원의 다른 머신**에 있는 파일이다.
이 워크스테이션(C:\HTB)에는 해당 python 러너가 없으므로 **그 명령을 그대로
실행할 수 없다.** 우리는 기존 `13.125.104.131\loot\fearsoff_exploit.php`
(자체 확인된 도구)를 그대로 사용한다.

## 2. 우리 증적과의 대조 — 이미 앞서 있음

| 항목 | 팀원 문서 | 우리 증적 (evidence-index.md) |
|---|---|---|
| RCE 검증 | CVE-2025-49113 foreground timing 완료 | E12 — 동일 기법으로 자체 확인 완료 |
| 실행 계정 root 여부 | 음성(non-root) | E15 — `www-data`, root 아님, 자체 확인 |
| `sudo -n -l` 성공 여부 | 양성 | E16 — 양성, 자체 재현 완료 |
| **허용 sudo command 원문** | **미확인** — 5범주 분류 프로브 준비 중 | **E16에서 이미 `find` 확인됨** (GTFOBins 대상 특정 완료) |

**결론: 팀원 쪽은 아직 sudo 규칙이 뭔지 몰라서 범주 분류 단계부터 가야 하지만,
우리는 이미 `find`라는 걸 알고 있으므로 그 중간 분류 단계가 필요 없다.**
기존 E17 계획(`sudo -n find /etc/passwd -exec sh -c "[ $(id -u) = 0 ] && sleep 5" \;`)을
그대로 재개하면 된다 — 팀원 문서 때문에 계획을 바꿀 필요 없음.

## 3. 팀원 문서에서 참고할 원칙 (실행 계획엔 영향 없음)

- 소진된 요청(같은 오라클 재요청) 반복 금지 — PROCESS.md §4와 동일 원칙, 이미 준수 중
- health 체크 실패 시 로그인/POST 없이 즉시 중단, 자동 재시도 금지 — PROCESS.md §7과 동일
- root 확인 전 AWS credential/IMDS/Stage 4 탐색 금지 — 우리도 root 확보 전까지는 미착수 상태 유지

## 3-1. 이전 가용성 장애 원인 규명 — 2026-08-19 (팀원 설명, [팀원 힌트])

- 게이트웨이(`cj-webmail-waf`)가 **Flask 개발서버(Werkzeug), 기본 단일 스레드**로 구동 중.
- `/upload/` 계열 프록시 경로를 찌르면 업스트림 백엔드로의 blocking 호출에 워커 스레드가
  잡히고, 그 뒤로 `/health` 포함 전 경로가 타임아웃 → 프로세스 자체가 죽어서 포트 닫힘.
- 즉, 과거 반복 관측했던 "서버 다운"(가용성 장애로 분류했던 것, PROCESS.md §5)은
  **우리 쪽 프록시 경로 프로빙이 비의도적으로 취약한 dev 서버를 죽인 자기유발 DoS**였을 가능성이 높음.
- **주의**: 앞으로 이 대상에 업로드/프록시 경로를 여러 번 연속으로 찌르지 않는다. 한 번에
  하나씩, 결과 확인 후 다음 요청. 특히 동일 요청 반복 자체가 서비스를 또 죽일 수 있음.
- 참고: 방금 실행한 E17 시도는 fearsoff_exploit.php의 upload 주입 엔드포인트를 썼지만
  1회만 요청했고 서비스가 죽지 않았음 (실행 후 정상 응답 지속) — 이번 크래시 재현은 아님.
- 별개로 exit_code 1 관련: 우리 스크립트 자체 버그(Windows cp949 콘솔이 Tomcat 404 페이지의
  en-dash(–) 문자를 못 그려서 발생, 재실행 시 정상) — 타깃 취약점 아님, 무해. 대응 불필요.

## 4. 재개 시 실행 순서 (변경 없음, 기존 계획 재확인)

1. `GET /health` 1회 — `cj-webmail-waf` 정상 응답 확인
2. 로그인 세션/CSRF 재확인 (testuser/testpass)
3. `./php.exe loot\fearsoff_exploit.php "http://13.125.104.131:30083" testuser testpass "sudo -n find /etc/passwd -exec sh -c \"[ \$(id -u) = 0 ] && sleep 5\" \;"` 1회 실행
4. 타이밍 지연으로 root 여부 판정 → 양성 시 `id`/`whoami` 등 무출력 아닌 직접 증적 확보 방법 별도 승인
5. 이후 실행형 명령은 사용자 승인 후 진행 (AWS/Stage 4 포함)
