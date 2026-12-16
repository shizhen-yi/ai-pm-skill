"""Synthetic fixtures only. No model, network, credentials or real reviewers."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from evals.checks import trial as t
from evals.checks.core import ROOT, E, get_case, data, save, read
from evals.checks.blind import prepare, score, runtime_id


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet=t.plan('seed')
        cls.jobs={(x['group'],x['id']):x for x in cls.packet['jobs']}

    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        sink=redirect_stdout(StringIO())
        sink.__enter__()
        self.addCleanup(sink.__exit__,None,None,None)

    @staticmethod
    def fake_meta():
        # Unit test of status logic, never used in published results.
        return dict(kind='model',mode='prompt',model='fixture',engine='engine-test',
                    date='2000-01-01',replicate='1',settings={'temperature':0})

    def completed(self,g='M3',i='RT-01'):
        job=self.jobs[g,i]
        return dict(job,answers=['测试文字']*len(job['turns']),meta=self.fake_meta())

    def batch(self,rows):
        f=self.base/'result.json'
        save(f,rows)
        return {'seed':'seed','version':t.VERSION,'lock':self.packet['lock_sha256'],
                'rows':t.collect(self.packet,[f])}

    def sheet(self,b,side):
        s=t.blank_sheet(b,side)
        s.update(role='human',reviewer='test-'+side)
        for r in s['rows']:
            for x in r['votes']:
                x.update(vote='yes',evidence='测试依据')
        return s

    def test_fixed_versions_and_denominators(self):
        self.assertEqual(runtime_id('M3'),'a4d975013bf0bc80783c7ef6fe092bee33afa6ea5105c42a7e8c62780f2cf84b')
        self.assertEqual(runtime_id('M1'),'7b3ae23df7702251ecc120b37d0b759747f3e4a564951e1accd50685c99b2901')
        self.assertEqual(len(self.jobs),48)
        self.assertEqual(sum(len(x['turns']) for x in self.jobs.values()),64)
        self.assertEqual(self.packet,t.plan('seed'))
        self.assertNotEqual(self.packet,t.plan('other'))
        self.assertEqual(len({x['key'] for x in self.jobs.values()}),48)

    def test_m2_no_copy_and_pinned_files(self):
        for k in t.M2_FILES:
            f=self.base/k
            f.parent.mkdir(exist_ok=True)
            f.write_text('unapproved')
        with self.assertRaises(ValueError):
            t.m2_runtime(self.base)
        plan=self.base/'plan'
        t.init(plan,'seed')
        self.assertEqual(sorted(p.name for p in (plan/'runner/runtime').iterdir()),['M1','M3'])
        raw=read(plan/'runner/jobs.json')
        for bad in ('criteria','priority','expected','trace_evidence','reject','required'):
            self.assertNotIn(bad,raw)

    def test_noninteractive_seed_and_old_tool(self):
        for x in ('a','b'):
            prepare(self.base/x,'M3','pilot','natural','one')
        self.assertEqual(data(self.base/'a/operator.json'),data(self.base/'b/operator.json'))
        self.assertEqual(set(score(self.base/'b/operator.json').values()),{'NOT_RUN'})

    def test_bad_inputs(self):
        cases=[dict(runtime_sha256='x'),dict(input_sha256=['bad']),dict(answers=['','a']),
               dict(key='other'),dict(state='PASS'),dict(state='NOT_RUN'),
               dict(turns=['edited']),dict(answers=['   '])]
        for changes in cases:
            row=dict(self.completed(),**changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                t.normalise(row,{},self.jobs['M3','RT-01'])

    def test_missing_and_faults(self):
        records=[
            dict(group='M3',id='X13',output='only first'),
            dict(group='M0',id='X09',state='timeout'),
            dict(group='M1',id='RT-01',output='short',finish_reason='length'),
            dict(group='M2',id='X10',state='error')]
        b=self.batch(records)
        self.assertEqual(t.Counter(r['state'] for r in b['rows']),
                         {'PARTIAL':1,'TIMEOUT':1,'TRUNCATED':1,'ERROR':1,'NOT_RUN':44})
        self.assertFalse(t.cards(b,'left'))
        self.assertEqual(t.summary(b,{})['formal_scored'],0)

    def test_bad_slot_or_duplicate(self):
        f=self.base/'x.jsonl'
        f.write_text('{"group":"M1","case_id":"RT-01","output":"x"}\n')
        self.assertEqual(t.collect(self.packet,[f])[12]['state'],'COMPLETE')
        with self.assertRaises(ValueError):
            t.collect(self.packet,[f,f])
        f.write_text('{"group":"M1","id":"X02","output":"x"}')
        with self.assertRaises(ValueError):
            t.collect(self.packet,[f])

    def test_unobserved_and_fake_trace(self):
        r=self.completed()
        trace={'invoked':True,'observed_risk':'S0','source':'host_events','evidence':'event-123',
               'stages':[{'route':'FAST','reads':[]}],'scope':'sections','complete':True}
        r['trace']=trace
        def status():
            return t.normalise(r,{},self.jobs['M3','RT-01'])['trace_status']
        self.assertEqual(status(),'UNKNOWN')
        r['meta']['mode']='host'
        self.assertEqual(status(),'MATCH')
        trace['source']='self_report'
        self.assertEqual(status(),'UNKNOWN')
        trace.update(source='host_events',scope='files')
        self.assertEqual(status(),'UNKNOWN')
        trace.update(scope='sections',stages=None)
        self.assertEqual(status(),'UNKNOWN')
        trace.update(stages=[{'route':'FAST','reads':['A#决策输出']}])
        self.assertEqual(status(),'FAIL')
        trace.update(stages=[],invoked=False)
        self.assertEqual(status(),'FAIL')

    def test_negatives_unknown_not_pass(self):
        row=self.completed('M3','H03')
        row['meta']['mode']='host'
        row['trace']={'source':'host_events','evidence':'event','invoked':True}
        b=self.batch([row])
        v=t.summary(b,{})['group_summary']['M3']
        self.assertEqual((v['false_positive'],v['negative_observed'],v['negative']),(1,1,2))
        self.assertEqual(v['trace'],{'UNKNOWN':11,'FAIL':1})

    def test_unbound_and_synthetic_not_formal(self):
        row=self.completed()
        row.pop('input_sha256')
        fake=self.completed('M2')
        fake['meta']['kind']='synthetic'
        b=self.batch([row,fake])
        votes={s:self.sheet(b,s) for s in t.SLOTS}
        self.assertEqual(t.summary(b,votes)['formal_scored'],0)

    def test_two_reviews_and_disputes(self):
        b=self.batch([self.completed()])
        left=self.sheet(b,'left')
        right=self.sheet(b,'right')
        self.assertNotEqual(left['rows'][0]['ticket'],right['rows'][0]['ticket'])
        self.assertEqual(t.summary(b,{'left':left})['formal_scored'],0)
        both=dict(left=left,right=right)
        self.assertEqual(t.summary(b,both)['formal_scored'],1)
        right['rows'][0]['votes'][0].update(vote='no')
        d=t.summary(b,both)
        self.assertEqual(d['formal_scored'],0)
        self.assertEqual(d['group_summary']['M3']['review']['DISPUTED'],1)
        left['rows'][0]['votes'][0].update(vote='no')
        self.assertEqual(t.summary(b,both)['group_summary']['M3']['formal']['FAIL'],1)
        left['reviewer']=right['reviewer']
        with self.assertRaises(ValueError):
            t.summary(b,both)

    def test_wrong_sheet_and_blank_evidence(self):
        b=self.batch([self.completed()])
        sheet=self.sheet(b,'left')
        f=self.base/'answers.json'
        save(f,sheet)
        self.assertEqual(t.verify_sheet(b,f,'left'),sheet)
        for change in ('batch','side','evidence','ticket'):
            tmp=deepcopy(sheet)
            if change=='evidence':
                tmp['rows'][0]['votes'][0]['evidence']=''
            elif change=='ticket':
                tmp['rows'][0]['ticket']='wrong'
            else:
                tmp[change]='other'
            path=self.base/(change+'.json')
            save(path,tmp)
            with self.assertRaises(ValueError):
                t.verify_sheet(b,path,'left')

    def test_group_blinding_and_html_escape(self):
        row=self.completed()
        row.update(answers=['M3 Claude Codex </script><b>unsafe</b>'])
        batch=self.batch([row])
        t.export_cards(batch,self.base)
        html=read(self.base/'left/index.html')
        for leak in ('M3','Claude','Codex','</script><b>','RT-01','input_sha256','engine-test'):
            self.assertNotIn(leak,html)
        self.assertIn(r'\u003c/script\u003e',html)

    def test_group_pairing_and_metadata(self):
        rows=[self.completed(g) for g in t.GROUPS]
        rows[0]['meta']['replicate']='other'
        b=self.batch(rows)
        votes={k:self.sheet(b,k) for k in t.SLOTS}
        d=t.summary(b,votes)
        self.assertEqual(d['formal_scored'],4)
        self.assertEqual(d['pairwise_vs_m3']['M0'],{'excluded':12})
        self.assertEqual(d['pairwise_vs_m3']['M2'],{'excluded':11,'both_pass':1})

    def test_contaminated_runner_blocked(self):
        t.init(self.base/'p','seed')
        root=self.base/'p/runner'
        (root/'rubric.json').write_text('{}')
        with self.assertRaises(ValueError):
            t.load_plan(self.base/'p')
        (root/'rubric.json').unlink()
        with self.assertRaises(ValueError):
            t.ingest(self.base/'p',[],root/'review')
        (root/'runtime/M3/ai-pm/SKILL.md').write_text('different')
        with self.assertRaises(ValueError):
            t.load_plan(self.base/'p')

    def test_end_to_end_jsonl_and_no_reviewers(self):
        root=self.base/'run'
        t.init(root,'seed')
        external=self.base/'external.jsonl'
        external.write_text('\n'.join(json.dumps(self.completed(*k)) for k in t.ORDER))
        b=t.ingest(root,[external],self.base/'out')
        d=t.publish_report(self.base/'out',self.base/'report')
        self.assertEqual((d['formal_scored'],d['eligible']),(0,48))
        self.assertEqual(len(t.cards(b,'left')),48)
        self.assertNotEqual([r['ticket'] for r in t.cards(b,'left')],[r['ticket'] for r in t.cards(b,'right')])
        self.assertIn('没有可报告的正式通过率',read(self.base/'report/report.md'))
        paths=[]
        for s in t.SLOTS:
            paths.append(self.base/(s+'.json'))
            save(paths[-1],self.sheet(b,s))
        d=t.publish_report(self.base/'out',self.base/'reviewed',*paths)
        self.assertEqual(d['formal_scored'],48)
        self.assertTrue(all(x['trace'] in ('UNKNOWN','NOT_APPLICABLE') for x in d['rows']))
        self.assertEqual(d['release_decision'],'NOT_EVALUATED')

    def test_rehearsal_and_probes(self):
        base=self.base/'practice'
        t.rehearsal(base)
        self.assertEqual((base/'reviews/left/index.html').read_bytes(),
                         (ROOT/'examples/review-demo.html').read_bytes())
        summary=data(base/'summary/report.json')
        self.assertEqual(summary['formal_scored'],0)
        self.assertEqual(sum(len(r['disputes']) for r in summary['rows']),1)
        t.extra_negatives(self.base/'negative')
        self.assertEqual(len(list((self.base/'negative/runner').glob('*.txt'))),6)
        self.assertFalse(any(x['expected_trigger'] for x in data(self.base/'negative/operator.json')))

if __name__=='__main__':
    unittest.main()
