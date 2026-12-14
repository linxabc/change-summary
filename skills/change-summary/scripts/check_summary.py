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
STANDARD = ["Problem", "Risks & follow-ups"]
CODE_REF = r"`[^`\n]+:[1-9]\d*(?:[-–][1-9]\d*)?`(?: before)?"
TRAILING_REFS = re.compile(rf" \({CODE_REF}(?:, {CODE_REF})*\)$")
BOLD_LABEL = re.compile(r"^\*\*(\S.*?)\*\*: +")
STATUS = re.compile(r"^\*\*(?:Passed|Failed|Not verified)\*\*: +\S")


def split_sections(text):
    sections, headings, current, in_fence = {}, [], None, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            current = line[3:].strip()
            headings.append(current)
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}, headings


def bullets(section):
    prose = re.sub(r"```.*?```", "", section, flags=re.S)
    return [" ".join(item.split()) for item in re.findall(
        r"^- (.+(?:\n[ \t]+[^\n]+)*)", prose, flags=re.M
    )]


def check(text, render=False):
    errors, warnings = [], []
    sections, names = split_sections(text)

    required = REQUIRED + STANDARD if any(n in sections for n in STANDARD + ["Diagram"]) else REQUIRED
    for name in required:
        if name not in sections:
            errors.append(f"missing required section '## {name}'")
        elif not sections[name]:
            errors.append(f"section '## {name}' is empty")

    for n in sections:
        if n not in ORDER:
            errors.append(f"unexpected section '## {n}' (allowed: {', '.join(ORDER)})")
        if names.count(n) > 1:
            errors.append(f"duplicate section '## {n}'")
    known = [n for n in names if n in ORDER]
    if known != sorted(known, key=ORDER.index):
        errors.append(f"sections out of order: {known}; expected order {ORDER}")

    tldr = sections.get("TL;DR", "")
    if tldr:
        sentences = [s for s in re.split(r"(?<=[.!?。！？])\s+", tldr) if s.strip()]
        words = len(tldr.split())
        if len(sentences) > 2:
            errors.append(f"TL;DR has {len(sentences)} sentences; keep it to 1-2")
        if words > 70:
            warnings.append(f"TL;DR is {words} words; aim for under 60")

    solution = sections.get("Solution", "")
    if solution:
        items = bullets(solution)
        if not items:
            errors.append("Solution has no bullets; use '- **Specific fix**: explanation. (`path:line`)'")
        limit = 3 if required == REQUIRED else 5
        if len(items) > limit:
            warnings.append(f"Solution has {len(items)} bullets; aim for {limit} or fewer")
        for item in items:
            label = BOLD_LABEL.match(item)
            references = TRAILING_REFS.search(item)
            if not label or re.fullmatch(CODE_REF, label[1]):
                errors.append(f"Solution bullet should start with a bold fix label: {item[:80]}")
            if not references:
                errors.append(f"Solution bullet should end with `path:line` references: {item[:80]}")
            elif label and not item[label.end():references.start()].strip():
                errors.append(f"Solution bullet needs an explanation after its label: {item[:80]}")
            prose = item[:references.start()] if references else item
            words = len(re.sub(r"`[^`]*`", "x", prose).split())
            if words > 40:
                warnings.append(f"Solution bullet is {words} words before references; aim for ~40: {item[:60]}")

    verification = sections.get("Verification", "")
    if verification:
        items = bullets(verification)
        if not items:
            errors.append("Verification needs at least one status bullet")
        for item in items:
            if not STATUS.match(item):
                errors.append(f"Verification bullet should start with a bold status: {item[:80]}")

    if "Diagram" in sections:
        diagram = sections["Diagram"]
        m = re.search(r"^```mermaid\n(.*?)^```$", diagram, re.M | re.S)
        if not m or not m[1].strip():
            errors.append("Diagram section has no ```mermaid block")
        else:
            if not diagram[:m.start()].strip():
                errors.append("Diagram needs a text explanation before the Mermaid block")
            if render:
                err = render_mermaid(m[1])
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
