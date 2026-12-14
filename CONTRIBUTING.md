# Contributing

Read [AGENTS.md](AGENTS.md) and the [compatibility contract](docs/compatibility.md) before changing public behavior.

Keep one writer. Use read-only bounded agents only through the Skill delegation
gate. Match the verification and review to the change under [AGENTS.md](AGENTS.md).
Fix findings before integrating the candidate.

Use the local checks in [AGENTS.md](AGENTS.md), including the [source checks](#source-checks).
Do installation experiments with all five path overrides in temporary directories.
Never write a developer's persistent PATH or reset account state to pass tests.

## Delivery terms

In this repository, “发布” alone means pushing the verified source to the
intended remote. Confirm the remote commit and the applicable CI result.
The verified commit on `main` is the installation source. Identify it by SHA.
Check project-local Git identity with `codex-copilot release-check --json`
before committing. Keep global Git settings intact.
Keep existing tags intact. The delivery workflow ends with verification of the
pushed commit and its CI results.

## Source checks

Run `python3 scripts/check_source.py` before committing. Keep `VERSION` and
`pyproject.toml` aligned. Record changes under dated headings in CHANGELOG,
newest first. When the product version changes, keep a dated version entry.
Use PATCH for compatible fixes, MINOR for compatible features and MAJOR for
breaking changes. Preserve historical fixtures and independent schema versions.

After committing and before pushing, run `python3 scripts/check_source.py --committed`.
CI runs this same check. It rejects modified, staged, untracked or ignored
files in the copied product trees (`src`, `skill`, `agents`, `bin`, `VERSION`).
Only ignored `.pyc` and `.pyo` files are exempt. Resolve unexpected files
without discarding user work. Verify affected upgrade paths when changing
installation or compatibility. Fix regressions in a new commit.

## Upgrade delivery

An explicit request for “升级交付” or “upgrade delivery” in this project covers
the following sequence. A narrower request ends at its stated scope. A model
change still requires its own approval of the exact recommendation.

1. Verify the configured remote and latest `main`. Choose the merge path below,
   preserve user changes, and resolve conflicts before validating the candidate.
2. Commit the scoped changes and verify the outgoing files and destination.
   For a direct push, pass the required local checks and push to `main` without
   force. Follow the PR checks below when a PR is required.
3. Confirm that the change reached remote `main` and fast-forward a clean local
   `main`. If a PR was used, delete the reviewed branch after verifying its
   local head and ancestry. Use an expected-head lease for remote deletion.
   Leave a moved branch or one containing unmerged work intact.
4. Verify the local installation. When managed artifacts changed, preview and
   sync them from the verified `main` after checks pass. Keep the configured
   model and effort, and reuse applicable Desktop acceptance evidence.

Continue through waits and recoverable failures in the same chat. If a push is
rejected, verify the exact destination, authorization and outgoing payload
before any permitted retry. If access remains blocked, continue independent
checks and keep the branch available. When user action is required, report the
completed stages, the blocker, and the single action that can unblock delivery.

## Choose a merge path

For sole-maintainer work, run the applicable checks and review on the exact
candidate, then push directly to `main` without force when branch protections
allow it. For cosmetic README-only edits such as typo, wording and link
repairs, use the local diff, formatting and link checks in [AGENTS.md](AGENTS.md).
Use a PR when branch protections require one, when the maintainer wants a
shared review discussion, or when coordinating an outside contribution.
An existing PR can carry the work through integration.

Classify the change before choosing its review and acceptance checks. For
routine work, use parent review and the applicable tests. For L3, identify any
required independent reviewer and check feasibility before implementation.
Start the required review alongside CI when the candidate is ready. Reuse
review and test evidence for the behavior it covers when the reviewed code
and relevant inputs match. If a material change affects that evidence, rerun
the affected checks and obtain the applicable recheck.

For a PR, run its CI and complete the applicable review before merge. Pin the
verified head and recheck the candidate if the head or base moves. For direct
integration, verify the outgoing commit against current `main`, then check
the `main` CI run after the push. CI runs on PRs and pushes to `main`.
A feature branch push has no separate CI run.

Give the independent reviewer the candidate SHA, affected behavior, risk
boundaries and existing check results. Use the Skill's
[review continuation policy](skill/codex-copilot/references/routing.md#final-review-continuation)
for bounded follow-up and stalled reviews.

When the maintainer authorizes parent review of an L3 source candidate, record
the authorization and review findings for the exact commit. Keep native Desktop
evidence and automated results identifiable in the record. The repository's
integration choice leaves the product's runtime gates in effect.

Record the concrete problem, resulting behavior, compatibility impact, tests
and material limitations in the commit or PR description. Keep relevant evidence
in [docs/verification.md](docs/verification.md) and exclude secrets or raw
authentication errors. Update CHANGELOG for user-facing changes. Amend existing
governance documents when the owning rule needs clarification.
Include the bilingual README milestone check from [AGENTS.md](AGENTS.md) in
each update's documentation review.

## Change boundary checklist

Record the responsibility owner, affected interfaces or trust boundaries, and
exclusions. Explain why a new file belongs to that owner. Keep normative rules
in their owner documents listed in AGENTS.md and link to them. Use verification
records for evidence.
For a proposed expansion outside Desktop orchestration, stop scope creep and
obtain explicit user requirements before implementation. Do not silently add a
service, permission grant, background task or installed artifact.
