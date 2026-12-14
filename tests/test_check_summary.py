import pathlib
import re
import sys
import unittest

SKILL = pathlib.Path(__file__).resolve().parents[1] / "skills" / "change-summary"
sys.path.insert(0, str(SKILL / "scripts"))
from check_summary import check  # noqa: E402

SMALL = (
    "## TL;DR\nReports use the viewer's time zone.\n\n"
    "## Solution\n- **Use the viewer's time zone**: Format timestamps in the browser so "
    "reports use the local date. (`web/report.ts:18`)\n\n"
    "## Verification\n- **Passed**: 6 report tests (`npm test -- report`).\n"
)


class CheckSummaryTest(unittest.TestCase):
    def test_bundled_examples_pass(self):
        text = (SKILL / "references" / "examples.md").read_text()
        examples = re.findall(r"````markdown\n(.*?)````", text, re.S)
        self.assertEqual(len(examples), 2)
        for ex in examples:
            self.assertEqual(check(ex), ([], []), ex[:60])

    def test_readme_example_passes(self):
        readme = (SKILL.parents[1] / "README.md").read_text()
        example = re.search(r"```markdown\n(.*?)```", readme, re.S)
        self.assertIsNotNone(example)
        self.assertEqual(check(example[1]), ([], []))

    def test_bad_summary_fails(self):
        bad = "## Solution\nfixed stuff\n- updated logic\n## TL;DR\nA. B. C.\n## Diagram\nnone\n"
        errors, _ = check(bad)
        joined = "\n".join(errors)
        for needle in ["Verification", "out of order", "3 sentences", "bold fix label", "mermaid"]:
            self.assertIn(needle, joined)

    def test_old_path_first_format_is_rejected(self):
        text = SMALL.replace(
            "**Use the viewer's time zone**: Format timestamps in the browser so "
            "reports use the local date. (`web/report.ts:18`)",
            "**`web/report.ts:18`**: Format timestamps in the browser.",
        )
        self.assertTrue(any("bold fix label" in e for e in check(text)[0]))

    def test_code_reference_must_end_bullet(self):
        text = SMALL.replace("(`web/report.ts:18`)", "(`web/report.ts:18`) Trailing prose.")
        self.assertTrue(any("path:line" in e for e in check(text)[0]))

    def test_multi_file_and_deleted_line_references(self):
        text = SMALL.replace("(`web/report.ts:18`)", "(`web/report.ts:18-20`, `old.ts:8` before)")
        self.assertEqual(check(text), ([], []))

    def test_verification_leads_with_status(self):
        text = SMALL.replace("**Passed**: 6 report tests (`npm test -- report`).",
                             "`npm test -- report`: 6 passed.")
        self.assertTrue(any("Verification bullet" in e for e in check(text)[0]))

    def test_standard_requires_problem_and_risks(self):
        text = SMALL.replace("## Solution", "## Problem\nReports used the server time zone.\n\n## Solution")
        self.assertIn("missing required section '## Risks & follow-ups'", check(text)[0])

    def test_duplicate_headings_are_rejected(self):
        text = SMALL.replace("## Solution", "## TL;DR\nAnother header.\n\n## Solution")
        self.assertIn("duplicate section '## TL;DR'", check(text)[0])

    def test_diagram_needs_a_text_explanation(self):
        text = SMALL.replace("## Verification", "## Diagram\n```mermaid\nflowchart LR\nA --> B\n```\n\n## Verification")
        self.assertTrue(any("text explanation" in e for e in check(text)[0]))

    def test_long_bullet_warns(self):
        text = SMALL.replace("Format timestamps", "word " * 45 + "Format timestamps")
        errors, warnings = check(text)
        self.assertEqual(errors, [])
        self.assertTrue(any("words" in w for w in warnings))

    def test_headings_and_removed_lines_inside_fences_are_ignored(self):
        text = SMALL.replace("## Verification", "```diff\n- old\n+ new\n## Fake\n```\n\n## Verification")
        self.assertEqual(check(text), ([], []))


if __name__ == "__main__":
    unittest.main()
