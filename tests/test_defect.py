"""Synthetic records only. No live projects, messages, goals or schedules."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

skill = Path(os.getenv("TEST_SKILL", "project-manager")).resolve()
sys.path.insert(0, str(skill / 'scripts'))
from defect import check

sample = (skill / 'references/defect-check.md').read_text().split('```json\n')[1].split('```')[0]


def failed_case(step):
    step.pop('approval')
    step.pop('sync')
    step['return'] = step.pop('feedback')
    step['return']['ack']['action'] = 'return'
    step['test']['results']['重复提交'] = 'fail'
    step['test']['actual'] = '重试数量从一件变成两件'


def retry(record, status='失败'):
    step = json.loads(sample.replace('B2','B3').replace('B1','B2'))
    nxt = step['rounds'][0]
    nxt.update(reason=status, failure='重试数量增加', selfTest='第二轮研发记录')
    nxt['test']['evidence'] = '第二轮独立结果'
    nxt['dispatch']['receipt'] = '第二轮派发'
    nxt['feedback']['receipt'] = '第二轮回传'
    for action in ('dispatch', 'feedback'):
        h = nxt[action]
        h['ack'].update(id='round2-'+action,round=2,receipt=h['receipt'])
    nxt['sync']['record'] = 'C4'
    record['rounds'].append(nxt)
    return nxt


class DefectTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(sample)
        self.r = self.data['rounds'][0]

    def state(self, expected):
        out = check(self.data)
        self.assertEqual(out['state'], expected)
        self.assertEqual(out['complete'], expected == '已闭环')
        self.assertEqual(out['id'], 'INV-7')
        return out

    def test_three_roles(self):
        original = copy.deepcopy(self.data)
        self.state('已闭环')
        self.assertEqual(self.data, original)

    def test_wrong_build_in_each_handoff(self):
        for key in ['dispatch','test','approval','feedback','sync']:
            record = copy.deepcopy(self.data)
            record['rounds'][0][key]['build'] = 'B1'
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(record)

    def test_wrong_target(self):
        for key in ['dispatch','feedback']:
            record = copy.deepcopy(self.data)
            record['rounds'][0][key]['to'] = 'another project'
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(record)

    def test_three_roles_must_differ(self):
        self.data["qa"]="dev"
        with self.assertRaises(ValueError): check(self.data)

    def test_engineering_cannot_approve(self):
        self.r['approval']['by']='dev'
        with self.assertRaises(ValueError): check(self.data)

    def test_engineering_cannot_verify(self):
        self.r['verifier']='dev'
        self.r['test']['by']='dev'
        with self.assertRaises(ValueError): check(self.data)

    def test_missing_failed_version(self):
        del self.r['failedBuild']
        with self.assertRaises(ValueError): check(self.data)

    def test_engineering_test_not_passed(self):
        self.r['selfPassed']=False
        self.state('待自测通过')

    def test_missing_repair(self):
        del self.r['build']
        self.state('待修复')

    def test_no_ack_no_test(self):
        del self.r['dispatch']['ack']
        self.state('待派发核实')
        del self.r['dispatch']['receipt']
        self.assertIn('勿盲目重发',self.state('待派发核实')['next'])

    def test_no_independent_result(self):
        del self.r['test']
        self.state('待独立复验')

    def test_no_duplicate_self_test_evidence(self):
        self.r['test']['evidence']=self.r['selfTest']
        with self.assertRaises(ValueError): check(self.data)

    def test_no_isolation(self):
        self.r['test']['isolated']=False
        self.state('待独立复验')

    def test_partial_or_blocked(self):
        self.r['test']['results']['重复提交']='blocked'
        self.state('待补证')
        del self.r['test']['results']['重复提交']
        self.state('待补证')

    def test_failure_overrides_unrelated_block(self):
        failed_case(self.r)
        self.r['test']['results']['刷新回查']='blocked'
        self.state('已退回')

    def test_return_needs_ack(self):
        failed_case(self.r)
        del self.r['return']['ack']
        self.state('复验失败，待退回')
        retry(self.data)
        with self.assertRaises(ValueError): check(self.data)

    def test_failure_then_pass(self):
        failed_case(self.r)
        self.state('已退回')
        retry(self.data)
        rows=self.state('已闭环')['history']
        self.assertEqual([x['build'] for x in rows], ['B2','B3'])
        self.assertEqual([x['state'] for x in rows], ['已退回','已闭环'])
        self.assertEqual(self.r['test']['results']['重复提交'],'fail')

    def test_no_cross_round_reuse(self):
        for field in ['receipt','evidence','failedBuild']:
            record=copy.deepcopy(self.data)
            failed_case(record['rounds'][0])
            nxt=retry(record)
            if field=='receipt': nxt['dispatch']['receipt']=self.r['dispatch']['receipt']
            if field=='evidence': nxt['test']['evidence']=self.r['test']['evidence']
            if field=='failedBuild': nxt['failedBuild']='wrong'
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(record)

    def test_failed_cannot_approve(self):
        self.r['test'].update(actual='测试失败')
        self.r['test']['results']['重复提交']='fail'
        with self.assertRaises(ValueError): check(self.data)

    def test_pass_is_not_approval(self):
        self.r['approval']['decision']='defer'
        self.state('待总控核准')
        del self.r['approval']
        self.state('待总控核准')

    def test_close_not_sent(self):
        del self.r['feedback']
        self.state('已核准关闭，待回传')

    def test_sent_not_ack(self):
        del self.r['feedback']['ack']
        self.state('已核准关闭，待回传')

    def test_ack_not_synced(self):
        self.r['sync']['consistent']=False
        self.state('已回传，待同步')
        del self.r['sync']
        self.state('已回传，待同步')

    def test_regression_reopen(self):
        self.data['rounds'].append(dict(reason='复发',failedBuild='B4',failure='记录丢失',repro='重现刷新'))
        rows=self.state('已重开')['history']
        self.assertEqual(rows[0]['state'], '已闭环')
        self.assertEqual(len(rows),2)

    def test_reopen_pending_feedback(self):
        del self.r['feedback']
        self.data['rounds'].append(dict(reason='复发',failedBuild='B4',failure='记录丢失',repro='重现刷新'))
        self.state('已重开')

    def test_reopen_before_record_sync(self):
        del self.r['sync']
        retry(self.data, '交付记录同步前发现新回归')
        self.assertEqual([r['state'] for r in self.state('已闭环')['history']], ['已回传，待同步', '已闭环'])

    def test_reopen_then_repair(self):
        retry(self.data, '复发后重新修复')
        self.assertEqual([r['state'] for r in self.state('已闭环')['history']], ['已闭环', '已闭环'])

    def test_fallback_requires_policy_and_rationale(self):
        self.r['verifier']='pm'
        self.r['test']['by']='pm'
        del self.r['dispatch']
        self.state("待独立复验")
        self.data['requireQA']=False
        self.state("待独立复验")
        self.r['fallback']='允许总控独立复核'
        self.state('已闭环')

    def test_cli_status(self):
        for code in [0,1,2]:
            if code==1:del self.r['approval']
            if code==2:self.r['test']['by']='dev'
            r=subprocess.run([sys.executable,'-B',str(skill/'scripts/defect.py'),'-','--require-complete'],
                             input=json.dumps(self.data),text=True,capture_output=True)
            self.assertEqual(r.returncode,code,r.stderr)
            if code!=2:self.assertEqual(json.loads(r.stdout)['complete'],code==0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
