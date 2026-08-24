# 🚀 CJ CTF Final Evidence Collection - START HERE

## ✅ 생성된 것

2026-08-20에 새로운 증적 수집 가이드 패키지를 작성했습니다.

**경로**: `C:\HTB\CJ_CTF\Final_Evidence\`

---

## 📦 패키지 구성 (2,435줄 가이드)

### 1️⃣ 전체 가이드 (이 폴더)
```
Final_Evidence/
├── 00_START_HERE.md (← 지금 읽고 있음)
├── README.md (전체 개요)
└── EVIDENCE_STRUCTURE.md (증적 구조 정의)
```

### 2️⃣ 단계별 실행 계획 (5개 파일, ~44KB)
```
├── 01_STAGE1_EXECUTION_PLAN.md (FTP → Grafana → SSRF, 10 단계)
├── 02_STAGE2_EXECUTION_PLAN.md (Struts RCE → root, 5 단계)
├── 03_TRANSITION_STAGE3_EXECUTION_PLAN.md (Tag 확인 + Roundcube CVE, 8 단계)
├── 04_AWS_PII_EXECUTION_PLAN.md (AWS 권한상승 → DynamoDB, 10 단계)
└── 05_FINAL_EVIDENCE_SUBMISSION.md (증적 제출 & 정리, E-01~E-03)
```

### 3️⃣ 자동화 스크립트
```
└── RUN_EVIDENCE_COLLECTION.ps1 (PowerShell 마스터 스크립트)
```

---

## 🎯 목표 & 최종 Flag

```
FLAG{ssm_plaintext_to_pii_exfiltration}
```

**의미**: SSM에 평문 저장된 권한으로 DynamoDB PII 탈취

---

## ⚡ 5분 안에 시작하기

### Step 1: 이 파일들을 읽기
```
1. README.md (5분) - 전체 개요
2. 01_STAGE1_EXECUTION_PLAN.md 첫 부분 (5분) - Stage 1이 뭔지 이해
```

### Step 2: PowerShell에서 실행
```powershell
# Windows에서
cd C:\HTB\CJ_CTF\Final_Evidence

# 연결 확인 (dry-run)
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full -DryRun

# 실제 실행
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full
```

### Step 3: 증적 생성 확인
```powershell
# 생성된 JSON 파일 확인
ls *.json | wc -l  # 34개가 되어야 함

# Private 파일 확인
ls private/  # stage1-ftp.env, cj-ops-ci.bak 등
```

---

## 📋 단계별 설명

### 전체 공격 흐름

```
Stage 1 (43.200.51.235:8081)
    ↓
    ├─ FTP 익명 접근 → .env 파일
    ├─ Grafana Viewer 로그인
    ├─ 내부 Ops 도구 발견
    ├─ 2차 SQL Injection
    ├─ bcrypt 해시 추출 & 크랙
    ├─ Ops 관리자 로그인
    ├─ SSRF로 내부 서비스(9091) 접근
    ├─ Path Traversal로 CI 백업 탈취
    └─ GitHub PAT 발견
    
    ↓ (PAT로 private-test 저장소 접근)
    
Stage 2 (3.37.135.243:30082)
    ↓
    ├─ Struts 애플리케이션 분석
    ├─ CVE-2024-53677 (FileUploadInterceptor 주입)
    ├─ JSP 업로드 & 실행
    ├─ root 권한 확보
    └─ 새 GitHub PAT 발견 (private-test2)
    
    ↓ (annotated tag에서 Stage 3 IP 확인)
    
Stage 3 (13.125.104.131:30083)
    ↓
    ├─ Roundcube 로그인
    ├─ WAF parser 차등 (case, attribute order)
    ├─ CVE-2025-49113 timing RCE (7초 sleep)
    ├─ sudo -l로 find 명령 발견
    ├─ GTFO Bins find 이용해 root 권한 상승
    └─ /root/backup-to-cloud.sh에서 AWS 자격증명 발견
    
    ↓ (AWS 자격증명 사용)
    
AWS (Account 788365607228)
    ↓
    ├─ STS GetCallerIdentity (secu-wave-user)
    ├─ AssumeRole 2단계 (Role-SW-Dev → Role-SW-DataAccess)
    ├─ S3 ListBuckets & 오브젝트 읽기
    │   ├─ secuwave-backup-artifacts (Cognito pool ID)
    │   ├─ secuwave-snakegallery-pjt (설정)
    │   └─ secuwave-infra-sys (백업 자격증명)
    ├─ SSM GetParameter (/prod/dynamodb/table-name)
    └─ backup-admin 프로필로 최종 확인
    
    ↓ (backup-admin 자격증명 사용)
    
DynamoDB (PII)
    ↓
    ├─ Cognito Identity (게스트 자격) → secuwave-customers 20건
    ├─ SSM 파라미터 → 테이블명 secuwave-members 확인
    ├─ DescribeTable → 1,001 items 확인
    ├─ ProjectionExpression=id → 1,001개 ID 스캔
    │   └─ 이상 ID: SSM-FLAG (1개)
    └─ GetItem(id=SSM-FLAG) → **FLAG 획득!**
```

---

## 📊 증적 규모

### 생성될 JSON 파일 (34개)
- **Stage 1**: 10개 (FTP, Grafana, IDOR, SQLi, bcrypt, Ops, SSRF, Path Traversal)
- **Stage 2**: 5개 (Repo, Gateway, Upload, root, Topology)
- **Transition & Stage 3**: 8개 (Env, Roundcube, Tag, Login, WAF, Timing, UID, Sudo)
- **AWS**: 5개 (Identity, Role chain, S3, Key correlation, backup-admin)
- **PII**: 5개 (Cognito, SSM, members metadata, ID scan, FLAG)
- **최종**: 1개 (Final status)

### Private 파일 (격리 보관)
- `stage1-ftp.env` (FTP에서 회수, 환경변수 원문 포함)
- `cj-ops-ci.bak` (CI 백업, GitHub PAT 포함)
- `ops_cookies.txt` (Ops 세션 쿠키)
- AWS 자격증명 (Access Key, Secret)

---

## 🔍 각 단계별 시간 예상

| 구간 | 단계 수 | 예상 시간 | 비고 |
|------|--------|---------|------|
| Stage 1 | 10 | 30-45분 | 웹 인터랙션, 크랙 포함 |
| Stage 2 | 5 | 15-20분 | 업로드, 코드 실행 |
| Transition | 3 | 10분 | GitHub API 조회 |
| Stage 3 | 5 | 20-30분 | Timing proof 등 |
| AWS & PII | 10 | 20-30분 | CLI/SDK 명령 |
| **전체** | **33** | **90-150분** | 네트워크 상황에 따라 다름 |

---

## 🔑 주요 포인트

### 1. 각 파일은 독립적으로 따라갈 수 있음
- 각 `XX_STAGE*_EXECUTION_PLAN.md`는 그 단계의 **정확한 명령과 증적 방식**을 설명
- 코드 복사-붙여넣기 가능하도록 작성됨

### 2. 스크립트는 자동화를 위한 것
- `RUN_EVIDENCE_COLLECTION.ps1`은 **초기 연결 확인**과 **기본 증적 생성**만 함
- 웹 인터랙션/RCE는 **수동으로 각 명령 실행** 필요

### 3. 증적은 엄격하게 관리
- **공개**: 필드명, 개수, SHA-256, Request ID
- **비공개**: Secret, Token, 원문 데이터
- 모든 파일은 `private/` 폴더에 격리

### 4. Marker 파일로 재실행 방지
- 각 단계 후 `*-attempt.json` marker 생성
- 같은 marker 존재 시 재실행 금지
- 새 승인 & 새 marker 필요

---

## 🎓 학습 포인트

이 CTF는 다음을 증명합니다:

1. **계층적 권한 상승**
   - 익명 접근 → 저권한 사용자 → 관리자 → root → 클라우드 자격증명

2. **공격 체인의 길이**
   - 9단계 (Stage 1) × 3개 Stage = 27단계의 공격 흐름

3. **최신 취약점**
   - S2-067 (Apache Struts, 2024)
   - CVE-2025-49113 (Roundcube, 2025)
   - SSM 평문 저장 (설정 오류)

4. **클라우드 보안 실패**
   - 공개 자격증명
   - 과도한 IAM 권한
   - DynamoDB 무인증 접근

---

## ⚠️ 주의사항

### 실행 전 반드시 확인

- [ ] 대상이 정확히 **43.200.51.235, 3.37.135.243, 13.125.104.131만** 인지 확인
- [ ] AWS 계정이 **788365607228**인지 확인
- [ ] 격리된 도커 환경이 맞는지 확인
- [ ] 기존 증적은 참고만 하고 **새로 수집**하는 것임

### 보안 주의사항

- [ ] AWS 자격증명은 스크린샷/로그/Slack에 노출 금지
- [ ] GitHub PAT는 파일에만 저장, 터미널에 출력 금지
- [ ] 완료 후 모든 환경변수 제거 (`cleanup` 모드)
- [ ] 히스토리 삭제 (`.history` 파일 제거)

---

## 📞 문제 발생 시

### Stage 1에서 SSRF 포트 9091 못 찾음?
→ `01_STAGE1_EXECUTION_PLAN.md` S1-09에 정확한 URL 있음

### Stage 2 업로드 404?
→ `/upload/upload.action`이 아니라 `/upload-1.0.0/upload.action` 확인

### Stage 3 timing proof 지연 안 보임?
→ `03_TRANSITION_STAGE3_EXECUTION_PLAN.md` S3-03의 Python 스크립트 사용

### AWS 명령 InvalidClientTokenId?
→ `04_AWS_PII_EXECUTION_PLAN.md` A-05 단계 이전에 A-01~A-04 모두 완료해야 함

---

## ✨ 다음 단계

### 읽어야 할 순서
1. 이 파일 (지금) ✓
2. **README.md** (전체 개요)
3. **01_STAGE1_EXECUTION_PLAN.md** (첫 단계부터)
4. 각 단계별 계획 파일 순차 실행

### 실행해야 할 명령
```powershell
# 1. 경로 이동
cd C:\HTB\CJ_CTF\Final_Evidence

# 2. 마스터 스크립트로 연결 확인
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full -DryRun

# 3. 첫 번째 계획 읽기
code 01_STAGE1_EXECUTION_PLAN.md

# 4. 단계별 명령 실행
# (각 파일의 "명령" 섹션 복사-붙여넣기)

# 5. 완료 후 정리
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode cleanup
```

---

## 🎯 최종 성공 기준

| 기준 | 대상 | 상태 |
|------|------|------|
| **Flag 획득** | FLAG{ssm_plaintext_to_pii_exfiltration} | ✓ |
| **공격 체인** | 9 + 5 + 8 + 10 = 32 단계 완료 | ✓ |
| **증적 생성** | 34개 JSON + private 파일 | ✓ |
| **규칙 준수** | 민감값 격리, 필드명/SHA만 공개 | ✓ |
| **문서화** | 2,435줄 상세 가이드 | ✓ |

---

## 🚀 지금 바로 시작하세요!

```powershell
# Windows PowerShell 7+ 필요
cd C:\HTB\CJ_CTF\Final_Evidence

# Dry-run으로 확인
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full -DryRun

# 그 다음 README.md 읽기
code README.md

# 첫 번째 계획 시작
code 01_STAGE1_EXECUTION_PLAN.md
```

---

**생성일**: 2026-08-20  
**경로**: C:\HTB\CJ_CTF\Final_Evidence\  
**상태**: 준비 완료 ✅
