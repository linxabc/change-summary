import pathlib
import re
import sys
import unittest

SKILL = pathlib.Path(__file__).resolve().parents[1] / "skills" / "change-summary"
sys.path.insert(0, str(SKILL / "scripts"))
from check_summary import check  # noqa: E402


class CheckSummaryTest(unittest.TestCase):
    def test_bundled_examples_pass(self):
        text = (SKILL / "references" / "examples.md").read_text()
        examples = re.findall(r"````markdown\n(.*?)````", text, re.S)
        self.assertEqual(len(examples), 2)
        for ex in examples:
            errors, _ = check(ex)
            self.assertEqual(errors, [], ex[:60])

    def test_bad_summary_fails(self):
        bad = "## Solution\nfixed stuff\n- updated logic\n## TL;DR\nA. B. C.\n## Diagram\nnone\n"
        errors, _ = check(bad)
        joined = "\n".join(errors)
        for needle in ["Verification", "out of order", "3 sentences", "path:line", "mermaid"]:
            self.assertIn(needle, joined)

    def test_diff_block_lines_are_not_bullets(self):
        text = (
            "## TL;DR\nFixed it.\n\n## Solution\nKey idea.\n\n- **`a.py:1`**: x -> y\n\n"
            "```diff\n- old\n+ new\n```\n\n## Verification\n- ran tests\n"
        )
        self.assertEqual(check(text)[0], [])

    def test_also_line_does_not_count_toward_tldr_sentences(self):
        text = "## TL;DR\nMain change. Effect. Also: tweak A, fix B.\n\n## Solution\nIdea.\n\n- **`a.py:1`**: x\n\n## Verification\n- none\n"
        self.assertEqual(check(text)[0], [])

    def test_long_bullet_warns(self):
        text = "## TL;DR\nOk.\n\n## Solution\nIdea.\n\n- **`a.py:1`**: " + "word " * 70 + "\n\n## Verification\n- none\n"
        errors, warnings = check(text)
        self.assertEqual(errors, [])
        self.assertTrue(any("words" in w for w in warnings))

    def test_headings_inside_code_fences_are_ignored(self):
        text = "## TL;DR\nOk.\n\n## Solution\nIdea.\n\n- **`a.py:1`**: x\n\n```md\n## Fake\n```\n\n## Verification\n- none\n"
        errors, warnings = check(text)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
