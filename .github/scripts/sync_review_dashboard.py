#!/usr/bin/env python3
"""Render and sync the pinned GitHub Dashboard Issue for the VLE PR Review Queue.

Provides a single live board covering:
- Global queue counts (2/2 Strong Accept ready for admin, waiting-on-reviewer by stage,
  waiting-on-author, v0.2-candidate pool, design-todo, drafts).
- Admin action queue (2/2 Strong Accept awaiting merge/tag, 1/2 awaiting 2nd domain reviewer,
  and PRs idle > 3 days).
- Per-reviewer workload breakdown (1st Fresh / In Discussion / 2nd Review + collapsible PR lists).
- D01-D12 domain progress table aligned with `.github/reviewers.toml`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tomllib
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parents[2]
REVIEWERS_CONFIG = REPO_ROOT / ".github" / "reviewers.toml"
DASHBOARD_MARKER = "<!-- vle-review-dashboard -->"
DASHBOARD_TITLE = "[Dashboard] VLE PR Review Queue & Domain Progress"
MAX_ISSUE_BODY_CHARS = 62000

DOMAIN_META: list[tuple[str, str, str]] = [
    ("phys", "D01", "Physical Sciences"),
    ("med", "D02", "Clinical Medicine"),
    ("bio", "D03", "Life Sciences & Agri-Food"),
    ("ind", "D04", "Industrial Engineering"),
    ("geo", "D05", "Civil & Earth Sciences"),
    ("trans", "D06", "Transportation & Aerospace"),
    ("sport", "D07", "Competitive Sports"),
    ("game", "D08", "Games & Magic"),
    ("music", "D09", "Music & Acoustics"),
    ("art", "D10", "Arts & Media"),
    ("comm", "D11", "Human Communication"),
    ("forensics", "D12", "Forensics & Authentication"),
]
DOMAIN_PREFIXES = {p for p, _, _ in DOMAIN_META}
BOT_LOGINS = {"github-actions", "github-actions[bot]", "copilot-pull-request-reviewer", "copilot"}
ELIGIBLE_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
_MENTION_RE = re.compile(r"(?<!\w)@([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)")


def load_reviewer_config() -> dict:
    if not REVIEWERS_CONFIG.is_file():
        return {}
    return tomllib.loads(REVIEWERS_CONFIG.read_text(encoding="utf-8"))


def configured_roster_low(cfg: dict) -> set[str]:
    handles: set[str] = set()
    for u in cfg.get("default") or []:
        if str(u).strip():
            handles.add(str(u).strip().lower())
    for pool in (cfg.get("categories") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for pool in (cfg.get("domains") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for u in cfg.get("merge_maintainers") or []:
        if str(u).strip():
            handles.add(str(u).strip().lower())
    return handles


def approval_roster_for_category(category: str, cfg: dict) -> tuple[set[str], bool]:
    if category == "task-fix":
        fix_pool = [str(u).strip().lower() for u in ((cfg.get("categories") or {}).get("task-fix") or []) if str(u).strip()]
        if fix_pool:
            maintainers = {str(u).strip().lower() for u in (cfg.get("merge_maintainers") or []) if str(u).strip()}
            return set(fix_pool) | maintainers, True
    return configured_roster_low(cfg), False


def gh_api(endpoint: str, *, method: str = "GET", payload: dict | None = None, paginate: bool = False):
    cmd = ["gh", "api", endpoint, "--method", method]
    if paginate:
        cmd.extend(["--paginate", "--slurp"])
    stdin_text = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        stdin_text = json.dumps(payload)
    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True, check=True)
    out = proc.stdout.strip()
    if not out:
        return None
    data = json.loads(out)
    if paginate and isinstance(data, list) and all(isinstance(page, list) for page in data):
        return [item for page in data for item in page]
    return data


def fetch_open_prs_graphql(repo: str) -> list[dict]:
    owner, name = repo.split("/", 1)
    query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        openPrs: pullRequests(states: OPEN, first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            number
            title
            url
            isDraft
            updatedAt
            headRefOid
            author { login }
            labels(first: 20) { nodes { name } }
            files(first: 20) { nodes { path } }
            assignees(first: 10) { nodes { login } }
            reviewRequests(first: 10) { nodes { requestedReviewer { ... on User { login } } } }
            reviews(last: 50) { nodes { author { login __typename } authorAssociation state commit { oid } } }
            comments(last: 50) { nodes { author { login __typename } } }
          }
        }
      }
    }
    """
    nodes: list[dict] = []
    cursor: str | None = None
    for _ in range(10):
        cmd = [
            "gh", "api", "graphql",
            "-f", f"query={query}",
            "-f", f"owner={owner}",
            "-f", f"name={name}",
        ]
        if cursor:
            cmd.extend(["-f", f"cursor={cursor}"])
        proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
        res = json.loads(proc.stdout)
        conn = (((res or {}).get("data") or {}).get("repository") or {}).get("openPrs") or {}
        nodes.extend(conn.get("nodes") or [])
        pi = conn.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not pi.get("endCursor"):
            break
        cursor = str(pi["endCursor"])
    return nodes


def pin_issue_graphql(node_id: str) -> None:
    mutation = """
    mutation($issueId: ID!) {
      pinIssue(input: {issueId: $issueId}) {
        issue { number }
      }
    }
    """
    cmd = ["gh", "api", "graphql", "-f", f"query={mutation}", "-f", f"issueId={node_id}"]
    subprocess.run(cmd, text=True, capture_output=True, check=True)


def _is_human_non_author(author_obj: dict | None, pr_author: str) -> bool:
    if not isinstance(author_obj, dict):
        return False
    typename = str(author_obj.get("__typename") or "")
    login = str(author_obj.get("login") or "").strip()
    low = login.lower()
    if not low or typename == "Bot" or low.endswith("[bot]") or low in BOT_LOGINS:
        return False
    return low != pr_author.lower()


def _extract_domain(pr: dict) -> str:
    for node in ((pr.get("files") or {}).get("nodes") or []):
        path = str((node or {}).get("path") or "")
        segs = path.split("/")
        if len(segs) >= 3 and segs[0] == "tasks":
            prefix = segs[1].split("-")[0].lower()
            return prefix if prefix in DOMAIN_PREFIXES else "other"
    return "other"


def _age_days(iso_ts: str, now: dt.datetime) -> float:
    ts = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return max(0.0, (now - ts).total_seconds() / 86400.0)


def escape_md_cell(text: str, limit: int = 62) -> str:
    """Sanitize untrusted PR titles for Markdown table cells and defang @mentions/HTML."""
    cleaned = " ".join((text or "").split())
    if len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    for ch, rep in (
        ("\\", "\\\\"),
        ("|", "\\|"),
        ("<", "&lt;"),
        (">", "&gt;"),
        ("[", "\\["),
        ("]", "\\]"),
        ("`", "'"),
    ):
        cleaned = cleaned.replace(ch, rep)
    cleaned = _MENTION_RE.sub("@\u200b\\1", cleaned)
    return cleaned


def classify_prs(prs: list[dict], now: dt.datetime, cfg: dict | None = None) -> dict:
    """Classify open PRs into structured queue buckets using queue-aligned review eligibility."""
    config = cfg or {}
    state: dict = {
        "drafts": [],
        "ready_new_task": [],
        "ready_task_fix": [],
        "waiting_reviewer": [],
        "waiting_author": [],
        "candidates": [],
        "design_hold": [],
        "untriaged": [],
    }

    for pr in prs:
        if not isinstance(pr, dict):
            continue
        labels = {str((l or {}).get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
        if "infra" in labels:
            continue
        if pr.get("isDraft"):
            state["drafts"].append(pr)
            continue

        author = str(((pr.get("author") or {}).get("login")) or "")
        head_oid = str(pr.get("headRefOid") or "")
        dom = _extract_domain(pr)
        category = "task-fix" if "task-fix" in labels else ("new-task" if "new-task" in labels else "other")
        eligible_roster, strict_roster = approval_roster_for_category(category, config)

        req_reviewers = [
            str(((r or {}).get("requestedReviewer") or {}).get("login") or "")
            for r in ((pr.get("reviewRequests") or {}).get("nodes") or [])
            if ((r or {}).get("requestedReviewer") or {}).get("login")
        ]
        assignees = [
            str((a or {}).get("login") or "")
            for a in ((pr.get("assignees") or {}).get("nodes") or [])
            if (a or {}).get("login")
        ]

        human_reviews = [
            r for r in ((pr.get("reviews") or {}).get("nodes") or [])
            if isinstance(r, dict) and _is_human_non_author(r.get("author"), author)
        ]
        human_comments = [
            c for c in ((pr.get("comments") or {}).get("nodes") or [])
            if isinstance(c, dict) and _is_human_non_author(c.get("author"), author)
        ]

        latest_head_review: dict[str, tuple[str, str]] = {}
        for rv in human_reviews:
            login = str((rv.get("author") or {}).get("login") or "")
            low = login.lower()
            assoc = str(rv.get("authorAssociation") or "").upper()
            if strict_roster:
                if low not in eligible_roster:
                    continue
            elif eligible_roster and low not in eligible_roster and assoc not in ELIGIBLE_ASSOCIATIONS:
                continue
            elif not eligible_roster and assoc and assoc not in ELIGIBLE_ASSOCIATIONS:
                continue
            rstate = str(rv.get("state") or "")
            oid = str(((rv.get("commit") or {}).get("oid")) or "")
            if rstate not in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
                continue
            if rstate == "DISMISSED" or (head_oid and oid != head_oid):
                latest_head_review.pop(low, None)
            else:
                latest_head_review[low] = (login, rstate)
        approvers = [u for u, st in latest_head_review.values() if st == "APPROVED"]

        if len(approvers) >= 1:
            stage = "2nd_review"
        elif human_reviews or human_comments:
            stage = "1st_active"
        else:
            stage = "1st_fresh"

        entry = {
            "number": pr["number"],
            "title": str(pr.get("title") or ""),
            "url": str(pr.get("url") or ""),
            "author": author,
            "domain": dom,
            "category": category,
            "labels": labels,
            "reviewers": req_reviewers,
            "assignees": assignees,
            "approvers": approvers,
            "approval_count": len(approvers),
            "stage": stage,
            "age": _age_days(str(pr.get("updatedAt") or now.isoformat()), now),
        }

        if "design-todo" in labels:
            state["design_hold"].append(entry)
        elif "v0.2-candidate" in labels and labels.isdisjoint({"waiting-on-reviewer", "waiting-on-author"}):
            state["candidates"].append(entry)
        elif "ready-to-merge" in labels:
            if category == "task-fix":
                state["ready_task_fix"].append(entry)
            else:
                state["ready_new_task"].append(entry)
        elif "waiting-on-reviewer" in labels:
            state["waiting_reviewer"].append(entry)
        elif "waiting-on-author" in labels:
            state["waiting_author"].append(entry)
        elif "v0.2-borderline" in labels:
            state["candidates"].append(entry)
        else:
            state["untriaged"].append(entry)

    return state


def _fit_details_block(
    summary_html: str,
    header_lines: list[str],
    row_lines: list[str],
    budget: int,
) -> str:
    """Build a valid `<details>...</details>` block guaranteed to fit within `budget` chars."""
    opening = ["<details>", f"<summary>{summary_html}</summary>", "", *header_lines]
    closing = ["", "</details>", ""]
    base_len = len("\n".join(opening)) + 1 + len("\n".join(closing))
    if base_len > budget:
        return ""

    kept: list[str] = []
    used = base_len
    total = len(row_lines)
    for idx, row in enumerate(row_lines):
        remaining = total - idx - 1
        trunc_note = f"\n\n_({remaining} more rows omitted to fit GitHub Issue limit.)_" if remaining > 0 else ""
        projected = used + len(row) + 1 + len(trunc_note)
        if projected > budget:
            omitted = total - len(kept)
            if omitted > 0:
                kept.append(f"\n_({omitted} more rows omitted to fit GitHub Issue limit.)_")
            break
        kept.append(row)
        used += len(row) + 1
    return "\n".join([*opening, *kept, *closing])


def render_dashboard(
    repo: str,
    state: dict,
    cfg: dict,
    now: dt.datetime,
    *,
    stale_days: float = 3.0,
) -> str:
    date_str = now.astimezone(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M UTC+8")
    domains_cfg: dict[str, list[str]] = {
        k: [str(u).strip() for u in (v or []) if str(u).strip()]
        for k, v in (cfg.get("domains") or {}).items()
    }
    caps: dict[str, int] = {
        str(k).strip().lower(): int(v)
        for k, v in (cfg.get("max_workload") or {}).items()
        if str(k).strip() and not isinstance(v, bool)
    }

    wr: list[dict] = state["waiting_reviewer"]
    wr_fresh = [e for e in wr if e["stage"] == "1st_fresh"]
    wr_active = [e for e in wr if e["stage"] == "1st_active"]
    wr_second = [e for e in wr if e["stage"] == "2nd_review"]
    need_2nd_domain = [e for e in wr_second if not e["reviewers"]]
    stale_wr = sorted([e for e in wr if e["age"] >= stale_days], key=lambda x: -x["age"])

    curators = [str(u).strip() for u in (cfg.get("new_task_curation_assignees") or cfg.get("merge_maintainers") or [])]
    curator_str = ", ".join(f"`@{u}`" for u in curators) if curators else "admins"

    lines: list[str] = [
        DASHBOARD_MARKER,
        "## VLE PR Review Queue Dashboard",
        "",
        f"> Auto-synced at **{date_str}** · Policy: domain-scoped 2-reviewer sign-off (`[Strong Accept]` → `ready-to-merge` for {curator_str} / admins; `[Borderline]` → `v0.2-candidate` pool).",
        "",
        "### 1. Queue Overview",
        "",
        "| Stage | Count | Quick Filter |",
        "| :--- | ---: | :--- |",
        f"| **Ready for Admin Decision (`2/2` Strong Accept)** | **{len(state['ready_new_task'])}** | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:new-task label:ready-to-merge')}) |",
        f"| **Ready to Merge (`task-fix` `1/1`)** | **{len(state['ready_task_fix'])}** | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:task-fix label:ready-to-merge')}) |",
        f"| **Waiting on Reviewer — Total** (`1st Fresh` / `In Discussion` / `2nd Review`) | **{len(wr)}** (`{len(wr_fresh)}` / `{len(wr_active)}` / `{len(wr_second)}`) | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:waiting-on-reviewer')}) |",
        f"| **Waiting for 2nd Domain Reviewer (`1/2`, unassigned)** | **{len(need_2nd_domain)}** | _(held in domain until 2nd slot opens)_ |",
        f"| **Waiting on Author** | `{len(state['waiting_author'])}` | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:waiting-on-author')}) |",
        f"| **`v0.2-candidate` Pool** | `{len(state['candidates'])}` | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:v0.2-candidate')}) |",
        f"| **Design Hold (`design-todo`)** | `{len(state['design_hold'])}` | [View PRs](https://github.com/{repo}/pulls?q={quote('is:pr is:open label:design-todo')}) |",
        f"| **Untriaged / Drafts** | `{len(state['untriaged'])}` / `{len(state['drafts'])}` | [Drafts](https://github.com/{repo}/pulls?q={quote('is:pr is:open draft:true')}) |",
        "",
    ]

    # Section 2: Admin Action Queue (bounded to 25 rows per subsection so core tables always fit)
    lines.extend(["### 2. Admin Action Queue", ""])
    if state["ready_new_task"]:
        lines.extend([
            "#### `2/2` Strong Accept — Ready for Admin Merge / `v0.2-candidate` Tag",
            "| PR | Domain | Approvers | Assignee(s) | Idle |",
            "| :--- | :--- | :--- | :--- | ---: |",
        ])
        for e in sorted(state["ready_new_task"], key=lambda x: -x["age"])[:25]:
            apprs = ", ".join(f"`@{u}`" for u in e["approvers"]) or "-"
            asgn = ", ".join(f"`@{u}`" for u in e["assignees"]) or "-"
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | `{e['domain']}` | {apprs} | {asgn} | {e['age']:.1f}d |")
        if len(state["ready_new_task"]) > 25:
            lines.append(f"\n_({len(state['ready_new_task']) - 25} more `ready-to-merge` new-task PRs — use Quick Filter above.)_")
        lines.append("")

    if state["ready_task_fix"]:
        lines.extend([
            "#### `task-fix` Ready to Merge (`v0.2-candidates`)",
            "| PR | Author | Idle |",
            "| :--- | :--- | ---: |",
        ])
        for e in sorted(state["ready_task_fix"], key=lambda x: -x["age"])[:25]:
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | `@{e['author']}` | {e['age']:.1f}d |")
        lines.append("")

    if need_2nd_domain:
        lines.extend([
            "#### `1/2` Approved — Waiting for 2nd Domain Reviewer",
            "| PR | Domain | 1st Approver | Idle |",
            "| :--- | :--- | :--- | ---: |",
        ])
        for e in sorted(need_2nd_domain, key=lambda x: -x["age"])[:25]:
            apprs = ", ".join(f"`@{u}`" for u in e["approvers"]) or "-"
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | `{e['domain']}` | {apprs} | {e['age']:.1f}d |")
        lines.append("")

    if stale_wr:
        lines.extend([
            f"#### Stale `waiting-on-reviewer` PRs (`>= {stale_days:.0f}d` Idle)",
            "| PR | Domain | Stage | Reviewer(s) | Idle |",
            "| :--- | :--- | :--- | :--- | ---: |",
        ])
        for e in stale_wr[:20]:
            st_lbl = "2nd (1/2)" if e["stage"] == "2nd_review" else ("Discussion" if e["stage"] == "1st_active" else "1st Fresh")
            revs = ", ".join(f"`@{u}`" for u in e["reviewers"]) or "_unassigned_"
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'], 50)} | `{e['domain']}` | {st_lbl} | {revs} | {e['age']:.1f}d |")
        lines.append("")

    if not (state["ready_new_task"] or state["ready_task_fix"] or need_2nd_domain or stale_wr):
        lines.extend(["_No urgent admin actions right now._", ""])

    # Section 3: Reviewer Workload Board
    reviewer_domains: dict[str, list[str]] = defaultdict(list)
    canonical_login: dict[str, str] = {}
    for prefix, _, _ in DOMAIN_META:
        for u in domains_cfg.get(prefix) or []:
            canonical_login[u.lower()] = u
            reviewer_domains[u.lower()].append(f"`{prefix}`")
    for u in (cfg.get("categories") or {}).get("task-fix") or []:
        canonical_login.setdefault(str(u).lower(), str(u))
        reviewer_domains[str(u).lower()].append("`task-fix`")

    rev_buckets: dict[str, list[dict]] = defaultdict(list)
    for e in wr:
        for u in e["reviewers"]:
            canonical_login.setdefault(u.lower(), u)
            rev_buckets[u.lower()].append(e)

    all_rev_lows = sorted(
        set(canonical_login.keys()) | set(rev_buckets.keys()),
        key=lambda low: (-len(rev_buckets.get(low, [])), canonical_login.get(low, low).lower()),
    )

    lines.extend([
        "### 3. Reviewer Workload Board",
        "",
        "| Reviewer | Domains | Pending | 1st Fresh (`0/2`) | In Discussion (`0/2`) | 2nd Review (`1/2`) | Max Idle | Direct Queue |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ])
    for low in all_rev_lows:
        login = canonical_login.get(low, low)
        items = rev_buckets.get(low, [])
        c_fresh = sum(1 for e in items if e["stage"] == "1st_fresh")
        c_act = sum(1 for e in items if e["stage"] == "1st_active")
        c_sec = sum(1 for e in items if e["stage"] == "2nd_review")
        max_idle = f"{max(e['age'] for e in items):.1f}d" if items else "-"
        doms = ", ".join(reviewer_domains.get(low, [])) or "_fallback_"
        cap_note = f" _(cap {caps[low]})_" if low in caps else ""
        q_url = f"https://github.com/{repo}/pulls?q={quote(f'is:pr is:open review-requested:{login}')}"
        lines.append(
            f"| `@{login}`{cap_note} | {doms} | **{len(items)}** | {c_fresh} | {c_act} | {c_sec} | {max_idle} | [Open Queue]({q_url}) |"
        )
    lines.append("")

    # Section 4: D01-D12 Domain Progress (`new-task` only in `2/2 Ready` so 1/1 task-fix stays separate)
    lines.extend([
        "### 4. D01–D12 Domain Progress (`new-task`)",
        "",
        "| Domain | Reviewers | 1st Fresh | In Discussion | 2nd (`1/2`) | `2/2` Ready | `v0.2-candidate` | Waiting Author | Total Active |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    dom_rows = [*DOMAIN_META, ("other", "—", "Other / New Prefix")]
    for prefix, code, _ in dom_rows:
        d_fresh = sum(1 for e in wr_fresh if e["domain"] == prefix and e["category"] != "task-fix")
        d_act = sum(1 for e in wr_active if e["domain"] == prefix and e["category"] != "task-fix")
        d_sec = sum(1 for e in wr_second if e["domain"] == prefix and e["category"] != "task-fix")
        d_ready = sum(1 for e in state["ready_new_task"] if e["domain"] == prefix)
        d_cand = sum(1 for e in state["candidates"] if e["domain"] == prefix)
        d_auth = sum(1 for e in state["waiting_author"] if e["domain"] == prefix and e["category"] != "task-fix")
        d_tot = d_fresh + d_act + d_sec + d_ready + d_cand + d_auth
        if prefix == "other" and d_tot == 0:
            continue
        revs = ", ".join(f"`@{u}`" for u in (domains_cfg.get(prefix) or [])) or "_fallback_"
        if prefix == "med" and len(domains_cfg.get(prefix) or []) == 1:
            revs += " + _TBD_"
        dom_label = f"**{code}** `{prefix}`" if code != "—" else "`other`"
        lines.append(
            f"| {dom_label} | {revs} | {d_fresh} | {d_act} | {d_sec} | {d_ready} | {d_cand} | {d_auth} | **{d_tot}** |"
        )
    lines.append("")

    base_text = "\n".join(lines)
    remaining_budget = max(0, MAX_ISSUE_BODY_CHARS - len(base_text) - 200)

    # Budget Section 6 (`v0.2-candidate` pool, up to 25% of remaining budget, minimum 4000 if available)
    cand_text = ""
    if state["candidates"] and remaining_budget > 400:
        cand_budget = min(remaining_budget, max(4000, remaining_budget // 4))
        cand_rows = [
            f"| `{'v0.2-candidate (borderline)' if 'v0.2-borderline' in e['labels'] else 'v0.2-candidate'}` "
            f"| `{e['domain']}` | [#{e['number']}]({e['url']}) {escape_md_cell(e['title'], 55)} | `@{e['author']}` |"
            for e in sorted(state["candidates"], key=lambda x: x["number"])
        ]
        cand_text = _fit_details_block(
            f"<strong>v0.2-candidate Pool ({len(state['candidates'])})</strong>",
            ["| Pool Tag | Domain | PR | Author |", "| :--- | :--- | :--- | :--- |"],
            cand_rows,
            cand_budget,
        )
        if cand_text:
            remaining_budget -= len(cand_text) + 2

    # Section 5: Per-Reviewer Collapsible Queues with strict per-block budget so every <details> closes cleanly
    stage_order = {"2nd_review": 0, "1st_active": 1, "1st_fresh": 2}
    stage_badge = {
        "2nd_review": "2nd (`1/2`)",
        "1st_active": "Discussion (`0/2`)",
        "1st_fresh": "1st Fresh (`0/2`)",
    }
    detail_header = "### 5. Per-Reviewer Pending PRs (Click to Expand)\n"
    detail_parts: list[str] = []
    if remaining_budget > len(detail_header) + 100:
        detail_parts.append(detail_header)
        remaining_budget -= len(detail_header) + 1
        active_reviewers = [low for low in all_rev_lows if rev_buckets.get(low)]
        for idx, low in enumerate(active_reviewers):
            items = rev_buckets[low]
            login = canonical_login.get(low, low)
            items_sorted = sorted(items, key=lambda e: (stage_order[e["stage"]], -e["age"], e["number"]))
            rows = [
                f"| {stage_badge[e['stage']]} | `{e['domain']}` | [#{e['number']}]({e['url']}) {escape_md_cell(e['title'], 55)} | {e['age']:.1f}d |"
                for e in items_sorted
            ]
            # Share remaining budget fairly across remaining reviewers so early reviewers don't starve later ones.
            revs_left = len(active_reviewers) - idx
            block_budget = max(600, remaining_budget // revs_left) if remaining_budget >= 600 else remaining_budget
            block = _fit_details_block(
                f"<strong>@{login}</strong> — {len(items_sorted)} pending "
                f"(2nd: {sum(1 for e in items_sorted if e['stage']=='2nd_review')}, "
                f"Discussion: {sum(1 for e in items_sorted if e['stage']=='1st_active')}, "
                f"Fresh: {sum(1 for e in items_sorted if e['stage']=='1st_fresh')})",
                ["| Stage | Domain | PR | Idle |", "| :--- | :--- | :--- | ---: |"],
                rows,
                min(block_budget, remaining_budget),
            )
            if not block:
                detail_parts.append("_(Remaining per-reviewer details omitted to fit GitHub Issue size limit; use Direct Queue links above.)_")
                break
            detail_parts.append(block)
            remaining_budget -= len(block) + 1

    sections = [base_text]
    if detail_parts:
        sections.append("\n".join(detail_parts))
    if cand_text:
        sections.append(cand_text)
    combined = "\n\n".join(s.strip() for s in sections if s.strip()) + "\n"
    if len(combined) > MAX_ISSUE_BODY_CHARS:
        combined = base_text[: MAX_ISSUE_BODY_CHARS - 80] + "\n\n_(Truncated to fit GitHub Issue size limit.)_\n"
    return combined


def _is_trusted_dashboard_issue(item: dict, cfg: dict) -> bool:
    user = item.get("user") or {}
    login = str(user.get("login") or "").lower()
    utype = str(user.get("type") or "")
    assoc = str(item.get("author_association") or "").upper()
    maintainers = {str(u).strip().lower() for u in (cfg.get("merge_maintainers") or []) if str(u).strip()}
    return (
        login == "github-actions[bot]"
        or utype == "Bot"
        or login in maintainers
        or assoc in ELIGIBLE_ASSOCIATIONS
    )


def find_dashboard_issue(repo: str, cfg: dict) -> int | None:
    issues = gh_api(f"repos/{repo}/issues?state=open&per_page=100", paginate=True) or []
    matches: list[int] = []
    for item in issues:
        if not isinstance(item, dict) or "pull_request" in item:
            continue
        if DASHBOARD_MARKER in str(item.get("body") or "") and _is_trusted_dashboard_issue(item, cfg):
            matches.append(int(item["number"]))
    if len(matches) > 1:
        raise RuntimeError(
            f"Ambiguous dashboard issues {matches} carry {DASHBOARD_MARKER}; "
            "set `[dashboard].issue_number` in `.github/reviewers.toml`."
        )
    return matches[0] if matches else None


def resolve_configured_issue(cfg: dict) -> int | None:
    raw = (cfg.get("dashboard") or {}).get("issue_number")
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        num = int(raw)
        return num if num > 0 else None
    except (TypeError, ValueError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync the pinned VLE PR Review Queue Dashboard Issue.")
    ap.add_argument("--repo", required=True, help="owner/repo")
    ap.add_argument("--issue", type=int, default=None, help="Canonical dashboard issue number (overrides reviewers.toml)")
    ap.add_argument("--create-if-missing", action="store_true", help="Create the dashboard issue if none exists")
    ap.add_argument("--pin", action="store_true", help="Pin the dashboard issue via GitHub GraphQL")
    ap.add_argument("--dry-run", action="store_true", help="Print rendered dashboard without mutating GitHub")
    ap.add_argument("--output", default="", help="Optional path to save rendered Markdown")
    args = ap.parse_args()

    cfg = load_reviewer_config()
    prs = fetch_open_prs_graphql(args.repo)
    now = dt.datetime.now(dt.timezone.utc)
    state = classify_prs(prs, now, cfg=cfg)
    body = render_dashboard(args.repo, state, cfg, now)

    if args.output:
        Path(args.output).write_text(body, encoding="utf-8")

    if args.dry_run:
        print(body)
        return 0

    issue_num = args.issue or resolve_configured_issue(cfg) or find_dashboard_issue(args.repo, cfg)
    if issue_num:
        existing = gh_api(f"repos/{args.repo}/issues/{issue_num}")
        if not isinstance(existing, dict) or "pull_request" in existing or existing.get("state") != "open":
            raise RuntimeError(f"Configured dashboard target #{issue_num} is not an open issue.")
        if DASHBOARD_MARKER not in str(existing.get("body") or "") or not _is_trusted_dashboard_issue(existing, cfg):
            raise RuntimeError(f"Refusing to overwrite issue #{issue_num} (requires both {DASHBOARD_MARKER} and trusted author).")
        print(f"Updating Dashboard Issue #{issue_num} ({len(body)} chars)...")
        updated = gh_api(
            f"repos/{args.repo}/issues/{issue_num}",
            method="PATCH",
            payload={"title": DASHBOARD_TITLE, "body": body},
        )
        if args.pin and isinstance(updated, dict) and updated.get("node_id"):
            pin_issue_graphql(str(updated["node_id"]))
            print(f"Pinned Dashboard Issue #{issue_num}.")
    elif args.create_if_missing:
        print(f"Creating Dashboard Issue in {args.repo} ({len(body)} chars)...")
        created = gh_api(
            f"repos/{args.repo}/issues",
            method="POST",
            payload={"title": DASHBOARD_TITLE, "body": body},
        )
        print(f"Created Dashboard Issue #{created['number']}: {created['html_url']}")
        if args.pin and isinstance(created, dict) and created.get("node_id"):
            pin_issue_graphql(str(created["node_id"]))
            print(f"Pinned Dashboard Issue #{created['number']}.")
    else:
        print("No canonical Dashboard Issue configured or found (set [dashboard].issue_number or use --create-if-missing); skipping.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
