# change-summary

An [Agent Skill](https://agentskills.io) that makes coding agents summarize their changes in one fixed, scannable format: a TL;DR, the root cause, a **precise** solution anchored to `file:line`, a **Mermaid diagram when the change is complex**, honest verification, and risks.

Works with any agent that supports the open `SKILL.md` standard, including Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot, Grok Build, OpenCode, and others. Agents without skill support can use it as plain instructions.

## What you get

````markdown
## TL;DR
Checkout no longer double-charges when the payment provider is slow: retries now reuse one idempotency key, and the order is marked paid only from the webhook.

## Problem
When Stripe took longer than our 10 s client timeout, the job queue retried, and each retry sent a new charge with a fresh idempotency key...

## Solution
Make the charge request idempotent per order and move the "paid" transition to the webhook.

- **`server/payments/charge.py:31`**: idempotency key is now `f"order-{order.id}-charge"` instead of `uuid4()` → Stripe deduplicates every retry for the same order.
- **`server/webhooks/stripe.py:22`**: new `charge.succeeded` handler calls `order.mark_paid()`, which ignores orders already paid → the webhook is the single source of truth.

## Diagram
(Mermaid sequence diagram of the retry and webhook flow)

## Verification
- `pytest server/tests/payments -q`: 41 passed, including new `test_retry_reuses_idempotency_key`.
- Not verified: behavior under real production latency.

## Risks & follow-ups
- Orders stay `pending` until the webhook arrives (usually < 2 s).
````

Full examples, including the rendered diagram, are in [`skills/change-summary/references/examples.md`](skills/change-summary/references/examples.md).

Key rules the skill enforces:

- **Two sizes.** Small changes get TL;DR, Solution, and Verification only. Everything else gets every section.
- **Precise solutions.** Every bullet starts with a bolded `path:line`, states what changed *and why it fixes the problem*, and stays under ~40 words.
- **Diagrams only when they help.** A diagram is added when 3+ components interact, a cross-component flow or state machine changes, or the fix depends on timing, *and* the bullets alone would be hard to follow. Diagrams are Mermaid (plain text, rendered by GitHub, IDEs, and most chat UIs), optionally rendered to PNG with `mermaid-cli`.
- **Honest verification.** Only commands that were actually run; everything else is listed as not verified.
- **Mixed commits.** The primary change leads; unrelated changes are listed as "Also:" and flagged for splitting.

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

`scripts/check_summary.py` (Python 3, standard library only) checks a summary against the format: required sections and their order, TL;DR length, `path:line` anchors and bullet length in Solution, and a Mermaid block in Diagram. With `--render` it also renders the diagram through `npx @mermaid-js/mermaid-cli` to catch syntax errors.

```bash
python3 skills/change-summary/scripts/check_summary.py summary.md --render
```

Agents can run it as a self-check; you can also use it in CI to lint PR descriptions.

## How it was tested

Claude, GPT, Gemini, and Grok models each summarized the same three commits: a 4-line fix, a 2-file change, and a 37-file feature with unrelated side changes. All 12 summaries passed the format checker and every Mermaid diagram rendered. The models disagreed on whether the 2-file fix needed a diagram. After the rule was clarified, GPT and Grok both skipped the diagram for that fix and included one for the larger change. All four follow-up summaries passed the checker.

These were model trials with the skill instructions loaded explicitly, not end-to-end trials of each CLI. Claude Code discovered the skill in `.claude/skills/` and exposed `/change-summary`, but generating a summary there required signing in. Codex and Gemini CLI were not tested directly.

Run the checker's unit tests with:

```bash
python3 -m unittest discover -s tests
```

## License

[MIT](LICENSE)
