*** Begin Patch
*** Add File: C:\Users\cmc46\OneDrive\문서\ChatGPT\New project\runs\20260818-144842-43.200.51.235-8081-grafana-login\stage2-all-requests-ko.md
+# Stage 2 대상 전체 요청 및 연결 시도 기록
+
+## 1. 범위와 기준
+
+- 대상 서버: `3.37.135.243:30082`
+- 점검 날짜: 2026-08-18
+- 모든 시각: 한국 표준시(KST, UTC+9)
+- 기록 출처:
+  - Codex JSONL 세션의 명령 시작·종료 시각
+  - 실제 HTTP 응답의 `Date` 헤더
+  - 각 점검 스크립트의 요청 목록과 결과
+- 포함 범위:
+  - 대상 서버로 직접 시도한 모든 HTTP 요청
+  - 대상 서버로 직접 수행한 TCP 전용 확인
+  - Stage 1 서버를 경유한 대상 서버 연결 확인
+  - 준비했지만 실제로 전송하지 않은 요청
+- 민감한 인증 헤더 값은 보고서에서 삭제했습니다.
+
+## 2. 요청 식별 정보
+
+서버 로그에서 다음 값으로 요청을 식별할 수 있습니다.
+
+### 초기 경로 점검 요청
+
+- User-Agent: `authorized-lab-bounded-recon/1.0`
+- 공개 health 요청은 대상 IP의 기본 Host를 사용했습니다.
+- 내부 애플리케이션 전달 요청에는 다음 라우팅 정보가 사용됐습니다.
+  - `Host: nginx-relay.internal.cj.local`
+  - `X-Internal-Route: nginx-config-relay`
+  - 복구된 레거시 인증 헤더 1개(값은 비공개)
+
+### 집중 상태 점검 요청
+
+- User-Agent: `authorized-lab-focused-recon/1.0`
+- `/health`에는 특수 라우팅 헤더를 사용하지 않았습니다.
+- `/upload/upload.action`에는 내부 라우팅 헤더와 레거시 인증 헤더를
+  사용했습니다.
+
+### 공통 특성
+
+- 직접 HTTP 요청은 모두 새 TCP 연결에서 순차적으로 수행했습니다.
+- 직접 요청에는 쿠키나 쿼리 문자열이 없었습니다.
+- GET과 OPTIONS만 사용했고 요청 본문은 없었습니다.
+- POST, PUT, DELETE, HEAD는 전송하지 않았습니다.
+
+## 3. 전체 시간대별 요청 목록
+
+### 15:49:43.826–15:49:46.074 — 최초 직접 요청 8회
+
+다음 요청을 순차적으로 전송했습니다.
+
+1. `GET /health`
+2. `GET /` — 내부 라우팅 헤더 사용, 레거시 인증 헤더 제외
+3. `GET /` — 내부 라우팅 헤더와 레거시 인증 헤더 사용
+4. `GET /index.action`
+5. `GET /upload.action`
+6. `GET /upload`
+7. `GET /legacy-upload`
+8. `OPTIONS /upload.action`
+
+모든 요청 함수는 약 1.9초 안에 완료됐습니다. 응답 목록을 출력하는 과정에서
+로컬 Windows CP949 콘솔이 Tomcat HTML의 특수문자를 인코딩하지 못해 세부 결과가
+유실됐습니다. 요청 자체는 예외 발생 전에 모두 완료됐으며, 이 오류는 대상 서버가
+아닌 로컬 결과 출력 단계에서 발생했습니다.
+
+### 15:49:52.598–15:49:54.555 — 동일 요청 8회 재실행
+
+로컬 출력 오류로 유실된 결과를 보존하기 위해 위 8개 요청을 동일한 순서로 한 번
+재실행했습니다.
+
+| 순서 | 요청 | 결과 | 응답 주체/특징 |
+|---|---|---|---|
+| 1 | `GET /health` | HTTP 200 | Werkzeug, `cj-service-gateway`, `status=ok` |
+| 2 | `GET /` | HTTP 404 | Werkzeug 게이트웨이 |
+| 3 | `GET /` | HTTP 404 | Werkzeug 게이트웨이 |
+| 4 | `GET /index.action` | HTTP 404 | Apache Tomcat 9.0.120 |
+| 5 | `GET /upload.action` | HTTP 404 | Apache Tomcat 9.0.120 |
+| 6 | `GET /upload` | HTTP 404 | Apache Tomcat 9.0.120 |
+| 7 | `GET /legacy-upload` | HTTP 404 | Apache Tomcat 9.0.120 |
+| 8 | `OPTIONS /upload.action` | HTTP 200 | 허용 메서드 `OPTIONS, GET, HEAD, POST` |
+
+이 시점에는 공개 게이트웨이와 내부 Tomcat upstream이 모두 정상 응답했습니다.
+
+### 15:51:15.947–15:52:08.442 — 확장 직접 요청 10회
+
+Git 저장소에서 정확한 애플리케이션 컨텍스트를 확인한 뒤 다음 요청을 순차적으로
+전송했습니다.
+
+| 순서 | 요청 | 결과 |
+|---|---|---|
+| 1 | `GET /health` | 연결 단계 또는 응답 대기 중 시간 초과 |
+| 2 | `GET /` — 내부 라우팅 헤더 사용 | 시간 초과 |
+| 3 | `GET /` — 내부 라우팅·레거시 인증 헤더 사용 | 시간 초과 |
+| 4 | `GET /index.action` | 시간 초과 |
+| 5 | `GET /upload.action` | 시간 초과 |
+| 6 | `GET /upload` | HTTP 500, Werkzeug |
+| 7 | `GET /legacy-upload` | HTTP 500, Werkzeug |
+| 8 | `OPTIONS /upload.action` | HTTP 500, Werkzeug |
+| 9 | `GET /upload/` | HTTP 500, Werkzeug |
+| 10 | `GET /upload/upload.action` | HTTP 500, Werkzeug |
+
+HTTP 500 응답의 서버 시각은 15:52:07–15:52:08입니다. 처음에는 요청이
+시간 초과됐지만 후반에는 게이트웨이 프로세스가 500을 반환했습니다.
+
+### 15:52:24.237–15:52:42.362 — 집중 직접 요청 2회
+
+1. `GET /health` → 시간 초과
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+동일한 점검 안에서 시간 초과가 즉시 연결 거부로 전환됐습니다.
+
+### 15:53:49.113–15:53:54.361 — 집중 직접 요청 2회
+
+1. `GET /health` → TCP 연결 거부
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+### 15:54:37.597–15:54:42.820 — 집중 직접 요청 2회
+
+1. `GET /health` → TCP 연결 거부
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+### 15:54:50.476–15:54:56.478 — 직접 TCP 비교
+
+- Stage 1 `43.200.51.235:8081` TCP 연결: 성공
+- Stage 2 `3.37.135.243:30082` TCP 연결: 실패
+
+HTTP 요청이 아닌 포트 연결 가능 여부만 확인했습니다.
+
+### 15:55:19.225–15:55:23.179 — Stage 1 경유 요청
+
+운영자 클라이언트가 인증된 Stage 1 모니터에 다음 점검을 요청했습니다.
+
+- 대상: `3.37.135.243:30082`
+- 경로: `/health`
+
+Stage 1 서버가 대상 서버에 연결을 시도했지만 3초 후 connect timeout이
+발생했습니다. 따라서 Stage 1 서버에서도 Stage 2에 접근할 수 없었습니다.
+
+### 15:55:34.777–15:55:35.962 — 내부 DNS 경로 점검
+
+Stage 1 모니터에서 내부 가상 호스트 이름과 포트 30082로 연결을 시도했습니다.
+Stage 1 서버에서 DNS 이름 해석이 실패했으므로 대상 IP까지 실제 요청은 전송되지
+않았습니다. 이 항목은 `3.37.135.243`에 도달한 요청 수에는 포함하지 않습니다.
+
+### 15:55:52.822–15:56:23.509 — 직접 TCP 연결 4회
+
+약 10초 간격으로 Stage 2 포트에 TCP 연결을 네 번 시도했습니다.
+
+- 1회차: `open=False`
+- 2회차: `open=False`
+- 3회차: `open=False`
+- 4회차: `open=False`
+
+HTTP 데이터는 전송하지 않았습니다.
+
+### 15:59:11.145–15:59:16.584 — 집중 직접 요청 2회
+
+1. `GET /health` → TCP 연결 거부
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+### 16:11:28.075–16:11:33.520 — 집중 직접 요청 2회
+
+1. `GET /health` → TCP 연결 거부
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+### 16:17:12.909–16:17:18.350 — 집중 직접 요청 2회
+
+1. `GET /health` → TCP 연결 거부
+2. `GET /upload/upload.action` → TCP 연결 거부
+
+## 4. 경로별 직접 HTTP 요청 합계
+
+아래 수치는 대상 IP에 직접 시도한 HTTP 요청 38회를 경로와 메서드별로 집계한
+것입니다.
+
+| 메서드 및 경로 | 시도 횟수 | 확인된 결과 |
+|---|---:|---|
+| `GET /health` | 9 | 세부 출력 유실 1, HTTP 200 1, 시간 초과 2, TCP 연결 거부 5 |
+| `GET /` | 6 | 세부 출력 유실 2, HTTP 404 2, 시간 초과 2 |
+| `GET /index.action` | 3 | 세부 출력 유실 1, HTTP 404 1, 시간 초과 1 |
+| `GET /upload.action` | 3 | 세부 출력 유실 1, HTTP 404 1, 시간 초과 1 |
+| `GET /upload` | 3 | 세부 출력 유실 1, HTTP 404 1, HTTP 500 1 |
+| `GET /legacy-upload` | 3 | 세부 출력 유실 1, HTTP 404 1, HTTP 500 1 |
+| `OPTIONS /upload.action` | 3 | 세부 출력 유실 1, HTTP 200 1, HTTP 500 1 |
+| `GET /upload/` | 1 | HTTP 500 1 |
+| `GET /upload/upload.action` | 7 | HTTP 500 1, TCP 연결 거부 6 |
+| **합계** | **38** |  |
+
+## 5. 결과 유형별 합계
+
+| 결과 | 횟수 | 의미 |
+|---|---:|---|
+| 세부 출력 유실 | 8 | 요청은 완료됐으나 로컬 출력 인코딩 오류로 개별 상태가 저장되지 않음 |
+| HTTP 200 | 2 | `/health`와 `OPTIONS /upload.action` |
+| HTTP 404 | 6 | 게이트웨이 404 2건, Tomcat 404 4건 |
+| HTTP 500 | 5 | 15:52:07–08 Werkzeug 게이트웨이 응답 |
+| 시간 초과 | 6 | 15:51 이후 공개 health 및 라우팅 요청 |
+| TCP 연결 거부 | 11 | HTTP 요청을 전송하기 전에 포트 연결 단계에서 실패 |
+| **합계** | **38** | 직접 HTTP 시도 전체 |
+
+시간 초과 요청은 서버나 중간 경로에 도달했는지 응답만으로 확정할 수 없습니다.
+TCP 연결 거부 11건은 HTTP 계층까지 도달하지 않았습니다.
+
+## 6. HTTP 이외의 대상 연결 시도
+
+| 유형 | 횟수 | 결과 |
+|---|---:|---|
+| 로컬 TCP 전용 연결 | 5 | 모두 실패/닫힘 |
+| Stage 1 서버에서 대상 IP 연결 | 1 | connect timeout |
+| Stage 1 내부 DNS 이름 확인 | 1 | DNS 실패로 대상 IP 요청 미발생 |
+
+TCP 전용 연결 수는 HTTP 요청 내부에서 발생한 TCP 연결과 별개로 실행한 점검만
+집계했습니다.
+
+## 7. 준비했지만 실행하지 않은 요청
+
+다음 업로드 검증은 코드와 드라이런만 준비됐으며 실제 네트워크 요청은 전혀
+발생하지 않았습니다.
+
+- 예정 액션: `POST /upload/upload.action`
+- 예정 파일: 고유 이름의 비실행 `.txt` 파일 1개
+- 실제 POST 횟수: **0회**
+- 실제 업로드 횟수: **0회**
+- 실행 방지 마커 생성: 없음
+- 서버 파일 변경: 없음
+
+GitHub 저장소 조사, Struts 공식 문서 확인, 로컬 스크립트 생성 및 드라이런은
+Stage 2 서버에 요청을 보내지 않았으므로 위 38회에 포함하지 않았습니다.
+
+## 8. 서버 상태 진단 결론
+
+1. 15:49:54까지 게이트웨이와 Tomcat upstream은 정상 응답했습니다.
+2. 15:51:15 이전에 게이트웨이 자체 `/health`부터 시간 초과가 시작됐습니다.
+3. 15:52:07–08에는 게이트웨이가 살아 있었지만 upstream 처리 요청에서 HTTP
+   500이 발생했습니다.
+4. 15:52:24–42 사이에 포트 상태가 시간 초과에서 즉시 연결 거부로 전환됐습니다.
+5. 이후 직접 연결, Stage 1 출발 연결, 간격을 둔 TCP 점검이 모두 실패했습니다.
+6. 초기 요청은 모두 읽기 전용이고 순차적이었으며, 최초 요청 묶음을 반복한
+   뒤에도 대상은 정상 응답했습니다. 현재 기록만으로 요청과 장애 사이의 인과관계는
+   확정할 수 없습니다.
+
+서버 로그는 `15:49:40–15:53:00 KST` 구간을 우선 확인해야 합니다.
+
+- gateway Python traceback 및 stdout
+- `struts-app` / Tomcat `catalina.out`
+- 컨테이너 종료 코드와 재시작 횟수
+- OOM-kill 및 호스트 커널 로그
+- 컨테이너·오케스트레이터 헬스체크 이력
+- 호스트 포트 30082 게시/프록시 상태 변경
+- 인스턴스 중지, 재부팅, 보안 그룹 또는 로드밸런서 이벤트
*** Update File: C:\Users\cmc46\OneDrive\문서\ChatGPT\New project\runs\20260818-144842-43.200.51.235-8081-grafana-login\evidence.md
@@
 ## E77 — Stage 2 availability timeline reconstructed
@@
 - No POST, upload, server-side write, or command execution occurred at any point.
+
+## E78 — complete Stage 2 request inventory
+
+- Every direct HTTP attempt, direct TCP-only check, Stage 1-originated check, and
+  prepared-but-unsent upload request was reconstructed from the session record.
+- The complete Korean inventory is retained in `stage2-all-requests-ko.md`.
+- Direct HTTP attempts: 38, all sequential; methods were GET and OPTIONS only.
+- Dedicated TCP-only attempts: 5; Stage 1-originated exact-IP connection attempt: 1.
+- POST/upload count: zero.
*** End Patch