"""V5 regressions. Only temporary roots, mock receipts and local temporary Git repositories."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

skill=Path(os.environ.get("TEST_SKILL","project-manager")).resolve()
sys.path.insert(0,str(skill/"scripts"))
import defect
from health import review_facts
from intake import classify,asset_type
from registry import execute
from start import plan


class TestRecords(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path("examples/verified.json").read_text())
        self.r=self.data["rounds"][0]

    def reject(self):
        step=self.r
        step["approval"].update(decision="reject",reason="原验收条件还要求刷新后查询正确的数量")
        step["return"]=step.pop("feedback")
        step["return"]["ack"]["action"]="return"
        step.pop("sync")

    def test_rejection_after_qa_then_resubmit(self):
        next_round=copy.deepcopy(self.r)
        self.reject()
        self.assertEqual(defect.check(self.data)["state"],"已退回")
        next_round.update(reason="总控退回",build="B3",failedBuild="B2",selfTest="新自测",failure="数量不一致")
        for key in ("test","approval","dispatch","feedback","sync"):
            next_round[key]["build"]="B3"
        for key in ("dispatch","feedback"):
            step=next_round[key]
            step["receipt"]=key+"-new"
            step["ack"].update(id="ack-"+key,round=2,build="B3",receipt=step["receipt"])
        next_round["test"]["evidence"]="新复验"
        self.data["rounds"].append(next_round)
        self.assertEqual([h["state"] for h in defect.check(self.data)["history"]],["已退回","已闭环"])

    def test_rejection_pending_receipt(self):
        self.reject()
        del self.r["return"]["ack"]
        self.assertEqual(defect.check(self.data)["state"],"验收拒绝，待退回")

    def test_rejection_needs_reason(self):
        self.reject()
        self.r["approval"].pop("reason")
        with self.assertRaises(ValueError):defect.check(self.data)

    def test_no_conflicting_return(self):
        self.r["return"]=self.r["feedback"]
        with self.assertRaises(ValueError):defect.check(self.data)

    def test_swapped_ack(self):
        self.r["feedback"]["ack"]=self.r["dispatch"]["ack"]
        with self.assertRaises(ValueError):defect.check(self.data)

    def test_origin_matches_all_dimensions(self):
        for field in ("by","action","round","build","receipt","project","defect","id"):
            record=copy.deepcopy(self.data)
            record["rounds"][0]["feedback"]["ack"][field]=self.r["dispatch"]["ack"]["id"]
            with self.subTest(field=field),self.assertRaises(ValueError):
                defect.check(record)

    def test_normalize_before_compare(self):
        for evidence in ("  研发记录2   ","研发记录２","研发记录2\n"):
            self.r["test"]["evidence"]=evidence
            with self.assertRaises(ValueError):defect.check(self.data)

    def test_legacy_history_can_be_read_but_not_accepted(self):
        self.r["feedback"]["ack"]="旧文本确认"
        result=defect.check(self.data)
        self.assertTrue(result["legacy"])
        self.assertFalse(result["complete"])

    def test_legacy_ack_cannot_be_reused(self):
        self.r["feedback"]["ack"]=self.r["dispatch"]["ack"]["id"]+" "
        with self.assertRaises(ValueError):defect.check(self.data)


class TestRegistry(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base=Path(td.name).resolve()
        self.home=self.base/"local-store"
        self.root=self.base/"项目 A"
        self.root.mkdir()
        env=patch.dict(os.environ,CODEX_HOME=str(self.home),GIT_CONFIG_GLOBAL=os.devnull)
        env.start()
        self.addCleanup(env.stop)
        self.q=dict(root=str(self.root),hostId="local",projectId="p-1")

    def git(self,*a):
        return subprocess.check_output(["git","-c","user.name=Fixture","-c","user.email=test@example.invalid",
            "-c","commit.gpgsign=false","-c","core.hooksPath="+os.devnull,*a],cwd=self.root,text=True).strip()

    def store(self,op,**kw):
        return execute({**self.q,"op":op,**kw})

    def init(self):
        self.git("init","-q","-b","main")
        (self.root/"source.py").write_text("x=1")
        self.git("add","source.py")
        self.git("commit","-qm","first")
        self.store("checkpoint",revision=0,values=dict(head=self.git("rev-parse","HEAD"),branch="main",open=["BUG-3"]))

    def test_read_only_health(self):
        data=plan(self.root,"$project-manager 自检")
        self.assertEqual(data["intent"],"health")
        self.assertTrue(data["health"])
        self.assertFalse(self.home.exists())
        self.assertEqual(list(self.root.iterdir()),[])

    def test_concurrent_process_claims(self):
        q={**self.q,"role":"qa","op":"claim"}
        children=[subprocess.Popen([sys.executable,"-B",str(skill/"scripts/registry.py")],
                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) for _ in range(8)]
        for p in children:
            p.stdin.write(json.dumps(q))
            p.stdin.close()
        results=[]
        for p in children:
            results.append(json.loads(p.stdout.read()))
            p.stdout.close()
            self.assertEqual(p.wait(timeout=12),0)
        self.assertEqual(sum(a["claimed"] for a in results),1)
        self.assertEqual(len(self.store("read")["pending"]),1)
        self.assertFalse(self.store("claim",role="qa")["claimed"])
        self.assertEqual(next(self.home.rglob('*.json')).stat().st_mode & 0o777,0o600)

    def test_conflicting_claim_and_manual_recovery(self):
        req=self.store("claim",role="qa")["request"]
        with self.assertRaises(ValueError):
            self.store("forget",role="qa",expected=req,revision=0)
        self.store("forget",role="qa",expected=req,revision=1)
        new=self.store("claim",role="qa")
        self.assertNotEqual(req,new["request"])
        with self.assertRaises(ValueError):
            self.store("bind",role="qa",request=req,threadId="old")

    def test_isolation_and_stale_checkpoint(self):
        self.init()
        with self.assertRaises(ValueError): self.store("read",projectId="other")
        with self.assertRaises(ValueError): self.store("checkpoint",revision=0,values={"phase":"old"})
        with self.assertRaises(ValueError): self.store("checkpoint",revision=1,values={"token":"invalid"})
        self.assertFalse(self.store("read",root=str(self.base/"other"))["roles"])
        self.assertEqual(self.store("read")["checkpoint"]["open"],["BUG-3"])

    def test_malformed_index_prevents_writes(self):
        self.init()
        p=next(self.home.rglob('*.json'))
        p.write_text("{")
        with self.assertRaises(ValueError): self.store("claim",role="qa")
        self.assertEqual(p.read_text(),"{")
        self.assertEqual(plan(self.root,"自检")["inspection"]["mode"],"full")

    def test_incremental_and_dirty_fallback(self):
        self.init()
        x=plan(self.root,"检查")
        self.assertEqual(x["inspection"]["mode"],"delta")
        self.assertEqual(x["inspection"]["paths"],[])
        self.assertEqual(x["checkpoint"]["open"],["BUG-3"])
        (self.root/"new.js").write_text("change")
        self.assertEqual(plan(self.root,"检查")["inspection"]["mode"],"full")
        self.git("add","new.js")
        self.git("commit","-qm","delta")
        d=plan(self.root,"检查")["inspection"]
        self.assertEqual(d["paths"],["new.js"])
        self.assertEqual(len(d["commits"]),1)
        self.assertEqual(plan(self.root,"自检")["inspection"]["mode"],"full")
        self.assertEqual(plan(self.root,"检查",full=True)["inspection"]["mode"],"full")
        self.git("switch","-qc","other")
        self.assertEqual(plan(self.root,"继续开发")["inspection"]["mode"],"full")

    def test_advance_two_checks_cannot_lose_open_items(self):
        self.init()
        self.store("checkpoint",revision=1,values={"receipts":["one"],"turns":{"engineering":"rev-a"}})
        with self.assertRaises(ValueError):
            self.store("checkpoint",revision=1,values={"open":[]})
        saved=self.store("read")["checkpoint"]
        self.assertEqual(saved["open"],["BUG-3"])
        self.assertEqual(saved["receipts"],["one"])

    def test_large_change_fallback(self):
        self.init()
        for n in range(61):
            (self.root/f"{n}.txt").write_text("fixture")
        self.git("add",".")
        self.git("commit","-qm","large")
        self.assertEqual(plan(self.root,"检查")["inspection"]["mode"],"full")

    def test_excluded_files_do_not_leak_into_delta(self):
        self.init()
        self.put_private()
        self.git("add",".")
        self.git("commit","-qm","excluded")
        inspection=plan(self.root,"检查")["inspection"]
        self.assertEqual(inspection["omitted"],2)
        self.assertEqual(inspection["paths"],[])

    def put_private(self):
        (self.root/"secrets").mkdir()
        (self.root/"secrets"/"one.txt").write_text("mock")
        (self.root/".env").write_text("mock")

    def test_read_only_health_bad_inputs(self):
        self.store("bind",role="qa",threadId="test")
        with self.assertRaises(ValueError):
            review_facts(self.store("read"),{**self.q,"roles":[]})

    def test_missing_commit_fallback(self):
        self.init()
        self.store("checkpoint",revision=1,values={"head":"a"*40})
        self.assertEqual(plan(self.root,"检查")["inspection"]["mode"],"full")

    def test_health_schedules_and_bindings(self):
        self.store("bind",role="product",threadId="lead")
        self.store("bind",role="qa",threadId="tester")
        facts={**self.q,"roles":{"product":{"id":"lead","status":"idle"},
               "qa":{"id":"tester","status":"active"}},"authorized":{"qa":"tester"},
               "schedules":[{"id":"night","target":"lead","status":"ACTIVE","lastResult":"completed"}]}
        saved=self.store("read")
        self.assertEqual(review_facts(saved,facts),[])
        facts.update(returnTargets={"qa":"lead"},expectedIntervalMinutes=360)
        self.assertTrue(review_facts(saved,facts))
        facts["schedules"][0]["intervalMinutes"]=360
        self.assertEqual(review_facts(saved,facts),[])
        self.assertTrue(review_facts(saved,dict(facts,expectedIntervalMinutes=60)))
        for target in (None,"tester","old-lead"):
            self.assertTrue(review_facts(saved,dict(facts,returnTargets={"qa":target})))
        self.assertTrue(review_facts(saved,dict(facts,projectId="other")))
        self.assertTrue(review_facts(saved,dict(facts,authorized={})))
        self.assertTrue(review_facts(saved,dict(facts,schedules=facts["schedules"]*2)))
        facts["schedules"][0]["lastResult"]=None
        self.assertTrue(review_facts(saved,facts))
        self.assertEqual(self.store("read"),saved)

    def test_refuse_unsafe_locations(self):
        with self.assertRaises(ValueError):self.store("read",root=str(self.base))
        with self.assertRaises(ValueError):self.store("read",hostId="elsewhere")

    def test_filename_assets(self):
        for path,asset,tag in [
          ("check_voice.py","testCode","testing"),("check_clean.cjs","testCode","testing"),
          ("启动配音.command","launcher","delivery"),("install_audio.sh","launcher","delivery"),
          ("使用说明.md","manual","product"),("model/README.md","dependency",None),
          ("demo/测试素材.wav","media",None),("reports/results.xml","testReport","testing"),
          ("src/check.mts",None,"engineering")]:
            self.assertEqual(asset_type(Path(path)),asset)
            self.assertEqual(classify(Path(path)),{tag} if tag else set())


if __name__=="__main__":unittest.main()
