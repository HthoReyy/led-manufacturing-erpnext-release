# Handover validation — 2026-12-19 UTC

> Historical result of the handover check. Later authorized work and the accepted
> Feature 004 commits make the same verifier report differences from the preserved
> baseline. The baseline is intentionally unchanged.

This task changed instructions, documentation, a static verifier and Claude/Spec
Kit integration configuration only. Existing Feature 004 application changes are
preserved exactly; the ordinary Git diff also includes those pre-existing changes.
No commit, push, merge, branch switch, reset, clean, stash or discard occurred.

## Executed checks

From `/workspace/development/lmd-bench/feature004-specification`:

| Actual command / check | Result |
|---|---|
| `python -B scripts/verify_handover.py --baseline /workspace/development/handover-preservation-20261219/baseline.json` | **43 checks passed, 0 failed**. 111 distinct structured source/path/symbol references, 16 named JavaScript functions, handover Markdown targets and native navigation paths valid. |
| `git diff --check` | Passed; no whitespace errors in the current tracked diff. |
| `git worktree list --porcelain`, branch/HEAD/status/ref comparisons | Three expected worktrees verified; all refs/HEADs/branches unchanged. Main's existing dirty/untracked work and Feature 003 clean state preserved. |
| Per-file comparison against initial external baseline | Every original application/test/research and `specs/` file unchanged; no original files removed. Only the 11 allowed existing handover/doc/config files differ from initial bytes. All new Git-visible files are handover/integration files. |
| Protected configuration and symlink comparison | All **25** configuration hashes across **24** retained sites/common config match; main app mapping unchanged; Feature 004 runtime mapping inspected separately. No configuration contents copied into Git. |
| Native `git rev-parse HEAD` / `git status --porcelain` | Frappe and ERPNext at documented pinned commits, both clean. |
| `SPECIFY_FEATURE_NO_PERSIST=1 bash .specify/scripts/bash/check-prerequisites.sh --json --paths-only` | Resolved Feature 004 root/spec/plan/tasks correctly, without changing local pointer. |
| `SPECIFY_FEATURE_NO_PERSIST=1 bash .specify/scripts/bash/resolve-template.sh plan-template --json` | Exact project plan override resolved; all original templates/scripts/overrides and Constitution 2.0.0 remain byte-identical. |
| `specify --version`, `specify integration status`, `specify extension list` | 1.4.5; integration status OK; Codex+Claude co-installed, Codex automation default retained, zero modified/missing managed files; no extensions. |
| Official Claude installation | First verified on `/tmp/led-speckit-claude-probe`; then installed nine user-invocable skills in the target. All generated files match the official manifest; local script references exist. All nine skills require explicit invocation. |
| Existing Feature 004 `SHA256SUMS` | **53/53** entries match; originals untouched. |
| Frozen EXP-02 / EXP-03 manifest checksum files | **2/2** entries match; all research bytes also match initial baseline. No experiment rerun. |
| Archive member verification and `git bundle verify` | Original **466-file** Feature 004 tree and **28-file** protected context verified; accepted Git history bundle valid. Final overlay and recovery verification are recorded in the package README and `package-validation.json`. |
| Credential exclusion scan | Compared source/archive candidates and all 522 reachable Git blobs against actual private site secret values and private-key headers. Passed; site configs, SQL dumps, private runtime and agent session logs excluded. |
| `git check-ignore` for new deliverables/private state | New CLAUDE.md, official skills, verifier and workspace visible to Git; local Claude settings and `.specify/feature.json` remain ignored. |

The external `validation.json` records machine-readable results. The package
`SHA256SUMS`, member manifests and recovery verifier cover the final handover too.
An auxiliary template-read helper initially ran before its parallel producer had
created the output file; the sequential resolver/read comparison then passed.
This was a tooling-order failure, not an application test result or site operation.

## Scope and limits

There were no application imports, database connections, site commands, migrations,
posting, provision/restore, browser replay, asset rebuild, deployment or operational
enablement in this task. Config/source equality is not a fresh database row audit;
no database mutation was issued by the handover. Site liveness and effective user
rights remain unverified here. Existing historical tests retain their original
source/site/date conditions and are not reported as newly passed.

Claude interactive discovery in VS Code was not executed. Its repository setup uses
the installed official integration and the documented project skill layout; confirm
command discovery when opening the first Claude session. No service/app secrets or
account settings are included.

Feature 004's **33 completed implementation tasks and 24 open human review items**
are unchanged. Human acceptance and local checkpoint authorization remain owner
decisions. Feature 003 deployment/enablement restrictions and deferred performance
work remain. No research artifact, native core or protected environment was changed
by this task. The handover stops before Feature 005 or any operational action.
