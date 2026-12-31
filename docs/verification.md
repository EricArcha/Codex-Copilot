# Verification evidence

## 2027-01-01 — Upgrade guidance ends at a warning

An isolated npm upgrade from 2.5.0 to 3.0.2 showed the previous settings
but gave no way to ask Codex to explain them before choosing what to undo.
The user wanted to keep High while removing two other overrides. Installation
consent alone cannot identify that selection.

Checked [Skill invocation](https://learn.chatgpt.com/docs/build-skills),
[subagent defaults](https://learn.chatgpt.com/docs/agent-configuration/subagents)
and [Fast controls](https://learn.chatgpt.com/docs/config-file/config-reference)
on 2027-01-01. The prompt starts a conversation. The installer cannot enforce
the model's later actions and never performs the edit.

## 2027-01-01 — Missing upgrade advice

In an isolated home the official 2.5.0 npm package set four global
preferences. Upgrading to 3.0.1 left them in place without a reminder.
The 3.0.1 manifest had an empty change list, but the transaction's
recovery.json still identified the prior install.json. A 2.5.0 install
also recorded entries when all four settings already matched. A later
manual change from 3 to 6 must never be presented as needing reversal.

## 2026-12-31 — Cross-page UI review

The user reported that individually approved pages presented an equivalent
primary action as either a button or plain text. Typography, color, spacing,
wrapping and feedback lacked comparison across screens. The original reviews
were unavailable for attribution. In 3.0.0 a reviewer could sample pages in
isolation, check feedback separately from return and recovery, and inspect
a shared control without tracing the callback used by each screen.

Checked [Skill references](https://learn.chatgpt.com/docs/build-skills) and
[subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
on 2026-12-31. Keep the existing review and follow-up paths.

Synthetic browser exercise with three editors sharing a save control. Compare
a Chinese label at 440 px in light mode and English and French labels at
320 px in dark mode with text enlarged from 16 to 26 px. In each editor,
save normally and after a simulated offline failure, return and reopen from
another editor. Use A as the design reference.

- Flag B's primary action styled as plain text and its clipped French label
  (48 px of content in 27 px). The still shows “Saved”. Reopening showed
  the old value in all six B runs. Its callback wrote only to a draft.
  Each failed attempt also discarded input before retry.
- Preserve C's intentional full-width action, native checkbox appearance
  across themes and readable two-line labels. A and C retained edits and
  showed the new value after return in all twelve runs.

These are checks against seeded cases, not a measured reviewer detection
rate or native device coverage. Installed tests check the instructions only.

## 2026-12-28 — Isolated worker preflight

In a recent development task the first Terra assignment returned without
an edit. Ten later assignments left verification to the parent. The parent
also received engineering rejections after taking over. These observations
do not establish a model performance difference.

Checked [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents),
[skills](https://learn.chatgpt.com/docs/build-skills),
[pricing](https://learn.chatgpt.com/codex/pricing),
[agent usage](https://help.openai.com/en/articles/20001275),
[Astra usage](https://help.openai.com/en/articles/20001516),
[Astra launch](https://openai.com/index/introducing-gpt-6-3-astra/) and
[Terra release notes](https://help.openai.com/en/articles/9624314-model-release-notes).
The role file's fixed model takes precedence over a spawn request. CLI
0.180.0 and the Desktop catalog list gpt-6.3-astra and gpt-6.1-terra at
high effort. Catalog presence alone cannot verify runtime selection.

Desktop 26.1218.51550 loaded one project worker with no model pin.
From an Astra Medium parent the recorded child turns matched explicit
Astra High and Terra High requests with fork_turns=none. Astra fixed a
failing correction/deletion example, ran two checks, then passed four
on continuation with the original marker and model. Terra performed a
separate edit and two checks. Neither saw a later parent marker, and
Terra lacked Astra's marker. The initial thread delegation was visible.
Large logs stayed local apart from requested samples. This tests client
records and context separation only. Files remain shared.

A previous deletion fix missed longer revision chains. A separate path
check missed aliases of the protected directory. Keep related failures
together for repair and verify each original finding independently.
These examples support regression checks, not a predicted saving.

## 2026-12-28 — Leave global Codex configuration untouched

On 2.8.1 an isolated fresh install created config.toml and proposed writing
agent defaults and Fast mode over user choices. Direct uninstall of an old
manifest could remove the current model and multi-agent setting when they
matched historical values. The user requested full retirement of global
settings management. Check actual file identity, contents and timestamps
across install, repair, failure and uninstall, including old records.
The configuration syntax check remains read-only. The installer still owns
its role files, Skill policies, launcher, runtime and private state.

Independent review reproduced a second route: a malformed old manifest
listed config.toml as an obsolete agent, so upgrade and uninstall proposed
removing it. An overridden share directory could also occupy the missing
configuration path. Reject overlapping targets before any transaction.

## 2026-12-28 — User-controlled subagent concurrency

The 2.8.0 preview proposed changing a user's limit from 6 to 3, blocking
the automatic upgrade. Isolated tests reproduced the overwrite, insertion
of 3 when unset, and legacy uninstall reverting 3 to an earlier value.
Exercise install, subsequent user edits, doctor, repeat install and uninstall
with active and retired records. Keep the other required settings intact.

Checked 2026-12-28 in the [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
and [subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents).
The concurrency setting is optional and has a legacy alias. It limits open
child threads independently of Copilot's per-task call budget.

## 2026-12-28 — Audit and early correction

On 2.7.1, the installed discovery tool lost an explicitly selected short
task when another plan grew to 66 KB. Selection and archive also rejected
the long plan. A real multi-worktree handoff left the original checkout
pointing indirectly to a task already archived elsewhere.

Isolated audit reproductions found that rollback removed a concurrently
recreated directory, uninstall lost the recovery record for a missing adopted
Skill, and a non-executable launcher passed both doctor and reinstall checks.
A completed copy left the entire new distribution alongside recovery material.
After the first commit a force-staged ignored addition was missing from the
review tree even after its working content changed.

In a workflow reuse task the approved patch preserved seven originals but
changed behavior at the entry point. Engineering review limited its verdict,
yet the final reply claimed complete reuse. Repeated fixes then extended a
new classifier without reconsidering its necessity. Another task revisited
path aliases across multiple repair rounds before addressing directory identity.
Checking for Skill phrases alone detected none of this. Check the first
discriminating user path before broad work, and keep goal and engineering
verdicts separate. Archive checks can detect contradictory records, not
prove model judgment or enforce behavior outside the helper.

Both Python bootstraps duplicated the same pointer resolution and fallback.
Both READMEs prohibited all red-band delegation even though the Skill permits
task-specific consent. The old archive command also moved an ACCEPTED plan
with an unfinished required step. Installed entry tests now exercise refusal
before any move, including a final unchecked step beyond the preview, and
successful closure with optional observations outstanding.

A five-path 2.7.1 upgrade kept the original backup and added no second
distribution. The isolated doctor reported complete installation, with
login absent in the empty test home. Installed tools selected the intended
linked task at 65,535, 65,536, 65,537, 131,072, 1,048,576 and 5,242,880
bytes for the plan, sibling and spec. A final unchecked step beyond 5 MiB
blocked archive. Checking it allowed the move. Discovery reported a stale
selection after archive and after moving a worktree.

The sibling case exposed the old discovery failure before implementation.
Historical comparisons support testing the user entry and reconsidering
repeated fixes. Future unprompted agent behavior and quota savings remain
unmeasured.

First independent review found four gaps in the candidate. A copied
symlink launcher could forward chmod to a user file. A later uninstall
target edited during an earlier removal could be deleted. A malformed
acceptance separator could select legacy rules. A moved worktree replaced
by a link to a sibling could silently choose the sibling's same-named task.
These cases require refusal or a stale selection with user files intact.

Checked 2026-12-28: [Skills](https://learn.chatgpt.com/docs/build-skills)
support bundled instructions and scripts; [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
support custom roles. No runtime hooks or new model assumptions.

## 2026-12-27 — Cleanup advice at closeout

The 2.7.0 closeout reported a retained validation copy and logs. Only
after the user asked did the follow-up identify a reproducible patch and
two logs differing only in timing. The original requirement covered
worthwhile cleanup suggestions, but the installed instructions only
required preservation and notes. This exposed a reporting gap. It did
not establish that those files warranted removal or authorize cleanup.

## 2026-12-27 — Scope, handoff advice and retained evidence

A project authorized a design in stages. An early slice excluded page
structure. Its controls passed tests and review, but the lead asked for
merge approval before comparing the whole page with the approved design.
The user caught the mismatch. The narrow scope predated the first context
summary. After a later summary, integration exposed a real failure. The user
had requested continued work in that chat. Interrupting diagnosis to suggest
a switch would have been inappropriate.

An early plan suggested switching at every independently resumable stage.
Review caught the missing check for actual benefit. The plan also still
marked closeout optional when the user later requested the full scope.
During the previous release, a separate verification copy remained after
delivery without a clear recheck condition. Another interrupted task reused
its logs and file digests to resume validation. These observations support preserving evidence
and reusing existing checks. They establish neither data loss nor a benefit
from switching chats.

Checked 2026-12-27: [Skills](https://learn.chatgpt.com/docs/build-skills)
can bundle instructions and references. [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
support role instructions. Installed text and isolated file checks cannot
establish future judgment, sustained focus or token savings.

## 2026-12-27 — Explicit handoff and task closure

In 2.5.0 a project note reporting no active work competed with three paused
plans awaiting field observations. An older paused task also competed with a
current plan that explicitly excluded restarting it. One plan header still
described delivery as unauthorized after its log recorded approval and delivery.
Temporary projects reproduced an ACCEPTED plan offered for resume, a task
handoff masking newer plan text and an orphaned handoff after moving only
the plan. Archived records also included unfinished work. Archive location
alone cannot establish acceptance.

In a temporary checkout, inserting an empty destination between the initial
existence check and rename let the first implementation replace that directory.
Reserve the destination with exclusive directory creation. A five-path upgrade
from 2.5.0 exercised switching tasks, closing an unrelated task, and preserving
the original note. This does not establish real chat behavior.

Checked 2026-12-27: [Skills](https://learn.chatgpt.com/docs/build-skills)
supports bundled scripts and references. [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
describes spawning and follow-ups. Neither guarantees correct task selection
in a new conversation.

Candidate review found that replacing the archive parent with a link between
validation and rename could redirect a task outside the project. An empty
local handoff also blocked a valid plan, and a failed selection clear after
a successful move did not identify the new location. Cover these transitions
in isolated tests.

## 2026-12-26 — Optional dual design review

The missed visual defects and task regressions below motivate separate
attention when both risks matter. The user requested an optional recommendation
with explicit approval, preserving ordinary review budgets. No live comparison
yet establishes that two sessions outperform one. Reuse the existing reviewer
route and independent contexts. Verify each client's actual isolation and
continuation support before dispatch.

Checked 2026-12-26: [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
describes spawning and follow-ups. [Skills](https://learn.chatgpt.com/docs/build-skills)
documents bundled references. Neither guarantees two independent judgments.

## 2026-12-26 — Missed design defects and reference gaps

Across two projects the user reported missed visual imbalance, internal geometry
and expanded states despite passing layout checks, unapproved asset drift,
repeated defects, lost context on return or refresh, redundant controls and
summaries treating plans as facts. Engineering approval sometimes preceded
delivery without design review. Implementations lost functions, first-view
information or efficiency against references. Some defects were caught by review.
Individual runs and their original instructions were not available for attribution.

Two npm pack tests failed with EPERM writing the user cache in the sandbox.
Use temporary test caches. A literal lowercase taste assertion also rejected
the same instruction at sentence start. Check its meaning across case changes.

2.4.0 requires explicit design checkpoints and actual rendering there. It leaves
ordinary UI evidence implicit and gives little guidance on independent sampling,
benchmark trade-offs, severity or distinguishing preference from demonstrated harm.
Its installation tests check instructions and role separation, not visual judgment.
Use scoped checks, reuse valid evidence and leave live behavior for an authorized task.

Checked 2026-12-26: [Skills](https://learn.chatgpt.com/docs/build-skills) and
[subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) support
the existing bundled references and delegation model. Neither guarantees rendered access.
[W3C](https://www.w3.org/WAI/test-evaluate/tools/) cautions against relying on tools alone.
[NN/g](https://www.nngroup.com/articles/ten-usability-heuristics/) and
[GOV.UK](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing)
inform relevance, recovery and realistic tasks.

## 2026-12-25 — Design evidence and duplicate planning output

A user reported that engineering approval missed problems in rendered typography,
interaction and fidelity. Both ordinary 2.3.1 reviewers discourage style-only
comments. The Git snapshot identifies source, but cannot establish which build
produced a screenshot. No independent visual run was performed during planning.
In the same task the planning reply repeated steps, commands and the regression
matrix already saved in task files, obscuring the decision awaiting confirmation.

Checked 2026-12-25: [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
supports follow-up instructions and describes inherited permissions. A read-only
instruction does not guarantee isolation. [Skills](https://learn.chatgpt.com/docs/build-skills)
supports bundled references. This client exposes a fresh context option and
follow-ups by agent ID. Verify availability per client. Neither source establishes
visual access, interactive coverage or session recovery across restarts.

## 2026-12-24 — Missing initial checkpoints

A project reached multiple milestones before its first commit bundled 177 files
and 22,187 insertions. Earlier units had no individual rollback points. The
workflow checked scope only when committing. In a fresh Git repository the
review helper also failed at `git read-tree HEAD` (exit 128), preventing
required review before the first commit. These issues were observed separately.

Review reproduced another gap with an empty temporary index. A force-staged
ignored file on an unborn branch was absent from the tree even after edits.
Include paths already staged for the first commit and verify that edits change
the snapshot while the real index stays byte-identical.

## 2026-12-23 — Product version lagged behind delivery

The installed copy of 8233294 still reported 2.2.1 after account-specific
review settings shipped on main. Metadata alignment alone passed. Record the
version decision before each delivery independently of registry publication.
The 2.3.0 entry documents the new account requirement and inactive global values.

## 2026-12-23 — Account switch within the cache lifetime

Reproduced on 1fd5f54 with a temporary state directory and simulated RPC.
After an allowed Pro read and a manual Sol choice, switching to a denied
Plus account within 60 seconds returned Pro/allowed on both normal status
and a refresh timeout. A successful refresh showed Plus/denied but still
selected Sol. The [response schema](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/schema/typescript/v2/GetAccountRateLimitsResponse.ts)
and [app-server docs](https://developers.openai.com/codex/app-server)
checked 2026-12-23 tie optional accountId to the observation. Cache age
and integrity alone cannot identify the currently active account.
A simulated denial started at 10 arriving after a success started at 20
still returned the earlier account scope and passed the proposed preference
write check. Retain the denial but never select settings from that late result.
Review reproduced the same stale identity with an access database write
failure for both allowed and denied responses. Neither may expose prior
account windows or select its review preference.

For future policy reviews, compare official sources below with the evolving
[ModelDial subscription measurements](https://modeldial.com/subscriptions?provider=OpenAI).
Record the observation date, tier, model and whether figures were measured
or extrapolated. On 2026-12-23 the site distinguished measured Pro 200/500
from inferred Pro 100. Investigate discrepancies against official sources
before changing routing. No runtime fetch or fixed conversion factor.

## 2026-12-22 — Low quota and reviewer selection

Users reported repeated interruptions without an actionable choice. Two Dec 19
reviews paused at 14% and 26% five-hour allowance. The latter needed explicit
one-task permission to finish a re-review. On Dec 22, 20% weekly blocked a new
L3 start under the previous Skill despite ordinary usage being available.
Use task consent for low allowance only. Preserve denial and recovery checks.

Checked [pricing](https://learn.chatgpt.com/codex/pricing),
[agent usage](https://help.openai.com/en/articles/20001275),
[Astra usage](https://help.openai.com/en/articles/20001516),
[launch](https://openai.com/index/introducing-gpt-6-3-astra/),
[plan identifiers](https://github.com/openai/codex/blob/main/codex-rs/app-server-protocol/schema/typescript/PlanType.ts)
and [subagents](https://developers.openai.com/codex/subagents) on 2026-12-22.
Plus, Pro and Business Standard/Premium have about 3× the included usage of
6.2 Astra at Standard speed, not a comparison with Sol or paid credits.
Local `codex debug models` lists gpt-6.3-astra medium and high. Keep existing
role pins and avoid guessing the seat behind other plan identifiers.

Historical run and session identifiers use consistent local aliases throughout the public records.

## Missed L1 review — 2026-12-21

An archived phone playback plan started with a local change and no shared
logic. It later added transcript search and playback controls. The plan still
recorded main self-check, 0/0 calls and ACCEPTED. The reported extraction
shared transcript access between search and existing transcription. The
current callers confirm that overlap. The exact intermediate revision was
unavailable. Passing local tests left the independent review outstanding.

Replay: keep the work at L1 and introduce the shared reader. Expect main
to switch from self-check to required review (0/2 before dispatch), retain
prior evidence where applicable and withhold acceptance pending review.

## Partial delivery and handoff — 2026-12-19

**Reported in one L3 task.** A worker delivered an interface and a test.
Main finished the implementation. The plan still showed only setup complete
even after local builds, tests and review were recorded elsewhere. A single
checkbox covered both local work and outstanding device and service checks.
The next reader had to reconstruct ownership and the first unfinished check.

One writer call and three calls to the same reviewer used all four calls.
A second fix round had separate approval. Closing the review findings left
external acceptance open. This account does not establish why the worker
stopped, whether the handoff changes prevent recurrence or any cost savings.

Checked the [Skill format](https://developers.openai.com/codex/skills/)
and [subagent configuration](https://developers.openai.com/codex/subagents/)
on 2026-12-19. The workflow uses existing instructions and roles.

## 2.2.0 workflow evidence — 2026-12-19

**Observed.** The 2.1.1 work combined two bounded fixes with the first npm
trusted publisher setup. The release conversation treated the whole job as
L3. Commit `fdaab94` spans 13 files including tests, documentation and version
metadata. It restores Python fallback when invoking the installed CLI and
includes npm files in `check_source.py --committed`. The two reproductions
are recorded below. Configuring who can publish was a separate delivery action.

The December 15 Desktop L1 example below used both child calls, a full
suite and 21 main-session tool calls (about 0.87M tokens including context).
The November 29 sample went the other way. A single-file change to accepted
inputs, counts and errors was called L0 even though it changed behavior.

**Interpretation.** File counts can overstate or hide complexity. A focused
startup repair warrants independent review even when its intended behavior
is clear. One review can cover the two fixes together. Granting publisher
access needs its own authorization and checks. Changing how the product
enforces trust would warrant L3. These are routing judgments. The historical
run does not measure billed cost or savings from the revised workflow.

## 2026-12-15: npm installation and committed-tree observations

- On macOS, npm 2.1.0 installed successfully with only `python` available, but
  invoking the installed CLI directly exited 127 because it required `python3`.
- In a temporary clone, `check_source.py --committed` accepted changes to
  `npm/codex-copilot.js` and `package.json`.

## npm default installation — 2026-12-15

- Official source, fetched 2026-12-15 through the npm documentation repository
  (`npm/documentation`, `content/packages-and-modules/securing-your-code/trusted-publishers.mdx`),
  published at https://docs.npmjs.com/trusted-publishers : trusted publishing needs npm CLI
  11.5.1+ and Node 22.14.0+, `id-token: write`, GitHub-hosted runners, and a trusted
  publisher configured in the package settings on npmjs.com (so the package must already
  exist). Provenance is generated automatically for a public package from a public repository.
- `npm view codex-copilot` returned E404 on 2026-12-15 before the first publish: the name was
  unclaimed.
- Local macOS, Node 24.23.0, npm 11.21.3, Python 3.14: `npm pack` includes every tracked file
  in `src`, `skill`, `agents`, `bin` and `VERSION` with executable modes kept. With all five
  path overrides in a temporary directory and a private npm cache, `npx --package <tarball>
  codex-copilot install` showed the plan, refused non-interactive use without `--yes`, accepted
  `y` at the prompt through a pseudo-terminal, and installed. After deleting the npm cache the
  installed launcher ran and `doctor --skip-quota --json` reported `installation_state`
  `complete`; only `chatgpt_login` (temporary `CODEX_HOME`) and `path` failed. A repeat install
  reported no changes. `--mode symlink` and `--mode=symlink` exited 2 before Python ran. With the
  installed launcher deleted, `npx ... uninstall` removed all managed files and restored settings.
- `tests/test_npm_package.py` repeats the pack, tarball install, cache removal and symlink
  refusal checks; it skips when Node or npm is absent. Windows `py -3` selection was not run
  locally.
- Commit 5965b07 (2.1.0) passed all 13 CI jobs, and the Windows jobs ran the npm tests rather
  than skipping them: https://github.com/EricArcha/Codex-Copilot/actions/runs/49508638886 .
- First publish, 2026-12-15 10:52 UTC: the owner (npm user `archjosh`) published 2.1.0 by hand
  from a clean clone of 5965b07 after `check_source.py --committed` and the full test suite
  (39 files, no `.pyc`). Without a terminal `npm publish` exits with `EOTP`; under a
  pseudo-terminal it opens the browser confirmation and then succeeds.
- While processing the new package the registry briefly listed only a `0.0.0-stage` placeholder;
  about two minutes later `latest` was 2.1.0 and the placeholder remained in `versions`. npm's
  staged-publishing page (`npm/documentation`,
  `content/packages-and-modules/securing-your-code/staged-publishing.mdx`, fetched 2026-12-15)
  describes this placeholder for new packages. `npm stage list codex-copilot` showed nothing staged.
- From the public registry with an empty npm cache and all five path overrides,
  `npx codex-copilot@latest install --yes` installed 2.1.0; after deleting the cache, `doctor`
  reported `installation_state` `complete`.
- Not yet done: the trusted publisher for `publish.yml`, so no tag-based publish has run.

## Reliability audit of 3a2e9aa — 2026-12-15

These are pre-fix observations, not acceptance results.

- F1 and F4 (synthetic RPCs). Clearing spend alone lost a simultaneous member
  limit. An ordinary denial followed by spend also lost spend on a later read.
  With 25% left in a secondary window of missing duration, legacy reported
  yellow and explicit permission returned unknown instead of red.
- F3 and S5 (isolated files). Failed legacy preference migration hid a critical
  JSON result. An existing settings object with unrelated content was replaced.
- S1 and S2 (isolated CLI). Directly uninstalling a cc3a8ae install left
  multi_agent enabled. Selecting a previous managed model after upgrade caused
  uninstall to overwrite that later user choice.
- S3 (fault injection). A source check failed after configuration was written.
  Rollback erased a concurrent edit. S4 (clean clone). The prescribed CRLF
  checkout of bin/codex-copilot.cmd was misclassified as modified.
- F2 (temporary Git repository). An unborn nested repository broke git add.
  The shell recipe still returned success with the baseline tree. Porcelain
  alone also cannot distinguish edits to an already modified path.
- S6 and F5 (workflow inspection and synthetic catalog). Status selected an
  unavailable role without a required client check. Reapplying the latest
  preference at recheck could replace the original reviewer. F6 (CLI and
  documentation comparison). Both guides promised JSON fields in text mode,
  unconditional stops on tight and independent review without the red exception.
- Checked [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
  on 2026-12-15. Agent files can pin model and effort but cannot impose a
  separate sandbox. Reusing the same session depends on the active client's
  capabilities. Cross-chat session availability is not assumed.
- Independent review of tree 767b79e reproduced three further cases. A repeat
  denial with two windows kept only the first single-window evidence. A broken
  bucket map hid a valid spend denial. Failure to journal a config backup
  rolled back a user's concurrent change before the installer had written.

## 2.0.0 — 2026-12-15

- Official sources fetched 2026-12-15:
  [Best practices](https://learn.chatgpt.com/guides/best-practices) ("Toggle with
  `/plan` or `Shift`+`Tab`"),
  [Developer commands](https://learn.chatgpt.com/docs/developer-commands.md?surface=desktop),
  [App Server](https://developers.openai.com/codex/app-server) (a plan is a
  `{id, text}` chat entry),
  [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) and
  [Config reference](https://learn.chatgpt.com/docs/config-file/config-reference).
  Plan mode writes no file and cannot name a template or location; the export
  request ([#10486](https://github.com/openai/codex/issues/10486)) is closed as
  not planned and the save-directory request
  ([#12878](https://github.com/openai/codex/issues/12878)) is open. Official
  documentation does not state that Plan mode is read-only. Custom-role
  `sandbox_mode` is documented as having no effect for subagents.
- M0 probe (codex-cli 0.177.4): project-local `.codex/agents/` was not loaded
  in an untrusted checkout ("Untrusted project-local configuration is
  disabled"); the dispatched default child wrote the file under
  `workspace-write`, and a second `codex exec` could not start the installed
  `copilot_scout`. The read-only sandbox is unproven, so 2.0 does not rely on
  it; every read-only child is followed by a `git status --porcelain` check.
- Session-log evidence of looping (`~/.codex/sessions/2026/12/`, repository
  sessions): two 2026-12-14 main sessions ran 3.5 and 6.3 hours, with 30.39M
  and 24.56M cumulative input tokens (about 99% cached) against 94k and 115k
  output. One session ran the full suite 18–19 times, `check_source` 14–15
  times, `git status` 36 and `git diff` 33, and mixed discussion, release
  cleanup, README, implementation, install and push. Causes recorded then:
  overlong rules, no stop condition, too much in one chat. 2.0 replaces them
  with the five "Avoid loops" rules, one task per chat, and task files.
- M0 also observed the CLI deprecating `[features].multi_agent`. 2.0 no longer
  manages that key and leaves the user's value. `agents.default_subagent_model`
  and `agents.default_subagent_reasoning_effort` remain valid, and an explicit
  dispatch value wins.
- Result observed on macOS arm64 with Python 3.14.6: `python3
  scripts/check_source.py` printed `Source checks passed: 2.0.0`; the full
  suite ran 188 tests with 6 skipped and reported OK; `git diff --check` was
  clean. Both READMEs carry the same number of milestone rows (29) and the
  same command examples; the dead-link grep from the plan returns no matches
  outside `docs/implementation`, `.codex-copilot` and the changelog history.
  These checks exercise the CLI and fixtures; they do not prove Desktop GUI
  behavior, live account rollovers or model entitlement.
- Independent Opus review (NEEDS_FIX, three P1) and one fix round: uninstall
  restores retired 1.x settings, the Terra role carries the 2.0 contract, and
  candidates are full-tree snapshots. A narrow re-review accepted the fix.
- Live Desktop tests on 2026-12-15 (user-run, codex-cli 0.177.4, Plus):
  - L1 in another repository: accepted with 2/2 calls, 0 fix rounds, one full
    suite, quota read before each dispatch, unchanged `git status` after the
    read-only reviewer, matching snapshot hashes, archived. The main session
    used 21 tool calls and about 0.87M tokens.
  - Heavy task in a Swift app: spec frozen and unchanged, Terra never received
    it, review found three real P1 defects, one fix round, then the agent
    stopped after two consecutive acceptance failures. The main session used
    101 tool calls and about 9.15M tokens including signed builds and GUI checks.
  - Failures observed and fixed in the Skill text: (1) the placeholder snapshot
    command broke under zsh on first use; (2) task files inside the snapshot
    forced an artificial "do not edit plan.md during review" ordering;
    (3) "approved budget" in the tight band was undefined after plan
    confirmation was removed, causing an extra approval stop; (4) a test
    command that never ran (unwritable compiler cache) counted as one of the
    two allowed failures; (5) a sandbox-blocked quota refresh returned unknown
    repeatedly and `status --json` was read ten times. The snapshot command now
    in task-files.md produced identical hashes under zsh and sh, included staged
    and untracked files, ignored `.codex-copilot/` edits and left the real index
    unchanged. Read-only sandbox enforcement remains unproven: no read-only
    child attempted a write.

## Delivery, recovery and ordinary access — 2026-12-14

- The L3 change from `fe7bfe7` covers Skill delivery checkpoints, quota and
  cache trust, role policy, execution rows and optional status advice. One
  parent writer used the approved 2/3 route with independent planning and
  a reserved final review. The original Desktop turn was GPT-6.3 Astra High.
  The catalog listed Persistent. The parent kept the approved High selection.
- The first engineering run exposed a compatibility regression when older
  cache writers omitted null diagnostics. A Yellow gate then denied repair
  because the required review could not be reserved. The maintainer expressly
  authorized repair and final review by the original parent for this exact
  source candidate. The managed run remains paused with one planner call,
  failed engineering and pending review. No independent final review was
  dispatched and no product gate was changed to authorize this integration.
- Parent review separated absent diagnostics from missing permission or
  modified authorization data in cache verification. It also checked that
  advice pauses a Yellow L3, budget and session bindings survive a restart,
  and first-review failure cannot close a run as completed.
- A separate extraction of the role policy matched all 61,440 legacy matrix
  decisions and passed the existing suite (309 tests including seven skips).
  The full candidate also includes offline tests for a 52-ID baseline,
  a failed first implementation, findings, races, scope changes, repeated
  receipts, organization restrictions and five capacity cases across seven
  plan labels. These scenarios use synthetic inputs only.
- A copy install with a disposable home and all five path overrides reported
  complete and no changes on the second preview. The empty home had no login
  or persistent PATH change. A separate `fe7bfe7` reader accepted old rows,
  rejected new status and begin operations, and a restored SQLite backup
  preserved both budgets in the current reader.
- The CLI checks evidence IDs and declared sessions. It cannot prove absence
  of side effects or GUI behavior. New native Terra recovery, an actual mode
  switch and other account tiers need applicable Desktop evidence. No paid
  comparison, default change or account switching was part of verification.

## Three Desktop entries and project handoffs — 2026-12-14

- The maintainer authorized direct parent implementation, review and integration
  of the combined L3 source candidate based on `8a035db`, including the model,
  recovery and README work described below. No independent child was dispatched.
- Parent review checked that automatic invocation stays on the main Skill only,
  shortcut installation participates in rollback, and local records cannot
  authorize actions. The first full run caught a changed installation notice.
  Restoring its original prefix fixed the compatibility check.
- On macOS, 301 tests passed and seven Windows-only tests were skipped. All
  three Skill validators and the release metadata check passed. The READMEs
  matched on 26 milestones and 30 command examples. Local links resolved.
- A temporary copy install with all five overrides and a disposable home exposed
  the main, Plan and Handoff entries as enabled through the Desktop-bundled
  CLI 0.177.4 App Server `skills/list` with a forced reload. The installed
  helper distinguished missing, unique, ambiguous, linked and invalid records.
  No model call, GUI interaction or global startup hook was used. Native
  discovery does not verify a future model's interpretation of a handoff.

- Windows CI on [d398133](https://github.com/EricArcha/Codex-Copilot/actions/runs/49200988520)
  showed that the test wrote platform newlines but expected LF. The follow-up
  writes explicit UTF-8 bytes and checks both LF and CRLF preservation on every
  platform. Product files are unchanged by this follow-up.

## Model policy, engineering repair and window recovery — 2026-12-14

- The maintainer chose parent implementation and verification for this L3
  working tree based on `8a035db`. No independent planning, agent dispatch,
  live Desktop continuation, integration or publication was performed.
- On macOS with Python 3.14.6, 293 tests passed and seven Windows-specific
  tests were skipped. Skill validation and release metadata checks passed.
  Both READMEs matched across 25 milestone rows and 30 parsed command examples.
  Local links, section anchors and demo image paths resolved.
- Both PATH and Desktop-bundled Codex CLI 0.177.4 listed the required pairs.
  The candidate diagnostic found Astra 6.3 High listed and the existing local
  Astra 6.2 reviewer out of date. A copy installation with all five paths
  isolated matched all eight roles and fingerprints. Its launcher created a
  six-call policy with zero consumption. Doctor reported the expected missing
  login in the empty test home. The user installation and defaults stayed intact.
- CLI and ledger fixtures exercised both writer routes with and without a
  pre-review repair, an independent verdict and a same-session recheck.
  Time-controlled quota fixtures covered partial rollover, stale and cached
  observations, unavailable reads, wrong threads and unchanged allowance
  guards. These simulations do not establish live account rollover or native
  continuation. No persistent effort or comparative model run was exercised.

## Planning, handoff and local evidence source candidate — 2026-12-13

- Disposable-repository tests exercise staged, unstaged, combined and duplicate
  staged-deletion/untracked statuses, same-status and index-only drift, branch and
  HEAD changes, symlink type changes, invalid baseline and incomplete evidence.
  The helper reads local evidence without staging or changing files.
- Independent review found Git filter execution, an ambiguous pending-review
  recovery path and conflicting instructions for saving post-review records.
  The maintainer directed the parent to implement and verify these three fixes.
  The parent checked the original 16-path snapshot before editing. No independent
  re-review of the repaired candidate or live Desktop continuation was performed.
- Both same-size tracked-file probes originally started their configured clean
  or process driver. After repair neither marker appeared. The helper reported
  unavailable evidence for those fixtures and a gitlink. An unused global LFS
  definition still allowed collection.
- The isolated ledger test allowed reviewer comparison, denied the guarded
  parent's Python and verification commands, and kept the failed review call
  consumed with no verdict on pause. Hook and ledger code were unchanged.
- A copy installation with five isolated paths preserved role permissions and
  model settings. The installed helper compared the frozen candidate twice,
  distinguished later review and handoff notes, then detected a new code edit.
  These checks exercise the helper and simulate the documented record sequence.

## Reserved review recovery source candidate — 2026-12-04

- The source candidate changes Desktop dispatch and an optional project hook.
  It keeps the cumulative ledger, original thread and independent receipt gates.
  The legacy L1 path uses a retained live Red observation because old records
  did not store window identifiers. It cannot prove a historical rollover.
- Automated tests replay a disk candidate, a completed Terra call, a Red legacy
  record and an eligible fresh window. They cover the one remaining review,
  duplicate requests, competing reservations, cached quota, paused hook state,
  shell command restrictions and recorded-window rollover. Hook activation and
  native automatic continuation require separate Desktop evidence.
- Copies of the original old ledger row, rebound to isolated fixture threads,
  used live App Server observations in Green and Yellow to reserve the original
  second slot. A repeated request replayed, a new request at 2/2 was denied
  before refreshing quota, and the disk candidate hashes remained unchanged.
  An isolated bundled Desktop 0.171.0-alpha.13.2 Goal with a scripted
  local model and fake rate limits denied unrelated work, then ran status and
  reserved the original 2/2 review. No online model was called.
- In an isolated native Desktop fallback probe, the exact pretrusted alternate
  command ran during a held Red window in its authorized directory. The same
  command in a different directory was denied without creating its marker.
  Unrelated work was denied and the candidate remained intact. Production hook
  activation and native online review remain unverified.
- The macOS test suite passed 267 of 274 tests, with seven Windows-only skips.
  Skill validation, release metadata and an isolated copy installation passed.
- For this source integration, the sole maintainer explicitly authorized parent
  review of the revised L3 candidate after the first independent review and
  repair. Parent review checked preserved receipts and quota authority, original
  thread and session binding, and the hook's trusted command and directory scope.
  It also covered malformed shell payloads and disallowed shell expansion in
  configured alternate commands. Runtime independent-review policy remains in force.

## Desktop planning and resume source update — 2026-12-04

- Reviewed the explicit planning request, a request to implement a heavy change,
  and the handoff from an existing draft to implementation. Planning-only
  ends at the draft. Heavy implementation still requires bound independent
  planning evidence and normal write authorization.
- Walked through the Mole case against the candidate instructions. A missing
  dispatch setting awaiting approval leads to a checkpoint. An unchanged blocker
  on the next resume leads back to that checkpoint. A verified repair returns to
  the original delivery. Moving ahead while blocked requires an already authorized
  delivery with its own acceptance in the plan or checkpoint.
- The macOS suite passed 261 of 268 tests, with seven Windows-only skips. Skill
  validation and release metadata checks passed. In an isolated copy install,
  App Server listed the candidate as enabled with the planning entry.
- App Server discovery and the scenario review do not exercise an automatic
  Desktop continuation. That behavior remains unverified in a live resumed turn.

## Heavy Desktop rework source candidate — 2026-12-03

- On macOS, 261 of 268 tests passed, with seven Windows-only skips. CLI
  integration exercised both rework routes with simulated Green quota and
  native-session receipts, reaching 5/5 for Terra and 3/3 for the parent.
  Gate tests covered stale evidence, session mismatches, unresolved writers,
  low quota, the closing slot and recovery of the previous 3/3 policy. The
  Skill validator, release metadata and whitespace checks passed.
- A copy in an isolated installation reported complete managed artifacts.
  The copied launcher accepted the Terra rework budget with zero consumed
  calls. This installation used an isolated Codex home without a login.
- The installed baseline authorized independent planning in the current
  Desktop chat and recorded the completed native planner session. Trusted
  quota then returned Yellow, and the baseline denied parent write
  authorization. The verification run stopped at a checkpoint. Live native
  Terra repair and reviewer continuation with the candidate Skill, and
  independent L3 final review of the source candidate, remain pending.
- The sole maintainer explicitly authorized parent review for source integration
  of `2c0f3be`. The parent reviewed the budget, receipt binding, review
  evidence and legacy behavior, and ran the full local suite again. Eight
  concurrent repair requests and eight concurrent recheck requests each
  produced one reservation. A cancelled recheck kept completion blocked.
  In the current Desktop chat, the candidate CLI read a trusted Red
  observation and denied parent write authorization with zero calls consumed.
  The positive native continuation path still needs live verification.
  [Cross-platform CI for the product candidate](https://github.com/EricArcha/Codex-Copilot/actions/runs/47028604887) passed all 13 jobs.

## Desktop fresh-chat acceptance of installed 1.4.0 — 2026-11-29

- A naturally phrased fix request in a fresh Desktop chat automatically invoked
  the installed Skill. The chat classified the single-file sample as L0 even
  though the requested behavior changed accepted inputs, output counts and
  error handling. It changed the sample and passed all four existing tests.
- A gated Sol High reviewer was dispatched in a separate Desktop session and
  completed the review successfully. The run trace recorded one successful
  review. This exercise did not dispatch a Terra implementation worker or a
  planner. It predates the classification clarification in the current source.

## Desktop task routing candidate 1.4.0 — 2026-11-28

- Local verification passed 253 of 260 tests, with seven Windows-only skips on
  macOS. The Skill validator, release metadata and whitespace checks passed.
  Fresh copy installation in an isolated environment enabled automatic
  invocation, matched the managed roles and was idempotent.
- The first independent Sol High terminal-review attempt failed at the platform
  allowance limit. Its receipt and consumed slot remain in the original run.
  The user authorized one further attempt. The recovery ledger began at one
  consumed call and closed its review work at the cumulative limit of two.
  The second reviewer verified the corrected candidate in the same review turn
  and passed it without remaining P0–P2 findings. The prior user-approved plan
  served as planning input for this one-time self-upgrade.
- The reviewed source was applied to the local copy installation. Doctor
  reported complete, automatic invocation on, and matching role/configuration
  artifacts. The saved Sol High and service-tier settings were preserved. A
  repeated upgrade preview found no changes. A host App Server skills scan
  from a neutral working directory found one enabled user-level Copilot skill.
- Fresh Desktop automatic-trigger behavior and actual new Terra/planner
  dispatches remain pending. The current run has no remaining authorized agent
  calls. The allowance measurement crossed a window reset, and no comparable
  old/new allowance experiment was run.

## Upgrade delivery and Desktop reload guidance — 2026-11-19

- Local suite passed 240 of 247 tests, with seven platform-specific skips.
  Skill validation and 1.3.4 source-version checks passed.
- In a temporary install with all five overrides, upgrading from 1.3.3 to
  1.3.4 and re-running the preview produced no reload guidance with identical
  roles and invocation mode. The Desktop CLI catalog offered a different
  model in the fixture. Replaying the prior Keep decision left both the
  fixture configuration and the actual configuration byte-for-byte intact.
  The 1.3.3 user-facing post-restart acceptance is documented below.
- A temporary Git remote rejected a simulated push, preserving both refs.
  Deletion with an outdated expected head failed and preserved the moved
  branch. The CI failure branch was checked against the contributor workflow.

## Desktop chat model confirmation — 2026-11-19

- Desktop is the primary workflow. The installed Skill guides authorized
  installation, a separate chat confirmation of the computed model and
  effort, and application of the exact confirmed preview. The terminal uses
  the shared recommendation and transaction.
- From the current macOS Desktop chat's tool shell, an isolated installation
  with all five path overrides used the actual Desktop-bundled CLI catalog.
  The available preview kept old settings, a stale token was rejected, and
  a fresh token applied the exact proposed pair without dropping other
  settings. The live 1.3.3 user installation reported complete and the
  existing default model already matched; it was not changed.
- Local suite: 246 tests discovered, 239 passed and seven platform skips.
  Skill validation, release metadata checks and independent L3 review passed.
- **Post-restart Desktop chat acceptance passed.** The user confirmed that
  the acceptance chat was opened after restarting Desktop and explicitly
  invoked the installed 1.3.3 Skill in its first message. The isolated preview
  offered GPT-6.2 Sol / Medium. The user selected Keep in the chat, and the
  isolated GPT-6.1 Terra / Low configuration remained byte-for-byte intact.
  The actual GPT-6.2 Sol / Medium configuration also matched its original
  hash. The confirmed-apply path was exercised in a separate isolated test.

## Confirm the recommended new-chat default — 2026-11-19

- An isolated terminal install confirmed that the recommendation appears after
  installation, Enter keeps both settings, and yes applies the displayed model
  and effort. Tests exercise multiple recommendations, skipped and explicit
  unattended choices, revalidation, symlink mode and uninstall ownership.
- The independent GPT-6.2 Sol High L3 review passed. The local suite passed
  238 of 245 tests with seven platform skips. Skill validation, release metadata
  and whitespace checks passed.
- Local copy upgrade to source 1.3.2 reported complete. It kept the existing
  model and effort, and the repeat preview reported no changes.

## Quota cache and default-model migration — 2026-11-19

- The macOS Desktop managed shell reported Seatbelt with networking disabled.
  Its App Server failed at initialization with `permission_denied`. A host
  macOS login shell with the same PATH CLI returned live App Server windows.
  The sandbox result did not reproduce in the host login shell.
- A deterministic interleaving reproduced the shared quota temporary-file
  race without sandbox restrictions. After the fix, both writes succeed and
  readers see a complete snapshot. Startup uses a separate install-only
  diagnostic, then the existing quota command and host permission flow.
- An isolated install using all five path overrides verified the legacy Sol
  migration, idempotence and uninstall restoration. The compatible catalog
  test used the validated Desktop CLI catalog entry. The older PATH CLI
  produced the missing-model notice. Tests also cover concurrent config edits,
  stale manifest preferences and the installed launcher configuration path.
- Local checks passed: 241 tests discovered, 234 passed and seven platform
  skips, Skill validation, release metadata and whitespace. The independent
  GPT-6.2 Sol High L3 final review passed after fixes.
- Local copy upgrade to source 1.3.1 passed installation checks and a host
  login-shell live quota query with a valid cache. The actual default was
  already GPT-6.2 Sol Medium at install time. No published release or fresh
  Desktop startup was verified.

## CI trigger and merge policy update — 2026-11-19

- The workflow parsed successfully. Compared with the previous revision, the
  only workflow change is the push branch filter. PR, `main` and `v*` tag
  triggers retain all 12 OS/Python jobs, the Skill job and read-only permissions.
- Local verification discovered 238 tests. 231 passed and seven macOS platform
  skips were reported. The Skill validator, release metadata and project-local
  identity checks passed. Both README milestone lists were checked together.
  This contributor workflow change adds no product milestone.

## GPT-6.2 routing candidate — 2026-11-18

- Requirement: support the latest documented Sol/Astra models and clarify the
  division of work. Responsibility owners: routing, delegation, execution and
  model. Interfaces touched: internal exact model pins and managed agent
  artifacts; no schema, host permission, trust acquisition, quota thresholds,
  budgets, collection, service-tier preference or automatic discovery expansion.
- Official [model guide](https://learn.chatgpt.com/docs/models),
  [selection guide](https://learn.chatgpt.com/docs/model-selection),
  [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) and
  [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) checked
  today. Capability order: Astra, Sol, Terra, Luna. The product retains explicit
  Premium L3 Astra, everyday Sol development/review, bounded Terra fixes/visual
  work and focused read-only Luna exploration. API prices are not allowance data.
- CLI 0.166.0 on PATH listed prior models. Desktop's bundled
  0.169.0-alpha.11.1 listed gpt-6.2-sol and gpt-6.2-astra with Low/Medium/High
  among their efforts. No persistent PATH, CLI installation or sandbox change.
- Full suite: 238 discovered, 231 passed, seven platform-specific skips on macOS.
  Symlink capability is probed by the existing tests. Skill Creator validation,
  release metadata (source 1.3.0) and whitespace checks passed. Both README
  milestones now include the same newest-first source event, without claiming
  a published release. Remote multi-OS CI and fresh Desktop loading are untested.
- Installer-owned fixture tests/fixtures/source-1.2.0.zip is the immutable product
  snapshot of ba67666126fc771b0376f63dfc0eaff363771ab6. Prior fixtures unchanged.
  All five isolated path overrides are used for upgrade/idempotence/uninstall,
  edited-agent rejection and manifest-failure rollback. User settings, history
  and measurement preference survive. Old-model reservations remain readable
  and consumed; replay/rebinding/resume and unsupported models/efforts fail closed.
- A single real managed model exec probe used gpt-6.2-sol Medium with the bundled
  CLI, existing trusted cache, empty read-only workspace and fixed disabled-tool
  flags. It returned 42 for 17 + 25 and completed successfully. The CLI also
  emitted a nonblocking code-mode-host-unavailable item; no tool activity was
  observed. This proves a bounded Sol inference path, not Astra entitlement,
  comparative quality or savings.
- Independent L3 final review PASS, no actionable findings. The gate used live
  app-server Green quota and the installed gpt-6.1-sol High reviewer (capability
  tier 2), avoiding installation of unreviewed policy. The reviewer independently
  ran all 238 tests and checked all 39 fixture product files against the baseline
  with Windows CRLF conversion accounted for. No product changes followed review.
  The run consumed one managed probe and one reviewer, with one recheck reserved.
- Local upgrade preview showed no managed-setting value changes; project-local
  identity release-check passed.
- Installed the reviewed local 1.3.0 source candidate after preserving config,
  manifest and runtime-pointer snapshots alongside transaction backups. Version
  is 1.3.0; doctor reports complete, runtime_available=true, no failed checks or
  warnings, and successful live app-server quota. Installed Sol reviewers pin
  gpt-6.2-sol High; Premium reviewer pins gpt-6.2-astra High. Repeat actual install
  and preview both report no changes. Implicit invocation remains off.
- The execution ledger closed completed with engineering/review passed and two
  of three authorized calls consumed. Trace reports one successful reviewer and
  COMPLIANT. Optional measurement ended once using live quota; percentages are
  account observations, not task costs. No release/tag/PR or remote CI was run;
  a Desktop restart/fresh-chat load and live Astra inference remain unverified.

## Array-table configuration repair — 2026-11-04

- Responsibility owner: config editing/managed installation. Changes affect TOML
  insertion boundaries and diagnostic prose, not dispatch authorization, quota
  trust, model policy, telemetry or host permissions. Existing JSON fields and
  version 1.2.0 remain unchanged; changes are recorded as Unreleased.
- Reproduced missing agent defaults despite intact installed artifacts. An
  authorized repair with the old editor inserted keys into a later
  `[[skills.config]]` entry because array tables did not end section bounds.
  The fixed editor recognizes array boundaries and checks resulting values.
- 234 tests discovered: 227 passed, seven platform-specific skips on macOS.
  Installer tests use all five isolated path overrides. Regressions cover
  array-table boundaries, unrelated registrations, uninstall restoration,
  configuration drift, preview preservation, safe repair and idempotence.
- First independent L3 review found header-like array text inside multiline
  strings could be modified. Candidate header prefixes are now parsed to exclude
  unfinished values; basic/literal multiline preservation regressions pass.
- Second independent review found assignment-looking text in multiline strings
  could still be rewritten. Assignment scans now require complete TOML prefixes
  too; expanded regressions and all 234 tests pass.
- After explicit user authorization for one additional review, cumulative
  consumption was carried forward as two used calls with a three-call ceiling.
  Final independent L3 review returned PASS with no actionable findings; it
  reran all 234 tests and six additional basic/literal multiline reproductions
  across root, dotted-root and section assignment scans, including restoration.
  The final reviewed runtime was installed locally and doctor again returned
  complete with live app-server quota; repeat-install preview was unchanged.
- Skill validator, release metadata check (1.2.0), whitespace and project-local
  commit identity checks passed. Both README milestone sections were checked
  together; this maintenance fix needs no milestone entry.
- Authorized local installation repair returned doctor complete, all checks
  passing and live app-server quota. Repeat-install preview reported no changes.
  The initial repair's two known misplaced settings were removed with a backup;
  correct agent settings and unrelated registrations were retained. Desktop
  restart/fresh-chat loading remains user-side; other OS CI was not run locally.

## Terra routing candidate — 2026-10-29

- Baseline at 55b995d1e4fca4552ef528229d7078c54c0fafed: 219 tests discovered,
  212 passed and seven platform-specific skips on macOS. Updated candidate: 230
  discovered, 223 passed and the same seven skips. Skill validation, release
  metadata (1.2.0), whitespace and project-local commit-identity checks passed.
- Regression coverage includes every profile/band/level parent route, Terra's
  L1/implementation/model/effort fences, review reservation and request replay,
  shared Sol/Terra writer ownership under concurrency and unknown outcomes,
  grant resistance, bound follow-ups and the closing reserve.
- The installer-owned test fixture `tests/fixtures/source-1.1.0.zip` is an immutable
  product-tree archive of 55b995d1e4fca4552ef528229d7078c54c0fafed (source version
  1.1.0, not a claimed public release). It adds upgrade, unknown-file collision,
  rollback, repeat-install and uninstall coverage under all five isolated path
  overrides. Existing 0.1.x fixtures were not changed.
- Official model-selection and model pages were fetched on 2026-10-29; Terra's
  exact ID is gpt-6.1-terra. The local model catalog lists it, and CLI 0.160.1 meets
  its documented 0.159.0 minimum. No live Terra worker inference, model-quality
  comparison or allowance-saving result is claimed by the regression tests.
- Initial managed doctor reported complete installation at 1.1.0. The necessary
  command-scoped host-approved status query returned live app-server windows;
  optional measurement was already enabled and reused that Start cache.
  Independent L3 review, remote CI, publication and actual local upgrade are
  recorded separately when completed; a Desktop restart remains user-side.
- Independent L3 final review returned PASS with no actionable findings. The
  reviewer inspected routing, role/model/effort restrictions, shared writer locks,
  grants, pinned follow-ups, managed installation/rollback and privacy boundaries;
  independently ran 105 focused tests (98 passed, seven Windows-specific skips),
  release metadata and whitespace checks; and verified the 1.1.0 fixture against
  the baseline allowing declared Windows line-ending conversion. The reviewed
  working tree is the implementation committed for the 1.2.0 PR; no product edits
  were made after review. Gate evidence used live app-server quota, Green balanced
  L3 and the declared Sol High final-review role, with one of two reserved calls
  consumed. Native configuration is declared, not backend billing telemetry.

Local validation on 2026-10-02 used Windows, Python 3.13.7 and Codex CLI 0.159.0-alpha.12.1.

- Baseline at `8df44bb`: 71 tests, 5 failures and 13 errors. The full installer rejected Windows; one error independently demonstrated missing symlink privilege.
- Updated full suite: 104 tests discovered; 98 passed and 6 skipped. Four skips require unavailable Windows symlink privilege; two exercise POSIX-only behavior (the original 0.1.0 installer and a child ignoring SIGTERM). Copy installation and business logic are not skipped. The final affected-module rerun also passed.
- The installed Skill Creator `quick_validate.py` accepted the updated Skill.
- Real app-server quota reads succeeded. Tests additionally verify unknown/cache degradation, malformed responses, EOF, timeout, partial lines and descendant cleanup. No quota fixture was used for the live check.
- Real copy installation adopted the verified existing Skill registration after backing it up, installed all six regular agent files and managed settings, and reported `doctor: complete`. Upgrading to the reviewed source and a subsequent no-change installation succeeded. Persistent user PATH was not modified.
- Isolated tests cover Unicode/space paths, `.cmd` arguments/exit codes, custom runtime paths, conflicts, backups, upgrade and uninstall restoration, edited files/settings, failed rollback and mocked user PATH ownership.
- An independent GPT-6.1 Sol High review found lifecycle issues; their reproductions now pass and no blocking findings remain. Model routing, privacy and delegation policies were retained.

GitHub Actions [run 36981531703](https://github.com/EricArcha/Codex-Copilot/actions/runs/36981531703) passed all 12 Windows, Linux and macOS test jobs with Python 3.11–3.14, plus the official Skill validation job. The first run exposed a macOS exited-process-group cleanup error; reaping the leader before signaling and unconditional pipe cleanup fixed it. The Windows runner explicitly enables and probes symlink capability; Linux/macOS additionally run the archived original 0.1.0 installer upgrade regression. Check the PR's latest Actions results for executed platform evidence.

After the user restarted Codex Desktop on 2026-10-02, all six installed role types were dispatched in fresh bounded child sessions and returned successful file-read smoke results: copilot_scout, copilot_investigator, copilot_worker, copilot_reviewer, copilot_final_reviewer and copilot_astra_final_reviewer. The runtime used the role configurations for Luna Low, Sol Medium/High and Astra High. This verifies dispatch and a representative tool read, not a long task for each role. Trace run record-01 records six successes and explicit user authorization to exceed the default delegation budget. The test used a temporary premium route; the default profile remained balanced. No source or user configuration was changed by the probes. Symlink installation on this local ordinary-user Windows account remains unavailable; default copy mode is verified.

Caught installation failures retain unique backups and a recovery journal. Forced process interruption and external file locks may require manual recovery. The persistent Windows PATH registry operation is opt-in and its lifecycle is tested using a mocked registry; no live user PATH write was performed during validation.

The archived fixture in `tests/fixtures/release-0.1.0.zip` contains the original source components and MIT license from commit `8df44bb92beb45a7e387a4a2cd9d7fe381ea9662`, for offline upgrade testing.

A later macOS CI run revealed the same Darwin EPERM edge on an exited descendant group during the final SIGKILL. The cleanup helper now checks /bin/ps group/state output only after Darwin denies a signal: it accepts an absent or zombie-only group, preserves denials for live members, and fails if inspection is unavailable or malformed. This follows [Apple XNU killpg1](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_sig.c#L1612), which excludes zombies from group iteration. Regression checks include real TERM-ignoring descendants, ten repeated real descendant cleanups on macOS, and explicit live-member/inspection-error cases. The existing independent reviewer rechecked this affected finding without blocking findings.

## 1.0.0 release validation (2026-10-02)

- Source baseline: main 8f6e23e, 104 tests passed locally on macOS (7 platform-specific skips); Skill validator passed.
- Immutable 0.1.1 upgrade fixture is an archive of src, skill, agents, bin, VERSION and LICENSE from 8f6e23e3e2cca89cbcc81278380074c0220f2ebf. The existing 0.1.0 fixture is unchanged.
- Real restricted-host query returns unknown with state_initialization_failed; no raw stderr is emitted or saved. The same host-approved query returns real windows with source=app-server.
- The actual L3 balanced final-review gate refreshed live quota with source=app-server and retained its cumulative budget. Trace run record-02 records the declared review.
- User-install dry-run upgrades only managed artifacts; all six managed settings are unchanged. Actual installation is performed only after release verification.
- Version metadata and v1.0.0 tag checks pass. Cross-platform CI and final review evidence are recorded in the release PR. Restart-dependent fresh-chat role loading requires the user to restart Desktop; this running chat cannot certify a future restart.

- Final local suite: 114 tests passed with 7 platform-specific skips; Skill and release metadata validators passed. Independent GPT-6.1 Sol High review found one denied-cache exception leak. The cache existence probe was removed; refresh/non-refresh regressions now pass. The reviewer rechecked affected paths (26 tests) and reported no blocking findings.

- Pre-release boundary follow-up defines responsibility owners and scope fences in existing governance files. A copy-install regression verifies the runtime contains only src/skill/agents/bin/VERSION and excludes repository-root governance, tests, scripts and user files outside the product trees.

- Boundary follow-up suite: 118 tests passed with 7 platform skips. An actual temporary Git repository verifies that ignored .env/private.key product files block tag validation while installer-excluded bytecode is allowed; diagnostics omit private filenames.

## Introduction media and README — 2026-10-04

- Added bilingual project milestones grounded in source history; only v1.0.0 is described as a tagged stable release.
- Completed a 24-second workflow illustration with music and cue sound effects. A 1080p 60fps master, 720p 30fps web MP4, 640px GIF and poster remain outside installed product trees.
- Verified seven representative frames, deterministic seeks, playback controls and phone-size scaling with zero browser errors. Chromium loads and plays the web H.264/AAC export. Both MP4s are 24 seconds with an audio stream; final web audio measured -17.2 LUFS and -1.5 dBFS true peak.
- README uses a centered, linked GIF preview with separate web/master MP4 entry points. No embedded player HTML is required in GitHub Markdown.
- Local repository suite: 118 tests run, 7 Windows-specific tests skipped on macOS; Skill validator, release metadata and whitespace checks pass. Runtime, agent configurations, installation and permission behavior are unchanged.

## GitHub Release withdrawal (2026-10-05)

- At the owner's request, GitHub Release 401943324 was returned to draft (`draft=true`); the `v1.0.0` tag and source version remain unchanged.
- Bilingual README headings and milestones now describe the source version and link to its tag instead of the withdrawn public Release. Runtime, installation instructions and demo assets are unchanged.

## Installation/quota diagnostics candidate 1.0.1 — 2026-10-05

- Confirmed source checkout from installation manifest: baseline 400609c. Installed
  artifacts matched; only service_tier differed (standard expected, default current).
  Exact-value aggregation caused incomplete despite intact installed files.
- Read-only comparison on Windows/Python 3.13.7/Codex CLI 0.160.0 used the npm
  wrapper selected by PATH. Restricted execution classified state_initialization_failed;
  host-approved execution with unchanged configuration returned real App Server
  windows. The historical process_exit cause and natural exit code remain unknown.
  No evidence links that failure to service_tier or depleted allowance.
- Candidate unit suite: 132 tests, 6 capability/platform skips on this Windows
  account. Copy/business tests passed; symlink privilege was probed by the existing
  test helper. Skill validation and release metadata checks passed.
- Five-override isolated tests cover retirement, repeat install, uninstall,
  configuration-preserving rollback, dispatch safety and managed agent drift.
  Real-pipe simulated servers cover strict initialization, natural versus cleanup
  exit codes, deadlines and process-tree cleanup. They are not live quota evidence.
- Independent L3 review, candidate CI and Windows upgrade acceptance are pending
  at this checkpoint; subsequent entries record actual results.

### Mac final acceptance handoff (installation/quota completed; restart pending)

The baseline 400609c was produced on the owner's Mac; this alone does not validate
live quota access. Shared configuration/RPC regressions apply to macOS as well.
After candidate CI passes, use the same reviewed candidate commit as Windows:

1. Read `${CODEX_COPILOT_STATE_DIR:-$HOME/.codex-copilot}/install.json` locally;
   locate repo_root, config_path, agent/launcher targets and mode. Keep private
   configuration and credentials out of shared outputs. Check Git state and the
   actual CLI/Python versions; preserve local edits before fetching this branch.
2. Record the pre-upgrade doctor summary by absolute launcher path. Back up config,
   manifest and runtime pointer locally. Select the recorded candidate commit,
   run the source install --dry-run, then install only the reviewed artifact plan.
   The tier preference must stay unchanged; use copy mode if agent symlinks fail.
3. Use the manifest's absolute launcher for doctor --json and one
   status --refresh --json. Required settings/artifacts must pass; quota acceptance
   requires source=app-server, read_success=true and actual windows. Record PATH
   warnings separately. Fresh-chat role loading follows a user-timed Desktop restart.
4. For permission/state errors, make at most one command-specific host-approved
   comparison after the execution context changes. Report safe category, phase and
   natural exit code; do not copy credentials or reset account state.
5. Append the sanitized result and tested commit here. Real-device results below
   distinguish installation/quota acceptance from restart-dependent role loading.

Rollback handoff: retain the installer's backup_dir and recovery.json plus the
pre-upgrade manifest/runtime pointer backup. Compare each affected target with
its new manifest fingerprint before restoring its original. For config, restore
only keys changed by this upgrade that still equal their newly installed values;
never replace a current whole config if subsequent user edits exist. Preserve
measurement preferences/history and unrelated state. Stop and report conflicts or
missing backups; do not use downgrade installation as destructive recovery.

- L3 reviewer reproduced direct legacy uninstall restoring tier, omitted runtime
  pointer records yielding complete, and symlink target edits escaping link-only
  fingerprints. Fixes preserve tier even before upgrade, enforce expected artifact
  coverage, and record/verify symlink instruction content. Legacy link-only agents
  need a source-verified upgrade. Both mock and real-symlink regressions were added;
  real-symlink tests remain capability-dependent on this Windows account.

- Revised Windows suite: 136 tests, 7 platform/capability skips; no business failures.
  L3 reviewer rechecked 34 diagnostics/CLI tests (3 capability skips) and reported no
  blockers after the three fixes. A proposed extra cache-consistency hardening delta
  was withdrawn when the second authorized review hit model capacity. The shipped
  changes retain the reviewed cache provenance/TTL behavior. Both dispatches count
  against the same cumulative run budget; no budget override was used.

### Windows installed acceptance and CI (completed)

- Reviewed runtime source commit: 330f6383b4fa0263d8500e4f08b5e21a97b9c2b4.
  All 13 jobs passed in [candidate CI](https://github.com/EricArcha/Codex-Copilot/actions/runs/37221851774):
  Windows/macOS/Linux Python 3.11–3.14 plus the Skill validator. macOS automated
  checks passed; the owner's Mac real-device acceptance remains pending.
- Formal copy upgrade preview had zero actual setting changes and used its bound
  plan token. Installed version is 1.0.1; service_tier=default is retained and its
  prior ownership record is retired. Repeat-install preview needs no changes.
- Pre-upgrade config/manifest/runtime-pointer backups are under the state directory,
  backups/pre-1.0.1-record-03. Transaction backups/recovery
  mapping are under backups/transaction-a. No auth files were copied.
- Parsed full Codex configuration is identical before/after. Existing installer
  text writing normalized LF to CRLF on Windows; this is the only byte difference.
  Profile and measurement preference presence/content and persistent user PATH
  match the pre-upgrade baseline. Measurement remains off; history was not removed.
- By the absolute installed launcher, host-approved doctor reports ok=true,
  installation_state=complete, runtime_available=true, and quota read_success=true,
  available=true, source=app-server. The resolved runtime is the existing npm entry
  via Node selected by PATH, still Codex CLI 0.160.0.
- A separate installed status --refresh read returned actual 300/10080-minute windows
  with remaining 48%/66%, band=yellow, no quota error and cache_status=valid. These
  are observations at acceptance time, not future allowance guarantees.
- The ordinary restricted installed launcher still reports process_exit at initialize,
  natural exit code 1, expired cache and unavailable quota, while installation remains
  complete and service_tier is nonblocking. Earlier direct restricted diagnostics
  classified state_initialization_failed. Host-approved success proves the environment
  matters but does not establish the exact low-level cause of every historical exit.
- Reviewer trace record-03 is COMPLIANT: one successful L3
  final review, one model-capacity failure for the withdrawn optional delta; no override.
- GitHub connector denied draft-PR creation (403). Automatic approval then rejected
  reusing Git credentials for a direct API write as insufficiently authorized. That
  script never executed; no token was read/output/persisted. The reviewed branch is
  pushed, but PR creation is pending explicit authorization. No main merge, tag,
  public Release or Desktop restart occurred.

### Windows restricted initialization root cause — 2026-10-05

- A targeted source-reader reproduction returned state_initialization_failed at
  initialize, natural exit code 1. Its bounded stderr identified SQLite state
  initialization and Windows OS error 5 (access denied); no raw stderr was saved.
- Read-only Win32 CreateFileW/OPEN_EXISTING permission probes requested a write
  handle without writing bytes. The restricted process was denied (error 5) for
  the Codex state directory and existing SQLite databases. The same directory
  and state database probes succeeded (error 0) in host-approved execution.
- No CODEX_SQLITE_HOME environment override or sqlite_home configuration override
  was active. The selected npm/Node CLI and existing user configuration were
  unchanged. One host-approved absolute-launcher doctor returned complete,
  runtime_available=true and live source=app-server/read_success=true.
- This establishes the current reproduction's cause: the restricted execution
  context denies writes needed by App Server's local SQLite initialization.
  Existing command-scoped host approval resolves the tested quota operation;
  no global sandbox change, ACL change, credential copying, state relocation or
  account cleanup was performed. The CLI does not auto-escalate permissions.
- The old historical process_exit event still has no retained underlying error;
  this reproduction does not retroactively prove its exact cause. Mac real-device
  acceptance remains pending and is not inferred from this Windows result.
- Official context: [Windows sandbox](https://learn.chatgpt.com/docs/windows/windows-sandbox)
  documents write boundaries; [environment variables](https://learn.chatgpt.com/docs/config-file/environment-variables)
  documents SQLite state defaulting to CODEX_HOME. No runtime code change was
  required for this permission boundary; the existing quota reference already
  prescribes one command-scoped host-approved attempt after context changes.
- Revalidation: host-approved full suite ran 136 tests successfully (7 capability/
  platform skips); Skill and release metadata validation passed. Restricted suite
  attempts failed on temporary test-artifact access, including a workspace-scoped
  TEMP attempt; they are not counted as passes. Their owned test processes were
  stopped and the newly created workspace temporary directory was removed.

### Mac installed acceptance — 2026-10-05

- Synced candidate branch `codex/installation-quota-diagnostics` at
  8570d0859078c2c753bd50fe948a1026b0479e97. Its product trees are identical to the
  Windows-reviewed runtime commit 330f6383b4fa0263d8500e4f08b5e21a97b9c2b4;
  the later commits add verification documentation. Latest
  [candidate CI](https://github.com/EricArcha/Codex-Copilot/actions/runs/37225177884)
  passed all 13 jobs, including macOS Python 3.11–3.14.
- Local macOS, Python 3.14.6, Codex CLI 0.147.0 via its npm launcher selected by
  PATH: 136 tests ran successfully
  with 7 Windows-only skips. Native symlink capability probes and symlink business
  regressions passed. Existing five-path-override isolated regressions passed,
  covering historical upgrades, configuration preservation, rollback, changed
  artifacts and dispatch checks. Skill validator, release metadata and whitespace
  checks passed. These tests do not substitute for the live checks below.
- Before upgrade, the absolute installed launcher reported complete 1.0.0 and
  live quota in host-approved execution. The existing manifest matched this source
  checkout and copy mode. Backups of existing config, manifest, runtime pointer,
  measurement preference and metric history files were retained locally under the state
  directory at backups/pre-1.0.1-mac-record-04.
  No authentication files were copied or private configuration contents shared.
- Applied the reviewed copy-upgrade preview through its bound plan token; actual
  setting changes were zero. Installed version is 1.0.1. Full configuration bytes
  and parsed values are identical before/after, including the tier preference.
  One historical tier ownership record was retired. The profile file was absent
  before and after (the effective profile remains balanced). Measurement
  preference and existing metrics history were byte-identical during upgrade;
  measurement remains enabled. Persistent PATH was not changed. Repeat-install
  preview reports `Already installed; no changes.`
- Transaction originals and recovery mapping remain under state-directory
  backups/transaction-b. No rollback was needed. The rollback
  handoff above continues to apply; backups are retained rather than automatically
  restoring or downgrading the installation.
- Installed absolute-launcher restricted doctor reports ok=true, complete,
  runtime_available=true and all required settings/artifacts valid, with a quota
  warning: state_initialization_failed, phase=initialize, natural exit code 1,
  expired cache, read_success=false and available=false. This Mac observation does
  not establish the SQLite/OS-level cause demonstrated on Windows.
- One command-scoped host-approved comparison reports complete,
  runtime_available=true, no failed/warning checks and live quota
  source=app-server/read_success=true/available=true/cache_status=valid. A separate
  required installed status --refresh returned real 300/10080-minute windows,
  remaining 26%/63%, band=red, and no error. These are time-bound observations.
  No global sandbox policy, folder permissions, credentials or account state were
  changed. The user explicitly authorized continuing L3 work and final-review
  delegation despite the Red-band pause.
- Installation and live-quota acceptance are complete. Restart-dependent fresh
  Desktop chat role loading remains pending a user-timed restart; this active chat
  cannot certify that future restart.
- Independent GPT-6.1 Sol High final review found no blocking issues. The reviewer
  confirmed matching product trees, sanitized acceptance evidence and retained
  originals for all 12 transaction recovery mappings. A documentation correction
  clarifies the absent profile file rather than claiming it was backed up.
  Trace run record-04 records one successful final review
  using live app-server quota and the explicit user-authorized Red-band override;
  compliance is `OVERRIDDEN BY USER`, not a default-budget compliant dispatch.


### Mac post-restart role-loading acceptance — 2026-10-05 (completed)

- In the user's post-restart Desktop acceptance chat, tested source commit
  8570d0859078c2c753bd50fe948a1026b0479e97 and installed version 1.0.1.
  Installed absolute-launcher doctor reports complete, runtime_available=true,
  matching artifacts and required settings. Restricted quota initialization still
  warns; one command-scoped host-approved status succeeded with actual App Server
  windows (initial remaining 21%/62%, Red).
- The user explicitly approved continuing the six-role read-only acceptance,
  exceeding the cumulative delegation budget and a temporary premium route.
  Every child passed the installed CLI gate using the same canonical run UUID
  and live source=app-server; no child recursively delegated. All six actual
  role sessions successfully used a tool to read VERSION as 1.0.1:
  copilot_scout (Luna Low), copilot_investigator and copilot_worker (Sol Medium),
  copilot_reviewer and copilot_final_reviewer (Sol High), and
  copilot_astra_final_reviewer (Astra High).
- Trace run record-05 records six dispatches and six
  successful completions, with compliance OVERRIDDEN BY USER. Model/effort
  entries describe configured roles, not independent backend billing telemetry.
  These bounded probes verify fresh role loading and representative tool access;
  reviewer probes are not source reviews or full development-task acceptance.
- Configuration and all six agent-file fingerprints are unchanged; the profile
  file's presence/content is unchanged and the effective default remains balanced.
  No installation, persistent PATH, sandbox policy or account-state changes were
  performed. Only this verification evidence was appended to the existing local
  documentation edits.
- Optional local measurement was already enabled. Begin/end used the same UUID;
  begin had no fresh cached snapshot and end read App Server once. The incomplete
  start observation cannot support an allowance-cost or savings comparison.
- Local revalidation: 136 tests completed successfully with 7 Windows-only skips;
  Skill Creator validation and release metadata check (1.0.1) passed. Installation,
  live-quota and post-restart role-loading acceptance are now complete on this Mac.


### PR merge-gate pipe cleanup regression — 2026-10-05

- PR #7 CI run 37227389650 exposed a macOS/Python 3.14 race: an exited App
  Server reader causes buffered stdin close to raise BrokenPipeError, masking
  the RPC diagnostic and leaving stdout/stderr unclosed. Earlier push CI passed;
  that does not invalidate this observed failure.
- A deterministic real-process regression injects the close failure and failed
  before the fix. Cleanup now ignores only stdin BrokenPipeError from the stopped
  child and closes both output pipes even if another close raises. Successful
  results, original failure phase/natural exit code and other cleanup failures
  retain their behavior.
- All 11 pipe tests pass; the original RPC diagnostic test passed 30 consecutive
  local repetitions. Full suite: 137 tests, 7 Windows-only skips; Skill validator,
  release metadata and whitespace checks pass.
- Additional independent Sol High final review found no blockers and reran all
  11 pipe tests successfully. Trace record-06 records
  one successful review with explicit user-approved override. Its live gate
  observed Green after the natural quota refresh; the override flag remains
  recorded. Cross-platform checks on this repair are required before merge.
- This repair changes source only. Installed-device and six-role acceptance
  above describe the pre-repair installed runtime; no new user installation or
  release publication was performed by this merge-gate repair.

- Follow-up push CI 37227647687 exposed a distinct test-server race: the RPC
  error fixture exited after sending its responses before waiting for client
  initialization/quota requests, allowing a legitimate process_exit instead of
  the expected protocol_error. The fixture now waits for corresponding requests.
  This does not weaken the category or secret-redaction assertions. The same
  independent reviewer rechecked the test-only follow-up with no blockers and
  reran all 11 pipe tests. Full local suite remains 137 tests with 7 Windows skips;
  Skill, release and whitespace checks pass. Runtime repair is unchanged.

## Bounded execution candidate 1.1.0 — 2026-10-07

- Responsibility owner: execution/delegation enforce cumulative budgets and role
  policy; model constructs data-plane invocations; metrics remains a best-effort
  privacy-safe projection. Trust changes are limited to local durable authorization,
  explicit user-declared grants and caller-declared opaque acceptance evidence.
  Exclusions: no user installation, global settings/permissions, credential handling,
  Any-Persona changes, exact billing or Desktop-parent hard enforcement.
- Incident verification independently reproduced the documented live-* receipt
  totals by content-hash deduplication and confirmed eight formal artifacts with
  no final blind scores. Retained dispatches all used live app-server quota;
  unavailable reads were not observed in those successful gate events. Account
  deltas cannot be attributed as exact task costs.
- A restricted current quota query reproduced state_initialization_failed at
  initialize, natural exit 1. A command-scoped host-approved comparison succeeded
  with two actual windows. This establishes the execution-context distinction,
  not a proven macOS SQLite file/OS-error root cause for every historical failure.
- Local suite: 184 discovered, 177 passed, seven Windows-specific skips on macOS.
  New regressions cover scoped grants, structural policy, closing reserves,
  concurrent reservations, interrupted/replayed calls, ledger corruption and
  write failure, rotation-independent counts, native follow-up identity,
  batch evidence/scoring, incomplete effect acceptance, privacy and Git identity.
  Existing installation tests use all five isolated path overrides. Skill Creator
  validation, release metadata 1.1.0 and whitespace checks passed.
- One bounded live probe obtained trusted Yellow quota and started the fixed model
  command. The parser rejected a native message representation; the attempt remains
  recorded as failed/consumed, not retrospectively rewritten. Offline native receipt
  inspection found Reasoning/AgentMessage item variants and no tools in the matched
  receipt. The parser now accepts those exact variants; a deterministic real-process
  regression passes. A successful live rerun is not claimed.
- Independent L3 review and cross-platform CI results are recorded below when
  available. Project-local Git identity is absent at this checkpoint; no commit,
  branch push, tag, public release or user installation is claimed.

### Independent review and bounded closure

- One actual reserved copilot_final_reviewer (GPT-6.1 Sol High, balanced) passed the
  source gate with live app-server Yellow. It independently identified six issues:
  paused-stage bypass, identical-count resume, metrics-dependent durable recovery,
  effective-band L3 fallback, uncertain model outcomes (including interruption),
  and recovered legacy trace visibility. Root fixed them as the sole writer.
- The same active review turn rechecked affected changes without another dispatch;
  58 focused offline tests passed and no actionable findings remained. Post-spawn
  timeout/KeyboardInterrupt now preserves an unknown outcome and observed session;
  unknown turns block continuation, expansion and completed closure. Status opens
  its ledger read-only, and durable resume does not depend on readable metrics.
- Final full local suite: 184 discovered, 177 passed, seven platform skips; Skill,
  release metadata and whitespace checks passed. Cross-platform CI and a successful
  corrected live model smoke remain unverified. No user installation was changed.
- Run record-07 consumed two managed starts (one failed
  model probe, one successful independent review), no route override, total cap 3.
  It is paused as an acceptance checkpoint. Trace records one compliant declared
  reviewer; the failed probe is unchanged. An approval review initially conflated
  child ordinal 1 with model/global ordinal 1; a read-only request-ID check proved
  they differ, and exact-ID closure preserved the failure without changing budget.
- Missing project-local commit identity remains awaiting user confirmation. No
  commit, push, tag, publication or cross-platform CI success is claimed.
- Optional measurement reused the initial Start values and made one final read:
  same-window primary used 51% to 79% (28 percentage points), secondary 8% to 12%
  (4 points). These are shared-account observations, not exact task billing or
  measured savings; Desktop parent usage is outside managed-start enforcement.

### Pre-push revalidation — 2026-10-07

- Repeated full local suite: 184 discovered, 177 passed, seven Windows-specific
  skips on macOS; Skill validation, 1.1.0 metadata and whitespace checks passed.
- Isolated copy-mode upgrade from the actual supported 1.0.1 distribution to
  1.1.0 used all five path overrides. Configuration bytes, measurement preference,
  profile and a history sentinel remained unchanged; repeat installation was
  idempotent. No persistent user PATH or global installation changed in this test.
- Remote main matched the branch base before commit preparation. Host-approved
  GitHub authentication succeeded; restricted authentication diagnostics alone
  were misleading. The next live quota checkpoint returned Red, so the corrected
  smoke requires a specific finite user authorization or natural recovery.

### Authorized pre-push smoke checkpoint — 2026-10-07

- The user confirmed the repository-local EricArcha commit identity and exactly
  one finite evaluation/probe exception. Identity validation now passes; global
  Git identity was not changed.
- Run record-08 had total/smoke caps of one, no closing
  reserve, and one 600-second grant. Its sole request
  record-09 started the fixed isolated model command,
  but rejected an unexpected item before completion. It remains unknown/consumed,
  the grant is exhausted, and the run is paused. No retry was started.
- The observed native session identifier was retained. Its local rollout was
  empty and read-only history inspection yielded no items; the exact rejected
  representation and whether it represented a tool are not established. The
  generic rejection message is not evidence of actual tool use. Accepting guessed
  item types or retroactively marking the probe successful would be unjustified.
- Corrected live end-to-end acceptance therefore remains blocked. The source may
  be committed/pushed for CI and draft review, but this checkpoint does not qualify
  for the requested local upgrade or publication. Existing local 1.0.1 stays installed.

### Cross-platform follow-up

- First push/PR CI passed all eight macOS/Linux Python 3.11–3.14 jobs and Skill
  validation. All four Windows jobs exposed one test cleanup failure: a test-owned
  sqlite3 connection context committed its transaction without closing the handle.
- The test now uses contextlib.closing around that connection, retaining the actual
  corruption assertion and transaction commit. Runtime enforcement is unchanged;
  the independent L3 production review still covers the same production source.
- The full local suite, Skill and release checks still pass. Windows rerun results
  belong to the subsequent exact-commit CI, not the first failed CI.

### Real end-to-end diagnosis and acceptance — 2026-10-07

- Follow-up diagnosis retained caller-owned JSONL before parser rejection, outside
  metrics/state. The reproduced rejected item was item.completed/error carrying
  the CLI notice about the enabled experimental skip_host_skill_discovery feature.
  It was not a tool. Earlier missing receipts cannot prove that every historical
  rejection was the same item; the reproduced parser defect is now established.
- Managed arguments suppress unstable-feature notices for that invocation only;
  no global config changes. Non-fatal error/Error items are forwarded to callers,
  while actual tool items and top-level error/turn.failed remain rejected. A real
  subprocess regression covers notice followed by success and both terminal errors.
- Diagnostic run record-10 preserves its consumed/unknown
  attempt and is paused. Acceptance run record-11 imports
  that one consumed attempt explicitly, total cap 4/reserve 1, smoke cap 2. This
  retains cumulative accounting rather than rewriting failure or resetting budget.
- Two actual managed model calls succeeded: first returned a fresh random token;
  a follow-up bound to the same observed session correctly repeated the previous
  token. Both request replays returned executed=false without another process.
  Direct smoke evidence passed; no domain-effect conclusion is claimed from it.
- Full local suite: 185 discovered, 178 passed, seven Windows-specific skips. Skill
  validator, release metadata 1.1.0 and whitespace checks passed. One reserved
  independent L3 final review and exact-commit CI remain required before install.

- Independent copilot_final_reviewer found no actionable issues in the two-file
  executable/test delta; all 13 focused tests passed. Additional subprocess probes
  confirmed both notice case variants are forwarded and a following tool event is
  still rejected. It independently checked the retained diagnostic and cumulative
  four-call ledger accounting, without making model/network/quota calls itself.
- The acceptance budget is exhausted (one imported diagnostic, two real model turns,
  one successful reviewer). The run is honestly closed as a paused checkpoint:
  smoke advancement preceded final review, so the existing stage-bound acceptance
  API cannot attach review acceptance without a new pilot call. No stage or outcome
  was rewritten and no fifth call was made. Repo acceptance is evidenced separately
  by direct smoke receipts, independent review and exact-commit CI; no comparison
  effect or runtime publication_eligible claim is made.

### Verified local synchronization

- Product commit e23f677c68abe21de460e029d3a40a6aedc528e9 passed all 13 CI
  jobs (Windows/macOS/Linux × Python 3.11–3.14 and Skill validation):
  https://github.com/EricArcha/Codex-Copilot/actions/runs/37641524577 .
- After reviewing the managed plan, the user-authorized copy installation upgraded
  1.0.1 to 1.1.0 from that exact clean source. Additional local backups preserved
  the prior config, manifest and runtime pointer; installer transaction backups
  also remain. Config, measurement preference, profile, execution ledger and metrics
  were byte-identical immediately after installation. No persistent PATH changes.
- Installed launcher reports 1.1.0; host-approved doctor reports complete installation,
  runtime available and successful live app-server quota. Repeat dry-run requires no
  changes. Replaying the successful request through the installed launcher returns
  executed=false, no model output and unchanged total consumption 4/4.
- Optional measurement ended once using doctor's existing snapshot, without another
  quota read. Its baseline covers the acceptance portion only, excluding the earlier
  diagnostic; it is a shared-account observation rather than exact task cost.
- No merge, public release or tag was performed. Desktop restart/fresh-chat loading
  is a user-side follow-up and was not claimed as tested in this active chat.

### Merge and restart closure — 2026-10-07

- PR #8 was merged into remote main as a7b61ec7fea148f322fa59b34e84590fe78ae31d.
  Local main was fast-forwarded to the same commit with a clean working tree.
  All 13 merge-commit CI jobs passed (Windows/macOS/Linux × Python 3.11–3.14
  and Skill validation):
  https://github.com/EricArcha/Codex-Copilot/actions/runs/37644359871 .
- Earlier statements about missing merge or pending restart describe their dated
  checkpoints; this section records their subsequent closure. The user confirmed
  restarting Codex Desktop. After that restart, installed doctor reported complete
  installation, runtime available, successful live app-server quota and no warnings.
- Installed version remains 1.1.0. Every managed artifact matches its manifest; the
  installed product matches main and the execution reference is present. The managed
  installation preview is idempotent and requires no changes. No reinstall or new
  model/subagent call was needed for this closure check.
- Final local revalidation: 185 tests discovered, 178 passed, seven Windows-specific
  skips on macOS; Skill validator and release metadata checks passed.
- Implementation and local-install acceptance can close. Raw diagnostic receipts
  remain caller-owned; automatic retention of every rejected receipt was not added.
  The user-confirmed restart and doctor checks do not claim an additional native
  agent dispatch from a fresh chat. Prior paused/unknown records remain preserved.
  Public tagging/release is outside this completed scope.

### GitHub hosted runner capacity — 2026-12-19

- In run 50338152050, the macOS 3.12 job's first three attempts were cancelled
  after 18:59, 15:01 and 15:01 without acquiring a hosted runner (GitHub macOS
  arm64 capacity). The fourth queued for 10:04, then completed its job in 40 seconds.

### Privacy review of 2.2.0 — 2026-12-19

The public tree contained 15 local path references and 42 occurrences of internal
identifiers. Two PR descriptions repeated identifiers. Two audio comments carried
creation times and track identifiers. Local task files appeared in untracked files.
A local doctor JSON report contained 22 home-directory prefixes. The npm registry
listed a personal contact for all four versions, including versions whose archives
contained no such address. The audit found no confirmed exposed credentials.

The 2.2.1 candidate replaces internal identifiers with local aliases and records
the scope of approvals without quoting messages. PRs #1 and #7 use the same
aliases as this document. The owner confirmed the existing public npm contact.
The root task directory stays local. The two MP3 files retain the original
credit and audio, verified by decoding and comparing SHA-256 hashes. Their
comments and source tags no longer contain generation times or song IDs.
Older revisions and published archives remain unchanged.

The first privacy review reproduced a traceback containing a local path when a
shared diagnostic was interrupted. A PATH warning appeared as a failure in the
summary, and an archive with an email in a filename passed content-only scanning.

### Privacy checks on push and pull requests — 2026-12-19

The earlier public records and package filename findings also apply to repository
checkouts. A clean checkout has no staged additions, so the default staged scan
would miss a private value already committed. Daily CI checks tracked names and
text in the checked-out snapshot, including the first push of a branch.
