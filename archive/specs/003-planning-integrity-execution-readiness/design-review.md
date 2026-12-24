# Feature 003 — consolidated technical design review

**2026-12-15. Complete through Analyze; application implementation not started.**

1. **Governance applied:** Constitution **2.0.0**, actual approval/date from [owner-authorization.md](owner-authorization.md), original ratification 2026-11-30 preserved. All eight approved files match the proposed diff after resolving approval slots and adding the required temporary constitution sync comment. Historical outline/specifications/BPMN/certified/research evidence untouched.
2. **Feature context:** [003-planning-integrity-execution-readiness](spec.md) is the verified next sequential feature and active pointer. Git stays `main`, HEAD `719c1231ea8ec2c9d47fb9650f1c37d0f5e300db`; no branch hook, commit or publication. Specify, Clarify (zero questions), Plan, Checklist, Tasks and Analyze completed from installed 1.4.5 skills. Owner-resolved decisions were not re-asked.
3. **Architecture:** reuse existing MM/MTS calculations and lineage; add focused release-control, source-consistency and canonical stock-quantity services. Guard every creating route, including MRP generic storage and MTS delta. Initial creation only for proved dedicated MM/MTS cases; standalone generic ERPNext, Snapshot, Linked Plan and unproved lifecycle overlap remain what-if/non-issuable. Scenario Calculate is planned to be blocked before simulation/save; legacy result bytes stay readable with unsupported/historical labeling, and the current eligible Production Control comparator remains.
4. **Persistence:** exactly one proposed regular DocType, **LED Operational Release**, one Company row with active run/revision, material proof and issued/transition evidence. Ten canonical fields plus three existing review-JSON binding fields and eight issued-manifest fields are specified in [data-model.md](data-model.md). No native DocType field or stock allocation ledger; no existing MRP snapshot/result rewrite.
5. **Transaction/native consistency:** Company authority and existing named workflow/item/obligation locks are acquired on the original writer before ordered full-source range fences. Proposed closure is 44 regular name/PRIMARY tables plus Singles' existing secondary-index range; EOF, empty/gap protection and caps must be proved. One fresh read-only connection computes the complete domain/batch; nested rereaders/locking calls are forbidden there. Writer-local staged output prevents detached-reader invisibility. Native Draft, canonical quantity proof, Claim/allocations, review and release manifest share one outer transaction and rollback. Exact committed retry reads the proved target; source changes require replan/review. A Company mutex/Claim is **not physical stock reservation**.
6. **RBAC/migration:** existing reviewer role plus run/source rights activates/reviews; existing Planner/MR Create issues. New control metadata gets guarded read access only, no user authority writes, new role, native posting/ledger grant or old permission widening. Future schema sync creates only the new DocType; no active-state/review backfill. All migrations, fixtures, native posting, deployment and profile enablement remain separately unauthorized. Planned source mode defaults off until exact site/version/schema/hook/database proof and owner enablement approval.
7. **Traceability:** [traceability.md](traceability.md) maps **14 FR / 12 BR / 5 SC / 15 AC / 21 fields** to **37 unchecked tasks** and planned unit/API/concurrency/native evidence. [acceptance.md](acceptance.md) retains stable approved acceptance IDs. Thirty-two reviewer items remain unchecked; no test or approval is inferred from a generated artifact.
8. **Analyze:** [analysis.md](analysis.md) reports **0 critical/high artifact gaps**, no unmapped task or dependency cycle. Three residual execution risks remain: exact fence/native race proof; complete deployment/source closure and global contention; isolated same-dataset native execution/recovery. All are assigned blocking tests and fail-closed enablement rules. This is an implementation-ready proposed design, not proven operational safety or implemented fixes.
9. **Recommended sequence:** owner design/implementation approval -> disabled control/schema and source-proof foundations -> canonical quantity/reuse -> operational activation/review/whole-batch issuance -> real isolated race/rollback proof -> scenario containment (parallel disjoint work allowed) -> guarded same-dataset native execution/replan and preservation -> human acceptance; deployment/enablement requires its own authorization. Initial successors accept fully proved terminal prior obligations only; unresolved/open carry-forward is blocked rather than replaced with an allocation engine.
10. **Actual verification:** 8/8 governance files matched approval; **36 document/coverage/preservation assertions passed**, 13 initial Markdown files parsed with no local-link/table/fence errors, `git diff --check` passed. Package versions and database schema/capacity were read-only inspected, not modified. No application/native test, source fence, migration, seed, posting or experiment was executed in this phase. Earlier 104-test/four-reproduction results are prior evidence only.

## Exact workflow commands and effects

`$speckit-*` are installed skill instructions, not executable shell binaries. They were carried out in the authorized order using their actual setup/template scripts and artifact generation. No extension hooks existed before/after the workflows.

```sh
# Preflight, no-persist initial context
 git rev-parse --show-toplevel
 git branch --show-current
 git rev-parse HEAD
 git status --porcelain=v1 --untracked-files=all
 readlink -f ../apps/led_planning
 SPECIFY_FEATURE_NO_PERSIST=1 bash -c '. .specify/scripts/bash/common.sh; get_feature_paths'

# Constitution workflow + separately approved seven-file synchronization
 bash .specify/scripts/bash/resolve-template.sh constitution-template --json
 git apply --check /workspace/development/audit-reports/LED-proposed-governance-amendment-2026-12-15.diff
 git apply --include=.specify/memory/constitution.md /workspace/development/audit-reports/LED-proposed-governance-amendment-2026-12-15.diff
 git apply --exclude=.specify/memory/constitution.md /workspace/development/audit-reports/LED-proposed-governance-amendment-2026-12-15.diff
 # Python resolved actual approval slots, added required sync comment and compared 8 files.

# Specify: next-directory scan -> 003; resolved template -> spec and active pointer
 bash .specify/scripts/bash/resolve-template.sh spec-template --json

# Clarify -> Plan -> Checklist -> Tasks -> Analyze setup, in order
 bash .specify/scripts/bash/check-prerequisites.sh --json --paths-only
 bash .specify/scripts/bash/setup-plan.sh --json
 bash .specify/scripts/bash/check-prerequisites.sh --json --template checklist-template
 bash .specify/scripts/bash/setup-tasks.sh --json
 bash .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks

# Authorized artifact authoring helpers; these wrote documentation only
 python3 /tmp/lmd-feature003-authorized-20261215/write_design.py
 python3 /tmp/lmd-feature003-authorized-20261215/write_contracts.py
 python3 /tmp/lmd-feature003-authorized-20261215/write_tasks.py

# Read-only artifact validation (inline Python) and whitespace check
 git diff --check
```

The database check used Bench Python `-B`, PyMySQL, `SET SESSION TRANSACTION READ ONLY`, `START TRANSACTION WITH CONSISTENT SNAPSHOT`, SELECT/version/schema/count queries, then rollback/close. MariaDB=10.11.19, RR, read_only=1; package metadata Frappe=16.56.0, ERPNext=16.54.0, led_planning=0.1.0. No credentials were printed. The helpers and raw preservation baseline are in `/tmp/lmd-feature003-authorized-20261215`; the normal feature artifacts are in this directory.

**Stop reached:** no `$speckit-implement`, application/core edit, site mutation, certified/research change, commit, push or merge. Design approval and implementation authorization remain pending; every implementation task and reviewer marker is unchecked.
