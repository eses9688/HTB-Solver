"""Builds an operation-map graph. Most targets are a single standalone node.
CJ_CTF is the one documented multi-host pivot chain in this repo (see PROCESS.md),
so it expands into one node per host subfolder, ordered by the chain PROCESS.md
declares; any host folder PROCESS.md doesn't mention is kept but marked unordered
rather than silently guessed into the chain."""
import re
from pathlib import Path

from ..config import REPO_ROOT, MULTI_STAGE_TARGETS

IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
CHAIN_RE = re.compile(r"다단계\s*체인\s*작업\(([^)]+)\)")
README_STAGE_ROW_RE = re.compile(
    r"\|\s*\*?\*?(\d+)\*?\*?\s*\|\s*([^\|]+?)\s*\|\s*([^\|]+?)\s*\|\s*([^\|]+?)\s*\|"
)


def parse_chain_order(target_dir: Path) -> list[str]:
    """Returns host identifiers (IPs or names) in documented pivot order, from
    PROCESS.md's '다단계 체인 작업(A → B → C)' line. Empty if not found."""
    process_md = target_dir / "PROCESS.md"
    if not process_md.exists():
        process_md = REPO_ROOT / "PROCESS.md"
    if not process_md.exists():
        return []
    text = process_md.read_text(encoding="utf-8", errors="ignore")
    m = CHAIN_RE.search(text)
    if not m:
        return []
    return [part.strip() for part in re.split(r"→|->", m.group(1)) if part.strip()]


def parse_readme_stage_status(target_dir: Path) -> dict[str, dict]:
    """Best-effort: README.md 'Quick Overview' table → {stage_number: {target, status, note}}."""
    readme = target_dir / "README.md"
    if not readme.exists():
        return {}
    text = readme.read_text(encoding="utf-8", errors="ignore")
    out = {}
    for m in README_STAGE_ROW_RE.finditer(text):
        stage_no, stage_target, status, note = m.groups()
        if not stage_no.isdigit():
            continue
        out[stage_no] = {"target": stage_target, "status": status, "note": note}
    return out


def build_stage_nodes(target_dir: Path) -> tuple[list[dict], list[tuple[str, str]]]:
    """Returns (nodes, edges) where edges are (from_stage_key, to_stage_key)."""
    chain_order = parse_chain_order(target_dir)
    readme_status = parse_readme_stage_status(target_dir)

    subdirs = [p for p in target_dir.iterdir() if p.is_dir()]
    subdir_names = {p.name for p in subdirs}

    nodes: list[dict] = []
    seen_keys: set[str] = set()

    for i, host in enumerate(chain_order, start=1):
        status_info = readme_status.get(str(i), {})
        matched_dir = host if host in subdir_names else None
        nodes.append(
            {
                "stage_key": host,
                "label": status_info.get("target", host),
                "kind": "stage",
                "status": status_info.get("status", "").strip() or None,
                "order_index": i,
                "folder_path": str((target_dir / matched_dir).relative_to(REPO_ROOT))
                if matched_dir
                else None,
            }
        )
        seen_keys.add(host)

    # host-like subfolders not covered by the documented chain (e.g. merged-in
    # engagements) — keep visible, but explicitly unordered.
    for p in sorted(subdirs):
        if p.name in seen_keys:
            continue
        if not IP_RE.match(p.name):
            continue
        nodes.append(
            {
                "stage_key": p.name,
                "label": p.name,
                "kind": "stage",
                "status": "문서화된 체인 순서 밖 (병합된 자료로 추정)",
                "order_index": None,
                "folder_path": str(p.relative_to(REPO_ROOT)),
            }
        )

    # README "Quick Overview" stages beyond the IP pivot chain — entry gained via
    # stolen credentials, not a network pivot, so PROCESS.md doesn't list it. Still
    # a documented, numbered stage (e.g. "AWS (DynamoDB)"), so show it explicitly
    # as a credential-pivot node rather than dropping it.
    last_order = max((n["order_index"] or 0) for n in nodes) if nodes else 0
    extra_stage_nos = sorted(
        (no for no in readme_status if int(no) > len(chain_order)),
        key=int,
    )
    for stage_no in extra_stage_nos:
        info = readme_status[stage_no]
        target_label = info.get("target", "")
        matched_dir = next(
            (p for p in subdirs if p.name.lower() in target_label.lower()), None
        )
        key = matched_dir.name if matched_dir else f"stage_{stage_no}"
        if key in seen_keys:
            continue
        last_order += 1
        nodes.append(
            {
                "stage_key": key,
                "label": f"{target_label} (자격증명 재사용 진입)",
                "kind": "credential-pivot",
                "status": info.get("status", "").strip() or None,
                "order_index": last_order,
                "folder_path": str(matched_dir.relative_to(REPO_ROOT))
                if matched_dir
                else None,
            }
        )
        seen_keys.add(key)

    # connect by order_index sequence, not list position — unordered nodes are
    # interspersed in `nodes` and must not break the chain.
    ordered_nodes = sorted(
        (n for n in nodes if n["order_index"] is not None),
        key=lambda n: n["order_index"],
    )
    edges = [
        (ordered_nodes[i]["stage_key"], ordered_nodes[i + 1]["stage_key"])
        for i in range(len(ordered_nodes) - 1)
    ]
    return nodes, edges


def is_multi_stage(target_name: str) -> bool:
    return target_name in MULTI_STAGE_TARGETS
