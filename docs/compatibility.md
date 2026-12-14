# Compatibility contract from 1.0.0

## Supported environment

The product supports Python 3.11+ with standard-library runtime dependencies on
Windows, macOS and Linux, in Codex Desktop. CI exercises Python 3.11–3.14 on all
three platforms. New Python versions require validation; no claim of automatic
future compatibility is made. Full workflow diagnostics require Codex CLI
0.147.0+ and a ChatGPT login. Account model availability is checked at runtime.
The external Skill validator uses PyYAML; it is not a product dependency.
The optional Terra worker introduced in 1.2.0 requires CLI 0.159.0+ and account
access to `gpt-6.1-terra`; other workflows retain their existing requirements.

## Stable interfaces

Public CLI commands and existing JSON field names/types retain their meaning
through 1.x. New optional fields are allowed; clients must ignore unknown fields.
Existing success/failure exit-code behavior is preserved. Diagnostic prose is
not a parsing interface; use `error_category` and `retryable` for quota errors.
`retryable` means retry after resolving the condition or a later deliberate query,
not permission to poll or automatically retry.

Quota error categories: permission_denied, state_initialization_failed,
process_exit, authentication_failed, initialization_failed, timeout,
protocol_error, state_write_failed. A successful live observation stays
source=app-server even when caching fails; it carries state_write_failed.
Unknown observations remain source=unavailable. Fresh successful cache fallback
retains the existing 60-second bound and labels its source explicitly.
`doctor --skip-quota` checks installation without making a live quota read.
The default `doctor` behavior still includes live quota.

Hidden underscore commands, exact model IDs, effort routing and quota thresholds
are internal policy interfaces, not fixed forever. Changes still require a changelog
entry, validated configurations and delegation-budget regression coverage.

In 1.2.x and 1.3.x, Green/Yellow L0 recommended Terra (Medium, or Low for
Conservative Green). The original `copilot_terra_worker` used Terra Medium and
was limited to L1 implementation. It shared the unresolved writer slot
with `copilot_worker`, including unknown outcomes. Ordinary review and the fixed
`model exec` data plane keep Sol. Existing records and schemas remain readable;
an upgrade adds the new fingerprinted agent without replacing unrelated settings.
Parent routes are recommendations and cannot switch the active Desktop chat.

## Model refresh from 1.3.0

Responsibility owners are routing (parent recommendations), delegation (managed
roles), execution (reservation validation) and model (isolated data-plane pins).
The requirement is GPT-6.2 support with the existing task/effort/permission matrix:
Sol becomes `gpt-6.2-sol`, Premium Astra becomes `gpt-6.2-astra`; Terra/Luna and
all effort, role, phase, quota and budget limits remain unchanged. No new host
permission, trust source, collected data, dynamic model selection or agent is added.
The fixed data plane uses GPT-6.2 Sol Medium from this version.

Verify model/effort availability in the executing client's `codex debug models`.
The Desktop-bundled CLI may be newer than PATH; 0.169.0-alpha.11.1 was verified
for the new catalog, while 0.166.0 listed the prior models. This is observed
compatibility evidence, not a claimed universal minimum. Missing account access
requires a checkpoint or an explicit separately supported route, never silent
substitution in a role or automatic CLI/PATH/config changes.

Existing trace/ledger schemas and records remain readable. Reservations bound to
prior models cannot resume or replay under the new model policy, and attempts
cannot regain budget. Checkpoint/finish active old-model runs before upgrading;
retain their records. New requests still pass the cumulative budget and current
policy checks. Installation preserves unrelated configuration and measurement
preferences/history, validates fingerprints, and rolls back transaction failures.

## Skill entries and local handoffs

Full installs manage three sibling directories. The installer retains the
original `skill` artifact and adds two `skill_entry` artifacts on schema 2.
The main entry alone follows the invocation preference. Both shortcuts require
explicit selection and refer to the main Skill's shared instructions. Existing
`codex-copilot plan`, `handoff` and `resume` prompts remain supported. CLI syntax
is unchanged. Upgrades retain the current preference and protect conflicting
files. The single-Skill install still works with the original prompts.

The Skill owns a first-use check in each project chat. There is no global startup
hook. The installed helper reads at most one regular UTF-8 record up to 64 KiB
at the project root, in `.codex-copilot` or in one of up to 128 task entries.
Multiple matches return paths only. Linked, ambiguous or unavailable records
cannot grant authority. No content enters metrics, quota reads or the ledger.
Only an explicit save request creates a project document. The repository's
own `.codex-copilot/handoff.md` is ignored locally by Git. Installing the
product never changes another repository's ignore rules.

## Current model policy

`model_policy` owns fixed model IDs, role/effort pairs, writer membership and
the PATH catalog reader. Agent TOMLs remain installation inputs. Delegation
checks the installed name, pair, sandbox and managed integrity. Execution
checks pinned identities again. Premium Green L3 recommends GPT-6.3 Astra
Medium and the Premium L3 reviewer uses GPT-6.3 Astra High. Other roles and
default-model consent remain unchanged. Earlier Astra receipts remain readable
but cannot be rebound. No additional effort or role is authorized.

`doctor` adds `model_catalog` with PATH source, availability and a tri-state
`listed` value for each role. `installed_match` reports whether installed role configuration and managed integrity pass the current policy check. Missing capability is a warning separate from
installation integrity. A new native reservation, managed model call or launch
requires the selected pair in the PATH CLI catalog. Planning also preflights
the required reviewer and a declared Terra writer. Catalog inspection never
selects an alternative or proves Desktop entitlement. Launch previews and
failed capability checks leave the active profile unchanged.

## User data and upgrades

Never overwrite unknown files or replace the whole Codex configuration. Preserve
user edits, unrelated settings, measurement preferences and recorded history.
Uninstall restores only eligible managed values. Install confirmation is bound
to the inspected plan. Failed upgrades retain rollback/recovery evidence.

From 1.3.2, a successful interactive installation or upgrade can offer the
current L1 routing recommendation for new chats. It uses the current profile
and a fresh trusted quota cache when available (Unknown otherwise) without a
live quota read. The executing CLI must verify the recommended model and
reasoning effort. The separate question defaults to keeping the current
settings. `install --yes` keeps them and reports how to opt in.
`install --yes --set-default-model` opts in explicitly. The optional model
transaction can fail independently of installation. It binds the change to the
reviewed configuration and restores the prior setting on uninstall when still
owned. The active chat's model is unaffected.

From 1.3.3, Desktop chat previews that same recommendation with
`default-model --json` and applies only the separately confirmed plan with
`default-model --apply-plan <token> --json`. A plan token binds the recommended
pair and the reviewed local configuration and installation. It is not a
permission grant. Ordinary development tasks do not change the global default.

Support upgrade from 0.1.0 and 0.1.1 to 1.0.0 and from earlier 1.x
versions to later 1.x versions. Historical fixtures are immutable source snapshots.
Do not require downgrades to be supported; recovery uses installer backups and
journals, not overwriting user data with an older installation.

From 1.4.0, new copy installations default to implicit invocation `on`; explicit invocation
continues to use `$codex-copilot`.
The installer records `implicit_invocation` (`on` or `off`) and preserves it on upgrade.
Legacy manifests without the field remain readable; upgrading them switches to `off`
with a notice unless `--implicit-invocation on` is given. Enabling implicit invocation
requires copy mode and changes only the installed Skill copy; symlink installs use
the repository default `off`. Restart Desktop after changing the choice. Doctor adds
`implicit_invocation`, reporting `unknown` when no manifest or field is present.

New native L3 runs require `run begin --workflow heavy` with a closing reserve. The
new `light`, `standard` and `heavy` Desktop workflows use optional fields on the
existing run ledger. Historical runs without those fields keep their existing
reservation rules and counts. Completed planner, writer and reviewer receipts
remain opaque. Complete or checkpoint roles pinned to the previous Terra or Luna
effort before upgrading, because a follow-up cannot change its model or effort.
The installer manages Luna High, Terra High and a read-only Sol High planner
through the normal ownership and fingerprint checks.

Managed Desktop mutations bind to the original thread UUID. Planning and
independent review receipts require distinct child sessions. Yellow L1 with
required review needs a completed Terra implementation before the Sol review.
Heavy work requires Green capacity for independent planning and review before
authorization to write. A bounded Terra writer may use the third Green slot.
Role, model, effect and publication evidence remain separate.

New heavy runs may opt into one review rework round with
`run begin --review-rework terra|parent`. The Terra route fixes the normal and
maximum budgets at 3 and 5 calls. The parent route uses 2 and 3. Both hold the
last slot for review. The approved writer route and budget are durable. Rework
requires findings from a completed first review, the original author, fresh
engineering checks and a second verdict from the original reviewer. Child
follow-ups retain the original role, model, effort, profile and session while
keeping separate request IDs and receipts. This uses optional fields on schema
1. Records without the opt-in retain their prior rules and counters. Complete
or checkpoint opted-in runs before switching to a build that predates the flag.

Add `--engineering-rework` at creation to authorize one pre-review repair
after failed engineering checks, with the approved writer. Terra then requires
3 normal and 6 maximum calls. Parent remains at 2 and 3. The closing reserve
stays at 1. Keep both flags on resume. A repair invalidates engineering and
review evidence and requires new checks. Review findings retain their own
single round. Older policies gain no repair or additional calls.

Desktop `route_band` is the current eligibility band. `effective_band` remains
the historical maximum. The execution ledger retains optional per-window
restrictions, observation time, duration and reset times on schema 1. Only
a fresh App Server observation with matching windows, nondecreasing resets
and an expired, advanced limiting window can lift its restriction. Legacy
reserved-review recovery remains available under its existing evidence rules.
A rollover leaves call totals, grants, session bindings, approval scope and
allowance guards unchanged. Data-plane runs keep their original policy.

Product version, installer manifest schema, quota cache fields and measurement /
trace schemas evolve separately. Read supported old records with defaults for
new optional fields. Any incompatible persisted format needs a tested migration
and an explicit changelog entry; schema changes must not silently discard history.

## Ordinary access and optional recovery

`permission` distinguishes allowed, denied, unknown (null), invalid and legacy
(absent). Check `ordinary_usage_blocked` and `restriction` before interpreting
capacity. The selected Codex bucket and organization controls take precedence.
Status can add `advice` for an explicit task shape. It describes a possible
parent mode. Plan labels, caller flags and metrics never authorize execution.
Desktop must establish the actual mode. Fixed roles and preferences are unchanged.

The local state root now includes `quota-access.sqlite3` for ordering trusted
reads and retaining restrictions beyond the JSON cache lifetime. Older cache
entries require a normal trusted refresh. The test fixture environment variable
cannot supply production observations. A local account digest compares available
account IDs in the cache and run. It is omitted from status, metrics and trace.
Without a stable ID a client cannot prove an account or workspace transition.
No raw account identity, balance or evidence content enters the execution ledger.

The SQLite execution database stays at version 1. Existing row format 1 retains
its budgets. Only new opt-in Terra contracts use row format 2. Heavy
`--pre-review-recovery` shares one pre-review slot within 3/6. L1
`--light-review-rework` reserves an original-session repair and recheck within
2/4. Both keep one closing slot. They bind evidence UUIDs, the parent, original
sessions, permission scope and approved policy. The operator verifies actual
diffs, side effects and Desktop receipts. Older clients reject these rows.
Before rollback, pause or finish them and preserve both databases using an
offline copy or SQLite backup. Resume only with a compatible client. Keep the
ordinary access guard in place. Never clear state to regain capacity.

## Permissions, trust and privacy

CLI reads official App Server quota itself. Desktop tool output may corroborate
status and supply existing measurement observations, but cannot authorize a
child or override the delegation gate. No caller-reported band or percentage
is accepted by the gate. Run-wide cumulative budgets remain binding. Desktop eligibility follows the
window rules above. The strictest observation remains in history.

When sandbox permissions block a necessary CLI query or local state write,
request host-approved execution for that command. Do not modify global sandbox
policy, folder permissions or authentication files. Rejection/unavailability
uses explicit diagnostics and the unknown route. It is temporary degradation,
not the normal successful workflow. No polling or per-turn quota reads.

Child stderr is bounded in memory and discarded after classification. Raw stderr,
RPC errors, account secrets, paths and prompts must never enter metrics/trace or
persisted diagnostics. Measurement remains opt-in and does not erase records when
disabled. Reset credits are never suggested or redeemed by this Skill.

## Distribution and authority boundaries

The copied user runtime contains only src, skill, agents, bin and VERSION.
Repository-root governance, CI scripts, tests/fixtures, evidence and user files
outside those product trees are not installed. The product trees are copied
recursively; they must contain only product content. The pre-push source check rejects
local additions and edits in those trees. The installer copies files without
consulting Git. Agent files declare validated roles; they cannot expand
model, effort, phase or host permissions independently of the runtime gate.
Documentation explains contracts; verification evidence cannot create policy.
Diagnostic recovery guidance requests command-specific host approval and never
performs privilege escalation itself. Measurement observes; delegation authorizes.

See [source checks](../CONTRIBUTING.md#source-checks) for ignored-file exclusions.

## Diagnostics and preference ownership from 1.0.1

`service_tier` is a user preference, not a Copilot dispatch requirement. Installation
never creates or changes it. Upgrades move prior ownership records into optional
`retired_config_changes` in manifest schema 2; missing means an empty list. Records
and backups remain available, but retired settings are not restored on uninstall.
Existing 0.1.x migrations retain their current tier rather than restoring the
pre-install value recorded by the old installer.

Required agent settings and `features.fast_mode=false` remain managed. Doctor
adds `config_checks` with key, expected/actual, missing, matches, impact and blocking;
only known related settings are displayed. Installation state describes managed
artifacts and required settings; `runtime_available` independently describes CLI,
Python, login and parseable configuration. It does not guarantee model entitlement
or available quota. Missing launcher PATH is an independent warning.

Doctor and status add `quota_status`: read_success, available, source, cache_status,
error_category, retryable, phase, process_exit_code and next_step. Doctor's warning
check `ok=true` means the diagnostic can continue, not that quota was obtained.
A live empty-window response can have read_success=true and available=false.
Cached observations always have read_success=false. Cache status is valid, expired,
missing, invalid, unreadable, write_failed or not_checked. Failure phase is startup,
initialize, quota_read or cache_write; a null exit code means no natural exit was
observed before cleanup. Successful reads have no failure phase. These diagnostics
are not serialized into quota-cache records and never enter metrics or trace.

Dispatch checks required settings before any quota override and verifies the
selected managed agent artifact when an installation manifest exists. Run-wide
cumulative authorization, model/effort policy and trusted quota acquisition remain
independent of diagnostic status. Diagnostic output does not grant host permissions.

New symlinked agent records also carry optional content_fingerprint in schema 2.
Link address and dereferenced instructions must both match. Legacy link-only agent
records cannot authorize dispatch: an upgrade can adopt them only when link identity
still matches and content equals the reviewed source, then records the content hash.
Copy mode keeps its existing whole-file fingerprints. Doctor checks that every
required artifact has a manifest record, including the runtime pointer. Direct
uninstall through 1.0.1 also preserves a tier still actively recorded by an old manifest.

## Bounded execution from 1.1.0

For Desktop workflows with an engineering-verified candidate awaiting independent
review, a fresh App Server observation in an eligible route may authorize the
last already-reserved review slot after a recorded restrictive window expires
and a window advances. Historical bands, receipts, thread binding, allowance
guards and cumulative limits remain in force. Earlier schema-1 L1 Terra pairs
without recorded window identifiers can recover that last slot from a retained
live Red observation and a fresh eligible live window. This compatibility path
does not prove which window changed. Cache fallback cannot authorize recovery.
No diagnostic or optional measurement data is used as authority.

The optional project-scoped resume hook is a guard for a specified original run
and verified candidate awaiting review. It depends on Codex hook trust and
PreToolUse coverage, and does not install itself or intercept hosted tools.
It does not evaluate the content or authorization of other planned deliveries.
The project owner may explicitly configure one exact alternate Bash command,
its acceptance and its absolute working directory. The hook permits it only
while a trusted restrictive window remains held and no review turn is active.

Execution authorization has its own schema-1 SQLite ledger under the local state
root. It is independent of installer schema, quota cache, metrics rotation and
opt-in measurement. Native child dispatch and managed model turns reserve cumulative
capacity transactionally; failure, cancellation, timeout and unknown outcomes never
refund a slot. New requests are denied when the ledger is unavailable or invalid.
Existing public fields retain their meanings. New optional request/grant identifiers
are canonical UUIDs; traces remain declared configuration, not billing telemetry.

Internal `_delegate dispatch` now requires an explicitly begun run and request ID;
bare `--override` is rejected. A scoped grant records a user-authorization declaration
for a finite count and expiry. It changes route/cap eligibility only, never total-call,
closing-reserve, observation, role/model/effort, single-writer or configuration policy.
Follow-ups pin the original session configuration and consume new capacity. Legacy
traces remain readable, but cannot authorize new work without explicit confirmed
consumption recovery. No automatic history migration, reset or deletion is performed.

A run may dispatch only one fresh final-review session without a bounded user grant.
Rechecks use a follow-up of that reviewer session and still consume cumulative child
and total-call capacity. Investigator → final review exhausts the legacy two-child
Green budget; 1.4.0 Desktop workflows apply the route-specific caps above.
Legacy recovered consumption retains its existing limits without inferring prior sessions.

`run begin/status/checkpoint/close`, `grant`, `model exec` and `release-check` are
additive interfaces. Budgets require normal/worst totals, the authorized total and a
closing reserve; absent budgets permit offline preflight only. Model stages use explicit
bounded caps (default 3 per smoke/pilot/batch), caller-owned opaque evidence references
and real successful call records. Comparison expansion requires executed scoring and
paired-evidence declarations. Domain fidelity and acceptance evidence remain the
caller's responsibility; publication_eligible does not grant publication permission.

`model exec` supports CLI installations exposing all required isolation feature flags
(tested with 0.160.1); unsupported installations fail before generation. It constructs
GPT-6.2 Sol Medium arguments without caller overrides and uses an empty stable cwd,
read-only sandbox and disabled host tools. Output belongs to the caller; Copilot stores
no prompts, responses, raw receipts or CLI command text. Native Codex session storage
is used for explicitly bound continuations. At-most-once applies to managed CLI starts,
not backend-internal retries, Desktop parent turns or unrelated processes.

Bulk turns use only the recent successful quota cache, without per-turn live readers
or polling. Missing/expired quota blocks expansion. Native child dispatch retains its
existing necessary live refresh. Explicit optional primary-window observation guards
reuse the trusted Start cache, emit a concise notice and never change measurement
preferences. Window changes do not rebase guards or restore capacity; percentage-point
limits cannot guarantee the cost of an in-flight turn or exact task attribution.

Repository identity checks require project-local name/email and matching effective
author/committer values. They never change local/global Git configuration or expose
identity values. Permission recovery remains command-scoped host approval, never a
global sandbox, credential or state relocation workaround.
