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

    def test_verdicts_worded_with_on_are_matched_and_resolved(self):
        body = self.CHECKLIST + f"- **Approved** on `{SHA}`.\n- **Passed** on `{SHA}`.\n"
        self.assertEqual(c.check_task("t.md", task(status="Complete", body=body), known(SHA)), [])
        unknown = self.CHECKLIST + f"- **Approved** on `{SHA}`.\n- **Passed** on `{OTHER}`.\n"
        errs = c.check_task("t.md", task(status="Complete", body=unknown), known(SHA))
        self.assertTrue(any(OTHER[:7] in e for e in errs), errs)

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


def indexed(text, name="t.md"):
    return c.index_row(name, text)


class GeneratedIndex(unittest.TestCase):
    def test_row_uses_title_status_role_branch_and_last_passed_sha(self):
        body = f"**Passed** for `{OTHER}`\n**Passed** for `{SHA}`\n"
        row = indexed(task(status="Complete", body=body).replace("# Task: Example", "# Task: Build the thing"))
        self.assertEqual(
            row,
            "| [Build the thing](t.md) | Coder \u2014 API | Complete | `feature/x` | `ef62f83` |",
        )

    def test_verdicts_worded_with_on_count_as_well_as_for(self):
        text = f"# T\n\n- **Status:** Complete\n\n- **Approved** on `{OTHER}`.\n- **Passed** on `{SHA}` with a clean checkout.\n"
        self.assertTrue(indexed(text).endswith("| n/a | `ef62f83` |"), indexed(text))

    def test_the_legacy_wording_on_the_same_sha_counts(self):
        text = f"# T\n\n- **Status:** Complete\n\n- **Passed** on the same `{SHA}` with a clean checkout.\n"
        self.assertTrue(indexed(text).endswith("| n/a | `ef62f83` |"), indexed(text))

    def test_title_drops_the_task_prefix_only(self):
        self.assertIn("[Austin demo map design](t.md)", indexed("# Austin demo map design\n\n- **Status:** Complete\n"))
        self.assertIn("[Do it](t.md)", indexed("# Task: Do it\n\n- **Status:** Ready\n"))

    def test_role_falls_back_to_owner(self):
        text = "# T\n\n- **Status:** Ready\n- **Owner:** Orchestrator\n"
        self.assertIn("| Orchestrator |", indexed(text))

    def test_combined_branch_and_worktree_line_gives_the_branch(self):
        text = "# T\n\n- **Status:** Complete\n- **Branch and worktree:** `feature/y`, `.worktrees/y`\n"
        self.assertIn("| `feature/y` |", indexed(text))

    def test_missing_branch_and_verdict_show_n_a(self):
        row = indexed("# T\n\n- **Status:** Ready\n- **Role:** Designer\n")
        self.assertTrue(row.endswith("| Designer | Ready | n/a | n/a |"), row)

    def test_only_the_first_status_line_counts(self):
        text = "# T\n\n- **Status:** Complete\n- **Status:** Ready for review. Reopened.\n"
        self.assertIn("| Complete |", indexed(text))

    def test_fields_below_the_first_section_heading_are_ignored(self):
        text = "# T\n\n- **Status:** Complete\n\n## Later\n\n- **Branch:** `late`\n- **Role:** Late role\n"
        row = indexed(text)
        self.assertNotIn("late", row)
        self.assertIn("| n/a | Complete | n/a | n/a |", row)

    def test_fenced_examples_are_ignored(self):
        text = "# T\n\n- **Status:** Ready\n```\n- **Branch:** `fake`\n**Passed** for `%s`\n```\n" % SHA
        row = indexed(text)
        self.assertNotIn("fake", row)
        self.assertNotIn(SHA[:7], row)

    def test_unrecognised_status_is_shown_not_hidden(self):
        self.assertIn("| ? |", indexed("# T\n\n- **Status:** Done-ish\n"))

    def test_table_has_header_and_one_row_per_task_in_name_order(self):
        table = c.render_index([("b.md", task(status="Ready")), ("a.md", task(status="Complete"))])
        lines = table.splitlines()
        self.assertEqual(lines[0], "| Task | Role | Status | Branch | Verified SHA |")
        self.assertEqual(lines[1], "| --- | --- | --- | --- | --- |")
        self.assertIn("(a.md)", lines[2])
        self.assertIn("(b.md)", lines[3])
        self.assertEqual(len(lines), 4)


class Main(unittest.TestCase):
    def run_main(self, args):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = c.main(["check_task_logs.py", *args])
        return code, out.getvalue()

    def make_dir(self, files):
        import shutil
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="tasklogs_"))
        self.addCleanup(lambda: shutil.rmtree(d, ignore_errors=True))
        for name, text in files.items():
            (d / name).write_text(text, encoding="utf-8")
        return d

    def test_index_flag_prints_the_table_and_exits_zero(self):
        d = self.make_dir({"a.md": task(status="Ready", branch=False)})
        code, out = self.run_main(["--index", str(d)])
        self.assertEqual(code, 0)
        self.assertIn("| Task | Role | Status | Branch | Verified SHA |", out)
        self.assertIn("(a.md)", out)

    def test_no_stored_index_is_required_or_checked(self):
        d = self.make_dir({"a.md": task(status="Ready", branch=False)})
        code, out = self.run_main([str(d)])
        self.assertEqual(code, 0, out)
        (d / "README.md").write_text("| [a](a.md) | R | Complete | n/a | n/a |\n", encoding="utf-8")
        code, out = self.run_main([str(d)])
        self.assertEqual(code, 0, out)


class CitedTestsExist(unittest.TestCase):
    FILE = "class A:\n    def test_a(self):\n        pass\n"

    def reader(self, files):
        calls = []

        def read_at(sha, path):
            calls.append((sha, path))
            return files.get(path)

        read_at.calls = calls
        return read_at

    def check(self, evidence, files=None, tick="x", before=True):
        if before:
            evidence += " It fails at `ef62f83~1`."
        read_at = self.reader({"tests/x.py": self.FILE} if files is None else files)
        text = task(body=f"- [{tick}] Item. Evidence: {evidence}\n")
        return c.check_task("t.md", text, known(SHA), read_at), read_at

    def test_existing_class_and_test_pass_and_are_read_at_the_cited_sha(self):
        errs, read_at = self.check("`tests/x.py::A::test_a` passes at `ef62f83`")
        self.assertEqual(errs, [])
        self.assertEqual(read_at.calls, [("ef62f83", "tests/x.py")])

    def test_file_missing_at_the_sha_fails(self):
        errs, _ = self.check("`tests/gone.py::A::test_a` passes at `ef62f83`")
        self.assertEqual(len(errs), 1)
        self.assertIn("tests/gone.py", errs[0])
        self.assertIn("does not exist", errs[0])

    def test_test_name_missing_from_the_file_fails(self):
        errs, _ = self.check("`tests/x.py::A::test_b` passes at `ef62f83`")
        self.assertEqual(len(errs), 1)
        self.assertIn("test_b", errs[0])

    def test_class_name_missing_from_the_file_fails(self):
        errs, _ = self.check("`tests/x.py::B::test_a` passes at `ef62f83`")
        self.assertEqual(len(errs), 1)
        self.assertIn("B", errs[0])

    def test_a_name_that_only_appears_inside_a_longer_word_does_not_count(self):
        errs, _ = self.check("`tests/x.py::A::test` passes at `ef62f83`")
        self.assertEqual(len(errs), 1)

    def test_a_cited_test_without_a_before_state_fails(self):
        errs, _ = self.check("`tests/x.py::A::test_a` passes at `ef62f83`", before=False)
        self.assertEqual(len(errs), 1)
        self.assertIn("before", errs[0])

    def test_a_cited_test_with_a_before_state_passes(self):
        errs, _ = self.check("`tests/x.py::A::test_a` fails at `ef62f83~1`, passes at `ef62f83`", before=False)
        self.assertEqual(errs, [])

    def test_evidence_without_a_cited_test_needs_no_before_state(self):
        errs, _ = self.check("`python -m unittest` passes at `ef62f83`", before=False)
        self.assertEqual(errs, [])

    def test_a_name_that_only_appears_in_a_comment_or_string_does_not_count(self):
        source = "class A:\n    def test_a(self):\n        pass\n    # test_b is planned\n    NOTE = 'test_c'\n"
        files = {"tests/x.py": source}
        for name in ("test_b", "test_c"):
            errs, _ = self.check(f"`tests/x.py::A::{name}` passes at `ef62f83`", files)
            self.assertEqual(len(errs), 1, name)

    def test_async_test_functions_count(self):
        files = {"tests/x.py": "async def test_z():\n    pass\n"}
        errs, _ = self.check("`tests/x.py::test_z` passes at `ef62f83`", files)
        self.assertEqual(errs, [])

    def test_parametrised_suffix_is_ignored(self):
        errs, _ = self.check("`tests/x.py::A::test_a[case1]` passes at `ef62f83`")
        self.assertEqual(errs, [])

    def test_the_last_sha_without_a_parent_suffix_is_used(self):
        errs, read_at = self.check("`tests/x.py::A::test_a` fails at `ef62f83~1`, passes at `ef62f83`")
        self.assertEqual(errs, [])
        self.assertEqual(read_at.calls[0][0], "ef62f83")

    def test_with_only_a_parent_sha_or_none_it_reads_head(self):
        _, only_parent = self.check("`tests/x.py::A::test_a` fails at `ef62f83~1`")
        self.assertEqual(only_parent.calls[0][0], "HEAD")
        _, none = self.check("`tests/x.py::A::test_a`")
        self.assertEqual(none.calls[0][0], "HEAD")

    def test_commands_without_a_test_reference_are_not_read(self):
        errs, read_at = self.check("`python -m unittest discover -s dryrun` passes at `ef62f83`")
        self.assertEqual(errs, [])
        self.assertEqual(read_at.calls, [])

    def test_unticked_boxes_are_not_read(self):
        errs, read_at = self.check("`tests/gone.py::A::t`", tick=" ")
        self.assertEqual(errs, [])
        self.assertEqual(read_at.calls, [])

    def test_the_check_is_skipped_when_no_reader_is_given(self):
        text = task(body="- [x] Item. Evidence: `tests/gone.py::A::t` at `ef62f83`\n")
        self.assertEqual(c.check_task("t.md", text, known(SHA)), [])


def compose_task(status, project, port):
    return task(status=status, body=f"- **Compose project and port:** `{project}`, `{port}`\n")


class ComposeResources(unittest.TestCase):
    def test_parse_reads_project_and_port(self):
        self.assertEqual(c.parse_compose(compose_task("Ready", "yesfly-x", 8085)), ("yesfly-x", "8085"))

    def test_parse_ignores_template_placeholders_and_missing_line(self):
        self.assertIsNone(c.parse_compose("- **Compose project and port:** `<project name>`, `<host port>`\n"))
        self.assertIsNone(c.parse_compose(task()))

    def test_parse_ignores_lines_inside_code_fences(self):
        text = "```\n- **Compose project and port:** `yesfly-x`, `8085`\n```\n"
        self.assertIsNone(c.parse_compose(text))

    def test_distinct_projects_and_ports_pass(self):
        found = {"a.md": ("Ready", "p-a", "8081"), "b.md": ("In progress", "p-b", "8082")}
        self.assertEqual(c.check_compose(found), [])

    def test_duplicate_port_among_open_tasks_fails(self):
        found = {"a.md": ("Ready", "p-a", "8081"), "b.md": ("In progress", "p-b", "8081")}
        errs = c.check_compose(found)
        self.assertEqual(len(errs), 1)
        self.assertIn("8081", errs[0])
        self.assertIn("a.md", errs[0])
        self.assertIn("b.md", errs[0])

    def test_duplicate_project_name_among_open_tasks_fails(self):
        found = {"a.md": ("Ready", "p-a", "8081"), "b.md": ("Blocked", "p-a", "8082")}
        errs = c.check_compose(found)
        self.assertEqual(len(errs), 1)
        self.assertIn("p-a", errs[0])

    def test_complete_tasks_release_their_resources(self):
        found = {"a.md": ("Complete", "p-a", "8081"), "b.md": ("Ready", "p-a", "8081")}
        self.assertEqual(c.check_compose(found), [])

    def test_reserved_default_port_fails(self):
        errs = c.check_compose({"a.md": ("Ready", "p-a", "8080")})
        self.assertTrue(any("8080" in e for e in errs))


class BeforeStateChanged(unittest.TestCase):
    FILE = "class A:\n    def test_a(self):\n        pass\n"

    def check(self, evidence, changed):
        calls = []

        def changed_between(before, after):
            calls.append((before, after))
            return changed

        text = task(body=f"- [x] Item. Evidence: {evidence}\n")
        errs = c.check_task("t.md", text, known(SHA), lambda sha, path: self.FILE, changed_between)
        return errs, calls

    EVIDENCE = "`tests/x.py::A::test_a` fails at `ef62f83~1`, passes at `ef62f83`"

    def test_an_implementation_change_between_the_states_passes(self):
        errs, calls = self.check(self.EVIDENCE, ["yesfly/lookup.py", "tests/x.py"])
        self.assertEqual(errs, [])
        self.assertEqual(calls, [("ef62f83~1", "ef62f83")])

    def test_a_test_only_change_passes(self):
        errs, _ = self.check(self.EVIDENCE, ["tests/x.py"])
        self.assertEqual(errs, [])

    def test_no_change_at_all_between_the_states_fails(self):
        errs, _ = self.check(self.EVIDENCE, [])
        self.assertEqual(len(errs), 1)
        self.assertIn("no change", errs[0])

    def test_a_task_log_only_change_fails(self):
        errs, _ = self.check(self.EVIDENCE, ["tasks/a.md", "tasks/b.md"])
        self.assertEqual(len(errs), 1)
        self.assertIn("no change", errs[0])

    def test_an_unresolvable_comparison_is_reported(self):
        errs, _ = self.check(self.EVIDENCE, None)
        self.assertEqual(len(errs), 1)
        self.assertIn("compare", errs[0])

    def test_nothing_is_compared_without_a_reader(self):
        text = task(body=f"- [x] Item. Evidence: {self.EVIDENCE}\n")
        self.assertEqual(c.check_task("t.md", text, known(SHA)), [])


class PortsInUse(unittest.TestCase):
    def test_a_busy_port_on_an_open_task_is_reported(self):
        found = {"a.md": ("Ready", "p-a", "8081"), "b.md": ("In progress", "p-b", "8082")}
        errs = c.check_ports(found, lambda port: port != "8082")
        self.assertEqual(len(errs), 1)
        self.assertIn("8082", errs[0])
        self.assertIn("b.md", errs[0])

    def test_complete_tasks_are_not_probed(self):
        probed = []
        c.check_ports({"a.md": ("Complete", "p-a", "8081")}, lambda port: probed.append(port) or True)
        self.assertEqual(probed, [])

    def test_the_flag_is_off_by_default(self):
        import contextlib
        import io
        import shutil
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="tasklogs_"))
        self.addCleanup(lambda: shutil.rmtree(d, ignore_errors=True))
        (d / "a.md").write_text(compose_task("Ready", "p-a", 8091), encoding="utf-8")
        probed = []
        original = c.port_is_free
        c.port_is_free = lambda port: probed.append(port) or False
        self.addCleanup(lambda: setattr(c, "port_is_free", original))
        with contextlib.redirect_stdout(io.StringIO()):
            c.main(["x", str(d)])
            self.assertEqual(probed, [])
            code = c.main(["x", "--check-ports", str(d)])
        self.assertEqual(probed, ["8091"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
