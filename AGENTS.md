# Codex-Copilot repository guidance

## Purpose

Codex-Copilot is a small Skill plus a thin CLI: `install`, `uninstall`, `doctor`, `status`
and `set review-model`. It drives development through task files
(`.codex-copilot/tasks/<id>/` with `spec.md` and `plan.md`), cheap child agents and one
independent review. Hard checks cover quota hard stops, transactional installation
with rollback and acceptance consistency when archiving new-format tasks through
`task.py`. There is no execution ledger, no
measurement, metrics or trace.

## Layout

- `src/codex_copilot/` — CLI, installer, quota reader, settings and routing.
- `skill/` — `codex-copilot` (workflow plus `references/`), `codex-copilot-plan` and
  `codex-copilot-handoff`.
- `agents/` — five managed role files. `tests/`, `scripts/` and `docs/` support development.
- `package.json` and `npm/codex-copilot.js` — the npm package; the Node launcher only finds
  Python and starts the CLI. `.github/workflows/publish.yml` publishes `v<VERSION>` tags.

## Development rules

1. Add a rule or mechanism only for a failure recorded in `docs/verification.md`. No
   speculative safeguards; build recovery paths only after live evidence.
2. Stay within the complexity budget enforced by `scripts/check_source.py`: Skill text
   ≤3500 words, `src` ≤3000 lines, managed roles ≤5, public commands ≤6. Raising a budget
   requires a written reason here; prefer deleting something instead.
3. Develop this repository with the product's own task files (`.codex-copilot/tasks/`).
4. Before relying on a Codex behavior (sandbox, plan mode, subagents, skills), confirm it
   in official documentation and record the URL and date below.

## Platform scope after 2.1.1

Target macOS only for new development and acceptance testing. Pause Windows
and Linux adaptation work. Retain the existing launchers and tests. Version
2.1.1 remains the cross-platform baseline.

Keep Python 3.11+ and the standard library on macOS. The npm launcher stays
a dependency-free Node script. One writer by
default. Never overwrite unknown user files or replace an entire Codex configuration;
managed installation is transactional and rolls back. Keep `README.md` and `README.zh-CN.md`
milestones aligned in newest-first order.

## Model and allowance policy sources

Before adding or re-routing a model, or changing quota thresholds, fetch and date the
official sources first: learn.chatgpt.com/codex/pricing, Help Center articles 20001275 and
20001516, and the model's launch post. Then confirm with `codex debug models`. Aggregators
and community posts are leads only. Record the URLs and fetch date in `docs/verification.md`.
Likewise record the URL and date for every Codex behavior in rule 4.

## Version decisions

Before committing, installing or pushing a delivery, apply CONTRIBUTING.md § Product versions.
Record the previous and new version or why it stays unchanged in the task plan.
Version each product delivery even when npm publication was never requested.
Only explicit npm authorization permits pushing a release tag.

## Verification

Checked 2027-01-01: [explicit Skill invocation](https://learn.chatgpt.com/docs/build-skills),
[subagent settings](https://learn.chatgpt.com/docs/agent-configuration/subagents)
and [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).

Checked 2026-12-28: [Skill resources](https://learn.chatgpt.com/docs/build-skills)
and [custom subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Run both before considering a change complete:

```bash
python3 scripts/check_source.py
PYTHONPATH=src python3 -m unittest discover -s tests
```

Push and PR CI scans tracked files for private data, runs `--committed` and validates all three Skills on Ubuntu.
Tag publishing checks VERSION and main ancestry, then runs the full suite on macOS
before a separate publish job. Validate edited Skills
with skill-creator's `quick_validate.py` (PyYAML required). Installation experiments use all five
path overrides in temporary directories; never change a persistent user PATH. Fix
regressions in a new commit.
