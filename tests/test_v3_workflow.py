"""3.0审查问题的合成回归：覆盖可通过的完整台账及逐项拒绝路径，不操作真实App。"""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_workflow as fixtures
from test_workflow import base_state, item
from check_project import check
from input_checks import check_inputs
from report_progress import progress
from workflow_rules import REQUIRES, GATES, check_modules, check_source_map


class AuditRegressionTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowTests(); self.fx.setUp(); self.root = self.fx.root

    def tearDown(self):
        self.fx.tearDown()

    def approval(self, state, key, gates, targets=None):
        art = next(a for a in state['artifacts'] if a['id'] == 'scope')
        state['approvals'].append({'id': key, 'kind': 'gate', 'scope': 'Synthetic only',
            'user_quote': 'Synthetic fixture, not actual approval', 'at': '2000-01-01',
            'gates': gates, 'targets': targets or [], 'build_id': 'b1',
            'artifacts': [{'id': art['id'], 'sha256': art['sha256']}]})

    def prepared(self):
        state = base_state(); self.fx.fill_inputs(state); self.fx.confirm_scope(state); self.fx.fill_mapping(state)
        return state

    def full(self):
        s = self.prepared()
        art = self.fx.artifact(s, 'pkg', 'candidate.bin', b'Synthetic metadata only, not APK')
        device = self.fx.artifact(s, 'device', 'device-report.txt', b'Synthetic report only')
        device['kind'] = 'device_report'
        s['project']['test_application_id'] = 'dev.example.test'
        s['latest_build_id'] = 'b1'
        s['builds'] = [{'id': 'b1', 'artifact_id': 'pkg', 'platform': 'android', 'application_id': 'dev.example.test',
            'version': '1+1', 'environment': 'test', 'signing': 'debug', 'sdk_mode': 'disabled',
            'identity_verified': True, 'identity_evidence': 'device', 'installations': []}]
        page = s['inventory']['pages'][0]
        page.update(design='approved', integration='done', app_acceptance='approved', evidence=['device'])
        self.approval(s, 'design', [], [{'id':'P01','revision':1}]); s['approvals'][-1]['kind'] = 'design'
        self.approval(s, 'app', [], [{'id':'P01','revision':1}]); s['approvals'][-1]['kind'] = 'app'
        module = {'id': 'home', 'revision': 1, 'targets': ['P01'], 'gates': {}}
        s['modules'] = [module]
        for phase in GATES:
            key = 'home-' + phase
            self.approval(s, key, ['home:' + phase], [{'id':'home','revision':1}])
            module['gates'][phase] = {'status':'approved','approval_id':key}
        for env in ['emulator','device']:
            target = 'synthetic-' + env
            s['builds'][0]['installations'].append({'platform':'android','environment':env,'device_id':target,
                'application_id':'dev.example.test','version':'1+1','installed_sha256':art['sha256'],'evidence':'device'})
            s['validations'].append({'id':env,'platform':'android','environment':env,'device_id':target,
                'build_id':'b1','package_sha256':art['sha256'],'module_id':'home','module_revision':1,
                'targets':[{'id':'P01','revision':1}],'at':'2000-01-01','result':'passed','evidence':['device']})
        for stage in REQUIRES:
            key = 'stage-' + stage
            self.approval(s, key, [stage])
            s['stages'][stage].update(status='approved',scope='Synthetic '+stage,criteria=['Synthetic condition'],approval_id=key)
        self.approval(s, 'final', ['final'])
        s['regressions'] = [{'build_id':'b1','modules':['home'],'result':'passed','paths':['Synthetic launch→home→return'],
            'evidence':['device'],'approval_id':'final'}]
        (self.root/'PROJECT_HANDOFF.md').write_text('Synthetic')
        (self.root/'docs').mkdir(exist_ok=True); (self.root/'docs/DELIVERY.md').write_text('Synthetic')
        return s

    def test_complete_synthetic_metadata_passes_final(self):
        s=self.full(); result=check(s,self.root,final=True)
        self.assertTrue(result['ok'],result['errors'])

    def test_no_zip_is_always_rejected_no_generated_replacement(self):
        s=self.prepared(); s['inputs']['spec_zip']={}
        self.assertFalse(check(s,self.root,inputs=True)['ok'])

    def test_default_dependencies_and_removed_dependency_block_skipping(self):
        s=self.prepared(); s['stages']['assets'].update(scope='icons',criteria=['approved'])
        self.assertFalse(check(s,self.root,stage='assets')['ok'])
        s['stages']['assets']['requires']=[]
        self.assertFalse(check(s,self.root,stage='assets')['ok'])

    def test_module_gate_cannot_skip_preview(self):
        s=self.prepared(); s['modules']=[{'id':'home','revision':1,'targets':['P01'],'gates':{}}]
        self.assertTrue(check_modules(s,'home','icons'))
        self.assertFalse(check(s,self.root,module_id='home',module_gate='native')['ok'])

    def test_candidate_without_device_can_pass_but_final_cannot(self):
        s=self.full();s['validations']=[];s['builds'][0]['installations']=[]
        s['modules'][0]['gates']['module']={'status':'blocked','reason':'No device available'}
        result=check(s,self.root,delivery=True)
        self.assertTrue(result['ok'], result['errors'])
        self.assertFalse(check(s,self.root,final=True)['ok'])
        self.assertTrue(result['warnings'])

    def test_final_rejects_missing_design_or_user_acceptance(self):
        s=self.full(); s['inventory']['pages'][0]['design']='draft'
        self.assertFalse(check(s,self.root,final=True)['ok'])
        s=self.full(); s['inventory']['pages'][0]['app_acceptance']='pending'
        self.assertFalse(check(s,self.root,final=True)['ok'])

    def test_new_build_does_not_inherit_device_count(self):
        s=self.full();self.assertEqual(progress(s)['categories']['pages']['device_verified'],1)
        s['latest_build_id']='b2';s['builds'].append(dict(s['builds'][0],id='b2',installations=[]))
        self.assertEqual(progress(s)['categories']['pages']['device_verified'],0)
        self.assertEqual(progress(s)['categories']['pages']['app_approved'],0)

    def test_changed_module_revision_invalidates_verification(self):
        s=self.full();s['modules'][0]['revision']=2
        self.assertEqual(progress(s)['categories']['pages']['device_verified'],0)
        self.assertFalse(check(s,self.root,final=True)['ok'])

    def test_wrong_package_hash_or_missing_installation_does_not_count(self):
        s=self.full();s['validations'][1]['package_sha256']='wrong'
        self.assertEqual(progress(s)['categories']['pages']['device_verified'],0)
        s=self.full();s['builds'][0]['installations']=[]
        self.assertEqual(progress(s)['categories']['pages']['device_verified'],0)

    def test_source_mapping_catches_unclassified_file_and_unmapped_unit(self):
        s=self.prepared();s['source_review']['files'].pop()
        self.assertTrue(check_source_map(s,self.root))
        s=self.prepared();s['source_review']['units'][0]['target']=None
        self.assertTrue(check_source_map(s,self.root))

    def test_source_count_stays_when_inventory_item_is_missing(self):
        s=self.prepared();s['inventory']['pages']=[]
        p=progress(s)['categories']['pages']
        self.assertEqual(p['source_total'],1);self.assertEqual(p['inventory_total'],0)
        self.assertTrue(check_source_map(s,self.root))

    def test_null_input_returns_readable_error_not_exception(self):
        s=self.prepared();s['inputs']['spec_zip']=None
        self.assertTrue(check_inputs(s,self.root))
        self.assertFalse(check(s,self.root,inputs=True)['ok'])
        s['inputs']=None;self.assertTrue(check_inputs(s,self.root))

    def test_header_only_png_cannot_pass_inputs(self):
        import hashlib
        s=self.prepared();raw=b'\x89PNG\r\n\x1a\n';(self.root/'bad.png').write_bytes(raw)
        s['inputs']['reference_screenshots']=[{'path':'bad.png','role':'synthetic','sha256':hashlib.sha256(raw).hexdigest()}]
        self.assertTrue(check_inputs(s,self.root))

    def test_android_artifact_not_accepted_as_ios_delivery(self):
        s=self.full();s['project']['platform']='ios'
        self.assertFalse(check(s,self.root,delivery=True)['ok'])

    def test_final_requires_regression_for_current_build(self):
        s=self.full();s['regressions'][0]['build_id']='old'
        self.assertFalse(check(s,self.root,final=True)['ok'])

    def test_platform_both_requires_separate_delivery_manifests(self):
        s=self.full();s['project']['platform']='both'
        self.assertFalse(check(s,self.root,delivery=True)['ok'])

    def test_final_cli_wires_all_guards(self):
        import subprocess
        s=self.full();path=self.root/'state.json';path.write_text(json.dumps(s))
        command=[sys.executable,str(Path(__file__).resolve().parent.parent/'scripts/check_project.py'),str(path),'--root',str(self.root),'--final']
        good=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(good.returncode,0,good.stdout+good.stderr)
        s['validations']=[];path.write_text(json.dumps(s))
        bad=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(bad.returncode,1)
        self.assertFalse(json.loads(bad.stdout)['ok'])

    def test_null_input_cli_returns_structured_failure(self):
        import subprocess
        s=self.prepared();s['inputs']['spec_zip']=None;path=self.root/'state.json';path.write_text(json.dumps(s))
        result=subprocess.run([sys.executable,str(Path(__file__).resolve().parent.parent/'scripts/check_project.py'),str(path),'--root',str(self.root),'--inputs'],capture_output=True,text=True)
        self.assertEqual(result.returncode,1)
        self.assertNotIn('Traceback',result.stderr)
        self.assertIn('inputs.spec_zip',json.loads(result.stdout)['errors'][0])

    def test_preflight_discovery_does_not_claim_runtime_ready(self):
        from unittest.mock import patch
        from preflight import inspect
        with patch('preflight.shutil.which',return_value=None):
            result=inspect('ios',self.root/'empty-skills')
        self.assertIn('xcodebuild',result['missing_required_executables'])
        self.assertFalse(result['ready_to_build'])
        self.assertTrue(all(not x['runtime_verified'] for x in result['executables']))

    def test_init_cli_requires_explicit_platform(self):
        import subprocess
        result=subprocess.run([sys.executable,str(Path(__file__).resolve().parent.parent/'scripts/init_demo.py'),'--root',str(self.root/'new'),'--name','Synthetic'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/'new').exists())


if __name__=='__main__':unittest.main()
