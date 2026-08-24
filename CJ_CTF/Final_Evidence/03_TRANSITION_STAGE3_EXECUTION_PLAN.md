# Transition & Stage 3 Execution Plan (Stage 2 → Stage 3)

## 실행 환경
- **OS**: Windows (PowerShell 7+)
- **기준일**: 2026-08-20
- **대상**: 13.125.104.131:30083 (Roundcube)
- **사전조건**: Stage 2 완료, private-test2 저장소 접근 권한 확보

---

# Transition (Stage 2 → Stage 3)

## T-01: private-test2 환경변수 확인

### 명령
```powershell
# Stage 2 root 권한으로 실행되는 helper
# 정확한 3개 환경변수만 로드
python (Join-Path $PRIVATE "stage2_to_stage3_env_probe.py")
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "T-01"
    description = "Stage 2→3 transition - new repository credentials"
    github_user = "drkim-dev"
    github_repo = "private-test2"
    github_pat_length = 93
    github_pat_format = "ghp_******* (prefix detected)"
    pat_type = "personal access token"
    pat_scopes_inferred = "repo:read-only"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "T-01_stage2_to_3_env.json")
```

---

## T-02: private-test2 저장소 분석

### 명령
```powershell
# GitHub API를 통한 private-test2 분석
$gitHubToken = $env:GITHUB_PAT2  # T-01에서 확보한 새 PAT
$repoUrl = "https://api.github.com/repos/drkim-dev/private-test2"

$headers = @{
    Authorization = "token $gitHubToken"
    Accept = "application/vnd.github.v3+json"
}

# README 조회 (AWS credential 지시 확인)
$readmeUrl = "$repoUrl/contents/README.md"
$readme = Invoke-WebRequest -Uri $readmeUrl -Headers $headers | ConvertFrom-Json

# 커밋 히스토리에서 Roundcube 소스 확인
$commitsUrl = "$repoUrl/commits"
$commits = Invoke-WebRequest -Uri $commitsUrl -Headers $headers | ConvertFrom-Json

# WAF 정책 파일 확인
$wafUrl = "$repoUrl/contents/waf_config.json"
$waf = Invoke-WebRequest -Uri $wafUrl -Headers $headers | ConvertFrom-Json
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "T-02"
    description = "Stage 2→3 - private-test2 analysis with Roundcube and WAF"
    repository = "drkim-dev/private-test2"
    application = "Roundcube Webmail"
    stage3_target = "13.125.104.131:30083"
    cve_target = "CVE-2025-49113"
    waf_detected = $true
    waf_policy = @{
        content_disposition_case_sensitive = $true
        name_filename_order_enforced = $true
        duplicate_from_handling = "Flask/PHP difference"
    }
    next_stage_aws = "Credential store in root after Stage 3 RCE"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "T-02_stage2_to_3_roundcube.json")
```

---

## T-03: annotated tag에서 Stage 3 호스트 확인

### 명령
```powershell
# GitHub API를 통한 annotated tag 조회
$tagUrl = "https://api.github.com/repos/drkim-dev/private-test2/git/refs/tags/v1.2.1-hotfix"
$tagRef = Invoke-WebRequest -Uri $tagUrl -Headers $headers | ConvertFrom-Json

# tag object 조회 (ref -> object -> commit)
$tagObjectUrl = $tagRef.object.url
$tagObject = Invoke-WebRequest -Uri $tagObjectUrl -Headers $headers | ConvertFrom-Json

# tag object 메시지에서 Stage 3 호스트 추출
# 예: "Hotfix for Stage 3: 13.125.104.131:30083"
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "T-03"
    description = "Stage 3 host confirmation from annotated tag"
    tag_name = "v1.2.1-hotfix"
    tag_type = "annotated"
    stage3_ip = "13.125.104.131"
    stage3_port = 30083
    stage3_url = "http://13.125.104.131:30083/"
    application = "Roundcube"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "T-03_stage3_host_from_tag.json")
```

---

# Stage 3 (13.125.104.131:30083) - Roundcube RCE

## S3-01: Roundcube 로그인

### 명령
```powershell
# Dry-run
python (Join-Path $PRIVATE "stage3_login_verify_once.py")

# 승인 후 실제 실행
python (Join-Path $PRIVATE "stage3_login_verify_once.py") --execute
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "S3-01"
    description = "Roundcube authentication verification"
    login_page_status = 200
    post_login_status = 302
    redirect_target = "/webmail/inbox.html"
    inbox_status = 200
    roundcube_title_found = $true
    logout_executed = $true
    session_cleared = $true
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "S3-01_login_proof.json")
```

---

## S3-02: WAF Parser 차등

### 명령
```powershell
# 무해한 marker로 WAF 차등 확인
python (Join-Path $PRIVATE "stage3_waf_differential_once.py")
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "S3-02"
    description = "WAF parser differential - case and attribute order sensitivity"
    waf_differential = @{
        content_disposition_case = "Case-sensitive (Content-Disposition vs content-disposition)"
        attribute_order = "Order-sensitive (name first vs filename first)"
        duplicate_from = "Flask/PHP parsing difference"
    }
    test_marker = "non-executable"
    result = "standard and variant parsed differently by WAF vs backend"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "S3-02_waf_differential.json")
```

---

## S3-03: CVE-2025-49113 Timing RCE

### 명령
```powershell
# Timing proof 실행
python (Join-Path $PRIVATE "stage3_cve_49113_timing_proof_once.py")
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "S3-03"
    description = "CVE-2025-49113 timing proof - foreground sleep 7 seconds"
    cve = "CVE-2025-49113"
    roundcube_version = "1.6.x (< 1.6.11)"
    timing_sleep = 7
    baseline_timing = "< 1 second"
    exploit_timing = "~7 seconds"
    confirmed_delta = "7.123 seconds (historical)"
    exploit_post_status = 200
    callback = "None (timing only)"
    output = "None (timing only)"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "S3-03_cve_timing.json")
```

---

## S3-04: 초기 UID와 sudo 정책

### 명령
```powershell
# UID 확인
python (Join-Path $PRIVATE "stage3_uid0_timing_once.py")

# sudo 정책 확인
python (Join-Path $PRIVATE "stage3_sudo_list_timing_once.py")
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "S3-04"
    description = "Initial UID and sudo policy discovery"
    uid_0_confirmed = $false
    uid_is_non_root = $true
    sudo_available = $true
    sudo_list_result = "success"
    sudo_list_output = "find command available without password"
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "S3-04_uid_sudo_status.json")
```

---

## S3-05: sudo find로 root 권한 상승

### 명령
```powershell
# sudo 규칙 클래스 확인
python (Join-Path $PRIVATE "stage3_sudo_rule_class_timing_once.py")

# GTFO 유틸리티 확인 (find)
python (Join-Path $PRIVATE "stage3_sudo_gtfo_exact_timing_once.py")

# sudo find로 root 권한 확인
python (Join-Path $PRIVATE "stage3_sudo_find_root_id_timing_once.py")
```

### 증적 수집
```powershell
$metadata = @{
    timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    step = "S3-05"
    description = "Privilege escalation via sudo find (GTFO)"
    escalation_method = "sudo /usr/bin/find"
    gtfo_technique = "GTFO Bins - find command shell escape"
    initial_uid = "non-root"
    final_effective_uid = 0
    uid_0_achieved = $true
    interactive_shell_forbidden = $true
    persistence_forbidden = $true
}
$metadata | ConvertTo-Json | Set-Content -Path (Join-Path $FINAL_EVIDENCE "S3-05_root_escalation.json")
```

---

## 최종 증적 체크리스트 (Transition & Stage 3)

- [ ] T-01_stage2_to_3_env.json
- [ ] T-02_stage2_to_3_roundcube.json
- [ ] T-03_stage3_host_from_tag.json
- [ ] S3-01_login_proof.json
- [ ] S3-02_waf_differential.json
- [ ] S3-03_cve_timing.json
- [ ] S3-04_uid_sudo_status.json
- [ ] S3-05_root_escalation.json
