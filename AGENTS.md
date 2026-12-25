# Guidance for coding agents

The project owner decides scope, business rules and acceptance. Reply to the owner in Vietnamese.

## Read first

1. `.specify/memory/constitution.md`
2. `specs/010-quarterly-production-planning/`, `specs/011-planning-depth/` and `specs/012-theory-alignment/` (`spec.md`, `plan.md`, `tasks.md`,
   `evidence.md`): the present product. `specs/013-team-release/`: how it reaches the team. `specs/014-guide-and-diagrams/`: the guide and the diagrams.
   `specs/015-document-lifecycle/`: closed, outdated and cancelled plans, one live order for one need
3. `docs/HUONG_DAN_SU_DUNG.md`: how people use it; `docs/DU_LIEU_DEMO.md`: the assumptions of the demo data
4. `docs/CO_SO_LY_THUYET.md`: the source of each rule and formula. A change of a rule or formula updates it, and `docs/THAM_KHAO.bib` for a new source
5. `docs/THIET_KE_HE_THONG.md`: architecture and data model; `docs/SO_DO.md`: UML, DFD and ERD diagrams; `docs/bpmn/`: the processes

`archive/` keeps what is still useful of the earlier product (Features 001 to 009): the native ERPNext processes and the summary of three old experiments.
It is history, not requirements. The rest was removed on 2026-12-25 and is in the Git history at `6727e61`.

## Code

`custom_apps/led_planning/led_planning/`

| Folder | Content |
|---|---|
| `engine/` | Pure calculations without Frappe: `forecasting`, `reconciliation`, `production`, `purchasing`, `capacity`, `costing`, `explosion` |
| `services/` | ERPNext reads and writes: `demand`, `masters`, `plan`, `orders`, `control`, `cost`, `tracking`, `links` |
| `api.py` | Methods of the page |
| `led_planning/` | DocTypes, the page `led-planner`, workspace |
| `demo/` | Demonstration data |
| `translations/vi.csv` | Vietnamese. Source strings are English and pass through `__()` or `_()` |

## Commands

```sh
PY=/workspace/development/lmd-bench/env/bin/python
(cd custom_apps/led_planning && $PY -m unittest led_planning.tests.test_engine)   # no site needed
$PY scripts/demo_site.py start          # http://led-plan-demo.localhost:18511
$PY scripts/demo_site.py test           # site tests, rolled back
$PY scripts/demo_site.py restore demo   # the demonstration data again
$PY scripts/demo_site.py today          # plans, orders and lots made again for today
$PY scripts/bpmn/build.py --check       # after a change of scripts/bpmn/processes.py run build.py --png; do not edit docs/bpmn/QT-* by hand
$PY scripts/diagrams.py --mermaid PATH/mermaid.min.js   # after a change of a Mermaid diagram in docs/; --check only draws
$PY specs/014-guide-and-diagrams/checks/guide.py        # after a change of a text of the page, or of the guide
$PY specs/012-theory-alignment/browser/journey.py /tmp/shots   # changes data: restore afterwards
```

Restart the web server after a change of Python code. Run `migrate` on the demo site after a change of a DocType, workspace or hook.

`compose.yaml` and `docker/` run the same demo with Docker. `.github/workflows/demo.yml` builds it from nothing and runs the engine and site tests.

## Limits

- Use only the site `led-plan-demo.localhost`. Do not touch `lmd.localhost`, other sites or other worktrees.
- Do not push, merge or deploy without an instruction of the owner.
- The repository is public. `LedPlan@2026` in `compose.yaml` is a public password by design, only for the local Docker demo.
- Keep every other password, site configuration, `.thesis-inputs/` and the private runtime folder out of Git.
- Do not edit `archive/`.
