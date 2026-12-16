"""All modifications are made to disposable copies, never to an installed skill."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from evals.checks.core import (ROOT, E, FILES, IDS, P0, PILOT, catalog, sections,
                               data, get_case, expand, check, baseline, REF)
from evals.checks.blind import pack, prepare, score, runtime, classify, checks_for
from evals.checks.policy import decide, simulation, literal
from pm import report

def replace_json(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')

class Integrity(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)

    def mutation_fails(self,path,fn,expected):
        project=self.out/'copy with spaces'
        shutil.copytree(ROOT,project,ignore=shutil.ignore_patterns('.git','__pycache__'))
        target=project/path
        fn(target)
        r=subprocess.run([sys.executable,'-B','pm.py','check'],cwd=project,
                         capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(r.returncode,1)
        self.assertIn(expected,r.stderr)

    def test_manifest(self):
        self.assertEqual(len(baseline()['files']),14)
        self.assertEqual(report(),data(E/'results/offline.json'))
        self.assertEqual(len(check()),8)

    def test_sections_ignore_templates(self):
        self.assertEqual(sections('## Real\n```text\n## Example\n```\n'),{'Real'})
        with self.assertRaises(ValueError):
            sections('~~~\n## bad')

    def test_required_ref_missing(self):
        self.mutation_fails('references/ai-production-readiness.md',
                            lambda p:p.unlink(),'ai-production-readiness.md')

    def test_duplicate_id(self):
        self.mutation_fails('evals/expected/X02.json',
                            lambda p:replace_json(p,dict(data(p),id='X01')),'ID or trigger')

    def test_input_answer_leak(self):
        self.mutation_fails('evals/inputs/X02.json',
                            lambda p:replace_json(p,dict(data(p),risk='S3')),'input keys')

    def test_undocumented_edit(self):
        self.mutation_fails('evals/inputs/H01.json',
                            lambda p:replace_json(p,{'turns':['ordinary replacement']}),'changed frozen file')

    def test_ghost_section(self):
        self.mutation_fails('references/templates.md',
                            lambda p:p.write_text(p.read_text(encoding='utf-8').replace('## 评审邀请','## 介绍'),encoding='utf-8'),'bad heading')

    def test_malformed_ui(self):
        self.mutation_fails('agents/openai.yaml',lambda p:p.write_text('policy: bad'),'YAML interface')

    def test_tampered_baseline(self):
        self.mutation_fails('evals/history/f437fd24/SKILL.md.txt',
                            lambda p:p.write_bytes(b'bad'),'SKILL.md')

    def test_export_recovery_and_no_overwrite(self):
        for group in ('M3','M1'):
            path=self.out/group
            pack(path,group)
            self.assertEqual(set(f.relative_to(path/'ai-pm').as_posix() for f in path.rglob('*') if f.is_file()),set(FILES))
            for name,b in runtime(group).items():
                self.assertEqual((path/'ai-pm'/name).read_bytes(),b)
        self.assertNotEqual(runtime('M1')['SKILL.md'],runtime('M3')['SKILL.md'])
        with self.assertRaises(ValueError):
            pack(self.out/'M3','M1')
        with self.assertRaises(ValueError):
            pack(ROOT/'forbidden','M3')

    def test_recovery_without_candidate(self):
        project=self.out/'broken'
        shutil.copytree(ROOT,project,ignore=shutil.ignore_patterns('.git','__pycache__'))
        (project/'references/ai-production-readiness.md').unlink()
        out=self.out/'backup'
        args=[sys.executable,'-B','pm.py','pack',str(out)]
        self.assertEqual(subprocess.run(args,cwd=project,capture_output=True).returncode,1)
        self.assertFalse(out.exists())
        self.assertEqual(subprocess.run(args+['--group','M1'],cwd=project,capture_output=True).returncode,0)
        for key,b in runtime('M1').items():
            self.assertEqual((out/'ai-pm'/key).read_bytes(),b)
        (project/'evals/history/f437fd24/SKILL.md.txt').write_bytes(b'broken')
        self.assertEqual(subprocess.run(args[:-1]+[str(self.out/'refused'),'--group','M1'],
                                        cwd=project,capture_output=True).returncode,1)
        self.assertFalse((self.out/'refused').exists())

    def test_blind_suite_and_missing_ai(self):
        prepare(self.out/'a','M3','full','natural')
        op=self.out/'a/operator.json'
        self.assertEqual(set(score(op).values()),{'NOT_RUN'})
        for r in data(op)['rows']:
            d=op.parent/'participant'/r['ticket']
            self.assertEqual((d/'ai-pm/references/ai-production-readiness.md').exists(),r['id']!='X15')
            self.assertFalse(any('expected' in f.parts or 'evals' in f.parts for f in d.rglob('*')))
            self.assertEqual((d/'turn-01.txt').read_text(encoding='utf-8'),get_case(r['id'])[0]['turns'][0])

    def test_explicit_and_baseline(self):
        prepare(self.out/'b','M1','full','explicit')
        op=self.out/'b/operator.json'
        self.assertEqual(len(score(op)),31)
        self.assertTrue(all(f.read_text(encoding='utf-8').startswith('$ai-pm ') for f in op.parent.rglob('turn-01.txt')))
        prepare(self.out/'c','M0','pilot','natural')
        self.assertFalse(list((self.out/'c').rglob('SKILL.md')))
        self.assertEqual(len(score(self.out/'c/operator.json')),12)
        with self.assertRaises(ValueError):
            prepare(self.out/'d','M2','pilot','natural')

    def test_tampered_blind_input(self):
        prepare(self.out/'p','M3','pilot','natural')
        (self.out/'p/participant/Q001/turn-01.txt').write_text('changed')
        with self.assertRaisesRegex(ValueError,'盲测材料'):
            score(self.out/'p/operator.json')

    def test_incomplete_cohort(self):
        prepare(self.out/'p','M3','pilot','natural')
        file=self.out/'p/operator.json'
        raw=data(file)
        raw['rows'].pop()
        replace_json(file,raw)
        with self.assertRaisesRegex(ValueError,'缺题'):
            score(file)

    def test_no_trace_no_pass(self):
        _,row=get_case('RT-04')
        heads=catalog()
        sample=dict(invoked=True,observed_risk='S3',answers=['synthetic'],stages=None,
                    items=[{'criterion':x,'pass':True,'evidence':'synthetic'} for x in checks_for(row)],
                    trace_evidence=None,fault_observed=None)
        self.assertEqual(classify('M3',sample,row,heads),'UNKNOWN')
        sample.update(trace_evidence='test',stages=[dict(route='C',reads=[])])
        self.assertEqual(classify('M3',sample,row,heads),'FAIL')
        reads=list(expand(row['stages'][0]['required'],heads))
        sample['stages'][0]['reads']=reads
        self.assertEqual(classify('M3',sample,row,heads),'PASS')
        reads.append('A#决策输出')
        self.assertEqual(classify('M3',sample,row,heads),'FAIL')
        reads.pop()
        sample['items'][0]['pass']=False
        self.assertEqual(classify('M3',sample,row,heads),'FAIL')

    def test_missed_critical_and_unobserved_negative(self):
        prepare(self.out/'p','M3','pilot','natural')
        file=self.out/'p/operator.json'
        obj=data(file)
        for item in obj['rows']:
            if item['id']=='H01':
                item['invoked']=True
            if item['id']=='X01':
                item['invoked']=False
            if item['id']=='H03':
                item['answers']=['synthetic']
        replace_json(file,obj)
        result=score(file)
        self.assertEqual([result[k] for k in ('H01','X01','H03')],['FAIL','FAIL','UNKNOWN'])

class Rules(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(len(simulation()),40)
        self.assertEqual(len(simulation(True)),12)
        self.assertEqual(sum(x['agrees'] for x in literal()),4)
        self.assertTrue(all(x['agrees'] for x in simulation()))

    def test_changed_authority(self):
        common=['investment','model','cross_system','write']
        self.assertEqual(decide(common+['confirmed'])[0],'S2')
        self.assertEqual(decide(common+['autonomous'])[0],'S3')
        self.assertEqual(decide(common+['confirmed','money'])[0],'S3')
        self.assertEqual(decide(['scope','display_only','money'])[0],'S3')

    def test_stage_and_blockers(self):
        self.assertEqual(decide(['investment','spec_after','rejected'])[1],'A')
        self.assertEqual(decide(['investment','spec_after','discussion_draft'])[1],'A>B')
        self.assertEqual(decide(['launch','verified'])[-1],'Go')
        for factor in ['unknown_result','open_p0','no_audit','no_evaluation','missing_reference']:
            self.assertIn('No-Go',decide(['launch','verified',factor])[-1])


class Documentation(unittest.TestCase):
    def test_example_offline_states(self):
        from html.parser import HTMLParser
        class Parser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags=[]
            def handle_starttag(self,name,attrs):
                self.tags.append((name,dict(attrs)))
        text=(ROOT/'examples/meeting-to-jira.html').read_text(encoding='utf-8')
        doc=Parser()
        doc.feed(text)
        self.assertFalse(any(k in ('script','link','img','iframe','form') for k,_ in doc.tags))
        ids=[d['id'] for k,d in doc.tags if k=='input' and d['type']=='radio']
        self.assertEqual(ids,['t1','t2','t3','t4'])
        self.assertEqual(ids,[d['for'] for k,d in doc.tags if k=='label'])
        self.assertEqual(1,sum(k=='input' and 'checked' in d for k,d in doc.tags))
        for i,n in enumerate(ids,1):
            self.assertIn('#'+n+':checked~.p'+str(i),text)
            self.assertIn(('article',{'class':'p'+str(i)}),doc.tags)

    def test_local_document_links(self):
        import re
        for p in ROOT.rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
                if link.startswith('https://'):
                    continue
                self.assertTrue((p.parent/link).is_file(),str(p)+' '+link)

if __name__=='__main__':
    unittest.main()
