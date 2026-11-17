"""Read-only access to the frozen EXP-01 demonstration snapshot."""
import json
from pathlib import Path
import frappe
from led_planning.tools.exp01_integrated import OUT


@frappe.whitelist()
def comparison():
    frappe.only_for(['System Manager','Manufacturing Manager','Manufacturing User'])
    config=json.loads((OUT/'exp01_config.json').read_text())
    frappe.has_permission('Company',ptype='read',doc='LED Manufacturing Demo',throw=True)
    return {'config':config,'results':json.loads((OUT/'exp01_results.json').read_text())}


@frappe.whitelist()
def confirmation(seed, origin, scenario):
    """Return one frozen EXP-02 case and the corresponding paired summary."""
    frappe.only_for(['System Manager','Manufacturing Manager','Manufacturing User'])
    frappe.has_permission('Company',ptype='read',doc='LED Manufacturing Demo',throw=True)
    directory=OUT/'exp02'
    manifest=json.loads((directory/'manifest.json').read_text())
    seed=int(seed)
    if seed not in manifest['seeds'] or origin not in manifest['origins'] or scenario not in manifest['scenarios']:
        frappe.throw('Choose a seed, origin and scenario in the frozen protocol')
    replication=json.loads((directory/f'replication_{seed}.json').read_text())
    summary=json.loads((directory/'summary.json').read_text())
    audit=json.loads((directory/'independent_audit.json').read_text())
    return {'manifest':manifest,'summary':summary,'audit':audit,
            'case':replication['origins'][origin]['results'][scenario],
            'fallback_items':replication['origins'][origin]['ppc_fallback_items']}


@frappe.whitelist()
def stock_flow(seed, origin, scenario):
    """Read-only EXP-03 secondary analysis, selected frozen episode."""
    frappe.only_for(['System Manager','Manufacturing Manager','Manufacturing User'])
    frappe.has_permission('Company',ptype='read',doc='LED Manufacturing Demo',throw=True)
    directory=OUT/'exp03'; manifest=json.loads((directory/'manifest.json').read_text())
    seed=int(seed)
    if seed not in manifest['seeds'] or origin not in manifest['origins'] or scenario not in manifest['scenarios']:
        frappe.throw('Choose an episode from the frozen EXP-03 protocol')
    raw=json.loads((directory/'raw_episodes.json').read_text())
    case=[x for x in raw if x['seed']==seed and x['origin']==origin and x['scenario']==scenario]
    if len(case)!=3:frappe.throw('Frozen episode is incomplete')
    return {'manifest':manifest,'summary':json.loads((directory/'summary.json').read_text()),'case':case}
