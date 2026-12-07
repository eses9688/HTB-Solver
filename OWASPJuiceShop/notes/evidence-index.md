# Evidence Index — OWASP Juice Shop (localhost:3000)

대상: 로컬 Docker 컨테이너 `bkimminich/juice-shop:latest` (실행 버전 v20.2.0)
표기 규칙은 루트 `README.md` 기준 — 본 작업은 전부 `[자체 확인]` (직접 실행/응답으로 확보).

| ID | 단계 | 명령/요청 | 파일 경로 | 핵심 확인 내용 | 상태 |
|---|---|---|---|---|---|
| E01 | 환경구성 | `winget install Docker.DockerDesktop` + `docker run -d -p 3000:3000 bkimminich/juice-shop` | - | 컨테이너 기동, HTTP 200 확인 | 완료 |
| E02 | 정찰 | `GET /api/Challenges` | - | 챌린지 116개 전수, id/key/solved 매핑 확보 | 완료 |
| E03 | 정보노출 | `GET /metrics` | - | Prometheus 메트릭 전체 노출 → Exposed Metrics 솔브 | 완료 |
| E04 | 디렉터리 리스팅 | `GET /ftp/`, `/support/logs/`, `/.well-known/` | - | 평문 디렉터리 인덱스 노출 확인 | 완료 |
| E05 | Null Byte 우회 | `GET /ftp/<file>.bak%2500.md` 등 | `loot/encrypt.pyc` | 확장자 차단(.bak/.yml/.gg) 전부 우회, 5개 파일 평문 획득 | 완료 |
| E06 | 암호분석 | `pydisasm encrypt.pyc` → `scripts/marshal27_py27_parser.py` | `scripts/`, `loot/encrypt.pyc` | Python 2.7 marshal에서 RSA N(250자리)/e=65537 정확 추출 | 완료 |
| E07 | 인수분해 | factordb.com API 조회 | - | N = p×q (각 161자리 소수) 확인, FF(완전분해) | 완료 |
| E08 | 복호화 | `scripts/decrypt_rsa_announcement.py` | `loot/announcement_decrypted.md` | RSA 평문 복원, 숨은 URL `/#/tokensale-ico-ea` 발견(브라우저 필요해 미솔브) | 완료 |
| E09 | CSAF 분석 | `GET /.well-known/csaf/*`, `docker exec` 소스 확인(`verify.js`) | `loot/csaf/` | 패치 미적용 권고문(2021 hoek proto-pollution) 특정, 기대 해시값 `config.get('challenges.csafHashValue')` 직접 확인 | 완료 |
| E10 | SQLi | `POST /rest/user/login` email=`' --` | - | admin/bender/jim 인증 우회 | 완료 |
| E11 | SQLi UNION | `GET /rest/products/search?q=')) UNION SELECT ...` | - | Users 테이블(이메일+해시) 전체 덤프, sqlite_master 스키마 덤프 | 완료 |
| E12 | 비즈니스 로직 | `docker exec` 소스 확인(`order.js`, `coupon.js`, `insecurity.js`) | - | 쿠폰 생성 함수에 비밀키 없음(z85 인코딩뿐) 확인 → 임의 90% 쿠폰 생성 가능 | 완료 |
| E13 | 매스 어사인먼트 | `POST /api/Users` body에 `role:"admin"` | - | 가입 즉시 admin 권한 획득 | 완료 |
| E14 | IDOR | `GET /rest/basket/:id` (타 유저 bid) | - | 접근 허용 확인 | 완료 |
| E15 | 파라미터 오염 | `POST /api/BasketItems` body에 `BasketId` 키 중복 | - | 1차 소유권 검사 우회, 타 바구니에 아이템 추가 | 완료 |
| E16 | 소스 분석 | `docker exec juice-shop /nodejs/bin/node -e "..."` 반복 | `loot/routes_dump1.txt`(세션 스크래치패드, 리포 미포함) | `build/routes/*.js` 전수 조사로 `challengeUtils.solve(If)` 조건 다수 특정 | 완료 |

## 사용 도구

- **PowerShell `Invoke-RestMethod`/`Invoke-WebRequest`** — 대부분의 API 호출
- **curl / Bash** — PowerShell의 JSON 이스케이프(백틱 등) 문제 회피용 보조
- **Python 3.12 + `pydisasm`(xdis 6.3.0) + `sympy`** — Python 2.7 pyc 디스어셈블 및 RSA 인수분해 시도
- **factordb.com API** — N의 사전 계산된 인수분해 조회 (sympy 로컬 인수분해가 100초 내 미종료)
- **`docker exec juice-shop /nodejs/bin/node -e "..."`** — 컨테이너 내부 `build/` 소스(트랜스파일된 JS) 직접 열람. 블랙박스 추측 대신 정확한 솔브 조건을 소스에서 확인하는 방식으로 전환한 결정적 지점
- **Chrome 확장 연동 실패** → 브라우저 클라이언트 측에서만 검증되는 챌린지(DOM/Reflected XSS, CSRF, Score Board 방문류)는 이번 세션에서 제외됨을 명시
