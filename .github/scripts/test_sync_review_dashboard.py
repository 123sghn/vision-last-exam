"""Offline unit tests for the pinned Review Queue Dashboard renderer."""
from __future__ import annotations

import datetime as dt
import unittest
from unittest import mock

import sync_review_dashboard as dash


def make_pr(
    number: int,
    *,
    domain: str = "phys",
    labels: tuple[str, ...] = ("new-task", "waiting-on-reviewer"),
    author: str = "contrib",
    reviewers: tuple[str, ...] = (),
    assignees: tuple[str, ...] = (),
    reviews: list[dict] | None = None,
    comments: list[dict] | None = None,
    draft: bool = False,
    updated_at: str = "2026-12-29T00:00:00Z",
    head_oid: str = "aaa111",
    title: str | None = None,
) -> dict:
    return {
        "number": number,
        "title": title or f"[Task] {domain}-sample-{number:03d}: Sample title",
        "url": f"https://github.com/example/vle/pull/{number}",
        "isDraft": draft,
        "updatedAt": updated_at,
        "headRefOid": head_oid,
        "author": {"login": author},
        "labels": {"nodes": [{"name": l} for l in labels]},
        "files": {"nodes": [{"path": f"tasks/{domain}-sample-{number:03d}/task.toml"}]},
        "assignees": {"nodes": [{"login": u} for u in assignees]},
        "reviewRequests": {"nodes": [{"requestedReviewer": {"login": u}} for u in reviewers]},
        "reviews": {"nodes": reviews or []},
        "comments": {"nodes": comments or []},
    }


class DashboardTests(unittest.TestCase):
    def test_classify_and_render_stages_domains_escaping_and_admin_queue(self):
        now = dt.datetime(2026, 12, 30, 12, 0, tzinfo=dt.timezone.utc)
        cfg = {
            "merge_maintainers": ["YihDu"],
            "new_task_curation_assignees": ["YihDu"],
            "max_workload": {"haideraltahan": 12},
            "categories": {"task-fix": ["bijiaxihh"]},
            "domains": {
                "phys": ["lijm48", "tongxuluo"],
                "med": ["WangRongsheng"],
                "bio": ["hxwxss", "haideraltahan"],
            },
        }
        prs = [
            # 1. Fresh 1st review with hostile title (pipe, HTML, backticked @mention)
            make_pr(
                101,
                domain="phys",
                reviewers=("lijm48",),
                updated_at="2026-12-26T00:00:00Z",
                title="[Task] phys-x | <b>boom</b> ping @everyone and `@admin`",
            ),
            # 2. In-discussion 1st review; outsider APPROVED must NOT count as 2nd_review
            make_pr(
                102,
                domain="phys",
                reviewers=("tongxuluo",),
                reviews=[{"author": {"login": "outsider", "__typename": "User"}, "authorAssociation": "NONE", "state": "APPROVED", "commit": {"oid": "aaa111"}}],
            ),
            # 3. 1/2 approved med PR waiting for 2nd domain reviewer (unassigned)
            make_pr(
                103,
                domain="med",
                reviewers=(),
                reviews=[{"author": {"login": "WangRongsheng", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}}],
            ),
            # 4. 2/2 Strong Accept ready-to-merge new-task assigned to YihDu
            make_pr(
                104,
                domain="bio",
                labels=("new-task", "ready-to-merge"),
                assignees=("YihDu",),
                reviews=[
                    {"author": {"login": "hxwxss", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}},
                    {"author": {"login": "haideraltahan", "__typename": "User"}, "authorAssociation": "COLLABORATOR", "state": "APPROVED", "commit": {"oid": "aaa111"}},
                ],
            ),
            # 5. Ready task-fix PR must NOT inflate `new-task` 2/2 Ready domain column
            make_pr(
                108,
                domain="phys",
                labels=("task-fix", "ready-to-merge"),
            ),
            # 6. Borderline v0.2-candidate pool
            make_pr(105, domain="bio", labels=("new-task", "v0.2-candidate", "v0.2-borderline")),
            # 7. Draft & infra
            make_pr(106, domain="phys", draft=True),
            make_pr(107, domain="phys", labels=("infra",)),
        ]

        state = dash.classify_prs(prs, now, cfg=cfg)
        self.assertEqual(len(state["ready_new_task"]), 1)
        self.assertEqual(len(state["ready_task_fix"]), 1)
        self.assertEqual(len(state["waiting_reviewer"]), 3)
        # Outsider approval on #102 stays 1st_active, NOT 2nd_review
        pr102 = next(e for e in state["waiting_reviewer"] if e["number"] == 102)
        self.assertEqual(pr102["stage"], "1st_active")

        md = dash.render_dashboard("example/vle", state, cfg, now)
        self.assertIn(dash.DASHBOARD_MARKER, md)
        self.assertIn("Ready for Admin Decision (`2/2` Strong Accept)** | **1**", md)
        self.assertIn("Waiting for 2nd Domain Reviewer (`1/2`, unassigned)** | **1**", md)
        self.assertIn("&lt;b&gt;boom&lt;/b&gt;", md)
        self.assertNotIn("ping @everyone", md)
        self.assertNotIn("'@admin'", md)
        # phys row should show 0 in `2/2 Ready` despite ready task-fix #108
        self.assertIn("| **D01** `phys` | `@lijm48`, `@tongxuluo` | 1 | 1 | 0 | 0 | 0 | 0 | **2** |", md)

    def test_large_scale_truncation_stays_under_limit_with_balanced_details_tags(self):
        now = dt.datetime(2026, 12, 30, 12, 0, tzinfo=dt.timezone.utc)
        cfg = {"domains": {"phys": ["lijm48", "tongxuluo"]}}

        # 600 candidates
        cand_prs = [make_pr(i, domain="phys", labels=("new-task", "v0.2-candidate")) for i in range(1, 601)]
        md_cand = dash.render_dashboard("example/vle", dash.classify_prs(cand_prs, now, cfg=cfg), cfg, now)
        self.assertLessEqual(len(md_cand), dash.MAX_ISSUE_BODY_CHARS)
        self.assertEqual(md_cand.count("<details>"), md_cand.count("</details>"))

        # 600 pending PRs
        pend_prs = [make_pr(i, domain="phys", reviewers=("lijm48",)) for i in range(1, 601)]
        md_pend = dash.render_dashboard("example/vle", dash.classify_prs(pend_prs, now, cfg=cfg), cfg, now)
        self.assertLessEqual(len(md_pend), dash.MAX_ISSUE_BODY_CHARS)
        self.assertEqual(md_pend.count("<details>"), md_pend.count("</details>"))

    def test_find_dashboard_issue_ignores_untrusted_and_rejects_ambiguous(self):
        cfg = {"merge_maintainers": ["YihDu"]}
        issues = [
            {"number": 99, "user": {"login": "random", "type": "User"}, "author_association": "NONE", "body": dash.DASHBOARD_MARKER},
            {"number": 100, "user": {"login": "YihDu", "type": "User"}, "author_association": "OWNER", "body": dash.DASHBOARD_MARKER},
        ]
        with mock.patch.object(dash, "gh_api", return_value=issues):
            self.assertEqual(dash.find_dashboard_issue("example/vle", cfg), 100)

        dup_issues = [
            {"number": 100, "user": {"login": "YihDu", "type": "User"}, "author_association": "OWNER", "body": dash.DASHBOARD_MARKER},
            {"number": 101, "user": {"login": "github-actions[bot]", "type": "Bot"}, "author_association": "NONE", "body": dash.DASHBOARD_MARKER},
        ]
        with mock.patch.object(dash, "gh_api", return_value=dup_issues):
            with self.assertRaises(RuntimeError):
                dash.find_dashboard_issue("example/vle", cfg)


if __name__ == "__main__":
    unittest.main()
