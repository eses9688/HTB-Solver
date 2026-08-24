# CJ 체인 작업 — 다단계 대상 개요

컨벤션: `PROCESS.md` (AGENTS.md 하네스 기반, 이 체인에 맞게 조정)

## 체인 구조

```
43.200.51.235:8081  (Stage 1, nginx/Grafana/ops-status)
   └─ GitHub PAT 탈취 → 커밋 메타데이터로 배포 IP 확인
        └─ 3.37.135.243:30082  (Stage 2, Struts2/Tomcat 업로드)
             └─ 어노테이트 git 태그 메시지로 IP 확인
                  └─ 13.125.104.131:30083  (Stage 3, Roundcube/CVE-2025-49113)
```

| 대상 | 폴더 | 현재 상태 | 상세 |
|---|---|---|---|
| 43.200.51.235 | `43.200.51.235/` | 초기 접근~내부 정찰 완료 | `43.200.51.235/notes/pentest-report.md` |
| 3.37.135.243 | `3.37.135.243/` | 업로드 경로 확인, RCE는 반증됨(basename 강제) | `3.37.135.243/notes/evidence-index.md` |
| 13.125.104.131 | `13.125.104.131/` | **root 권한 획득 (E17c)**, flag 위치 확인(E18-E25), AWS 환경변수 탐지(E33) | `13.125.104.131/notes/stage3-session-summary-20260819.md`, `13.125.104.131/notes/evidence-index.md` (E01-E34) |

## 각 대상 폴더 안의 `notes/evidence-index.md`가 1차 참고 문서다.
새 증적을 추가할 때는 `PROCESS.md` §1의 E-ID 규칙을 따른다.
