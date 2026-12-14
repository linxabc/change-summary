#!/usr/bin/env python3
"""Check a change summary against the change-summary format.

Usage:
    python3 check_summary.py SUMMARY.md [--render]
    cat SUMMARY.md | python3 check_summary.py -

--render also validates the Mermaid diagram by rendering it with
`npx -y @mermaid-js/mermaid-cli` (needs Node.js and network on first run).

Exit code 0 means no errors (warnings may still be printed).
"""
import os
import re
import subprocess
import sys
import tempfile

ORDER = ["TL;DR", "Problem", "Solution", "Diagram", "Verification", "Risks & follow-ups"]
REQUIRED = ["TL;DR", "Solution", "Verification"]
BULLET_ANCHOR = re.compile(r"^- \*\*`[^`]+:\d+(?:[-–]\d+)?`")


def split_sections(text):
    sections, current, in_fence = {}, None, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            current = line[3:].strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def check(text, render=False):
    errors, warnings = [], []
    sections = split_sections(text)
    names = list(sections)

    for name in REQUIRED:
        if name not in sections:
            errors.append(f"missing required section '## {name}'")
        elif not sections[name]:
            errors.append(f"section '## {name}' is empty")

    unknown = [n for n in names if n not in ORDER]
    for n in unknown:
        warnings.append(f"unexpected section '## {n}' (allowed: {', '.join(ORDER)})")
    known = [n for n in names if n in ORDER]
    if known != sorted(known, key=ORDER.index):
        errors.append(f"sections out of order: {known}; expected order {ORDER}")

    tldr = sections.get("TL;DR", "")
    if tldr:
        tldr = re.split(r"\bAlso:", tldr, maxsplit=1)[0]
        sentences = [s for s in re.split(r"(?<=[.!?。！？])\s+", tldr) if s.strip()]
        words = len(tldr.split())
        if len(sentences) > 2:
            errors.append(f"TL;DR has {len(sentences)} sentences; keep it to 1-2")
        if words > 70:
            warnings.append(f"TL;DR is {words} words; aim for under 60")

    solution = sections.get("Solution", "")
    if solution:
        prose = re.sub(r"```.*?```", "", solution, flags=re.S)
        bullets = [l for l in prose.splitlines() if l.startswith("- ")]
        if not bullets:
            errors.append("Solution has no bullets; add '- **`path:line`**: what -> why' items")
        if len(bullets) > 8:
            warnings.append(f"Solution has {len(bullets)} bullets; aim for 2-6")
        for b in bullets:
            if not BULLET_ANCHOR.match(b):
                errors.append(f"Solution bullet lacks a bolded `path:line` anchor: {b[:80]}")
            words = len(re.sub(r"`[^`]*`", "x", b).split())
            if words > 60:
                warnings.append(f"Solution bullet is {words} words; keep it to ~40: {b[:60]}")
        lead = prose.split("\n- ", 1)[0].strip()
        if not lead or lead.startswith("- "):
            warnings.append("Solution should open with one sentence stating the key idea")

    if "Diagram" in sections:
        m = re.search(r"```mermaid\n(.*?)```", sections["Diagram"], re.S)
        if not m:
            errors.append("Diagram section has no ```mermaid block")
        elif render:
            err = render_mermaid(m.group(1))
            if err:
                errors.append(f"Mermaid diagram failed to render: {err}")

    return errors, warnings


def render_mermaid(source):
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, "d.mmd"), os.path.join(d, "d.svg")
        with open(src, "w") as f:
            f.write(source)
        try:
            p = subprocess.run(
                ["npx", "-y", "@mermaid-js/mermaid-cli", "-q", "-i", src, "-o", out],
                capture_output=True, text=True, timeout=180,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"could not run mermaid-cli ({e})"
        if p.returncode != 0 or not os.path.exists(out):
            lines = (p.stderr or p.stdout).strip().splitlines()
            return next((l for l in lines if "Error" in l), lines[-1] if lines else "unknown error")
    return None


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__.strip())
        return 2
    text = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8").read()
    errors, warnings = check(text, render="--render" in argv)
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print("OK" if not errors else f"FAILED ({len(errors)} error(s))")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
