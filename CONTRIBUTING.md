# Contributing

Read [AGENTS.md](AGENTS.md) and the [compatibility contract](docs/compatibility.md) before
changing public behavior.

Keep one writer. Match tests and review to the change, and fix findings before integrating.

For versions after 2.1.1, develop and validate changes on macOS only. To keep
delivery time down, defer Windows and Linux adaptation work. Keep the existing
platform launchers and regression tests in place.

## Source checks

Run `python3 scripts/check_source.py` before committing. It verifies the `VERSION`,
`pyproject.toml`, `package.json` and `CHANGELOG.md` metadata and the complexity budgets listed in
[AGENTS.md](AGENTS.md); raising a budget needs a written reason there.

After committing and before pushing, run `python3 scripts/check_source.py --committed`. It
rejects modified, staged, untracked or ignored files in the copied product trees (`src`,
`skill`, `agents`, `bin`, `npm`, `package.json`, `VERSION`). Only ignored `.pyc` and `.pyo`
files are exempt. Every push and pull request runs the committed source check
and validates all three Skills on Ubuntu. The same job runs
`python3 scripts/check_privacy.py --tracked` on the checked-out filenames,
text and symlink targets. File numbers follow `git ls-files` order.
Review binary metadata separately. This scan covers the final snapshot only.
It cannot prevent a push or detect content removed in an intermediate commit. Run the full suite locally on macOS with
`PYTHONPATH=src python3 -m unittest discover -s tests`.

Do installation experiments with all five path overrides in temporary
directories, and never write a developer's persistent PATH or reset account state to pass
tests. Fix regressions in a new commit.

Run `python3 scripts/check_privacy.py` before committing to scan staged added lines, and
`python3 scripts/check_privacy.py --package` to scan the actual npm tarball. Findings
identify only a type, numbered file or package member, and line. Inspect locally to
resolve them. Binary staged files require manual review. These pattern checks are incomplete and do not replace manual review.
Review staged binaries separately, including embedded metadata. File numbers follow
`git diff --cached --no-renames --name-only` order. Before tagging and after publication,
compare the npm registry's current and historical `maintainers` and `_npmUser` fields
with the approved public contact or trusted publisher identity in a private terminal.
Keep addresses out of screenshots and CI logs. Registry records are separate from the tarball.

## Product versions

Compare the complete delivery with the last versioned product, including Skill
behavior and defaults. Choose the highest applicable change once per delivery.
Use PATCH for compatible fixes, MINOR for compatible features and MAJOR for
breaking changes to supported interfaces. Document migration steps for changed
settings. Documentation-only, test-only and repository maintenance changes
can keep the current version when installed behavior is unchanged.

Before committing a product delivery, update VERSION, pyproject.toml, package.json,
the dated CHANGELOG.md entry and both README badges and milestones together.
Do this even for a local install or a main-only push. Record the decision in
the task plan and verify the installed version when installing.

## Delivery

The verified commit on `main` is the installation source; identify it by SHA. Push verified
source without force when the applicable checks pass, then confirm the pushed commit and its
CI result. Keep global Git settings and existing tags intact.

Publish to npm only with explicit authorization. Verify the existing product
version is unpublished and matches the intended commit. Push `v<VERSION>`
from that verified `main` commit without another bump. `.github/workflows/publish.yml`
publishes through npm trusted publishing. The publisher is configured for
`EricArcha/Codex-Copilot` and `publish.yml` with publish and stage publish permissions.
The tag workflow checks VERSION and main ancestry and runs the full suite on macOS
before publishing from a separate job.

For both CI and releases, limit foreground waiting to five minutes. Replace
`RUN_ID` with the numeric run ID in this example.

```python
import subprocess
run_id = "RUN_ID"
url = f"https://github.com/EricArcha/Codex-Copilot/actions/runs/{run_id}"
try:
    subprocess.run(["gh", "run", "watch", run_id, "--exit-status", "--compact"],
                   timeout=300, check=True)
except subprocess.TimeoutExpired:
    print(f"Pending. Check {url}")
    raise SystemExit(124)
except subprocess.CalledProcessError as error:
    print(f"Watch failed. Check {url}")
    raise SystemExit(error.returncode)
```

A timeout leaves the remote run pending. Report the run link and observed outcome.
Only a successful run counts as passed. Avoid automatic retries or cancellations. If
publishing manually, use a clean clone of the verified commit and run
`python3 scripts/check_source.py --committed` first, because `npm publish` packs the files
on disk. Follow npm's current authentication and confirmation requirements.

## Change boundary

Record the responsibility owner, affected interfaces or trust boundaries, and exclusions in
the commit or PR description. For a proposed expansion outside Desktop orchestration, stop
scope creep and obtain explicit user requirements first. Update CHANGELOG for user-facing
changes and keep the bilingual README milestones aligned.
