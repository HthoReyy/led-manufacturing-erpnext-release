"""Business integrity negatives with explicit fixture-backed state; no site."""
import copy,json
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock,patch
from led_planning.services import release_control as ctl
from led_planning.services import release_sources as src

class Rejected(ValueError):pass

def reject(message,*args,**kw):raise Rejected(message)

class ReleaseControlTests(TestCase):
    def setUp(self):
        self.env=NS(session=NS(user='planner'),local=NS(),PermissionError=PermissionError,
            throw=reject,only_for=Mock(),has_permission=Mock(return_value=True),
            utils=NS(nowdate=lambda:'2026-12-16'),db=NS(get_value=Mock(return_value=NS(company='C',is_group=0,disabled=0))))
        p=patch.object(ctl,'frappe',self.env);p.start();self.addCleanup(p.stop)
        p=patch.object(ctl,'get_user_permissions',return_value={});p.start();self.addCleanup(p.stop)
    def runfixture(self):return NS(company='C',name='RUN',mode='ERPNext',status='Calculated',is_invalid=0,
        as_of_date='2026-12-16',input_json='{}',snapshot_json='{"warehouses":["W"]}',
        check_permission=Mock())
    def test_material_digest_does_not_change_with_source_row_order(self):
        a={'stocks':[{'item':'B','qty':'2'},{'item':'A','qty':'1'}],'boms':{'FG':['A','B']}}
        b={'boms':{'FG':['B','A']},'stocks':copy.deepcopy(list(reversed(a['stocks'])))}
        self.assertEqual(ctl.material_digest(a),ctl.material_digest(b))
        b['stocks'][0]['qty']='3';self.assertNotEqual(ctl.material_digest(a),ctl.material_digest(b))
    def test_each_relevant_material_category_changes_proof(self):
        original={'demand':'10','stock':'1','bom':'BOM1','supply':'2','reservation':'0','coverage':'0','uom':'Nos'}
        for key in original:
            changed={**original,key:'changed'}
            with self.subTest(key=key):self.assertNotEqual(ctl.material_digest(original),ctl.material_digest(changed))
    def test_obligation_ignores_index_but_separates_company_warehouse_date_demand(self):
        rec={'action':'Purchase','item':'RM','date':'2027-01-01','release_date':'2026-12-20','demand_id':'D','index':0}
        key=ctl.obligation_key('C',rec,'W')
        self.assertEqual(key,ctl.obligation_key('C',{**rec,'index':99},'W'))
        for candidate in [ctl.obligation_key('Other',rec,'W'),ctl.obligation_key('C',rec,'Other'),
                          ctl.obligation_key('C',{**rec,'date':'2027-01-02'},'W'),ctl.obligation_key('C',{**rec,'demand_id':'Other'},'W')]:self.assertNotEqual(key,candidate)
    def test_unsupported_generic_and_historical_dates_rejected(self):
        run=self.runfixture()
        with self.assertRaisesRegex(Rejected,'what-if'):ctl.supported(run,{'warehouses':['W']})
        run.input_json='{"mts":{}}'
        with self.assertRaises(Rejected):ctl.supported(run,{'mts':{'items':[]}})
        run.as_of_date='2026-12-15';run.input_json='{"mts":{"items":["FG"]}}'
        with self.assertRaisesRegex(Rejected,'date changed'):ctl.supported(run,{'mts':{'items':[1]}})
    def test_run_company_warehouse_and_target_permissions_are_not_bypassed(self):
        run=self.runfixture()
        for denied in ('Company','Warehouse','Material Request'):
            def permission(kind,**kw):
                if kind==denied:raise PermissionError('denied')
                return True
            self.env.has_permission=Mock(side_effect=permission)
            with self.subTest(denied=denied),self.assertRaises(PermissionError):ctl.authorize(run,creating=True)
        run.check_permission.assert_called_with('write')
    def test_role_denial_happens_before_source_lookup(self):
        self.env.only_for.side_effect=PermissionError('role denied')
        with self.assertRaises(PermissionError):ctl.authorize(self.runfixture(),reviewer=True)
        self.env.db.get_value.assert_not_called()
    def test_restricted_user_scope_is_denied_not_partially_aggregated(self):
        with patch.object(ctl,'get_user_permissions',return_value={'Warehouse':[{'doc':'W'}]}),self.assertRaises(Rejected):
            ctl.authorize(self.runfixture())
    def test_foreign_group_disabled_and_duplicate_warehouses_rejected(self):
        run=self.runfixture()
        for wh in (NS(company='Other',is_group=0,disabled=0),NS(company='C',is_group=1,disabled=0),NS(company='C',is_group=0,disabled=1)):
            self.env.db.get_value.return_value=wh
            with self.assertRaises(Rejected):ctl.authorize(run)
        run.snapshot_json='{"warehouses":["W","W"]}'
        with self.assertRaises(Rejected):ctl.authorize(run)
    def test_control_record_write_requires_server_intent_and_live_proof(self):
        doc=NS(company='C',revision=1,state='Active',active_run='RUN',decision_digest='d',activated_by='u',activated_at='now',history_json='[]',issued_manifest_json='[]')
        with self.assertRaises(Rejected):ctl.validate_control(doc)
        with ctl.write_intent(doc),patch.object(src,'current',return_value=None),self.assertRaises(Rejected):ctl.validate_control(doc)
        with ctl.write_intent(doc),patch.object(src,'current',return_value=object()):ctl.validate_control(doc)
        doc.state='Inactive';doc.revision=-1
        with ctl.write_intent(doc),patch.object(src,'current',return_value=object()),self.assertRaises(Rejected):ctl.validate_control(doc)
    def test_inactive_wrong_run_and_stale_revision_have_no_authority(self):
        run=self.runfixture()
        for d,rev in [(NS(state='Inactive',active_run=None,revision=0),0),(NS(state='Active',active_run='Other',revision=1),1),(NS(state='Active',active_run='RUN',revision=2),1)]:
            with patch.object(ctl,'_domain',return_value=d),self.assertRaises(Rejected):ctl._active(run,rev)
    def test_index_validation_rejects_bool_duplicates_negative_and_oversize(self):
        for indexes in ([True],[0,0],[-1],list(range(51)),[],None):
            with self.subTest(indexes=indexes),self.assertRaises(Rejected):ctl._indexes(indexes)
        self.assertEqual(ctl._indexes([2,0]),[0,2])
    def test_terminal_purchase_requires_both_conversion_and_receipt_completion(self):
        claim=NS(name='CL',company='C',native_name='MR',covered_qty=10,action='Purchase')
        self.env.get_doc=Mock(return_value=claim)
        self.env.get_all=Mock(return_value=[])
        domain=NS(company='C',issued_manifest_json=json.dumps([{'material_request':'MR','material_request_item':'MRI','claim':'CL','stock_qty':'10'}]))
        for trace in ({'unconverted':'1','outstanding':'0','orders':[]},{'unconverted':'0','outstanding':'1','orders':[]}, {'unconverted':'0','outstanding':'0','orders':[{'outstanding':'1'}]}):
            with patch('led_planning.adapters.purchase_lineage.reconcile_purchase_request',return_value=trace),self.assertRaisesRegex(Rejected,'remains open'):ctl._terminal(domain,{})
        with patch('led_planning.adapters.purchase_lineage.reconcile_purchase_request',return_value={'unconverted':'0','outstanding':'0','orders':[]}),self.assertRaises(Rejected):ctl._terminal(domain,{})
        with patch('led_planning.adapters.purchase_lineage.reconcile_purchase_request',return_value={'unconverted':'0','outstanding':'0','orders':[],'request_item':'MRI','claim':'CL'}):self.assertEqual(len(ctl._terminal(domain,{})),1)
    def test_terminal_hidden_request_is_rejected_before_claim_read(self):
        domain=NS(company='C',issued_manifest_json='[{"material_request":"Secret","claim":"CL","stock_qty":"10"}]')
        self.env.get_doc=Mock();self.env.has_permission.side_effect=PermissionError('hidden')
        with self.assertRaises(PermissionError):ctl._terminal(domain,{})
        self.env.get_doc.assert_not_called()
    def test_retry_hidden_target_never_reads_claim_or_returns_identity(self):
        run=self.runfixture();run.review_json='{"0":{"draft":"Secret"}}';run.result_json='{"recommendations":[{"item":"RM"}]}'
        self.env.get_all=Mock();self.env.has_permission.side_effect=PermissionError('hidden')
        with self.assertRaises(PermissionError):ctl._inspect(run,[0],None)
        self.env.get_all.assert_not_called()
    def test_retry_changed_native_child_is_passed_to_liveness_verifier(self):
        rec={'item':'RM','action':'Purchase','demand_id':'D','date':'2027-01-01','qty':'10'}
        run=self.runfixture();run.review_json='{"0":{"draft":"MR","status":"Approved"}}';run.result_json=json.dumps({'recommendations':[rec]})
        claim=NS(name='CL',company='C',item_code='RM',action='Purchase',demand_id='D',requirement_date='2027-01-01',covered_qty=10,warehouse='W',native_name='MR')
        domain=NS(issued_manifest_json='[{"claim":"CL","material_request":"MR","material_request_item":"MRI-original"}]',history_json='[]')
        self.env.get_all=Mock(return_value=['CL']);self.env.get_doc=lambda kind,name:claim if kind=='LED Replenishment Claim' else domain
        self.env.db.table_exists=lambda dt:True;self.env.db.exists=lambda *a:True
        with patch('led_planning.services.replenishment._native_is_live',side_effect=Rejected('child changed')) as live,self.assertRaisesRegex(Rejected,'child changed'):ctl._inspect(run,[0],'W')
        live.assert_called_once_with(claim,expected_child='MRI-original')
    def test_authority_reads_deny_hidden_history_and_writes(self):
        doc=NS(company='C',active_run='RUN',issued_manifest_json='[]',history_json='[{"run":"Historic","previous_issued":[{"material_request":"Hidden"}]}]')
        self.env.has_permission.side_effect=lambda dt,*a,**kw:not (dt=='Material Request' and kw.get('doc')=='Hidden')
        self.assertFalse(ctl.has_permission(doc));self.assertFalse(ctl.has_permission(doc,ptype='write'))
    def test_public_release_apis_enforce_permission_denial(self):
        from led_planning import api
        self.env.has_permission.side_effect = PermissionError('Company hidden')
        with self.assertRaises(PermissionError): api.get_release_status('C')
        self.env.get_doc = Mock(return_value=self.runfixture())
        self.env.only_for.side_effect = PermissionError('Reviewer denied')
        with patch.object(src, 'boundary') as boundary, self.assertRaises(PermissionError):
            api.activate_operational_release('RUN', 0)
        boundary.assert_not_called()

    def test_bound_retry_requires_matching_original_manifest_and_claim_permission(self):
        rec = dict(item='RM', action='Purchase', demand_id='D', date='2027-01-01', qty='10')
        run = self.runfixture()
        key = ctl.obligation_key('C', rec, 'W')
        run.review_json = json.dumps({'0': dict(draft='MR', status='Approved', release_revision=1,
                                                decision_digest='digest', obligation_key=key)})
        run.result_json = json.dumps({'recommendations': [rec]})
        claim = NS(name='CL', company='C', item_code='RM', action='Purchase', demand_id='D',
                   requirement_date=rec['date'], covered_qty=10, warehouse='W', native_name='MR')
        entry = dict(claim='CL', material_request='MR', material_request_item='MRI',
                     recommendation_index=0, obligation_key=key, stock_qty='10', stock_uom='Nos')
        domain = NS(active_run='RUN', revision=1, decision_digest='digest', history_json='[]')
        self.env.get_all = Mock(return_value=['CL'])
        self.env.get_doc = lambda kind, name: claim if kind == 'LED Replenishment Claim' else domain
        self.env.db.table_exists = lambda dt: True
        self.env.db.exists = lambda *a: True
        self.env.db.get_value = Mock(return_value='Nos')
        with patch('led_planning.services.replenishment._native_is_live') as live:
            for entries in ([], [dict(entry, claim='other')], [entry, entry],
                            [dict(entry, obligation_key='wrong')], [dict(entry, stock_qty='20')]):
                domain.issued_manifest_json = json.dumps(entries)
                with self.subTest(entries=entries), self.assertRaises(Rejected):
                    ctl._inspect(run, [0], 'W')
            domain.issued_manifest_json = json.dumps([entry])
            def permission(dt, **kwargs):
                if dt == 'LED Replenishment Claim':
                    raise PermissionError('hidden claim')
                return True
            self.env.has_permission.side_effect = permission
            with self.assertRaises(PermissionError):
                ctl._inspect(run, [0], 'W')
            live.assert_not_called()

    def test_retry_rejects_second_owner_even_when_native_name_differs(self):
        run = self.runfixture()
        run.review_json = json.dumps({'0': {'draft': 'MR1', 'status': 'Approved'}})
        run.result_json = json.dumps({'recommendations': [{'item': 'RM'}]})
        claims = [dict(name=name, source_run=run.name, recommendation_index=0,
                       state='Active', native_name=mr) for name, mr in [('C1','MR1'), ('C2','MR2')]]

        def matching(kind, *, filters, pluck, **kwargs):
            return [row[pluck] for row in claims if all(row[k] == v for k,v in filters.items())]

        self.env.get_all = matching
        with self.assertRaisesRegex(Rejected, 'ownership is ambiguous'):
            ctl._inspect(run, [0], 'W')
        self.assertEqual(self.env.has_permission.call_count, 1)
