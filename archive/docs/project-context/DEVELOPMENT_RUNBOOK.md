# Development and preservation runbook

Read [current state](CURRENT_STATE.md) and actual owner authority before commands.
Examples below document procedures; they do not authorize posting, deployment,
provisioning, restoration, a commit or a new feature.

## Paths and normal working directory

- Active root: `/workspace/development/lmd-bench/feature004-specification`.
- Bench: `/workspace/development/lmd-bench`; interpreter `env/bin/python`
  is Python 3.14.2. Node is v24.13.0. App packaging requires Python >=3.14.
- Original source: Bench `led-manufacturing-erpnext-release`; accepted comparison:
  Bench `feature003-implementation`. Main `apps/led_planning` selects the original.
- Feature 004 isolated runtime: Bench `verification/f004-runtime-20261218`;
  its `apps/led_planning` selects the Feature 004 app. Native sources shared with
  main remain Frappe 16.56.0 / ERPNext 16.54.0 at clean commits
  `49789a1711d4dde2be9c6888efe35651465f4b64` /
  `495380b59c8701629f25089bd3807e6ddf7f26c6` respectively.
- Feature 003 raw completion evidence:
  `/workspace/development/audit-reports/feature003-completion-20261217`.
  Later staging execution files: Bench `verification/f003-staging-20261217`.
- The approved outline is local/ignored in the original and Feature 003
  `.thesis-inputs/approved-thesis-outline.md`; absent in Feature 004. Read it there
  when needed; do not add personal source inputs to Git. A relevant local copy is
  preserved in `protected-context.tar.gz` outside Git.
- Historical `/workspace/development/frappe-bench/docs/led-manufacturing/` and
  `/workspace/development/feature01-test-bench/` are unavailable here. Some older
  linked runtime reports therefore cannot be opened. Repository acceptance records
  retain their historical claims; do not pretend the missing raw reports were read.
- Relevant existing Golden backup directory:
  `/workspace/development/led-golden-backups/feature01-20261202-181418`.
  It contains private recovery inputs; do not archive it into this handover or run
  a restore. A source snapshot cannot replace an authorized complete site backup.

## Session checks and proportionate validation

From the active root:

```sh
pwd
git branch --show-current
git rev-parse HEAD
git status --short --untracked-files=all
git worktree list --porcelain
readlink -f ../apps/led_planning
readlink -f ../verification/f004-runtime-20261218/apps/led_planning
SPECIFY_FEATURE_NO_PERSIST=1 bash .specify/scripts/bash/check-prerequisites.sh --json --paths-only
specify --version
specify integration status
specify extension list
```

For documentation/tool-transition verification only:

```sh
python -B scripts/verify_handover.py --baseline /workspace/development/handover-preservation-20261219/baseline.json
git diff --check
```

The verifier checks local Markdown links, code paths/symbols, integration manifests,
feature/checklist invariants, frozen/feature checksums, baseline source preservation,
protected checkouts/configurations, native commits/status and required ignored files.
It never imports the application or connects to a database. The baseline is local;
without it, cross-session preservation cannot be independently checked from Git
alone. Do not replace the original baseline with newly computed values to hide drift.

Historical application commands (already executed for Feature 004; **not rerun for
this handover**), from the feature root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/custom_apps/led_planning" ../env/bin/python -B -m led_planning.tests.feature003_site_free
node custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js
```

The runner excludes frozen EXP-01/02/03 execution. An intentional rollback fixture
prints FAIL while its test passes; inspect final SITE_FREE_RESULT and exit status.
The workload command in Feature 004 `implementation-evidence.md` writes a result
file: do not rerun it over frozen evidence. No new app regression is needed for
instruction/docs changes. Meaningful future code changes require their applicable
numerical, permission, concurrency and native compatibility checks.

## Isolated-site and operational boundaries

Read Feature 004 `technical-approval.md`, `quickstart.md`,
`integration/site-acceptance.md`, `integration/isolation.json` and `demo.md` before
any future replay. The authorized disposable identity is now occupied. Existing
Feature 003 reviewer/staging/disposable sites are also protected retained evidence.
Do not rerun an absent-target provisioner or creating driver against those sites.

For a separately authorized new isolated run: first prove unused site/database/
account identities, distinct database credentials, isolated Redis namespaces,
verified baseline backup, intended candidate source path and disabled scheduler,
email/integrations/operational release. Preserve source and historical record
comparisons before/after. Test through approved native/service interfaces, never
manual ledger writes. No such site creation or database operation occurred here.
Existing test scripts may consume private owner-policy files; their paths and
contents are local and must not be copied into repository docs or skill prompts.

Historical browser examples used December 18–19 business dates. On a later date,
choose a future valid window and recompute gap/target length from the certified
origin; do not weaken checks or alter certified demand to replay an old screenshot.
The disposable manager historically needed existing LED Auditor Read in addition
to Manufacturing Manager; do not expand global role grants to bypass source checks.

Feature 003 deployment-runbook.md is a separate, gated procedure. No main migration,
asset remap, operational activation, native posting, recovery or enablement is
included in this handover. Main app mapping must stay as verified.

### Integrated site for Features 001 to 009 (2026-12-21)

`led-int009-demo.localhost`, runtime `../verification/int009-runtime-20261221`, redis 16510, web 18510, own database account. It was built from a read-only
snapshot of masters. From the worktree, with `PYTHONPATH=$PWD/custom_apps/led_planning` and the Bench Python:

```bash
python scripts/integrated_isolated/provision.py check            # changes nothing; `create` refuses an occupied identity
python scripts/integrated_isolated/provision.py save|restore NAME  # database, demo.json and users.json together, digests checked
python -m led_planning.tests.integrated_009_site [trial] PHASE   # `trial` rolls back and compares every table
```

Order: restore `masters` → `base` → save the opening → `certify` → restore the opening → journey → `chain`, `native`, `baselines`, `batch`, `cost_*`. The exact commands
are in the [demo script](../../specs/integration-001-009/demo-script.md). A changed product file makes `enable` refuse until `certify` runs again.

### After the code arrives on another Bench

Not authorized by this document; it lists what the code needs. Back up the site and prove a restore first.

1. `bench --site SITE migrate` creates the DocTypes and pages of Features 005 to 009. It changed no business record on the isolated site.
2. `scripts/led_manufacturing_p01.py --bench BENCH --site SITE --rbac-only`, then `--verify`, applies and checks the approved permission matrix.
3. `bench build --app led_planning`. The built stylesheet is not in Git, and an old asset map leaves the new pages without layout.
4. `led_release_enabled` stays `false`. Nobody may see a production cost there until the owner accepts the cost roles for that site.

Recovery: restore the backup, or check out the former commit. The new DocTypes hold their own records only; native documents do not refer to them, so the
former code ignores their tables. Do not delete the tables, because proposals, replans and baselines are the history of decisions.

## Verified source preservation package

Local package: `/workspace/development/handover-preservation-20261219` (outside
all repository roots, owner-readable only). Its README, manifests and SHA256SUMS
are the recovery authority for the snapshot, not the repository's commit history.

| File | Purpose |
|---|---|
| `feature004-before-handover.tar.gz` + `.manifest.json` | 466 original source/spec/evidence files, including tracked/untracked files and required ignored feature pointer/CSS; exact bytes before this task. |
| `feature004-before-handover.patch` | Tracked delta from accepted parent; does not contain untracked implementation, so use the full tar too. |
| `project.bundle` | Reachable Git history/refs, including accepted Feature 003 and current branch pointers, without .git configuration/remotes or credentials. |
| `protected-context.tar.gz` + `.manifest.json` | Existing main dirty/untracked context, relevant local-only approved outline and preserved original/Feature 003 feature pointers. |
| `baseline.json` | Three worktree identities/statuses, complete initial file hashes and ignored inventory, app mapping, refs and hashes of 25 private configurations; no config contents. |
| `preservation-summary.json` | Initial archive/hash/bundle/secret-scan results. |
| `handover-additions.tar.gz` + `.manifest.json` | Final handover files and modified doc/config files as a separate overlay; no business code changes. |
| `validation.json`, `SHA256SUMS`, `README.md` | Final static validation, package-level checksums and step-by-step recovery. |

Original archives preserve a 1.8 MB source snapshot and approximately 1.4 MB Git
bundle; exact sizes/hashes belong in the package manifest. Required ignored files
are `.specify/feature.json` and the unchanged `public/dist/css/led_planning.bundle.FEATURE02.css`
used by the historical disposable runtime. Bytecode/cache files are reproducible
and excluded. Main's unrelated generated artifacts and private runtime are excluded.

Archive member hashes, safe extraction in a new temporary directory and Git bundle
verification are checked without replacing any checkout. Recovery means create a
new empty location, verify checksums, restore the base source tar, optionally apply
the handover overlay and verify its member hashes. Use the bundle for Git history
only under separately authorized recovery; never extract over a protected checkout
or reset its branch. Keep `.thesis-inputs` context local-only and feature pointers
in the intended checkout. See package README for exact commands and clone recipe.

This is **source recovery**, not database/runtime recovery. Site credentials,
private keys, signing/encryption material, site configs, SQL dumps, private browser
profiles and agent session logs are excluded. Existing Approved seals are bound to
their source site; do not reseal/rewrite them. A pre-Feature 004 server cannot read
new decision envelopes. Preserve a compatible decoder and forward-fix; any full
site restore requires separate authorization, original protected keys/files and a
write cutoff/reconciliation plan. Do not use source rollback to erase committed
native obligations or reinterpret historical acceptance.
