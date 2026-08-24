# CJ CTF Final Evidence Collection Guide

## 📋 개요

이 가이드는 **CJ 체인 CTF** (Stage 1 → AWS PII)의 **전체 공격 흐름을 다시 재현**하고 **새로운 증적을 수집**하기 위한 단계별 계획서입니다.

### 핵심 목표
- **최종 Flag**: `FLAG{ssm_plaintext_to_pii_exfiltration}`
- **공격 대상**: 43.200.51.235 (Stage 1) → 3.37.135.243 (Stage 2) → 13.125.104.131 (Stage 3) → AWS
- **증적 방식**: 비식별 (필드명, 개수, SHA-256만 공개) + 민감값 격리

---

## 📁 파일 구조

```
C:\HTB\CJ_CTF\Final_Evidence\
├── README.md (이 파일)
├── EVIDENCE_STRUCTURE.md (증적 구조 정의)
├── RUN_EVIDENCE_COLLECTION.ps1 (마스터 스크립트)
│
├── 01_STAGE1_EXECUTION_PLAN.md (Stage 1 상세 계획)
├── 02_STAGE2_EXECUTION_PLAN.md (Stage 2 상세 계획)
├── 03_TRANSITION_STAGE3_EXECUTION_PLAN.md (Transition & Stage 3)
├── 04_AWS_PII_EXECUTION_PLAN.md (AWS & PII 최종)
├── 05_FINAL_EVIDENCE_SUBMISSION.md (제출 가이드)
│
├── [생성될 증적 JSON 파일들...]
├── private/ (민감 파일 격리)
│   ├── stage1-ftp.env
│   ├── cj-ops-ci.bak
│   ├── ops_cookies.txt
│   └── [기타 민감 파일]
└── markers/ (marker 파일 - 재실행 방지)
```

---

## 🚀 빠른 시작

### 1. 사전 확인
```powershell
# 1-1. 기존 스크립트 확인
ls C:\HTB\CJ_CTF\*.py
ls C:\HTB\CJ_CTF\13.125.104.131\scripts\*.py

# 1-2. 네트워크 가용성 확인
Test-NetConnection 43.200.51.235 -Port 21
Test-NetConnection 43.200.51.235 -Port 8081
Test-NetConnection 3.37.135.243 -Port 30082
Test-NetConnection 13.125.104.131 -Port 30083
```

### 2. 마스터 스크립트 실행
```powershell
# Dry-run 모드 (실행 없이 계획만 수립)
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full -DryRun

# Stage 1 증적만 수집
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode stage1

# 모든 Stage 실행
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full
```

### 3. 단계별 상세 실행
각 Stage별로 해당하는 execution plan 문서를 열고 **정확히 단계대로** 실행:
- `01_STAGE1_EXECUTION_PLAN.md` → 모든 S1-01 ~ S1-10 단계 완료
- `02_STAGE2_EXECUTION_PLAN.md` → 모든 S2-01 ~ S2-05 단계 완료
- `03_TRANSITION_STAGE3_EXECUTION_PLAN.md` → T-01 ~ S3-05 완료
- `04_AWS_PII_EXECUTION_PLAN.md` → A-01 ~ PII-05 완료

### 4. 최종 정리
```powershell
# 세션 정리 및 민감 정보 제거
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode cleanup
```

---

## 📝 단계별 설명

### Stage 1: FTP → Grafana → Ops → SSRF (9개 단계)

| 단계 | 목표 | 취약점 | 증적 |
|------|------|--------|------|
| S1-01 | 포트 가용성 | 노출된 서비스 | 포트 스캔 |
| S1-02 | .env 파일 회수 | FTP 익명 접근 | 파일 SHA-256 |
| S1-03 | Grafana 로그인 | 약한 자격증명 | 세션 메타 |
| S1-04 | Ops 경로 발견 | 대시보드 링크 | 경로 확인 |
| S1-05 | Report 62 IDOR | 권한 검증 미흡 | 직접 접근 증명 |
| S1-06 | 2차 SQL Injection | ORDER BY 주입 | DBMS oracle |
| S1-07 | bcrypt 추출 | SQLi 출력 | 해시 메타 |
| S1-08 | Ops 로그인 | bcrypt 크랙 | 로그인 성공 |
| S1-09 | SSRF 내부 서비스 | HTTP monitor 도구 | 포트 9091 확인 |
| S1-10 | Path Traversal | 필터 우회 | CI 백업 파일 |

**결과**: GitHub PAT 확보 → Stage 2 IP 확인

---

### Stage 2: Struts RCE → root (5개 단계)

| 단계 | 목표 | 취약점 | 증적 |
|------|------|--------|------|
| S2-01 | Repo 분석 | private-test 접근 | 구조 확인 |
| S2-02 | Gateway 헬스 | 버전 정보 노출 | context 경로 |
| S2-03 | S2-067 업로드 | FileUploadInterceptor 주입 | 업로드 성공 |
| S2-04 | root 확인 | JSP RCE | uid=0 증명 |
| S2-05 | 환경 확인 | 인접 서비스 | flag 위치 부정 |

**결과**: Stage 2 root 권한 확보 → 새 PAT 발견

---

### Transition: GitHub Tag → Stage 3 (3개 단계)

| 단계 | 목표 | 방법 | 증적 |
|------|------|------|------|
| T-01 | 새 저장소 환경 | 환경변수 추출 | PAT 길이 확인 |
| T-02 | Roundcube 분석 | private-test2 | CVE 버전 확인 |
| T-03 | Stage 3 호스트 | annotated tag | IP 확인 |

**결과**: Stage 3 대상 확인 (13.125.104.131:30083)

---

### Stage 3: Roundcube CVE-2025-49113 (5개 단계)

| 단계 | 목표 | 취약점 | 증적 |
|------|------|--------|------|
| S3-01 | 로그인 | 약한 인증 | 세션 확인 |
| S3-02 | WAF 차등 | 파서 차등 | case/order 감지 |
| S3-03 | Timing RCE | CVE-2025-49113 | sleep 7초 증명 |
| S3-04 | UID & sudo | 초기 비root | sudo -l 성공 |
| S3-05 | sudo find root | GTFO Bins | uid=0 달성 |

**결과**: Stage 3 root 권한 확보 → AWS 자격증명 발견

---

### AWS: 권한 상승 → DynamoDB (5개 단계)

| 단계 | 목표 | 방법 | 증적 |
|------|------|------|------|
| A-01 | 기본 신원 | STS GetCallerIdentity | IAM 사용자 ARN |
| A-02 | Role 체이닝 | AssumeRole 2단계 | 최종 principal |
| A-03 | S3 버킷 | ListBuckets + 오브젝트 | 3개 버킷 발견 |
| A-04 | 키 상관 | Access Key ID 대조 | backup-admin 일치 |
| A-05 | backup-admin | 최종 STS 확인 | secu-wave-conf |

**결과**: DynamoDB 접근 자격증명 확보

---

### PII: DynamoDB 테이블 확인 (5개 단계)

| 단계 | 목표 | 방법 | 증적 |
|------|------|------|------|
| PII-01 | customers 샘플 | Cognito 게스트 | 20건 + 필드명 |
| PII-02 | SSM 파라미터 | 테이블명 확인 | secuwave-members |
| PII-03 | members 메타 | DescribeTable | 1,001 items |
| PII-04 | ID-only 스캔 | ProjectionExpression | 1,001개 ID + SSM-FLAG |
| PII-05 | **FLAG GetItem** | **최종 증명** | **FLAG{ssm_plaintext_to_pii_exfiltration}** |

---

## 🔒 증적 규칙

### ✅ 공개 가능
- HTTP Status Code
- Request ID (AWS)
- 파일 길이, SHA-256
- 필드명, 필드 개수
- 환경변수 이름
- 경로, 호스트, 포트
- 로컬 검증 결과 (true/false)

### ❌ 절대 공개 금지
- AWS Access Key ID / Secret Key
- GitHub PAT (토큰)
- 쿠키 값
- bcrypt / password 원문
- PII 원문 (이름, 이메일, 전화, 주소 등)
- HTTP 요청/응답 본문 (민감할 경우)

---

## 💾 파일 저장 위치

### Public Evidence (공개 공유 가능)
```
Final_Evidence/
├── S1-*.json (Stage 1 메타데이터)
├── S2-*.json (Stage 2 메타데이터)
├── S3-*.json (Stage 3 메타데이터)
├── A-*.json (AWS 메타데이터)
└── PII-*.json (PII 접근 메타데이터)
```

### Private Evidence (격리 보관)
```
Final_Evidence/private/
├── stage1-ftp.env (FTP 파일 - 환경변수 원문)
├── cj-ops-ci.bak (CI 백업 - GitHub PAT 포함)
├── ops_cookies.txt (Ops 쿠키 - 세션 정보)
├── aws_credentials_backup.json (AWS 자격증명 - private)
└── [기타 민감 파일]
```

---

## 🔄 워크플로우

### 권장 실행 순서
1. **사전 확인** (`EVIDENCE_STRUCTURE.md`)
   - 증적 구조 이해
   - 공개/비공개 규칙 확인

2. **Stage 1 진행** (`01_STAGE1_EXECUTION_PLAN.md`)
   - S1-01 ~ S1-10 순서대로 실행
   - 각 단계마다 JSON 증적 생성

3. **Stage 2 진행** (`02_STAGE2_EXECUTION_PLAN.md`)
   - S2-01 ~ S2-05 순서대로 실행
   - GitHub private-test 저장소 접근 확인

4. **Transition & Stage 3** (`03_TRANSITION_STAGE3_EXECUTION_PLAN.md`)
   - T-01 ~ T-03 전이 단계
   - S3-01 ~ S3-05 Stage 3 진행

5. **AWS & PII** (`04_AWS_PII_EXECUTION_PLAN.md`)
   - A-01 ~ A-05 AWS 권한 상승
   - PII-01 ~ PII-05 최종 flag 확보

6. **최종 정리** (`05_FINAL_EVIDENCE_SUBMISSION.md`)
   - E-01 증적 매트릭스 확인
   - E-02 제출본 작성
   - E-03 세션 정리

---

## 🛠️ 스크립트 사용법

### PowerShell 마스터 스크립트

#### 전체 실행 (Dry-run)
```powershell
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode full -DryRun
```

#### Stage별 실행
```powershell
# Stage 1만
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode stage1

# Stage 2만
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode stage2

# AWS & PII만
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode aws
```

#### 세션 정리
```powershell
.\RUN_EVIDENCE_COLLECTION.ps1 -Mode cleanup
```

---

## ⚠️ 주의사항

### 1. 재실행 금지
- **marker 파일이 존재하면 해당 단계 재실행 금지**
- 응답이 없어도 서버가 처리했을 가능성 있음
- 새 marker + 승인 필요

### 2. 네트워크 범위
- 대상: 43.200.51.235, 3.37.135.243, 13.125.104.131 **만**
- 다른 호스트/IP로 이동 시 즉시 운영자 보고

### 3. 민감 정보 관리
```powershell
# 히스토리 정리
Remove-Item -Path (Get-PSReadlineOption).HistorySavePath -Force

# AWS 자격증명 제거
$env:AWS_ACCESS_KEY_ID = $null
$env:AWS_SECRET_ACCESS_KEY = $null
```

### 4. 페이지네이션 금지
- DynamoDB Scan에서 LastEvaluatedKey 있어도 추가 page 스캔 금지
- 정확히 limit만큼만 조회

---

## 📊 최종 증적 체크리스트

### Stage 1 (10개)
- [ ] S1-01_port_scan.json
- [ ] S1-02_ftp_env_metadata.json
- [ ] S1-03_grafana_login.json
- [ ] S1-04_grafana_ops_path.json
- [ ] S1-05_idor_proof.json
- [ ] S1-06_sqli_oracle.json
- [ ] S1-07_bcrypt_metadata.json
- [ ] S1-08_ops_login.json
- [ ] S1-09_ssrf_config.json
- [ ] S1-10_backup_traversal.json

### Stage 2 (5개)
- [ ] S2-01_repo_analysis.json
- [ ] S2-02_context_probe.json
- [ ] S2-03_upload_proof.json
- [ ] S2-04_root_escalation.json
- [ ] S2-05_topology.json

### Transition & Stage 3 (8개)
- [ ] T-01_stage2_to_3_env.json
- [ ] T-02_stage2_to_3_roundcube.json
- [ ] T-03_stage3_host_from_tag.json
- [ ] S3-01_login_proof.json
- [ ] S3-02_waf_differential.json
- [ ] S3-03_cve_timing.json
- [ ] S3-04_uid_sudo_status.json
- [ ] S3-05_root_escalation.json

### AWS (5개)
- [ ] A-01_aws_base_identity.json
- [ ] A-02_aws_role_chain.json
- [ ] A-03_aws_s3_buckets.json
- [ ] A-04_aws_backup_admin_correlation.json
- [ ] A-05_aws_backup_admin_identity.json

### PII (5개)
- [ ] PII-01_cognito_customers.json
- [ ] PII-02_ssm_parameters.json
- [ ] PII-03_members_metadata.json
- [ ] PII-04_members_ids_scan.json
- [ ] PII-05_flag_item.json

### 최종 (1개)
- [ ] E-03_final_status.json

---

## 🎯 성공 기준

✅ **최종 Flag 획득**
```
FLAG{ssm_plaintext_to_pii_exfiltration}
```

✅ **공격 체인 전수 증명**
- Stage 1: FTP → Grafana → SSRF → GitHub
- Stage 2: Struts CVE-2024-53677 → root
- Stage 3: CVE-2025-49113 → sudo find → root
- AWS: 공개 자격증명 → Role chaining → DynamoDB
- PII: 회원 정보 1,021개 접근 가능 증명

✅ **증적 규칙 준수**
- 모든 민감값(Key, Token, 원문) private 격리
- 필드명, 개수, SHA-256만 공개
- 각 단계 독립 재현 가능

---

## 📚 참고 문서

- `EVIDENCE_STRUCTURE.md` — 증적 구조 정의
- `01_STAGE1_EXECUTION_PLAN.md` — Stage 1 상세
- `02_STAGE2_EXECUTION_PLAN.md` — Stage 2 상세
- `03_TRANSITION_STAGE3_EXECUTION_PLAN.md` — Transition & Stage 3
- `04_AWS_PII_EXECUTION_PLAN.md` — AWS & PII 최종
- `05_FINAL_EVIDENCE_SUBMISSION.md` — 제출 가이드

---

**기준일**: 2026-08-20  
**증적 경로**: C:\HTB\CJ_CTF\Final_Evidence\  
**최종 상태**: FLAG 획득, 공격 체인 전수 증명
