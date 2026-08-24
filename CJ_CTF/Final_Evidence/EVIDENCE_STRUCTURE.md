# Final Evidence Structure - Stage 1 to AWS PII

## 기준일: 2026-08-20
## 대상 계정: 788365607228
## 최종 Flag: FLAG{ssm_plaintext_to_pii_exfiltration}

---

## Stage 1 (43.200.51.235:8081)
### S1-01 포트 가용성
- [ ] TCP 21 open (FTP)
- [ ] TCP 8081 open (nginx)
- Evidence: port_scan_result.txt

### S1-02 FTP .env 회수
- [ ] stage1-ftp.env 파일 길이 & SHA-256
- [ ] 환경변수 키 목록 (값 제외)
- Evidence: ftp_env_metadata.json

### S1-03 Grafana 로그인
- [ ] 인증 성공 (HTTP 302)
- [ ] 세션 쿠키 (값 제외)
- [ ] Viewer 역할 확인
- Evidence: grafana_auth_metadata.json

### S1-04 내부-ops-001 대시보드
- [ ] 정확한 Ops 경로: /ops-status/
- Evidence: grafana_ops_path.txt

### S1-05 Report 62 IDOR
- [ ] 숨김 report 62 직접 읽기 성공
- [ ] /ops-status/admin/last-login-sort 발견
- Evidence: idor_proof.json

### S1-06 SQL 주입 oracle
- [ ] ORDER BY 주입 확인 (true/false)
- [ ] PostgreSQL 확인
- Evidence: sqli_oracle_proof.json

### S1-07 bcrypt 추출
- [ ] svc-monitor 계정의 bcrypt hash (길이, prefix만)
- [ ] 로컬 비교 성공
- Evidence: bcrypt_metadata.json

### S1-08 Ops 로그인
- [ ] 서비스 계정으로 성공적 로그인
- [ ] /ops-status/monitor 접근 가능
- Evidence: ops_login_metadata.json

### S1-09 SSRF 포트 9091
- [ ] 내부 metrics 서비스 포트 9091 확인
- [ ] /admin/dump-config 접근
- [ ] backups/ 디렉토리 발견
- Evidence: ssrf_internal_service.json

### S1-10 CI 백업 회수
- [ ] cj-ops-ci.bak 파일 다운로드
- [ ] 파일 길이 & SHA-256
- [ ] private-test 저장소 PAT 발견
- Evidence: ci_backup_metadata.json

---

## Stage 2 (3.37.135.243:30082)
### S2-01 private-test 저장소
- [ ] drkim-dev/private-test 읽기
- [ ] 배포 대상: 3.37.135.243:30082
- [ ] Struts 애플리케이션 구조
- Evidence: stage2_repo_analysis.json

### S2-02 Gateway health & context
- [ ] /health 응답 확인
- [ ] /upload-1.0.0/upload.action 접근
- Evidence: stage2_context_probe.json

### S2-03 비실행 proof 업로드
- [ ] Struts S2-067 취약점 확인 (업로드만)
- [ ] POST 200 응답
- Evidence: stage2_upload_proof.json

### S2-04 root self-delete
- [ ] uid=0(root) 확인
- [ ] 자동 삭제 JSP 실행
- Evidence: stage2_root_proof.json

### S2-05 환경 확인
- [ ] 인접 서비스 목록
- [ ] Flag 위치 아님 확인
- Evidence: stage2_topology.json

---

## Transition (Stage 2 → 3)
### T-01 private-test2 환경
- [ ] GITHUB_USER=drkim-dev
- [ ] GITHUB_REPO=private-test2
- [ ] 93자 PAT (값 제외)
- Evidence: stage2_to_3_env.json

### T-02 private-test2 분석
- [ ] Roundcube port 30083
- [ ] CVE-2025-49113 소스 확인
- Evidence: stage2_to_3_roundcube.json

### T-03 annotated tag
- [ ] v1.2.1-hotfix 태그
- [ ] Stage 3 호스트: 13.125.104.131
- Evidence: stage3_host_from_tag.json

---

## Stage 3 (13.125.104.131:30083)
### S3-01 Roundcube 로그인
- [ ] GET login page 200
- [ ] POST 302 redirect
- [ ] Inbox 접근 성공
- [ ] logout 실행
- Evidence: stage3_login_proof.json

### S3-02 WAF 차등
- [ ] Case 차등 (Content-Disposition)
- [ ] Attribute order 차등 (name/filename)
- [ ] 무해한 marker로 확인
- Evidence: stage3_waf_differential.json

### S3-03 CVE-2025-49113 Timing RCE
- [ ] foreground sleep 7초
- [ ] 기준 대비 약 7초 추가 지연
- [ ] 과거 확정: ~7.123초
- Evidence: stage3_cve_timing.json

### S3-04 초기 UID & sudo
- [ ] uid != 0 (초기 비root)
- [ ] sudo -n -l 성공
- Evidence: stage3_uid_sudo_status.json

### S3-05 sudo find root
- [ ] /usr/bin/find unrestricted
- [ ] effective UID 0
- Evidence: stage3_root_escalation.json

---

## AWS (Account 788365607228)
### A-01 기본 신원
- [ ] arn:aws:iam::788365607228:user/secu-wave-user
- [ ] 1회 STS call
- Evidence: aws_base_identity.json

### A-02 Role chaining
- [ ] Role-SW-Dev → Role-SW-DataAccess
- [ ] 각 900초 세션
- [ ] 최종 assumed-role/Role-SW-DataAccess
- Evidence: aws_role_chain.json

### A-03 S3 버킷
- [ ] secuwave-backup-artifacts
- [ ] secuwave-snakegallery-pjt
- [ ] secuwave-infra-sys
- [ ] Cognito Pool/Identity Pool 발견
- Evidence: aws_s3_buckets.json

### A-04 backup-admin 키 correlation
- [ ] Access Key ID 일치 확인
- Evidence: aws_backup_admin_correlation.json

### A-05 backup-admin STS
- [ ] Account 788365607228
- [ ] arn:aws:iam::788365607228:user/secu-wave-conf
- Evidence: aws_backup_admin_identity.json

---

## PII (AWS DynamoDB)
### PII-01 Cognito customers
- [ ] 20건 샘플 (원문 private)
- [ ] 필드: name, email, phone, address, bizname, biznum
- [ ] Request ID & SHA-256
- Evidence: pii_cognito_customers_metadata.json

### PII-02 SSM 파라미터
- [ ] /prod/dynamodb/access-note
- [ ] /prod/dynamodb/table-name = secuwave-members
- Evidence: pii_ssm_parameters.json

### PII-03 members DescribeTable
- [ ] ACTIVE 상태
- [ ] 1,001 items
- [ ] id String HASH key
- [ ] 20건 샘플 (원문 private)
- Evidence: pii_members_metadata.json

### PII-04 ID-only projection
- [ ] 1,001건 ID 조회
- [ ] 1,000개 정상 UDDDD
- [ ] 1개 특수 SSM-FLAG
- Evidence: pii_all_ids_scan.json

### PII-05 FLAG GetItem
- [ ] id=SSM-FLAG GetItem 1회
- [ ] FLAG{ssm_plaintext_to_pii_exfiltration}
- Evidence: pii_flag_item.json

---

## 최종 제출 (E-01 ~ E-03)
- [ ] 단계별 증적 매트릭스
- [ ] 비식별 제출본 (필드명, 개수, Request ID, SHA만)
- [ ] 세션 정리 (logout, 임시 자격증명 제거)

---

## 공개 증적 규칙
✓ HTTP Status, Request ID, 파일 길이, SHA-256
✓ 필드명, 필드 개수, 환경변수 이름
✓ 로컬 검증 결과 (true/false)
✓ 경로, 호스트, 포트

✗ 비밀값 (Secret, Token, Key, Password)
✗ 원문 데이터 (PII 원문, bcrypt, 쿠키 값)
✗ Payload 본문

---

## 파일 명명 규칙
`{stage}_{section}_{step}_{timestamp}.{ext}`

예:
- `stage1_ftp_s102_20260820_141500.json`
- `stage3_cve_s303_20260820_145230.json`
- `aws_pii_pii05_20260820_150100.json`
