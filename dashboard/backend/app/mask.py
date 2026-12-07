"""Phase 4 — 포트폴리오 공개 모드 마스킹.

읽기 전용 텍스트 치환만 한다: 저장소 파일은 절대 수정하지 않고, API 응답을 내보내기
직전에만 정규식으로 치환한다. AGENTS.md §12 PUBLIC_RELEASE 규칙을 따른다 — user/root
flag, 비밀번호/토큰/쿠키/임시ID, 대상 IP, 공격자(LHOST) IP를 각각의 플레이스홀더로 치환.

이 모듈은 탐지 휴리스틱일 뿐이다 — 정규식이 놓치는 패턴이 있을 수 있으므로, 실제
공개 전에는 사람이 한 번 더 검수해야 한다(SPEC에 가짜 안전감을 주지 않기 위해 명시).
"""
import re

REDACTED_FLAG = "[REDACTED — FLAG]"
REDACTED_SECRET = "[REDACTED]"
REDACTED_IP = "<TARGET_IP>"

# 마스킹하지 않는 "범용" 주소 — 특정 대상/계정을 식별하지 않는 상수.
SAFE_IPS = {"127.0.0.1", "0.0.0.0", "169.254.169.254", "255.255.255.255"}

IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")

# HTB 플래그: 32자리 hex(MD5 스타일), 또는 HTB{...} / flag{...} 형태
FLAG_HEX_RE = re.compile(r"\b[a-f0-9]{32}\b", re.IGNORECASE)
FLAG_BRACE_RE = re.compile(r"\b(?:HTB|flag)\{[^}]{1,200}\}", re.IGNORECASE)

# "password: xxx" / "비밀번호: xxx" / "Password=xxx" 류 — 라벨은 남기고 값만 치환
CREDENTIAL_LABEL_RE = re.compile(
    r"(?i)\b(password|passwd|비밀번호|token|api[_ -]?key|secret|credential)\s*[:=：]\s*"
    r"([^\s,;]+(?:\s+[^\s,;]+)?)",
)

# "자격 증명(`user` / `pass`)" / "계정 정보(...)" 류 — 라벨 뒤 괄호 안 전체를 치환
# (이 레포 writeup들이 실제로 쓰는 서술 패턴, §12 절에서 흔히 등장)
CREDENTIAL_PAREN_RE = re.compile(
    r"(?i)(자격\s*증명|계정\s*정보|credentials?)\s*\(([^)]{1,200})\)",
)

# FTP 프로토콜 로그 원본에 그대로 남는 "PASS xxx" 줄 (USER는 계정명이라 비밀 아님)
FTP_PASS_RE = re.compile(r"(?m)^(PASS)\s+(\S+)")


def mask_text(text: str | None) -> str | None:
    """IP/플래그/자격증명으로 보이는 값을 치환한다. None/빈 문자열은 그대로 반환."""
    if not text:
        return text

    def _ip_sub(m: re.Match) -> str:
        return m.group(0) if m.group(0) in SAFE_IPS else REDACTED_IP

    out = IPV4_RE.sub(_ip_sub, text)
    out = FLAG_BRACE_RE.sub(REDACTED_FLAG, out)
    out = FLAG_HEX_RE.sub(REDACTED_FLAG, out)
    out = CREDENTIAL_LABEL_RE.sub(lambda m: f"{m.group(1)}: {REDACTED_SECRET}", out)
    out = CREDENTIAL_PAREN_RE.sub(lambda m: f"{m.group(1)}({REDACTED_SECRET})", out)
    out = FTP_PASS_RE.sub(lambda m: f"{m.group(1)} {REDACTED_SECRET}", out)
    return out


def mask_fields(obj, fields: list[str]):
    """obj의 지정된 속성들을 마스킹한 "값 딕셔너리"로 돌려준다 (obj 자체는 변경하지 않음)."""
    return {f: mask_text(getattr(obj, f, None)) for f in fields}
