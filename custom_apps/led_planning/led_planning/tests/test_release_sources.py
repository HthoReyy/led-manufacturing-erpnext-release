"""Site-free admission decisions. These mocks do not prove database locking."""
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock, patch
from led_planning.services import release_sources as src

class SourceAdmissionTests(TestCase):
    def test_tuple_hook_keys_are_stable_but_handler_order_is_material(self):
        hooks={'doc_events':{('A','B'):{'validate':['first','second']},'*':['wildcard']}}
        original=src.digest(src.hook_payload(hooks))
        same={'doc_events':{'*':['wildcard'],('A','B'):{'validate':['first','second']}}}
        self.assertEqual(original,src.digest(src.hook_payload(same)))
        same['doc_events'][('A','B')]['validate'].reverse()
        self.assertNotEqual(original,src.digest(src.hook_payload(same)))
    def setUp(self):
        self.env=NS(conf={},local=NS(site='unit.invalid',document_cache={'old':1}))
        p=patch.object(src,'frappe',self.env);p.start();self.addCleanup(p.stop)
    def writer(self,**kw):
        db=NS(transaction_writes=0,rollback=Mock(),value_cache={'old':1},sql=Mock())
        for name in ('before_commit','after_commit','before_rollback','after_rollback'):
            setattr(db,name,NS(_functions=[]))
        for k,v in kw.items():setattr(db,k,v)
        return db
    def test_profile_off_even_when_clientlike_proof_config_present(self):
        self.env.conf={'led_release_profile':{'proved':True,'site':'unit.invalid'}}
        with self.assertRaises(src.ReleaseUnavailable):src.profile()
    def test_enabled_boolean_alone_does_not_establish_attestation(self):
        self.env.conf={'led_release_enabled':True}
        with self.assertRaises(src.ReleaseUnavailable):src.profile()
    def test_attestation_is_bound_to_source_and_site(self):
        conf={'site':'foreign.invalid','profile':src.PROFILE,'manifest_digest':'manifest',
              'source_digest':'code','runtime_digest':'native-hooks','schema_digest':'schema','proof_reference':'evidence'}
        self.env.conf={'led_release_enabled':True,'led_release_profile':conf}
        with patch.object(src,'manifest_digest',return_value='manifest'),patch.object(src,'source_digest',return_value='code'),patch.object(src,'runtime_digest',return_value='native-hooks'):
            with self.assertRaises(src.ReleaseUnavailable):src.profile()
            conf['site']='unit.invalid';conf['source_digest']='old-code'
            with self.assertRaises(src.ReleaseUnavailable):src.profile()
            conf['source_digest']='code';self.assertEqual(src.profile(),conf)
            conf['runtime_digest']='old-native-core'
            with self.assertRaises(src.ReleaseUnavailable):src.profile()
    def test_dirty_writer_is_never_rolled_back_by_admission(self):
        db=self.writer(transaction_writes=1)
        with self.assertRaises(src.ReleaseUnavailable):src._clean_writer(db)
        db.rollback.assert_not_called()
    def test_queued_callbacks_are_never_discarded(self):
        for name in ('before_commit','after_commit','before_rollback','after_rollback'):
            db=self.writer();getattr(db,name)._functions.append(lambda:None)
            with self.subTest(name=name),self.assertRaises(src.ReleaseUnavailable):src._clean_writer(db)
            db.rollback.assert_not_called()
    def test_existing_held_lock_is_not_silently_released(self):
        db=self.writer();self.env.local.led_replenishment_locks={'owner-lock'}
        with self.assertRaises(src.ReleaseUnavailable):src._clean_writer(db)
        db.rollback.assert_not_called();self.assertEqual(self.env.local.led_replenishment_locks,{'owner-lock'})
    def test_clean_preflight_view_is_reset_and_value_cache_cleared(self):
        db=self.writer();src._clean_writer(db)
        db.rollback.assert_called_once();self.assertEqual(db.value_cache,{})
        self.assertEqual(self.env.local.document_cache,{})
    def test_creating_requires_original_writer_and_nonreader_context(self):
        with self.assertRaises(src.ReleaseUnavailable):src.require_creation()
        writer=object();proof=NS(writer=writer,reader_open=False)
        token=src._current.set(proof);self.addCleanup(src._current.reset,token)
        self.env.local.db=object()
        with self.assertRaises(src.ReleaseUnavailable):src.require_creation()
        self.env.local.db=writer;proof.reader_open=True
        with self.assertRaises(src.ReleaseUnavailable):src.require_creation()
        proof.reader_open=False;self.assertIs(src.require_creation(),proof)
    def test_nested_boundary_rejects_before_profile_or_transaction(self):
        token=src._current.set(object());self.addCleanup(src._current.reset,token)
        with patch.object(src,'profile') as p,self.assertRaises(src.ReleaseUnavailable):
            with src.boundary('C'):pass
        p.assert_not_called()
    def fencedb(self,rows=0,engine='InnoDB',isolation='REPEATABLE-READ'):
        calls=[]
        def sql(query,args=None):
            calls.append((query,args))
            if '@@tx_isolation' in query:return [(isolation,'10.11-MariaDB')]
            if 'information_schema.TABLES' in query:return [(engine,)] if engine else []
            return [('row',)]*rows
        return NS(sql=sql),calls
    def test_row_cap_plus_one_never_counts_as_complete_fence(self):
        db,calls=self.fencedb(rows=3)
        with patch.object(src,'TABLES',('tabItem',)),patch.object(src,'ROW_CAP',2),self.assertRaises(src.ReleaseUnavailable):
            src.fence(src.Proof('C',db))
        self.assertEqual(sum('FOR UPDATE' in q for q,a in calls),1)
    def test_total_cap_and_unknown_engine_fail_closed(self):
        db,_=self.fencedb(rows=2)
        with patch.object(src,'TABLES',('tabItem',)),patch.object(src,'TOTAL_CAP',3),self.assertRaises(src.ReleaseUnavailable):
            src.fence(src.Proof('C',db))
        for engine in (None,'MyISAM'):
            db,calls=self.fencedb(engine=engine)
            with patch.object(src,'TABLES',('tabItem',)),self.assertRaises(src.ReleaseUnavailable):src.fence(src.Proof('C',db))
            self.assertFalse(any('FOR UPDATE' in q for q,a in calls))
    def test_read_committed_is_not_substituted_for_range_proof(self):
        db,_=self.fencedb(isolation='READ-COMMITTED')
        with self.assertRaises(src.ReleaseUnavailable):src.fence(src.Proof('C',db))
    def test_exhausted_aggregate_budget_never_starts_another_source_scan(self):
        db,calls=self.fencedb()
        proof=src.Proof('C',db);proof.metrics['hold_started']=0
        with patch.object(src.time,'monotonic',return_value=15),self.assertRaises(src.ReleaseUnavailable):
            src.fence(proof)
        self.assertFalse(any('FOR UPDATE' in query for query,args in calls))
    def test_singles_has_distinct_existing_secondary_index_query(self):
        db,calls=self.fencedb(rows=0);proof=src.Proof('C',db)
        with patch.object(src,'TABLES',('tabItem',)):src.fence(proof)
        regular=[q for q,a in calls if 'FROM `tabItem`' in q][0]
        singles=[q for q,a in calls if 'FROM `tabSingles`' in q][0]
        self.assertIn('FORCE INDEX(PRIMARY)',regular)
        self.assertIn(src.SINGLES_INDEX,singles);self.assertNotIn('SELECT name',singles)
        self.assertEqual(proof.metrics['rows_scanned'],0)
    def test_reader_failure_restores_writer_without_commit(self):
        writer=self.writer();reader=NS(begin=Mock(),close=Mock(),commit=Mock())
        self.env.local.db=writer
        def connect(**kwargs):self.env.local.db=reader
        self.env.connect=connect;proof=src.Proof('C',writer)
        with self.assertRaisesRegex(ValueError,'failure'):
            with src.fresh_reader(proof):
                self.assertIs(self.env.local.db,reader);raise ValueError('failure')
        self.assertIs(self.env.local.db,writer);reader.close.assert_called_once()
        reader.commit.assert_not_called();self.assertFalse(proof.reader_open)
    def test_lock_cleanup_is_idempotent_and_measures_hold_separately(self):
        writer=self.writer();proof=src.Proof('C',writer,metrics={'hold_started':10},held=['first','last'])
        with patch.object(src.time,'monotonic',return_value=12):proof.release();proof.release()
        self.assertEqual(proof.metrics['lock_hold_seconds'],2)
        self.assertEqual([c.args[1] for c in writer.sql.call_args_list],['last','first'])
    def test_all_native_creators_reject_without_private_creation_context(self):
        from led_planning.led_planning.doctype.led_mrp_run.led_mrp_run import LEDMRPRun
        from led_planning.services import mts_delta, replenishment
        creators = (
            lambda: LEDMRPRun._create_material_drafts(None, None, None, None),
            lambda: LEDMRPRun._store_recommendation_draft(None, None, None, None, None),
            lambda: mts_delta.create_draft(None, None, None, None, None, None),
            lambda: replenishment.claim_existing_or_create(None, None, None, None),
        )
        for create in creators:
            with self.subTest(create=create), self.assertRaises(src.ReleaseUnavailable):
                create()

    def test_order_visibility_requires_exact_actor_company_reader_and_live_fenced_writer(self):
        self.env.session = NS(user="planner")
        writer = self.writer()
        proof = src.Proof("C", writer, reader=object(), reader_used=True, reader_open=True)
        self.env.local.db = proof.reader
        self.assertIsNone(src.order_visibility("C", "planner"))
        token = src._current.set(proof)
        self.addCleanup(src._current.reset, token)
        seen = src.order_visibility("C", "planner")
        seen["SO"] = True
        proof.reader_open = False
        self.env.local.db = writer
        self.assertIsNone(src.order_visibility("C", "planner"))
        proof.prepared["verified_actor"] = "planner"
        self.assertIn("SO", src.order_visibility("C", None))
        self.assertIsNone(src.order_visibility("D", None))
        self.assertIsNone(src.order_visibility("C", "other"))
        self.env.session.user = "other"
        self.assertIsNone(src.order_visibility("C", None))
        self.env.session.user = "planner"
        self.env.local.db = object()
        self.assertIsNone(src.order_visibility("C", None))
        self.env.local.db = writer
        proof.cleanups_done = True
        self.assertIsNone(src.order_visibility("C", None))

    def test_certificate_and_permission_dependencies_are_in_fence(self):
        from pathlib import Path
        import json
        manifest = Path(__file__).resolve().parents[4] / 'specs/003-planning-integrity-execution-readiness/contracts/source-manifest.json'
        self.assertTrue({'tabSales Invoice Item', 'tabGL Entry', 'tabUser Role Profile',
                         'tabCompany Restriction', 'tabItem Reorder'}.issubset(src.TABLES))
        self.assertEqual(json.loads(manifest.read_text())['regular_name_tables'], list(src.TABLES))
