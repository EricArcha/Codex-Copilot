# Contributing

Read [AGENTS.md](AGENTS.md) and the [compatibility contract](docs/compatibility.md) before
changing public behavior.

Keep one writer. Match tests and review to the change, and fix findings before integrating.

## Source checks

Run `python3 scripts/check_source.py` before committing. It verifies the `VERSION`,
`pyproject.toml` and `CHANGELOG.md` metadata and the complexity budgets listed in
[AGENTS.md](AGENTS.md); raising a budget needs a written reason there.

After committing and before pushing, run `python3 scripts/check_source.py --committed`. It
rejects modified, staged, untracked or ignored files in the copied product trees (`src`,
`skill`, `agents`, `bin`, `VERSION`); only ignored `.pyc` and `.pyo` files are exempt. CI
runs the same checks. Do installation experiments with all five path overrides in temporary
directories, and never write a developer's persistent PATH or reset account state to pass
tests. Fix regressions in a new commit.

## Delivery

The verified commit on `main` is the installation source; identify it by SHA. Push verified
source without force when the applicable checks pass, then confirm the pushed commit and its
CI result. Keep global Git settings and existing tags intact.

npm releases: bump `VERSION`, `pyproject.toml`, `package.json` and `CHANGELOG.md` together,
then push the tag `v<VERSION>` from a verified `main` commit. `.github/workflows/publish.yml`
publishes through npm trusted publishing, so no npm token is stored. 2.1.0 was published by
hand and the trusted publisher is not configured yet. Before the first tag release, the owner
runs `npm trust github codex-copilot --file publish.yml --repo EricArcha/Codex-Copilot
--allow-publish`; a new trusted publisher expires unless it publishes within two days, so push
the tag right after. Until then, publish by hand from a clean clone of the commit after
`python3 scripts/check_source.py --committed`, because `npm publish` packs whatever is on disk.
Both `npm trust` and a manual `npm publish` need the owner's browser confirmation from a
terminal.

## Change boundary

Record the responsibility owner, affected interfaces or trust boundaries, and exclusions in
the commit or PR description. For a proposed expansion outside Desktop orchestration, stop
scope creep and obtain explicit user requirements first. Update CHANGELOG for user-facing
changes and keep the bilingual README milestones aligned.
