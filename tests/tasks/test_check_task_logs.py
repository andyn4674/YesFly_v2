import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import check_task_logs as c  # noqa: E402

SHA = "ef62f8307bbca73edd443c5a5f596fb7b6cf843a"
OTHER = "370415c5c72484a64140a40a1882e482468aab4f"


def known(*shas):
    return lambda s: any(k.startswith(s) or s.startswith(k) for k in shas)


def task(status="In progress", body="", branch=True):
    head = f"# Task: Example\n\n- **Status:** {status}\n- **Role:** Coder — API\n"
    if branch:
        head += "- **Branch:** `feature/x`\n"
    return head + "\n" + body


class CheckedBoxEvidence(unittest.TestCase):
    def test_ticked_box_without_evidence_fails(self):
        errs = c.check_task("t.md", task(body="- [x] Returns 400.\n"), known(SHA))
        self.assertEqual(len(errs), 1)
        self.assertIn("Evidence", errs[0])
        self.assertIn("t.md:", errs[0])

    def test_ticked_box_with_vague_evidence_fails(self):
        errs = c.check_task("t.md", task(body="- [x] Returns 400. Evidence: done\n"), known(SHA))
        self.assertEqual(len(errs), 1)

    def test_ticked_box_with_test_name_passes(self):
        body = "- [x] Returns 400. Evidence: `tests/api/test_flight_check.py::test_negative`\n"
        self.assertEqual(c.check_task("t.md", task(body=body), known(SHA)), [])

    def test_ticked_box_with_sha_passes(self):
        body = f"- [x] Returns 400. Evidence: passes at {SHA[:7]}\n"
        self.assertEqual(c.check_task("t.md", task(body=body), known(SHA)), [])

    def test_unticked_box_needs_no_evidence(self):
        self.assertEqual(c.check_task("t.md", task(body="- [ ] Later.\n"), known(SHA)), [])

    def test_template_inside_code_fence_is_ignored(self):
        body = "```markdown\n- [x] Example without evidence\n```\n"
        self.assertEqual(c.check_task("t.md", task(body=body), known(SHA)), [])


class StatusGate(unittest.TestCase):
    def test_unticked_box_blocks_review_and_later_statuses(self):
        for status in ("Ready for review", "Ready for QA", "Complete"):
            errs = c.check_task("t.md", task(status=status, body="- [ ] Open item.\n"), known(SHA))
            self.assertTrue(any("unticked" in e for e in errs), status)

    def test_unticked_box_is_fine_while_in_progress(self):
        self.assertEqual(c.check_task("t.md", task(body="- [ ] Open.\n"), known(SHA)), [])

    def test_status_with_trailing_note_is_recognised(self):
        status = "Ready for review. Reopened from Complete for a new addition."
        errs = c.check_task("t.md", task(status=status, body="- [ ] Open.\n"), known(SHA))
        self.assertEqual(len(errs), 1)

    def test_missing_status_line_fails(self):
        errs = c.check_task("t.md", "# Task\n\nNo status here.\n", known(SHA))
        self.assertTrue(any("Status" in e for e in errs))

    def test_unknown_status_fails(self):
        errs = c.check_task("t.md", task(status="Done-ish"), known(SHA))
        self.assertTrue(any("Status" in e for e in errs))


class ShaResolution(unittest.TestCase):
    def test_evidence_sha_that_does_not_exist_fails(self):
        body = "- [x] Item. Evidence: passes at abc1234\n"
        errs = c.check_task("t.md", task(body=body), known(SHA))
        self.assertTrue(any("abc1234" in e for e in errs))

    def test_verdict_sha_that_does_not_exist_fails(self):
        body = f"**Approved** for `{OTHER}`\n"
        errs = c.check_task("t.md", task(body=body), known(SHA))
        self.assertTrue(any(OTHER[:7] in e for e in errs))

    def test_sha_with_parent_suffix_resolves_the_sha(self):
        body = f"- [x] Item. Evidence: fails at `{SHA[:7]}~1` and passes at `{SHA[:7]}`\n"
        self.assertEqual(c.check_task("t.md", task(body=body), known(SHA)), [])

    def test_plain_words_are_not_treated_as_shas(self):
        body = "- [x] Item. Evidence: `defaced` handled, see `tests/x.py::test_a`\n"
        self.assertEqual(c.check_task("t.md", task(body=body), known(SHA)), [])


class VerdictGate(unittest.TestCase):
    CHECKLIST = "- [x] Item. Evidence: `tests/x.py::test_a`\n"

    def test_complete_checklist_task_needs_matching_approved_and_passed(self):
        body = self.CHECKLIST + f"**Approved** for `{SHA}`\n**Passed** for `{OTHER}`\n"
        errs = c.check_task("t.md", task(status="Complete", body=body), known(SHA, OTHER))
        self.assertTrue(any("same SHA" in e for e in errs))

    def test_complete_checklist_task_with_matching_verdicts_passes(self):
        body = self.CHECKLIST + f"**Approved** for `{SHA}`\n**Passed** for `{SHA}`\n"
        self.assertEqual(c.check_task("t.md", task(status="Complete", body=body), known(SHA)), [])

    def test_short_and_full_sha_count_as_the_same_commit(self):
        body = self.CHECKLIST + f"**Approved** for `{SHA}`\n**Passed** for `{SHA[:9]}`\n"
        self.assertEqual(c.check_task("t.md", task(status="Complete", body=body), known(SHA)), [])

    def test_ready_for_qa_needs_an_approved_verdict(self):
        errs = c.check_task("t.md", task(status="Ready for QA", body=self.CHECKLIST), known(SHA))
        self.assertTrue(any("Approved" in e for e in errs))

    def test_non_coding_task_needs_no_verdicts(self):
        errs = c.check_task("t.md", task(status="Complete", body=self.CHECKLIST, branch=False), known(SHA))
        self.assertEqual(errs, [])

    def test_legacy_task_without_checkboxes_is_not_held_to_the_verdict_gate(self):
        self.assertEqual(c.check_task("t.md", task(status="Complete"), known(SHA)), [])


class Index(unittest.TestCase):
    INDEX = (
        "| Task | Role | Status | Branch |\n| --- | --- | --- | --- |\n"
        "| [alpha](alpha.md) | Coder | Complete | `b` |\n"
        "| [beta](beta.md) | Coder | Ready | n/a |\n"
    )

    def test_matching_index_passes(self):
        self.assertEqual(c.check_index(self.INDEX, {"alpha.md": "Complete", "beta.md": "Ready"}), [])

    def test_status_drift_fails(self):
        errs = c.check_index(self.INDEX, {"alpha.md": "In progress", "beta.md": "Ready"})
        self.assertEqual(len(errs), 1)
        self.assertIn("alpha.md", errs[0])

    def test_task_missing_from_index_fails(self):
        errs = c.check_index(self.INDEX, {"alpha.md": "Complete", "beta.md": "Ready", "gamma.md": "Backlog"})
        self.assertTrue(any("gamma.md" in e for e in errs))

    def test_index_row_for_missing_task_fails(self):
        errs = c.check_index(self.INDEX, {"alpha.md": "Complete"})
        self.assertTrue(any("beta.md" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
