# Guidance for coding agents

The project owner decides scope, business rules and acceptance. Reply to the owner in Vietnamese.

## Read first

1. `.specify/memory/constitution.md`
2. `specs/010-quarterly-production-planning/`, `specs/011-planning-depth/` and `specs/012-theory-alignment/` (`spec.md`, `plan.md`, `tasks.md`,
   `evidence.md`): the present product
3. `docs/HUONG_DAN_SU_DUNG.md`: how people use it; `docs/DU_LIEU_DEMO.md`: the assumptions of the demo data
4. `docs/CO_SO_LY_THUYET.md`: the source of each rule and formula. A change of a rule or formula updates it

`specs/001` to `specs/009`, `specs/integration-*` and `archive/` describe the earlier product. They are history, not requirements.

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
$PY specs/012-theory-alignment/browser/journey.py /tmp/shots   # changes data: restore afterwards
```

Restart the web server after a change of Python code. Run `migrate` on the demo site after a change of a DocType, workspace or hook.

## Limits

- Use only the site `led-plan-demo.localhost`. Do not touch `lmd.localhost`, other sites or other worktrees.
- Do not push, merge or deploy without an instruction of the owner.
- Keep passwords, site configuration, `.thesis-inputs/` and the private runtime folder out of Git.
- Do not edit `archive/`.
