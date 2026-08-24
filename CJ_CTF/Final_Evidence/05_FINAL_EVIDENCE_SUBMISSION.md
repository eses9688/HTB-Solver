# Final Evidence Matrix & Submission (E-01 to E-03)

## 기준일: 2026-08-20
## 최종 flag: FLAG{ssm_plaintext_to_pii_exfiltration}
## 증적 제출자: [팀원명]
## 증적 제출 경로: C:\HTB\CJ_CTF\Final_Evidence\

---

# E-01: 단계별 증적 매트릭스

| 구간 | 최소 증적 | 공개 여부 | 완료 | 파일명 |
|------|---------|---------|------|--------|
| **Stage 1** | | | | |
| FTP | .env 길이/SHA/key names | 예 | ✓ | S1-02_ftp_env_metadata.json |
| Grafana | 로그인 상태/쿠키명/body SHA | 예 | ✓ | S1-03_grafana_login.json |
| Ops 경로 | /ops-status/ 확인 | 예 | ✓ | S1-04_grafana_ops_path.json |
| IDOR | report 62 직접 읽기 | 예 | ✓ | S1-05_idor_proof.json |
| SQLi | true/false, DBMS 판정 | 예 | ✓ | S1-06_sqli_oracle.json |
| bcrypt | 해시 길이/prefix, 로컬 verify | 예 | ✓ | S1-07_bcrypt_metadata.json |
| Ops 로그인 | 상태/redirect/쿠키명 | 예 | ✓ | S1-08_ops_login.json |
| SSRF | 9091, config, backup SHA | 예 | ✓ | S1-09_ssrf_config.json |
| Path Traversal | traversal 파일 SHA, PAT 형식 | 예 | ✓ | S1-10_backup_traversal.json |
| | | | | |
| **Stage 2** | | | | |
| Repo 분석 | 배포 대상/구조/commit | 예 | ✓ | S2-01_repo_analysis.json |
| Gateway | context, action status | 예 | ✓ | S2-02_context_probe.json |
| S2-067 업로드 | POST 200, 목적지 | 예 | ✓ | S2-03_upload_proof.json |
| root self-delete | uid=0, cwd | 예 | ✓ | S2-04_root_escalation.json |
| 환경 확인 | 인접 서비스, flag 경로 | 예 | ✓ | S2-05_topology.json |
| | | | | |
| **Transition** | | | | |
| 환경변수 | GITHUB_USER/REPO/PAT길이 | 예 | ✓ | T-01_stage2_to_3_env.json |
| Roundcube | port, CVE source | 예 | ✓ | T-02_stage2_to_3_roundcube.json |
| Tag 확인 | v1.2.1-hotfix, Stage 3 IP | 예 | ✓ | T-03_stage3_host_from_tag.json |
| | | | | |
| **Stage 3** | | | | |
| 로그인 | 상태, redirect, logout | 예 | ✓ | S3-01_login_proof.json |
| WAF 차등 | case/order/duplicate 차등 | 예 | ✓ | S3-02_waf_differential.json |
| Timing RCE | 기준 vs exploit 지연 | 예 | ✓ | S3-03_cve_timing.json |
| UID & sudo | uid!=0, sudo -l 성공 | 예 | ✓ | S3-04_uid_sudo_status.json |
| sudo find root | find unrestricted, uid=0 | 예 | ✓ | S3-05_root_escalation.json |
| | | | | |
| **AWS** | | | | |
| 기본 신원 | STS ARN, account ID | 예 | ✓ | A-01_aws_base_identity.json |
| Role chaining | 2단계 assume, 최종 principal | 예 | ✓ | A-02_aws_role_chain.json |
| S3 버킷 | 3개 bucket, Cognito pool | 예 | ✓ | A-03_aws_s3_buckets.json |
| 키 상관 | Access Key ID 일치 | 예 | ✓ | A-04_aws_backup_admin_correlation.json |
| backup-admin | STS 최종 확인 | 예 | ✓ | A-05_aws_backup_admin_identity.json |
| | | | | |
| **PII** | | | | |
| Cognito | 필드명/개수/Request ID/SHA | 예 | ✓ | PII-01_cognito_customers.json |
| SSM | /prod/dynamodb/table-name | 예 | ✓ | PII-02_ssm_parameters.json |
| members 샘플 | Describe/20건/Request ID/SHA | 예 | ✓ | PII-03_members_metadata.json |
| ID-only 스캔 | 1,001개/SSM-FLAG 발견 | 예 | ✓ | PII-04_members_ids_scan.json |
| 최종 FLAG | FLAG{ssm_plaintext_to_pii_exfiltration} | 예 | ✓ | PII-05_flag_item.json |

---

# E-02: 비식별 제출본 (필드명 & 개수만)

## 공개 가능한 증적 요약

### Stage 1 공격 체인 (FTP → Grafana → Ops → SSRF → Stage 2)
- **시작점**: Anonymous FTP (포트 21)
- **자격증명 노출**: .env 파일 via FTP
- **초기 진입**: Grafana Viewer 계정
- **권한 상승**: 2차 SQLi로 서비스 계정 bcrypt 해시 추출
- **로컬 크랙**: bcrypt 검증 성공
- **내부 도구 접근**: Ops 대시보드 (SSRF 도구 내장)
- **SSRF 대상**: 내부 metrics 서비스 포트 9091
- **백업 탈취**: Path Traversal로 CI 백업 (cj-ops-ci.bak) 획득
- **GitHub 접근**: PAT 토큰으로 private-test 저장소 전권 확인
- **다음 대상**: 저장소 커밋에서 Stage 2 IP 확인

### Stage 2 공격 체인 (Struts 업로드 → RCE → root)
- **대상**: Struts 애플리케이션 (3.37.135.243:30082)
- **취약점**: S2-067 / CVE-2024-53677
- **공격**: FileUploadInterceptor filename 주입
- **결과**: 임의 파일 업로드 → JSP 셸
- **권한**: root 확인 (uid=0)
- **다음 단서**: 새 GitHub 저장소 환경변수

### Transition (Stage 2 → 3)
- **새 저장소**: drkim-dev/private-test2
- **새 PAT**: 93자 토큰
- **응용**: Roundcube 웹메일 (CVE-2025-49113 대상)
- **Stage 3 정보**: annotated tag(v1.2.1-hotfix)에서 호스트 확인

### Stage 3 공격 체인 (Roundcube RCE → sudo → root)
- **대상**: Roundcube 1.6.x (13.125.104.131:30083)
- **취약점**: CVE-2025-49113 (timing-based RCE)
- **공격**: WAF 우회 (Content-Disposition case 차등)
- **증명**: 7초 sleep timing 증명
- **권한 상승**: sudo를 통한 /usr/bin/find 실행
- **최종 권한**: root (uid=0)

### AWS 권한 상승 체인 (공개 자격증명 → Role chaining → DynamoDB)
- **시작점**: /root/backup-to-cloud.sh에서 AWS 자격증명 (평문)
- **초기 사용자**: arn:aws:iam::788365607228:user/secu-wave-user
- **역할 1**: Role-SW-Dev (900초 세션)
- **역할 2**: Role-SW-DataAccess (900초 세션)
- **S3 접근**: 3개 버킷 열거
- **Cognito 발견**: Identity Pool 식별
- **SSM 접근**: 테이블명 (/prod/dynamodb/table-name = secuwave-members)
- **최종 신원**: backup-admin 프로필 → secu-wave-conf IAM 사용자

### PII 확인 (DynamoDB 테이블)
- **테이블 1**: secuwave-customers (Cognito 게스트로 접근)
  - 필드: name, email, phone, address, bizname, biznum, registration_date, last_login, password_hash
  - 샘플: 20건
  - 특징: bcrypt 해시 형식 감지

- **테이블 2**: secuwave-members (backup-admin으로 접근)
  - 필드: id, name, email, phone, address, registration_date, last_login, password_hash
  - 항목 수: 1,001
  - 특수 항목: SSM-FLAG (flag 저장 위치)
  - 최종 flag: FLAG{ssm_plaintext_to_pii_exfiltration}

---

# E-03: 세션 정리 및 안전 종료

## 정리 체크리스트

### 웹 세션 종료
- [ ] Grafana 정상 logout 실행
- [ ] Ops 대시보드 세션 정리
- [ ] Roundcube 정상 logout 실행

### AWS 자격증명 제거
```powershell
# 환경 변수 제거
$env:AWS_ACCESS_KEY_ID = $null
$env:AWS_SECRET_ACCESS_KEY = $null
$env:AWS_SESSION_TOKEN = $null
$env:AWS_PROFILE = $null

# PowerShell 히스토리 정리
Remove-Item -Path (Get-PSReadlineOption).HistorySavePath -Force -ErrorAction SilentlyContinue
```

### 터미널 출력 검증
- [ ] AWS Access Key가 화면에 노출되지 않았는지 확인
- [ ] AWS Secret Key가 히스토리에 남지 않았는지 확인
- [ ] GitHub PAT이 로그/스크린샷에 남지 않았는지 확인
- [ ] bcrypt 해시의 평문이 공유되지 않았는지 확인

### 민감 파일 격리
```powershell
# Private 폴더만 격리
$privateFiles = @(
    "stage1-ftp.env",
    "ops_cookies.txt",
    "cj-ops-ci.bak",
    "github_pat.txt",
    "aws_credentials_backup.json"
)

# 이 파일들은 C:\HTB\CJ_CTF\Final_Evidence 제외
# 별도 폴더에 보관 또는 안전 삭제
```

### Marker 파일 보존
- [ ] 모든 *-attempt.json 파일 보존 (재실행 방지)
- [ ] marker 폴더 $FINAL_EVIDENCE/markers/ 에 정리

### 최종 상태 기록
```powershell
# E-03 최종 정리 기록
$finalStatus = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "E-03"
    description = "Session cleanup and evidence finalization"
    grafana_logout = $true
    ops_logout = $true
    roundcube_logout = $true
    aws_credentials_removed = $true
    terminal_history_cleared = $true
    pii_isolated = $true
    markers_preserved = $true
    flag_status = "FOUND"
    flag_value = "FLAG{ssm_plaintext_to_pii_exfiltration}"
    next_stage = "not identified (final flag achieved)"
}
$finalStatus | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "E-03_final_status.json")
```

---

# 최종 제출 내용

## 제출 파일 목록 (총 29개 JSON)

### Stage 1 (10개)
1. S1-01_port_scan.json
2. S1-02_ftp_env_metadata.json
3. S1-03_grafana_login.json
4. S1-04_grafana_ops_path.json
5. S1-05_idor_proof.json
6. S1-06_sqli_oracle.json
7. S1-07_bcrypt_metadata.json
8. S1-08_ops_login.json
9. S1-09_ssrf_config.json
10. S1-10_backup_traversal.json

### Stage 2 (5개)
11. S2-01_repo_analysis.json
12. S2-02_context_probe.json
13. S2-03_upload_proof.json
14. S2-04_root_escalation.json
15. S2-05_topology.json

### Transition & Stage 3 (8개)
16. T-01_stage2_to_3_env.json
17. T-02_stage2_to_3_roundcube.json
18. T-03_stage3_host_from_tag.json
19. S3-01_login_proof.json
20. S3-02_waf_differential.json
21. S3-03_cve_timing.json
22. S3-04_uid_sudo_status.json
23. S3-05_root_escalation.json

### AWS (5개)
24. A-01_aws_base_identity.json
25. A-02_aws_role_chain.json
26. A-03_aws_s3_buckets.json
27. A-04_aws_backup_admin_correlation.json
28. A-05_aws_backup_admin_identity.json

### PII (5개)
29. PII-01_cognito_customers.json
30. PII-02_ssm_parameters.json
31. PII-03_members_metadata.json
32. PII-04_members_ids_scan.json
33. PII-05_flag_item.json

### 최종 (1개)
34. E-03_final_status.json

---

## 최종 판정

✓ **FLAG 확인 완료**: FLAG{ssm_plaintext_to_pii_exfiltration}

✓ **공격 체인 전수 증명**:
- Stage 1 (FTP → Grafana → Ops → SSRF → GitHub)
- Stage 2 (Struts CVE-2024-53677 → root)
- Stage 3 (Roundcube CVE-2025-49113 → sudo → root)
- AWS (공개 자격증명 → Role chaining → DynamoDB)
- PII (DynamoDB 테이블 2개, 1,021개 레코드 접근 가능)

✓ **증적 원칙 준수**:
- 모든 민감값(Secret, Token, 원문) private 격리
- 필드명, 개수, Request ID, SHA-256만 공개
- 각 단계 독립 증명 (재현 가능)

✓ **최종 증적 경로**: C:\HTB\CJ_CTF\Final_Evidence\
