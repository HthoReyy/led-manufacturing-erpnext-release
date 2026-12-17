"""Coarse scenario containment; site-free backend and actual form-script checks."""
import copy
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from led_planning import api
from led_planning.led_planning.doctype.led_production_scenario import led_production_scenario as scenario


class Blocked(ValueError):
    pass


def reject(message, *args, **kwargs):
    raise Blocked(message)


class ScenarioContainmentTests(unittest.TestCase):
    def fake_frappe(self):
        return SimpleNamespace(throw=reject, _=lambda value: value)

    def document(self, **changes):
        values = dict(name="OLD-SCENARIO", status="Draft", company="C", from_date="2026-12-01",
                      to_date="2026-12-31", baseline_mrp_run=None,
                      baseline_json=' {"work_orders": []} ',
                      input_json=' {"emergency_supply":{"RM":"10"}} ',
                      result_json=' {"late_quantity":"2", "material_shortage":"0"} ')
        values.update(changes)
        doc = SimpleNamespace(**values, check_permission=Mock(), save=Mock(), is_new=lambda: False)
        return doc

    def test_controller_rejects_before_read_simulation_save_or_mutation(self):
        for inputs in ('{"emergency_supply":{"RM":"10"}}', '{"capacity_factor":2}', '{}'):
            with self.subTest(inputs=inputs):
                doc = self.document(input_json=inputs)
                before = {key: getattr(doc, key) for key in ("baseline_json", "input_json", "result_json", "status")}
                with patch.object(scenario, "frappe", self.fake_frappe()), \
                     patch.object(scenario, "production_control", create=True) as reader, \
                     patch.object(scenario, "simulate", create=True) as simulate:
                    with self.assertRaisesRegex(Blocked, "unsupported"):
                        scenario.LEDProductionScenario.calculate(doc)
                doc.check_permission.assert_called_once_with("write")
                doc.save.assert_not_called()
                reader.assert_not_called()
                simulate.assert_not_called()
                self.assertEqual(before, {key: getattr(doc, key) for key in before})

    def test_controller_denies_missing_write_without_disclosing_model_state(self):
        doc = self.document()
        doc.check_permission.side_effect = PermissionError("denied")
        with self.assertRaises(PermissionError):
            scenario.LEDProductionScenario.calculate(doc)
        doc.save.assert_not_called()

    def test_public_api_rejects_without_dispatching_calculate_or_saving(self):
        doc = self.document(calculate=Mock())
        fake = SimpleNamespace(get_doc=Mock(return_value=doc))
        with patch.object(api, "frappe", fake), patch.object(scenario, "frappe", self.fake_frappe()):
            with self.assertRaisesRegex(Blocked, "unsupported"):
                api.calculate_scenario(doc.name)
        fake.get_doc.assert_called_once_with("LED Production Scenario", doc.name)
        doc.check_permission.assert_called_once_with("write")
        doc.calculate.assert_not_called()
        doc.save.assert_not_called()

    def test_public_api_retains_target_permission_check(self):
        doc = self.document(calculate=Mock())
        doc.check_permission.side_effect = PermissionError("denied")
        with patch.object(api, "frappe", SimpleNamespace(get_doc=lambda *args: doc)):
            with self.assertRaises(PermissionError):
                api.calculate_scenario(doc.name)
        doc.calculate.assert_not_called()

    def test_saved_history_cannot_be_rewritten(self):
        for field in ("input_json", "baseline_json", "result_json"):
            with self.subTest(field=field):
                original = {"input_json": ' {"a":1} ', "baseline_json": ' {"b":2} ',
                            "result_json": ' {"late_quantity":"2"} '}
                changed = dict(original, **{field: original[field] + " "})
                doc = SimpleNamespace(is_new=lambda: False, get_doc_before_save=lambda: original,
                                      get=lambda key: changed.get(key))
                with patch.object(scenario, "frappe", self.fake_frappe()):
                    with self.assertRaisesRegex(Blocked, "Historical scenario"):
                        scenario.LEDProductionScenario.validate(doc)
                self.assertEqual(changed[field], original[field] + " ")

    def test_unchanged_history_is_readable_without_parse_or_recalculation(self):
        original = {"input_json": ' {"opaque":"é"} ', "baseline_json": "old noncanonical bytes",
                    "result_json": ' {"late_quantity":"2"} '}
        before = copy.deepcopy(original)
        doc = SimpleNamespace(is_new=lambda: False, get_doc_before_save=lambda: original,
                              get=lambda key: original.get(key))
        with patch.object(scenario, "frappe", self.fake_frappe()):
            scenario.LEDProductionScenario.validate(doc)
        self.assertEqual(original, before)

    def test_form_does_not_publish_legacy_metrics_or_offer_coarse_calculation(self):
        source = Path(scenario.__file__).with_suffix(".js")
        script = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
for(const allowed of [false,true]){
 let refresh;const buttons=new Map(),intros=[],routes=[];
 const original={name:'OLD',status:'Calculated',input_json:' {"x":1} ',result_json:' {"late_quantity":"2","material_shortage":"0"} '};
 const doc=JSON.parse(JSON.stringify(original));
 const frm={doc,is_new:()=>false,has_perm:()=>true,
  set_intro:(text)=>{intros.push(text);},set_df_property:()=>{},
  add_custom_button:(label,fn)=>buttons.set(label,fn),remove_custom_button:(label)=>buttons.delete(label),
  call:()=>{throw Error('unexpected calculation');},
  dashboard:{add_comment:()=>{throw Error('legacy operational KPI exposed');}}
 };
 const frappe={ui:{form:{on:(_doctype,handlers)=>{refresh=handlers.refresh;}}},
   boot:{page_info:allowed?{'production-control':{}}:{}},set_route:(...args)=>routes.push(args)};
 const context={frappe,__:x=>x};vm.createContext(context);
 vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),context);
 for(let i=0;i<3;i++)refresh(frm);
 assert.deepStrictEqual(doc,original);assert(!buttons.has('Calculate non-posting scenario'));
 assert(intros.every(t=>t.includes('Historical overlay')&&t.includes('unsupported')));
 assert.strictEqual(buttons.size,allowed?1:0);
 if(allowed){buttons.get('Production Control')();assert.strictEqual(routes.length,1);assert.strictEqual(routes[0][0],'production-control');}
}
'''
        result = subprocess.run(["node", "-e", script, str(source)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
