---
name: change-summary
description: Summarizes code changes in a fixed, scannable format (TL;DR, Problem, Solution with precise file:line references, optional Mermaid diagram, Verification, Risks). Use after finishing a coding task, when writing a PR description or handoff note, or when the user asks to summarize, explain, recap, or describe changes, a diff, a commit, or a branch.
---

# Change Summary

Produce a summary a teammate can read in under a minute and act on. Lead with the outcome, pin every claim to code, and draw a diagram only when the change is hard to follow in prose.

## Workflow

1. **Collect the real changes.** Never summarize from memory. Use whichever applies:
   - Uncommitted work: `git status --short && git diff HEAD --stat && git diff HEAD`
   - A branch: `git diff <base>...HEAD --stat && git diff <base>...HEAD` (base is usually `main`)
   - A commit: `git show --stat <sha> && git show <sha>`
   - No git: the files you edited this session.

   For large diffs, read `--stat` first, then read the important files one at a time (`git show <sha> -- <path>`) instead of one huge dump.
2. **Find the core idea.** Before writing, answer in one sentence: what was wrong or missing, and what single idea fixes it? If you cannot, read more of the diff. If the change bundles unrelated concerns, identify the primary one and list the others (see "Mixed changes").
3. **Pick the size** (see table) and fill the template.
4. **Decide on a diagram** using the diagram rule below.
5. **Self-check** against the checklist at the bottom. Optionally save the summary to a file outside the repo and run `python3 <skill-dir>/scripts/check_summary.py <file>`; add `--render` to also validate the Mermaid diagram (needs Node.js).

| Size | When | Sections |
|------|------|----------|
| Small | One concern and ≤ ~30 changed lines (insertions + deletions) | TL;DR, Solution, Verification |
| Standard | Everything else | All sections except Diagram, which follows the diagram rule |

## Template

Use these exact headings, in this order. Omit a section only as the size table allows; never rename one.

````markdown
## TL;DR
<1–2 sentences. What changed and the effect, in plain words. No file names. For mixed changes, end with "Also: <short list>.">

## Problem
<What was wrong or missing. For bugs, the mechanism (root cause), not just the symptom.>

## Solution
<One sentence stating the key idea.>

- **`path/to/file.ext:LINE`**: <what changed> → <why it solves the problem>
- **`path/to/other.ext:LINE`**: ...

<Optional: the single most important before/after snippet, ≤ 12 lines, as a ```diff block.>

## Diagram
```mermaid
<flowchart / sequenceDiagram / stateDiagram-v2>
```

## Verification
- `<command>`: <observed result>
- Not verified: <what, and why>

## Risks & follow-ups
- <behavior change, migration, perf, compat, or known gap>, or "None known."
````

## Writing "precise solutions"

The Solution section is the point of the summary. Make it precise:

- **Map cause to fix.** Each bullet states what changed *and* why that addresses the problem. "Added null check" is not enough; "Guard `user.org` before reading `plan` because SSO users have no org yet" is. One `→` between the what and the why is fine; don't chain arrows.
- **Anchor to code.** Every bullet starts with a bolded `path:line`: the line number of the key changed line in the new version of the file (not the `@@` hunk start, which points at context). Ranges like `path:10-24` are fine. Use repo-relative paths; if a bullet names several files, give each its own `:line`.
- **Keep bullets short.** At most 2 sentences (~40 words) each, and usually 2–6 bullets. Details beyond that belong in the code, not the summary.
- **Group by intent, not by file.** One bullet per idea; list several files in a bullet if they serve the same idea. Skip mechanical noise (imports, formatting, renames) unless it is the change.
- **Order by importance.** The bullet that carries the fix goes first.
- **Name exact values.** Real function names, flags, thresholds, status codes, config keys. No "various improvements", "some cleanup", or "updated logic".
- **Show the crux, once.** If one hunk is the whole fix, include it as a short `diff` block. Never paste the whole diff.

### Mixed changes

When one diff bundles unrelated concerns, don't cram them into one story. The TL;DR describes the primary change and ends with "Also: <short list>." Solution bullets for the primary change come first; each secondary concern gets one bullet. Problem and Diagram cover only the primary change. Suggest splitting the commit or PR under Risks & follow-ups if the concerns are independent.

## Diagram rule

Add a `## Diagram` section only when **both** hold:

1. At least one trigger applies:
   - 3+ components that call or message each other are involved (services, modules, processes, client and server).
   - A request flow or data flow across components was added or reordered.
   - A state machine, retry/queue logic, or concurrency changed.
   - The fix depends on timing across components (race conditions, cache invalidation, event order).
2. A reader would struggle to follow it from the Solution bullets alone.

Otherwise skip it. Standard framework idioms inside one component (moving a call into `useEffect`, adding a guard clause, memoizing a value) never need a diagram, and neither does the same small fix applied in several files.

How to draw it:

- Use **Mermaid** in a fenced ```` ```mermaid ```` block. It is plain text, so every agent can write it, and GitHub, GitLab, most IDEs, and most chat UIs render it.
- Pick the type by question: *who calls whom, in what order* → `sequenceDiagram`; *what path does a request/data take* → `flowchart LR`; *what states exist* → `stateDiagram-v2`.
- Keep it ≤ 12 nodes or messages. Use the real names from the code.
- Highlight what changed: label new or changed edges/steps with `NEW` or `FIX` (e.g. `A -->|"FIX: retry with backoff"| B`), or show before/after as two `subgraph`s.
- Quote labels that contain punctuation: `A["parse(config)"]`.
- If your interface displays images (for example Cursor or a web chat; not a plain terminal), also render a PNG: write the block to a temp file outside the repo, run `npx -y @mermaid-js/mermaid-cli -i /tmp/diagram.mmd -o /tmp/diagram.png`, and embed it after the Mermaid block. If the summary is saved to a file (PR description, notes), put the PNG next to that file and link it relatively, or skip the PNG where Mermaid already renders (GitHub, GitLab). Keep the Mermaid block either way; it is the source of truth and still works as text if rendering fails.
- Do not use AI image generation for technical diagrams; it invents labels and arrows.

## Style

- Plain, complete sentences. Spell out terms; no arrow chains like `A → B → fails` in prose, no private shorthand.
- Be honest in Verification: list only commands you actually ran and what you saw. Reading the diff is not verification. If tests exist for the change and are cheap to run, run them; otherwise say what was not verified.
- No praise, filler, or restating the template instructions.
- Match the user's language if they are not writing in English; keep headings in English so tooling can parse them.

## Self-check

- [ ] TL;DR is 1–2 sentences and understandable without the rest.
- [ ] Problem names the root cause, not just the symptom (Standard size).
- [ ] Every Solution bullet starts with a bolded `path:line`, says *why*, and is at most 2 sentences.
- [ ] Diagram present if and only if both parts of the diagram rule hold; it is valid Mermaid with real names.
- [ ] Verification lists real commands and results, or explicitly says what was not verified.
- [ ] Nothing invented: every file, function, and value appears in the diff.

## Examples

See [references/examples.md](references/examples.md) for a Small and a Standard summary.
