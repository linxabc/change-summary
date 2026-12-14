# change-summary

An [Agent Skill](https://agentskills.io) that makes coding agents summarize their changes in one fixed, scannable format: a TL;DR, the root cause, a **precise** solution anchored to `file:line`, a **Mermaid diagram when the change is complex**, honest verification, and risks.

Works with any agent that supports the open `SKILL.md` standard, including Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot, Grok Build, OpenCode, and others. Agents without skill support can use it as plain instructions.

## What you get

```markdown
## TL;DR
Weekly reports now show dates in the viewer's time zone. A Monday evening entry in Los Angeles no longer shows up as Tuesday.

## Solution
- **Use the viewer's time zone**: Format `row.timestamp` in the browser's time zone so the date doesn't roll over at midnight UTC for viewers elsewhere. (`web/src/reports/WeeklyTable.tsx:48`)

## Verification
- **Passed**: 6 report tests, including Los Angeles at 01:30 UTC, still the previous day locally (`npm test -- WeeklyTable`).
```

See [the full examples](skills/change-summary/references/examples.md) for a standard summary with Problem, Diagram, and Risks & follow-ups.

Key rules the skill enforces:

- **Two sizes.** Small changes get TL;DR, Solution, and Verification. Standard summaries also explain the problem and flag risks or follow-ups.
- **Precise solutions.** Give each bullet a bold, meaningful fix label, explain why the fix works, and put the `path:line` references last.
- **Diagrams only when they help.** Use Mermaid when relationships or ordering are hard to understand in prose alone. Describe the key flow in text too.
- **Honest verification.** Lead with **Passed**, **Failed**, or **Not verified**. Put commands after the results.

## Why this format

- [Nielsen Norman Group's scanning research](https://www.nngroup.com/articles/layer-cake-pattern-scanning/) supports predictable headings and informative opening words. Here, that means leading with the outcome, then using fix labels readers can scan without reading file paths.
- [Google's technical writing guidance](https://developers.google.com/tech-writing/one/short-sentences) recommends one idea per sentence and lists for related items. Here, each bullet explains one mechanism and its effect.
- [GitHub's review guidance](https://docs.github.com/en/pull-requests/concepts/helping-others-review-your-changes) recommends explaining the problem, approach, and result, and pointing reviewers to the important files. A [code-review interview study](https://dl.acm.org/doi/10.1145/3236024.3236080) also found that reviewers valued the motivation alongside the change.
- [W3C guidance on complex images](https://www.w3.org/WAI/tutorials/images/complex/) calls for a text equivalent. The diagram helps visualize the flow, but the key information is available without it.

These sources inform the design; they don't establish that this exact template reads faster. The format checks below test conformance, not human reading speed.

## Install

**Any agent, one command** (uses the [`skills`](https://github.com/vercel-labs/skills) installer; it asks which agents to install for):

```bash
npx skills add linxabc/change-summary          # this project
npx skills add linxabc/change-summary -g       # all projects
```

**Manual install:** copy `skills/change-summary/` into your agent's skills directory.

| Agent | Personal (all projects) | Project |
|-------|-------------------------|---------|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.cursor/skills/` or `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.gemini/skills/` or `.agents/skills/` |
| Grok Build | `~/.grok/skills/` | `.grok/skills/` |

```bash
git clone https://github.com/linxabc/change-summary.git
cp -R change-summary/skills/change-summary ~/.claude/skills/   # pick your agent's path
```

**Agents without skill support:** paste the body of [`SKILL.md`](skills/change-summary/SKILL.md) into the agent's rules file (`AGENTS.md`, `.cursorrules`, a system prompt, and so on).

## Use

The agent picks the skill up automatically when you ask it to summarize, recap, or explain changes, or to write a PR description. You can also call it by name, for example `/change-summary` in Claude Code, or "use the change-summary skill to summarize this branch".

## Format checker

`scripts/check_summary.py` (Python 3, standard library only) checks heading order, fix-first Solution bullets with trailing `path:line` references, verification labels, and diagram prose. It flags overly long bullets as warnings. With `--render` it also renders the Mermaid diagram to catch syntax errors. Update older summaries that put file references or commands first before linting them against this format.

```bash
python3 skills/change-summary/scripts/check_summary.py summary.md --render
```

Agents can run it as a self-check; you can also use it in CI to lint PR descriptions.

## How it was tested

The current checker is tested against the small and standard examples and against common format errors. Fresh model trials exercised a small fix and a multi-component feature. The feature summary's first draft exceeded the length guidance; after revision, it passed the checker without warnings and its Mermaid diagram rendered.

In earlier trials of the original format, Claude, GPT, Gemini, and Grok models each summarized three commits. The models disagreed on whether a 2-file fix needed a diagram. After the rule was clarified, GPT and Grok both skipped the diagram for that fix and included one for the larger change.

These were model trials with the skill instructions loaded explicitly, not end-to-end trials of each CLI. Claude Code discovered the skill in `.claude/skills/` and exposed `/change-summary`, but generating a summary there required signing in. Codex and Gemini CLI were not tested directly.

Run the checker's unit tests with:

```bash
python3 -m unittest discover -s tests
```

## License

[MIT](LICENSE)
