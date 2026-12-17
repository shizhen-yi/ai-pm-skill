#!/usr/bin/env python3
"""Local skill review kit. Reads local fixtures only. Does not invoke an LLM."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from evals.checks.core import E, P0, NEG, IDS, PILOT, REF, SHA, get_case, check, data, need
from evals.checks.blind import AVAILABLE, CURRENT, pack, prepare, score, runtime_id
from evals.checks.policy import simulation, literal, decide
from evals.checks import trial

def report():
    heads=check()
    sim=simulation()
    need(all(x['agrees'] for x in sim),'跟预期不符的规则情景')
    control=literal()
    m=data(E/'results/model-status.json')['runs']
    need(len(m)==48 and {(r['group'],r['id']) for r in m}==
         {(g,i) for g in ['M0','M1','M2','M3'] for i in PILOT},'小测矩阵缺失')
    need(all(r['status']=='NOT_RUN' and r['output'] is None and r['trace'] is None for r in m),'未测快照有误')
    return dict(baseline=SHA,baseline_files=14,candidate_group=CURRENT,candidate_sha256=runtime_id(CURRENT),
                refs=len(REF),sections=sum(map(len,heads.values())),
                inputs=len(IDS),positive=len(IDS)-len(NEG),negative=len(NEG),p0=len(P0),
                literal_agreement=sum(r['agrees'] for r in control),literal_n=len(control),
                rules_agreement=len(sim),rules_n=len(sim),pilot_rules=simulation(True),
                real_model_runs=0,real_model_status='NOT_RUN',real_model_scope='original frozen pilot only',
                historical_matrix={'groups':['M0','M1','M2','M3'],'total':48,'runs':0,'status':'NOT_RUN'},
                field_examples='examples/field-test/runs.json')

def demo():
    print('AI PM  /  合成推演 · 无模型、无真实写入\n')
    for i in ('RT-18','X01','X02','X09','X10','X15'):
        facts=data(E/'fixtures/facts.json')[i]
        risk,route,mods,decision=decide(facts)
        print(i, get_case(i)[0]['turns'][0])
        print('   ',risk,route,'+'.join(mods),decision)
    print('\n同一需求的四轮信息变化，见 examples/meeting-to-jira.md')

def main():
    parser=argparse.ArgumentParser(description='AI PM · 离线检查与盲测包')
    cmd=parser.add_subparsers(dest='cmd',required=True)
    c=cmd.add_parser('check',help='检查题库、引用、清单和离线规则')
    c.add_argument('--json',action='store_true')
    cmd.add_parser('demo',help='六个合成场景的规则推演')
    p=cmd.add_parser('pack',help='导出运行文件到新的项目外目录')
    p.add_argument('out')
    p.add_argument('--group',choices=['M1','M3',*AVAILABLE],default=CURRENT)
    b=cmd.add_parser('prepare',help='导出独立随机盲题和单独的评审记录')
    b.add_argument('out')
    b.add_argument('--group',choices=['M0','M1','M3',*AVAILABLE],default=CURRENT)
    b.add_argument('--mode',choices=['natural','explicit'],default='natural')
    b.add_argument('--suite',choices=['pilot','full'],default='pilot')
    s=cmd.add_parser('score',help='汇总已人工填写的记录。缺测时返回 2')
    s.add_argument('operator')
    b.add_argument('--seed',help='可重复的旧版单组排序')
    trial.register(cmd)
    args=parser.parse_args()
    if args.cmd=='trial':
        return trial.execute(args)
    if args.cmd=='check':
        r=report()
        if args.json:
            print(json.dumps(r,indent=2,ensure_ascii=False))
        else:
            print('PASS · 基线 14/14 · 8 份参考 · 40 题 / 31 正 / 9 反 / 21 P0')
            print('离线标注事实与规则一致 40/40 · 关键词对照 %s/12'%r['literal_agreement'])
            print('历史四组固定记录 NOT_RUN · 0/48。新试跑见 examples/field-test/README.md。')
            print(CURRENT,'候选运行文件 SHA-256',r['candidate_sha256'])
    if args.cmd=='demo':
        check()
        demo()
    if args.cmd=='pack':
        pack(args.out,args.group)
        print('已导出',args.group,Path(args.out)/'ai-pm')
    if args.cmd=='prepare':
        prepare(args.out,args.group,args.suite,args.mode,args.seed)
        print('已生成。只提供 participant 中对应题签的运行包和当前一轮输入。隔离 operator.json。')
    if args.cmd=='score':
        print('单组轨迹检查，不能替代双人盲审或正式内容判分。')
        r=score(args.operator)
        print(json.dumps(r,indent=2,ensure_ascii=False))
        print('合计',dict(Counter(r.values())))
        for label,subset in [('P0',P0),('P1',set(IDS)-P0),('反例',NEG)]:
            keys=set(r)&subset
            print(label,'通过',sum(r[k]=='PASS' for k in keys),'/',len(keys))
        raw=data(Path(args.operator))
        if raw['group']!='M0':
            for label,negative in [('正例触发',False),('反例误触发',True)]:
                events=[x['invoked'] for x in raw['rows'] if (x['id'] in NEG)==negative]
                if events:
                    print(label,events.count(True),'/',len(events),'  未知',events.count(None))
        if 'FAIL' in r.values():
            return 1
        if not all(v=='PASS' for v in r.values()):
            return 2
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as error:
        print('检查中止 ·',error,file=sys.stderr)
        sys.exit(1)
