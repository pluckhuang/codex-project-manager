import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
skill = Path(os.environ.get("TEST_SKILL", "project-manager")).resolve()
sys.path.insert(0,str(skill/'scripts'))
import intake

class Intake(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"半途"
        self.root.mkdir()
    def write(self,*names):
        for name in names:
            f=self.root/name
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_text("DO_NOT_COPY\n")
    def call(self,*args,fail=False):
        r=subprocess.run([sys.executable,"-B",str(skill/'scripts/project.py'),args[0],str(self.root),'--name','试验|半途',*args[1:]],capture_output=True,text=True)
        self.assertEqual(r.returncode==0,not fail,r.stderr)
        self.assertNotIn('DO_NOT_COPY',r.stdout)
        return r.stdout
    def test_five_areas(self):
        paths={'product':'docs/v3/PRD.md','design':'design/login.fig','engineering':'apps/web/src/app.tsx','testing':'tests/test_login.py','delivery':'.github/workflows/release.yaml'}
        self.write(*paths.values())
        repo=json.loads(self.call('adopt'))
        for tag,path in paths.items():
            self.assertIn(path,repo['inventory']['areas'][tag]['paths'])
        self.assertEqual(repo['created'],[])
    def test_no_docs_backend(self):
        self.write('api/service.go','api/schema.sql')
        inv=json.loads(self.call('adopt'))
        self.assertEqual(inv['documents'],{})
        self.assertEqual(inv['inventory']['areas']['engineering']['count'],2)
        self.assertEqual(inv['inventory']['areas']['product']['count'],0)
        self.assertIsNone(inv['git'])
    def test_node_modules_as_source(self):
        self.write('src/stock.mjs', 'src/api.cjs', 'src/old.cts', 'src/check.mts', 'tests/stock.test.mjs')
        inv=json.loads(self.call('adopt'))['inventory']['areas']
        self.assertEqual(inv['engineering']['count'],4)
        self.assertEqual(inv['testing']['paths'],['tests/stock.test.mjs'])
    def test_prototype_only(self):
        self.write('原型/首页.html','v2.sketch','界面.xd')
        inv=json.loads(self.call('adopt'))['inventory']['areas']
        self.assertEqual(inv['design']['count'],3)
        self.assertEqual(inv['engineering']['count'],0)
        self.assertEqual(inv['delivery']['count'],0)
    def test_live(self):
        self.write('Dockerfile','deploy/dev.yaml','deploy/prod.yaml')
        before=list(self.root.rglob('*'))
        self.assertEqual(json.loads(self.call('live'))['inventory']['areas']['delivery']['count'],3)
        self.assertIn('未访问线上系统',self.call('live','--format','markdown'))
        self.call('live','--apply',fail=True)
        self.assertEqual(before,list(self.root.rglob('*')))
    def test_report_escape(self):
        self.write('design/<test>|[x].fig')
        report=self.call('adopt','--format','markdown')
        self.assertNotIn('<test>',report)
        self.assertNotIn('试验|半途',report)
        self.assertIn('待核实',report)
    def test_hidden_nested_link_and_secret(self):
        self.write('secrets/deploy.py','.env','docs/secret-产品需求.md','private/app.py','node_modules/index.ts','another/.git/config','another/src/a.py')
        f=self.root.parent/'outside';f.mkdir()
        (f/'confidential.ts').write_text('private')
        (self.root/'public').symlink_to(f)
        (self.root/'ref.ts').symlink_to(f/'confidential.ts')
        data=self.call('adopt')
        self.assertNotIn('secret-产品需求',data)
        x=json.loads(data)['inventory']
        self.assertEqual(x['scan']['nested'],1)
        self.assertEqual(sum(a['count'] for a in x['areas'].values()),0)
    def test_omit_nested_document_repo(self):
        self.write('docs/.git/config','docs/项目总纲.md','docs/project-management/验收矩阵.md')
        r=json.loads(self.call('adopt'))
        self.assertEqual(r['documents'],{})
        self.assertEqual(r['inventory']['scan']['nested'],1)
    def test_only_static_pipeline_evidence(self):
        self.write('.gitlab-ci.yml','ops/rollback.sh','checks/results.xml')
        result=json.loads(self.call('live'))
        self.assertEqual(result['inventory']['areas']['delivery']['count'],2)
        self.assertEqual(result['inventory']['areas']['testing']['count'],1)
        self.assertNotIn('deployed',result)
    def test_limits(self):
        self.write(*[f'src/{i}.ts' for i in range(17)],'a/b/c/d/e/f/g/h/test.py')
        x=intake.inventory(self.root)
        self.assertEqual(len(x['areas']['engineering']['paths']),8)
        self.assertEqual(x['areas']['engineering']['count'],17)
        self.assertTrue(x['scan']['depth_limit'])
        self.assertTrue(intake.inventory(self.root,max_entries=5)['scan']['truncated'])
    def test_test_code_is_not_evidence_of_implementation(self):
        self.write('tests/spec.js','pkg/stock_test.go','qa/result.json')
        a=intake.inventory(self.root)['areas']
        self.assertEqual(a['testing']['count'],3)
        self.assertEqual(a['engineering']['count'],0)
    def test_new_keeps_legacy_contract(self):
        a=json.loads(self.call('new','--objective','保留原版'))
        self.assertEqual(len(a['planned']),4)
        self.assertNotIn('inventory',a)
        self.assertFalse(list(self.root.iterdir()))

if __name__=='__main__':unittest.main(verbosity=2)
