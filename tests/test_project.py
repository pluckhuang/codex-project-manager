import json, subprocess, tempfile, sys, pathlib, os, unittest, re, yaml
P=pathlib.Path
skill=P(os.environ.get('TEST_SKILL','project-manager')).resolve()
class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.addCleanup(self.tmp.cleanup)
  self.root=P(self.tmp.name)/'示例 库存'
 def runScript(self, mode='new',apply=False,ok=True,objective='仓管员可核对库存'):
  cmd=[sys.executable,'-B',str(skill/'scripts/project.py'),mode,str(self.root),'--name','示例库存','--objective',objective]
  if apply:cmd+=['--apply']
  r=subprocess.run(cmd,text=True,capture_output=True)
  self.assertEqual(r.returncode==0,ok,r.stderr or r.stdout)
  if ok:return json.loads(r.stdout)
 def git(self,*args):
  return subprocess.check_output(['git','-C',str(self.root),*args],text=True)
 def test_preview_new(self):
  self.assertEqual(len(self.runScript()['planned']),4)
  self.assertFalse(self.root.exists())
 def test_repeat_and_resume(self):
  r=self.runScript(apply=True)
  self.assertEqual(len(r['created']),4)
  self.assertEqual(self.runScript(apply=True)['created'],[])
  (self.root/'docs/会话恢复.md').unlink()
  self.assertEqual(self.runScript(apply=True)['created'],['会话恢复.md'])
  self.assertIn('仓管员可核对库存',(self.root/'docs/项目总纲.md').read_text())
  self.assertFalse((self.root/'.git').exists())
 def test_modified_doc(self):
  self.runScript(apply=True)
  f=self.root/'docs/项目总纲.md'
  f.write_text('已有批准记录')
  self.runScript(apply=True,ok=False)
  self.assertEqual(f.read_text(),'已有批准记录')
 def test_existing_repo(self):
  self.root.mkdir()
  self.git('init','-q')
  (self.root/'docs').mkdir()
  f=self.root/'docs/R12验收矩阵.md'; f.write_text('first')
  self.git('add','.')
  self.git('-c','user.name=fixture','-c','user.email=role@example.invalid','-c','commit.gpgsign=false','-c','core.hooksPath=/dev/null','commit','-qm','fixture')
  f.write_text('work in progress')
  index=self.root/'.git/index'
  orig=(index.read_bytes(),self.git('rev-parse','HEAD'),f.read_bytes())
  report=self.runScript('adopt')
  self.assertEqual(report['documents']['acceptance'],['docs/R12验收矩阵.md'])
  self.assertEqual(report['git']['changes'],1)
  self.runScript('adopt',True,False)
  self.runScript('new',True,False)
  self.assertEqual(orig,(index.read_bytes(),self.git('rev-parse','HEAD'),f.read_bytes()))
 def test_redirects(self):
  self.root.mkdir()
  elsewhere=P(self.tmp.name)/'private';elsewhere.mkdir()
  (self.root/'docs').symlink_to(elsewhere)
  self.runScript(apply=True,ok=False)
  self.assertEqual(list(elsewhere.iterdir()),[])
 def test_no_nested(self):
  self.root.mkdir()
  self.git('init','-q')
  self.root=self.root/'sub'
  self.runScript('new',True,False)
  self.assertFalse(self.root.exists())
 def test_discovery(self):
  for f in skill.rglob('*.md'):
   for path in re.findall(r'\]\(([^)]*)\)',f.read_text()):self.assertTrue((f.parent/path).is_file(),path)
  meta=yaml.safe_load((skill/'agents/openai.yaml').read_text())
  self.assertIn('$project-manager',meta['interface']['default_prompt'])
  for f in skill.rglob('*'):
   if f.suffix in ('.md','.py','.js','.yaml'):
    t=f.read_text()
    self.assertNotRegex(t,r'/(?:Users|home)/[^/ ]+/')
    self.assertNotRegex(t,r'(?i)\b[a-f0-9]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b')

if __name__=='__main__':unittest.main(verbosity=2)
