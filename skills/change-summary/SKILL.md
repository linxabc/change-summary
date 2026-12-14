---
name: change-summary
description: Summarizes code changes in a fixed, scannable format (TL;DR, Problem, Solution with precise file:line references, optional Mermaid diagram, Verification, Risks). Use after finishing a coding task, when writing a PR description or handoff note, or when the user asks to summarize, explain, recap, or describe changes, a diff, a commit, or a branch.
---

# Change Summary

Write for a teammate scanning the summary. Put the outcome and any action they must take first. They should get the fix by reading the headings and bold bullet labels, then find the evidence when they need it.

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
| Small | One concern, roughly 30 changed lines or fewer, with no diagram or material rollout caveat | TL;DR, Solution, Verification |
| Standard | Everything else | All sections except Diagram, which follows the diagram rule |

## Template

Use these exact headings, in this order. Omit a section only as the size table allows; never rename one.

````markdown
## TL;DR
<One sentence on the main behavior change and who it affects. Use a second sentence only for the most important caveat, action, or secondary change. No file names.>

## Problem
<1–2 sentences. Explain the old behavior and its consequence. For bugs, name the cause or say if it's unconfirmed.>

## Solution
<Optional: one sentence tying several fixes together, only if it adds context.>

- **<Specific fix>**: <what changed and why it works>. (`path/to/file.ext:LINE`)
- **<Specific fix>**: <what changed and why it works>. (`path/to/other.ext:LINE`, `path/to/test.ext:LINE`)

<Optional: the single most important before/after snippet, ≤ 12 lines, as a ```diff block.>

## Diagram
<Explain the key sequence or branch in plain text so the diagram is optional to read.>

```mermaid
<flowchart / sequenceDiagram / stateDiagram-v2>
```

## Verification
- **Passed**: <what passed> (`<command>`).
- **Failed**: <what failed and where> (`<command>`).
- **Not verified**: <what was not checked and why>.

## Risks & follow-ups
- <material behavior change or action, with timing if known>, or "None known."
````

## Writing "precise solutions"

The Solution section is the point of the summary. Make it precise:

- **Lead with the fix.** Use a bold label with a specific verb and object, such as **Reuse one charge key**. Aim for 3–7 words; leave conditions and details for the explanation. Put the most important fix first.
- **Explain what and why.** Give one idea per bullet in one or two short sentences. Use precise names and values when they clarify the mechanism; omit mechanical edits and repeated context.
- **End with evidence.** Put the key repo-relative `path:line` references in parentheses at the end. Use actual changed lines, not diff hunk starts. For a deletion with no useful new line, cite the old line and label it `before`, e.g. (`old.py:12` before). Ranges like `path:10-24` are fine.
- **Keep it short.** Aim for 1–3 Solution bullets for Small or 2–5 for Standard, and about 40 words or fewer per bullet before references. Include a short diff only if it adds understanding beyond the bullets.

### Mixed changes

When one diff bundles unrelated concerns, lead with the primary change. A required action takes priority over an “Also” sentence. Cover the remaining relevant changes in Solution; Problem and Diagram cover the primary change. Suggest splitting independent changes if it would make review easier.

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
- Keep the essential steps and branches in nearby prose, and give any rendered image descriptive alt text. Don't put information only in the image.
- If your interface displays images (for example Cursor or a web chat; not a plain terminal), also render a PNG: write the block to a temp file outside the repo, run `npx -y @mermaid-js/mermaid-cli -i /tmp/diagram.mmd -o /tmp/diagram.png`, and embed it after the Mermaid block. If the summary is saved to a file (PR description, notes), put the PNG next to that file and link it relatively, or skip the PNG where Mermaid already renders (GitHub, GitLab). Keep the Mermaid block either way; it is the source of truth and still works as text if rendering fails.
- Do not use AI image generation for technical diagrams; it invents labels and arrows.

## Style

- Plain, complete sentences. Spell out terms; no arrow chains like `A → B → fails` in prose, no private shorthand.
- In Verification, include only the statuses that apply. Lead with any failure or material gap, state what you observed, and put the command last when there is one. Reading the diff does not verify behavior.
- In Risks & follow-ups, list concrete consequences and actions before minor caveats. For a PR summary, point to the key Solution bullet or ask a specific review question if it helps.
- No praise, filler, or restating the template instructions.
- Match the user's language if they are not writing in English; keep headings in English so tooling can parse them.

## Self-check

- [ ] In at most two sentences, the TL;DR says what changed, who is affected, and whether they must act.
- [ ] Problem names the root cause, not just the symptom (Standard size).
- [ ] Scanning only the bold Solution labels tells the story. Every bullet says why it works and ends with a precise code reference.
- [ ] A diagram is included only when both parts of the rule hold. Its key information is also in the prose.
- [ ] Verification leads with observed outcomes or an explicit gap.
- [ ] Nothing invented: every file, function, and value appears in the diff.

## Examples

See [references/examples.md](references/examples.md) for a Small and a Standard summary.
