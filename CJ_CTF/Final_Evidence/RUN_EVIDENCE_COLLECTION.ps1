# ============================================================================
# CJ CTF Final Evidence Collection Master Script
# ============================================================================
# 기준일: 2026-08-20
# 목표: Stage 1 → AWS PII까지 가이드에 따른 증적 수집
# 경로: C:\HTB\CJ_CTF\Final_Evidence\
# ============================================================================

param(
    [ValidateSet("full", "stage1", "stage2", "stage3", "aws", "pii", "cleanup")]
    [string]$Mode = "full",

    [switch]$DryRun = $false,
    [switch]$Verbose = $false
)

$ErrorActionPreference = "Stop"

# ============================================================================
# 환경 설정
# ============================================================================

# 기본 경로
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$PROJECT_DIR = "C:\Users\cmc46\OneDrive\문서\ChatGPT\New project"
$CTF_DIR = "C:\HTB\CJ_CTF"
$FINAL_EVIDENCE = Join-Path $CTF_DIR "Final_Evidence"
$SCRIPT_REPO = Join-Path $CTF_DIR "13.125.104.131\scripts"

# Stage 호스트
$STAGE1 = "43.200.51.235"
$STAGE1_PORT = 8081
$STAGE2 = "3.37.135.243"
$STAGE2_PORT = 30082
$STAGE3 = "13.125.104.131"
$STAGE3_PORT = 30083
$AWS_REGION = "ap-northeast-2"
$AWS_ACCOUNT = 788365607228

# 증적 저장소
$EVIDENCE_DIR = $FINAL_EVIDENCE
$PRIVATE_DIR = Join-Path $EVIDENCE_DIR "private"
$MARKERS_DIR = Join-Path $EVIDENCE_DIR "markers"

# ============================================================================
# 함수 정의
# ============================================================================

function Write-Log {
    param(
        [string]$Message,
        [ValidateSet("Info", "Warning", "Error", "Success")]
        [string]$Level = "Info"
    )

    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $color = @{
        "Info"    = "Cyan"
        "Warning" = "Yellow"
        "Error"   = "Red"
        "Success" = "Green"
    }

    Write-Host "[$timestamp] [$Level] $Message" -ForegroundColor $color[$Level]
}

function Create-EvidenceStructure {
    Write-Log "증적 디렉토리 구조 생성 중..." "Info"

    @($EVIDENCE_DIR, $PRIVATE_DIR, $MARKERS_DIR) | ForEach-Object {
        if (-not (Test-Path $_)) {
            New-Item -ItemType Directory -Path $_ -Force | Out-Null
            Write-Log "생성: $_" "Info"
        }
    }

    Write-Log "증적 구조 준비 완료" "Success"
}

function Test-Connectivity {
    param([string]$Host, [int]$Port)

    Write-Log "연결 테스트: $Host`:$Port" "Info"

    try {
        $tcpClient = New-Object System.Net.Sockets.TcpClient
        $tcpClient.Connect($Host, $Port)
        $tcpClient.Dispose()
        Write-Log "$Host`:$Port 응답 확인" "Success"
        return $true
    }
    catch {
        Write-Log "$Host`:$Port 연결 실패: $_" "Error"
        return $false
    }
}

function Get-EvidenceMetadata {
    param(
        [string]$Step,
        [string]$Description,
        [hashtable]$Data
    )

    $metadata = @{
        timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        step = $Step
        description = $Description
    }

    # 데이터 병합
    if ($Data) {
        $Data.Keys | ForEach-Object {
            $metadata[$_] = $Data[$_]
        }
    }

    return $metadata
}

# ============================================================================
# Stage 1 증적 수집
# ============================================================================

function Collect-Stage1 {
    Write-Log "Stage 1 증적 수집 시작 (43.200.51.235:8081)" "Info"

    # S1-01: 포트 가용성
    if (Test-Connectivity $STAGE1 21) {
        $meta = Get-EvidenceMetadata "S1-01" "FTP port connectivity" @{
            ftp_port = "open"
            http_port = "pending"
        }
        $meta | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "S1-01_port_scan.json")
        Write-Log "S1-01 완료" "Success"
    }

    if (Test-Connectivity $STAGE1 $STAGE1_PORT) {
        # S1-02: FTP .env 회수
        Write-Log "S1-02: FTP .env 파일 회수..." "Info"

        $ftpFile = Join-Path $PRIVATE_DIR "stage1-ftp.env"

        if (-not $DryRun) {
            try {
                # curl을 사용한 FTP 다운로드
                & curl.exe -sS --user "ftp:ftp" -o $ftpFile ("ftp://" + $STAGE1 + "/.env")

                if (Test-Path $ftpFile) {
                    $hash = Get-FileHash -Path $ftpFile -Algorithm SHA256
                    $size = (Get-Item $ftpFile).Length

                    $meta = Get-EvidenceMetadata "S1-02" "FTP .env retrieval" @{
                        file_name = "stage1-ftp.env"
                        file_size = $size
                        sha256 = $hash.Hash
                    }
                    $meta | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "S1-02_ftp_env_metadata.json")
                    Write-Log "S1-02 완료: SHA=$($hash.Hash.Substring(0, 16))..." "Success"
                }
            }
            catch {
                Write-Log "S1-02 실패: $_" "Error"
            }
        }
        else {
            Write-Log "S1-02 (dry-run)" "Info"
        }
    }

    # S1-03 ~ S1-10: 수동 실행 필요 (웹 인터랙션)
    Write-Log "S1-03 ~ S1-10은 수동 실행 필요 (Grafana 로그인, SSRF 등)" "Warning"
    Write-Log "01_STAGE1_EXECUTION_PLAN.md 참고" "Info"
}

# ============================================================================
# Stage 2 증적 수집
# ============================================================================

function Collect-Stage2 {
    Write-Log "Stage 2 증적 수집 시작 (3.37.135.243:30082)" "Info"

    if (Test-Connectivity $STAGE2 $STAGE2_PORT) {
        # S2-01: Repository 분석 (외부 실행 스크립트)
        Write-Log "S2-01: GitHub repository 분석..." "Info"

        $repoScript = Join-Path $SCRIPT_REPO "inspect_private_repo.py"
        if (Test-Path $repoScript) {
            if (-not $DryRun) {
                try {
                    & python $repoScript | Out-File -FilePath (Join-Path $EVIDENCE_DIR "S2-01_repo_analysis_raw.log")
                    Write-Log "S2-01 실행 완료" "Success"
                }
                catch {
                    Write-Log "S2-01 실행 실패: $_" "Warning"
                }
            }
        }
        else {
            Write-Log "스크립트 없음: $repoScript" "Warning"
        }

        # S2-02: Gateway 헬스 체크
        Write-Log "S2-02: Gateway health 확인..." "Info"

        $healthUrl = "http://$STAGE2`:$STAGE2_PORT/health"
        if (-not $DryRun) {
            try {
                $response = Invoke-WebRequest -Uri $healthUrl -ErrorAction Stop
                $meta = Get-EvidenceMetadata "S2-02" "Gateway health check" @{
                    status_code = $response.StatusCode
                    server = $response.Headers["Server"]
                }
                $meta | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "S2-02_context_probe.json")
                Write-Log "S2-02 완료: Status $($response.StatusCode)" "Success"
            }
            catch {
                Write-Log "S2-02 실패: $_" "Warning"
            }
        }
    }

    # S2-03 ~ S2-05: 수동 실행 필요 (업로드, RCE)
    Write-Log "S2-03 ~ S2-05는 수동 실행 필요 (파일 업로드, RCE)" "Warning"
    Write-Log "02_STAGE2_EXECUTION_PLAN.md 참고" "Info"
}

# ============================================================================
# Stage 3 증적 수집
# ============================================================================

function Collect-Stage3 {
    Write-Log "Stage 3 증적 수집 시작 (13.125.104.131:30083)" "Info"

    if (Test-Connectivity $STAGE3 $STAGE3_PORT) {
        Write-Log "Stage 3 Roundcube 응답 확인" "Info"

        $loginUrl = "http://$STAGE3`:$STAGE3_PORT/webmail/login.html"
        if (-not $DryRun) {
            try {
                $response = Invoke-WebRequest -Uri $loginUrl -ErrorAction Stop
                $meta = Get-EvidenceMetadata "S3-00" "Stage 3 connectivity" @{
                    status_code = $response.StatusCode
                    application = "Roundcube"
                }
                $meta | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "S3-00_connectivity.json")
                Write-Log "Stage 3 응답 확인" "Success"
            }
            catch {
                Write-Log "Stage 3 연결 실패: $_" "Warning"
            }
        }
    }

    # S3-01 ~ S3-05: 수동 실행 필요 (로그인, timing RCE, sudo)
    Write-Log "S3-01 ~ S3-05는 수동 실행 필요 (CVE-2025-49113 etc)" "Warning"
    Write-Log "03_TRANSITION_STAGE3_EXECUTION_PLAN.md 참고" "Info"
}

# ============================================================================
# AWS & PII 증적 수집
# ============================================================================

function Collect-AWS-PII {
    Write-Log "AWS & PII 증적 수집 시작..." "Info"

    # AWS 자격증명 확인
    if (-not $env:AWS_ACCESS_KEY_ID) {
        Write-Log "AWS_ACCESS_KEY_ID 환경변수 없음" "Warning"
        Write-Log "Stage 3 root권한에서 /root/backup-to-cloud.sh의 자격증명 로드 필요" "Info"
        return
    }

    Write-Log "AWS 자격증명 감지됨 (A-01 이후)" "Info"

    # A-01: 기본 신원
    Write-Log "A-01: AWS 기본 신원 확인..." "Info"
    if (-not $DryRun) {
        try {
            $identity = & aws sts get-caller-identity --output json | ConvertFrom-Json
            $meta = Get-EvidenceMetadata "A-01" "AWS base identity" @{
                account = $identity.Account
                arn = $identity.Arn
                user_id = $identity.UserId
            }
            $meta | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "A-01_aws_base_identity.json")
            Write-Log "A-01 완료" "Success"
        }
        catch {
            Write-Log "A-01 실패: $_" "Warning"
        }
    }

    # A-02 ~ A-05: AWS 역할 및 권한
    Write-Log "A-02 ~ A-05는 AWS CLI와 Python 스크립트로 자동화 가능" "Info"

    # PII-01 ~ PII-05: DynamoDB 접근
    Write-Log "PII-01 ~ PII-05: DynamoDB 테이블 스캔" "Info"
    Write-Log "04_AWS_PII_EXECUTION_PLAN.md 참고" "Info"
}

# ============================================================================
# 최종 정리
# ============================================================================

function Cleanup-Session {
    Write-Log "세션 정리 중..." "Info"

    # AWS 환경변수 제거
    @(
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_PROFILE"
    ) | ForEach-Object {
        Remove-Item -Path "env:\$_" -ErrorAction SilentlyContinue
        Write-Log "제거: $_ 환경변수" "Info"
    }

    # 최종 상태 기록
    $finalStatus = Get-EvidenceMetadata "E-03" "Final session cleanup" @{
        aws_credentials_removed = $true
        timestamp_cleanup = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    }
    $finalStatus | ConvertTo-Json | Set-Content -Path (Join-Path $EVIDENCE_DIR "E-03_final_status.json")

    Write-Log "세션 정리 완료" "Success"
}

# ============================================================================
# 메인 실행
# ============================================================================

function Main {
    Clear-Host
    Write-Log "============================================" "Info"
    Write-Log "CJ CTF Final Evidence Collection Script" "Info"
    Write-Log "============================================" "Info"
    Write-Log "날짜: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" "Info"
    Write-Log "모드: $Mode" "Info"
    Write-Log "Dry Run: $DryRun" "Info"
    Write-Log ""

    # 디렉토리 구조 생성
    Create-EvidenceStructure
    Write-Log ""

    # 모드별 실행
    switch ($Mode) {
        "full" {
            Collect-Stage1
            Write-Log ""
            Collect-Stage2
            Write-Log ""
            Collect-Stage3
            Write-Log ""
            Collect-AWS-PII
            Write-Log ""
            Cleanup-Session
        }
        "stage1" { Collect-Stage1 }
        "stage2" { Collect-Stage2 }
        "stage3" { Collect-Stage3 }
        "aws" { Collect-AWS-PII }
        "cleanup" { Cleanup-Session }
    }

    Write-Log ""
    Write-Log "============================================" "Info"
    Write-Log "증적 경로: $EVIDENCE_DIR" "Info"
    Write-Log "상세: 01_STAGE1_EXECUTION_PLAN.md 등 참고" "Info"
    Write-Log "============================================" "Success"
}

# 실행
Main
