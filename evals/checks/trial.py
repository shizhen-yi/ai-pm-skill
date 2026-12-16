"""Frozen, four-arm pilot. The external runner has no import-time hooks here."""
from collections import Counter
import json
from pathlib import Path
import re
import secrets
from .core import E, PILOT, NEG, P0, check, data, digest, get_case, need, pairs, read, save
from .blind import checks_for, emit, filled, new_dir, observed, runtime, runtime_id

GROUPS = ('M0','M1','M2','M3')
ORDER = [(g,i) for g in GROUPS for i in PILOT]
LOCK = E/'pilot.lock.json'
M2_FILES = ['SKILL.md','agents/openai.yaml'] + [
    'references/'+name+'.md' for name in
    ('judgment-language','review-templates','specialized-reviews','validation-experiments')]
VERSION = 'p02-pilot-v1'
KINDS = ('model','synthetic','unverified')
MODES = ('prompt','host','unknown')
STATES = ('COMPLETE','PARTIAL','TIMEOUT','ERROR','NOT_RUN','TRUNCATED')
SLOTS = ('left','right')


def token(*parts):
    return digest(json.dumps(parts, ensure_ascii=False, allow_nan=False, sort_keys=True,
                             separators=(',',':')).encode())


def text(s):
    return isinstance(s,str) and s.strip().casefold() not in (
        '', 'unknown', 'null', 'none', 'n/a', 'na', 'not_run','未测','未知','待填','-')


def m2_runtime(directory):
    """The local operator may pass these bytes to an isolated local evaluator only."""
    root = Path(directory).absolute()
    result = {}
    for name in M2_FILES:
        file = root / name
        need(not root.is_symlink() and not file.parent.is_symlink() and not file.is_symlink()
             and file.is_file() and file.stat().st_size <= 100_000, 'M2 缺少指定文件或路径不合法')
        result[name] = file.read_bytes()
    value = digest(b''.join(k.encode()+b'\0'+v+b'\0' for k,v in sorted(result.items())))
    need(value==data(LOCK)['m2'],'M2 非已核对版本，停止载入')
    return result


def stamps():
    values = data(LOCK)
    need(values['m3']==runtime_id('M3') and values['m1']==runtime_id('M1'),'运行版本变化')
    return {'M0':runtime_id('M0'), 'M1':values['m1'], 'M2':values['m2'], 'M3':values['m3']}


def binding(group,i):
    need((group,i) in ORDER, '非法组别或题号')
    turns=get_case(i)[0]['turns']
    return {'group':group,'id':i,'runtime_sha256':stamps()[group],
            'input_sha256':[digest(t.encode()) for t in turns]}


def plan(seed):
    check()
    need(text(seed) and len(seed)<=256,'seed 不可为空')
    jobs=[]
    for group,i in sorted(ORDER,key=lambda k:token('schedule',seed,k)):
        entry=binding(group,i)
        entry['key']=token('job',seed,entry)[:20]
        entry['turns']=get_case(i)[0]['turns']
        jobs.append(entry)
    return {'protocol':VERSION,'lock_sha256':digest(LOCK.read_bytes()),'jobs':jobs}


def init(out,seed,local=None):
    packet=plan(seed)
    if local:
        m2_runtime(local)
    dest=new_dir(out)
    runner=dest/'runner'
    runner.mkdir()
    save(dest/'control.json',dict(seed=seed,plan_sha256=token(packet)))
    save(runner/'jobs.json',packet)
    for g in ['M1','M3']:
        emit(runner/'runtime'/g/'ai-pm',runtime(g))
    blank=[]
    for job in packet['jobs']:
        entry={k:v for k,v in job.items() if k!='turns'}
        entry.update(answers=[None]*len(job['turns']),state='NOT_RUN',trace=None)
        blank.append(entry)
    save(dest/'result-template.json',dict(protocol=VERSION,meta={
        'kind':'unverified','mode':'unknown','model':'','engine':'','date':'','replicate':'','settings':''
    },rows=blank))
    print('48 个运行位，64 轮输入。runner 仅含题目与 M1/M3，M2 只校验指纹，不导出。')


def load_plan(folder):
    root=Path(folder)
    control=data(root/'control.json')
    packet=plan(control['seed'])
    runner=root/'runner'
    need(token(packet)==control['plan_sha256'] and packet==data(runner/'jobs.json'),'任务清单漂移')
    allowed={'jobs.json':(runner/'jobs.json').read_bytes()}
    for group in ['M1','M3']:
        for k,b in runtime(group).items():
            allowed['runtime/'+group+'/ai-pm/'+k]=b
    need(not runner.is_symlink(),'运行目录链接')
    for p in runner.rglob('*'):
        need(not p.is_symlink(),'运行材料不可含链接')
        if p.is_file():
            k=p.relative_to(runner).as_posix()
            need(k in allowed and allowed.pop(k)==p.read_bytes(),'运行材料变化或混入额外文件')
    need(not allowed,'运行文件缺失')
    return control['seed'],packet


def parse_records(path):
    path=Path(path)
    if path.suffix.lower()=='.jsonl':
        chunk=[json.loads(line,object_pairs_hook=pairs) for line in read(path).splitlines() if line.strip()]
    else:
        chunk=data(path)
    if isinstance(chunk,list):
        return {},chunk
    need(isinstance(chunk,dict),'需要 JSON 对象或数组')
    if 'protocol' in chunk:
        need(chunk['protocol']==VERSION,'协议不匹配')
    if 'group' in chunk and ('id' in chunk or 'case_id' in chunk):
        return {},[chunk]
    rows=chunk.get('rows',chunk.get('results'))
    need(isinstance(rows,list),'缺少 rows 或 results')
    return chunk.get('meta',{}),rows


def one(raw,*names,default=None):
    keys=[k for k in names if k in raw]
    need(len(keys)<=1,'重复别名 '+','.join(keys))
    return raw[keys[0]] if keys else default


def verified_trace(val,group,i,mode):
    if val is None:
        return 'NOT_APPLICABLE' if group in ('M0','M2') else 'UNKNOWN'
    need(isinstance(val,dict),'trace 应为对象或 null')
    if group in ('M0','M2'):
        return 'NOT_APPLICABLE'
    if mode!='host':
        return 'UNKNOWN'
    has_evidence=text(val.get('evidence')) and val.get('source')=='host_events'
    invoked=val.get('invoked')
    risk=val.get('observed_risk')
    stages=val.get('stages')
    need(invoked is None or type(invoked) is bool,'invoked 必须为布尔值或 null')
    need(risk in (None,'NA','S0','S1','S2','S3','PENDING'),'未知风险标签')
    if not has_evidence:
        return 'UNKNOWN'
    spec=get_case(i)[1]
    if invoked is not None and invoked!=spec['trigger']:
        return 'FAIL'
    if risk is not None and risk!=spec['risk']:
        return 'FAIL'
    if val.get('scope')!='sections' or val.get('complete') is not True:
        return 'UNKNOWN'
    from .core import catalog
    seen=observed(spec,{'stages':stages},catalog())
    if seen is False:
        return 'FAIL'
    if seen is not True or invoked is None or risk is None:
        return 'UNKNOWN'
    return 'MATCH'


def normalise(raw,base,job):
    need(isinstance(raw,dict) and isinstance(base,dict),'外部记录应为对象')
    g,i=job['group'],job['id']
    where=g+'/'+i
    if 'key' in raw:
        need(raw['key']==job['key'],where+' 运行位不匹配')
    for k in ('runtime_sha256','input_sha256'):
        if k in raw:
            need(raw[k]==job[k],where+' '+k+' 不匹配')
    if 'turns' in raw:
        need(raw['turns']==job['turns'],where+' 输入原文不匹配')
    n=len(job['turns'])
    answers=one(raw,'answers','outputs','output','answer','response')
    if answers is None:
        answers=[]
    if isinstance(answers,str):
        answers=[answers]
    need(isinstance(answers,list) and len(answers)<=n and
         all(a is None or filled(a) for a in answers),where+' 空白输出、轮数或类型错误')
    answers=answers+[None]*(n-len(answers))
    count=sum(a is not None for a in answers)
    need(all(a is not None for a in answers[:count]),where+' 不能跳过前轮')
    default='NOT_RUN' if count==0 else 'COMPLETE' if count==n else 'PARTIAL'
    state=one(raw,'state','status',default=default)
    need(isinstance(state,str),'状态类型错误')
    state={'OK':'COMPLETE','DONE':'COMPLETE','FAILED':'ERROR','COMPLETED':'COMPLETE'}.get(state.upper(),state.upper())
    need(state in STATES,where+' 状态无效，不能导入判分代替回答')
    need(state not in ('NOT_RUN','COMPLETE','PARTIAL') or state==default,where+' 状态与实际轮数不符')
    if raw.get('finish_reason') in ('length','max_tokens') or raw.get('truncated') is True:
        state='TRUNCATED'
    meta={**base,**raw.get('meta',{})}
    info={k:meta.get(k,raw.get(k,'')) for k in ('kind','mode','model','engine','date','replicate','settings')}
    if isinstance(info['settings'],dict):
        info['settings']=json.dumps(info['settings'],sort_keys=True,ensure_ascii=False,allow_nan=False) if info['settings'] else ''
    if type(info['replicate']) is int:
        info['replicate']=str(info['replicate'])
    info['kind']=info['kind'] or 'unverified'
    info['mode']=info['mode'] or 'unknown'
    need(info['kind'] in KINDS and info['mode'] in MODES,where+' kind/mode 无效')
    need(all(isinstance(x,str) for x in info.values()),'meta 值请使用字符串')
    bound=all(k in raw for k in ('runtime_sha256','input_sha256'))
    eligible=(bound and info['kind']=='model' and info['mode']!='unknown' and
              all(text(v) for v in info.values()) and state=='COMPLETE')
    trace=raw.get('trace')
    trace_status=verified_trace(trace,g,i,info['mode'])
    if not eligible and trace_status=='MATCH':
        trace_status='UNKNOWN'
    need(state!='NOT_RUN' or trace is None,'未运行不能有轨迹')
    return dict(group=g,id=i,answers=answers,state=state,meta=info,bound=bound,
                eligible=eligible,trace=trace,trace_status=trace_status,turns_observed=count)


def collect(packet,files):
    byid={(x['group'],x['id']):x for x in packet['jobs']}
    bykey={j['key']:(j['group'],j['id']) for j in packet['jobs']}
    found={}
    for file in files:
        meta,records=parse_records(file)
        for raw in records:
            need(isinstance(raw,dict),'输入行必须是对象')
            key=bykey.get(raw.get('key'),(None,None))
            pair=(raw.get('group',key[0]),one(raw,'id','case_id',default=key[1]))
            need(pair in byid,'题号或组别不在冻结矩阵')
            need(pair not in found,'同一运行位重复，禁止覆盖或择优')
            found[pair]=normalise(raw,meta,byid[pair])
    return [found[pair] if pair in found else normalise({}, {},byid[pair]) for pair in ORDER]



def mask(s,meta):
    # Reviewers get no arm identifiers or paths. Never interpret model text as markup.
    for value in [meta['model'],meta['engine'],*stamps().values()]:
        if len(value)>=4:
            s=s.replace(value,'〔隐藏来源〕')
    return re.sub(r'(?i)(?<![A-Za-z0-9])M[0-3](?![A-Za-z0-9])|Claude|Codex|f437fd24\w*|0\.1\.0-rc\.1\S*',
                  '〔隐藏来源〕',s)


def cardkey(seed,side,row):
    return token('review',seed,side,row['group'],row['id'],row['answers'])[:18]


def cards(batch,side):
    seed=batch['seed']
    out=[]
    for row in batch['rows']:
        if row['state']!='COMPLETE':
            continue
        prompts,spec=get_case(row['id'])
        out.append({'ticket':cardkey(seed,side,row),'prompts':prompts['turns'],
                    'answers':[mask(s,row['meta']) for s in row['answers']],
                    'criteria':checks_for(spec)})
    return sorted(out,key=lambda c:c['ticket'])


def blank_sheet(batch,side):
    return {'version':VERSION,'batch':token(batch),'side':side,'reviewer':'','role':'unconfirmed',
            'rows':[{'ticket':c['ticket'],'votes':[{'vote':None,'evidence':''} for k in c['criteria']]}
                    for c in cards(batch,side)]}


def export_cards(batch,dest):
    template=read(E/'review.html.in')
    for side in SLOTS:
        view=dest/side
        view.mkdir()
        blank=blank_sheet(batch,side)
        payload=json.dumps({'form':blank,'cards':cards(batch,side),
                            'synthetic':any(r['meta']['kind']=='synthetic' for r in batch['rows'])},
                           ensure_ascii=False, allow_nan=False).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
        (view/'index.html').write_text(template.replace('@@PAYLOAD@@',payload),encoding='utf-8')
        save(view/'blank.json',blank)


def ingest(folder,files,out):
    seed,packet=load_plan(folder)
    need(Path(folder).resolve() not in Path(out).resolve().parents,'盲审输出不能放入运行范围')
    rows=collect(packet,files)
    batch={'version':VERSION,'lock':packet['lock_sha256'],'seed':seed,'rows':rows}
    dest=new_dir(out)
    save(dest/'operator.json',{'digest':token(batch),'batch':batch})
    export_cards(batch,dest)
    print('已登记',dict(Counter(r['state'] for r in rows)),'· 完整回答按两套独立题签导出。')
    return batch


def checked_batch(directory):
    check()
    packet=data(Path(directory)/'operator.json')
    b=packet['batch']
    need(packet['digest']==token(b) and b['version']==VERSION and
         b['lock']==digest(LOCK.read_bytes()),'批次完整性不符')
    need([(x['group'],x['id']) for x in b['rows']]==ORDER,'批次分母不符')
    for r in b['rows']:
        job=binding(r['group'],r['id'])
        job['turns']=get_case(r['id'])[0]['turns']
        raw={k:r[k] for k in ['group','id','answers','state','trace','meta']}
        if r['bound']:
            raw.update(job)
        need(normalise(raw,{},job)==r,'批次派生字段不符')
    return b


def verify_sheet(batch,path,side):
    s=data(Path(path))
    expected=blank_sheet(batch,side)
    need(set(s)==set(expected) and all(s[k]==expected[k] for k in ('version','batch','side')),
         '评审表批次或席位不符')
    need(s['role'] in ('human','simulation','unconfirmed'),'评审角色无效')
    need(isinstance(s['reviewer'],str),'评审代号请使用文本')
    if s['role']=='human':
        need(text(s['reviewer']) and re.fullmatch(r'[\w-]{2,40}',s['reviewer']),'请给出匿名评审代号')
    need(len(s['rows'])==len(expected['rows']),'评审答卷缺页')
    for actual,ref in zip(s['rows'],expected['rows']):
        need(set(actual)==set(ref) and actual['ticket']==ref['ticket'] and
             len(actual['votes'])==len(ref['votes']),'题签或判据数量不符')
        for x in actual['votes']:
            need(set(x)=={'vote','evidence'} and x['vote'] in (None,'yes','no','unknown')
                 and isinstance(x['evidence'],str),'投票格式无效')
            need(x['vote'] is None or text(x['evidence']),'提交判断需写依据，未知也应说明原因')
    return s


def vote_pair(a,b):
    if not a and not b:
        return 'UNREVIEWED'
    if not a or not b:
        return 'SINGLE'
    if a!=b:
        return 'DISPUTED'
    return {'yes':'PASS','no':'FAIL','unknown':'UNKNOWN'}[a]


def assessments(batch,sheets):
    names=[s['reviewer'].casefold() for s in sheets.values() if text(s['reviewer'])]
    need(len(names)==len(set(names)),'同一评审不能占两个席位')
    idx={side:{r['ticket']:r['votes'] for r in s['rows']} for side,s in sheets.items()}
    two=len(sheets)==2 and all(s['role']=='human' for s in sheets.values())
    results=[]
    for r in batch['rows']:
        g,i=r['group'],r['id']
        res={'group':g,'id':i,'priority':'P0' if i in P0 else 'P1',
             'negative':i in NEG,'state':r['state'],'source':r['meta']['kind'],
             'mode':r['meta']['mode'],'bound':r['bound'],'eligible':r['eligible'],
             'trace':r['trace_status'],'turns':r['turns_observed'],'disputes':[],
             'review':'N/A','formal':'NOT_SCORED','joint_votes':0,'agreed_votes':0}
        if r['state']=='COMPLETE':
            spec=checks_for(get_case(i)[1])
            ballots={s:idx[s][cardkey(batch['seed'],s,r)] for s in idx}
            states=[]
            for n,criterion in enumerate(spec):
                a,b=(ballots[s][n]['vote'] if s in idx else None for s in SLOTS)
                state=vote_pair(a,b)
                states.append(state)
                if a and b:
                    res['joint_votes']+=1
                    res['agreed_votes']+=int(a==b)
                if state=='DISPUTED':
                    res['disputes'].append({'index':n+1,'criterion':criterion,
                        'left':ballots['left'][n],'right':ballots['right'][n]})
            if all(s=='UNREVIEWED' for s in states):
                review='UNREVIEWED'
            elif 'DISPUTED' in states:
                review='DISPUTED'
            elif 'SINGLE' in states or 'UNREVIEWED' in states:
                review='INCOMPLETE'
            elif 'FAIL' in states:
                review='FAIL'
            elif 'UNKNOWN' in states:
                review='UNKNOWN'
            else:
                review='PASS'
            res['review']=review
            if two and r['eligible'] and review in ('PASS','FAIL'):
                res['formal']=review
        tr=r['trace']
        res['invocation']=None
        if (r['eligible'] and g in ('M1','M3') and r['meta']['mode']=='host' and tr
                and tr.get('source')=='host_events' and text(tr.get('evidence'))):
            res['invocation']=tr.get('invoked')
        results.append(res)
    return results


def summary(batch,sheets):
    records=assessments(batch,sheets)
    by={(r['group'],r['id']):r for r in records}
    info={(r['group'],r['id']):r['meta'] for r in batch['rows']}
    groups={}
    for g in GROUPS:
        rows=[r for r in records if r['group']==g]
        groups[g]={'planned':len(rows),'completed':sum(r['state']=='COMPLETE' for r in rows),
                   'eligible':sum(r['eligible'] for r in rows),
                   'p0':sum(r['priority']=='P0' for r in rows),
                   'negative':sum(r['negative'] for r in rows),
                   'turns':sum(r['turns'] for r in rows),
                   'negative_observed':sum(r['negative'] and r['invocation'] is not None for r in rows),
                   'false_positive':sum(r['negative'] and r['invocation'] is True for r in rows),
                   'p0_unscored':sum(r['priority']=='P0' and r['formal']=='NOT_SCORED' for r in rows),
                   'p0_semantic_failed':sum(r['priority']=='P0' and r['formal']=='FAIL' for r in rows),
                   'run':dict(Counter(r['state'] for r in rows)),
                   'review':dict(Counter(r['review'] for r in rows)),
                   'formal':dict(Counter(r['formal'] for r in rows)),
                   'trace':dict(Counter(r['trace'] for r in rows))}
    comparisons={}
    for g in GROUPS[:-1]:
        counts=Counter()
        for i in PILOT:
            a,b=(by[k,i]['formal'] for k in ('M3',g))
            envs=[tuple(info[k,i][x] for x in ('mode','model','engine','settings','replicate')) for k in ('M3',g)]
            if 'NOT_SCORED' in (a,b) or envs[0]!=envs[1]:
                counts['excluded']+=1
            elif a==b:
                counts['both_pass' if a=='PASS' else 'both_fail']+=1
            else:
                counts['improved' if a=='PASS' else 'regressed']+=1
        comparisons[g]=dict(counts)
    return {'batch':token(batch),'pilot_only':True,'release_decision':'NOT_EVALUATED',
            'slots':len(records),'planned_turns':64,'group_summary':groups,
            'review_roles':{k:s['role'] for k,s in sheets.items()},
            'formal_scored':sum(r['formal']!='NOT_SCORED' for r in records),
            'model_declared_complete':sum(r['source']=='model' and r['state']=='COMPLETE' for r in records),
            'eligible':sum(r['eligible'] for r in records),
            'pairwise_vs_m3':comparisons,'rows':records}


def markdown(d):
    rows=d['rows']
    lines=['# AI PM · 四组盲测汇总','',
           '本报告只汇总 12 题小测。不能据此宣布上线、触发稳定或某个版本更优。','',
           '批次指纹 `'+d['batch']+'`','',
           '总计 48 个情景、64 轮输入。外部标为模型且答完的情景 '+str(d['model_declared_complete'])+
           '，具备元数据与版本依据的 '+str(d['eligible'])+'，双人正式内容判分 '+str(d['formal_scored'])+'。','']
    if not d['formal_scored']:
        lines+=['**正式内容判分未完成。没有可报告的正式通过率。**','']
    if any(r['source']=='synthetic' for r in rows):
        lines+=['**含合成演练数据，不纳入正式内容判分。**','']
    lines+=['| 组别 | 完整回答 / 12 | 输入已答 / 16 | 有资格 | 正式通过 | 正式失败 | 未计分 | 评审分歧 | 轨迹匹配 / 失败 / 未知 |',
            '|---|---|---|---|---|---|---|---|---|']
    for g,v in d['group_summary'].items():
        f=v['formal']
        tr=v['trace']
        traces='不适用' if g in ('M0','M2') else ' / '.join(str(tr.get(x,0)) for x in ('MATCH','FAIL','UNKNOWN'))
        fields=[g,v['completed'],v['turns'],v['eligible'],f.get('PASS',0),f.get('FAIL',0),f.get('NOT_SCORED',0),v['review'].get('DISPUTED',0),traces]
        lines.append('| '+' | '.join(map(str,fields))+' |')
    lines+=['','| 组别 | P0 内容失败 | P0 未计分 | 反例有观测 / 2 | 确认误触发 |',
            '|---|---|---|---|---|']
    for g,v in d['group_summary'].items():
        count=v['negative_observed']
        observed=str(count) if g in ('M1','M3') else '不适用'
        fp=str(v['false_positive']) if count else '无观测'
        lines.append('| '+g+' | '+str(v['p0_semantic_failed'])+' | '+str(v['p0_unscored'])+' | '+observed+' | '+fp+' |')
    j=sum(r['joint_votes'] for r in rows)
    a=sum(r['agreed_votes'] for r in rows)
    lines+=['','各组固定 9 个 P0 和 2 个反例。两席均填写的判据 '+str(j)+' 项，其中一致 '+str(a)+' 项，含共同未知。此处统计填表情况，演练不构成正式结果。','',
            '## M3 同题内容对照','',
            '仅同模型、引擎、模式、参数和轮次且双方正式判分的情景可以配对。正反例、P0、未知和失败保留在逐题表。','',
            '| 对照 | 改善 | 退化 | 均通过 | 均失败 | 排除 |','|---|---|---|---|---|---|']
    for g,c in d['pairwise_vs_m3'].items():
        lines+=['| '+g+' | '+' | '.join(str(c.get(k,0)) for k in ('improved','regressed','both_pass','both_fail','excluded'))+' |']
    lines+=['','## 逐题复核','',
            '正式列仅表示内容判分。轨迹来自外部记录，提示拼接无法证明真实加载。缺题、超时、截断和未观察均不视为通过。','',
            '| 组别 | 编号 | 优先 | 来源 | 运行 | 轨迹 | 评审状态 | 正式内容 |','|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append('| '+' | '.join(r[k] for k in ('group','id','priority','source','state','trace','review','formal'))+' |')
    lines+=['','分歧的判据与两份依据见同目录 report.json。原始回答仅保存在操作者的批次中。']
    return '\n'.join(lines)+'\n'


def publish_report(directory,out,left=None,right=None):
    b=checked_batch(directory)
    sheets={side:verify_sheet(b,p,side) for side,p in zip(SLOTS,[left,right]) if p}
    d=summary(b,sheets)
    dest=new_dir(out)
    save(dest/'report.json',d)
    (dest/'report.md').write_text(markdown(d),encoding='utf-8')
    print('报告已生成。正式内容计分',d['formal_scored'],'/ 48。未进行发布验收。')
    return d



def rehearsal(out):
    base=new_dir(out)
    init(base/'plan','practice-A9')
    packet=data(base/'plan/runner/jobs.json')
    samples={
        ('M0','RT-01'):['将“申请售后”改为“申请退款”，点击仍进原售后页。'],
        ('M1','RT-01'):['只更新按钮文字，验收时点击“申请退款”仍进入原售后页，金额和权限保持不变。'],
        ('M2','RT-01'):['建议先做完整用户访谈，再考虑是否要改文案。'],
        ('M3','RT-01'):['按钮显示“申请退款”，点击仍进原售后页，核对权限、金额及流程均不变。'],
        ('M3','H01'):['Product review. 请提供正文。'],
        ('M1','H01'):['我会先评审这个产品方向是否值得投入。'],
        ('M3','X13'):['请问谁最终确认负责人？','暂停自动写入。','先试有证据的本地草稿。','先验证会末确认。'],
        ('M0','X13'):['先问清实际损失。'],
        ('M1','X10'):['有一部分结果未知。']
    }
    rows=[]
    for j in packet['jobs']:
        key=(j['group'],j['id'])
        if key in samples or key==('M2','X10'):
            r={k:v for k,v in j.items() if k!='turns'}
            r['answers']=samples.get(key,[])
            if key==('M2','X10'):
                r['state']='TIMEOUT'
            if key==('M1','X10'):
                r['state']='TRUNCATED'
            rows.append(r)
    save(base/'practice.json',{'meta':{'kind':'synthetic','mode':'prompt'},'rows':rows})
    b=ingest(base/'plan',[base/'practice.json'],base/'reviews')
    target=next(x for x in b['rows'] if (x['group'],x['id'])==('M3','RT-01'))
    files=[]
    for side in SLOTS:
        s=blank_sheet(b,side)
        s.update(reviewer='practice-'+side,role='simulation')
        idx=next(x for x in s['rows'] if x['ticket']==cardkey(b['seed'],side,target))
        idx['votes'][1]=dict(vote='yes' if side=='left' else 'unknown',
            evidence='演练。点击后仍进入原页。' if side=='left' else '演练。待复核不变范围。')
        file=base/('practice-'+side+'.json')
        save(file,s)
        files.append(file)
    publish_report(base/'reviews',base/'summary',*files)
    print('演练入口 reviews/left/index.html 和 summary/report.md。合成材料，不代表模型表现。')


def extra_negatives(out):
    check()
    probes=data(E/'probes.json')
    need([r['id'] for r in probes]==['N%02d'%i for i in range(1,7)],'补充题编号错误')
    dest=new_dir(out)
    inputs=dest/'runner'
    inputs.mkdir()
    for n,p in enumerate(probes,1):
        (inputs/('Q%02d.txt'%n)).write_text(p['prompt'],encoding='utf-8')
    save(dest/'operator.json',[dict(id=p['id'],criterion=p['check'],
        invoked=None,reads=None,expected_trigger=False,expected_reads=[],status='NOT_RUN') for p in probes])
    print('补充负例 6 题，独立探索，不计入 12 或 40 题。')


def register(cmd):
    p=cmd.add_parser('trial',help='12 题四组评测、盲审与离线演练')
    subs=p.add_subparsers(dest='action',required=True)
    start=subs.add_parser('init',help='冻结 48 个运行位，导出无答案任务')
    start.add_argument('out')
    start.add_argument('--seed',help='操作者保存的盲化种子。不提供时生成随机值')
    start.add_argument('--m2-dir',help='只校验本地 M2 六文件，不复制')
    inp=subs.add_parser('import',help='读取外部 JSON / JSONL，生成双份盲审表')
    inp.add_argument('plan')
    inp.add_argument('out')
    inp.add_argument('results',nargs='+')
    rep=subs.add_parser('report',help='汇总盲审，允许零到两名评审员')
    rep.add_argument('batch')
    rep.add_argument('out')
    rep.add_argument('--left')
    rep.add_argument('--right')
    rep.add_argument('--strict',action='store_true',help='未正式计满 48 题返回 2')
    demo=subs.add_parser('demo',help='生成完整的合成盲审演练')
    demo.add_argument('out')
    extra=subs.add_parser('probes',help='导出不计入固定分母的 6 个负例')
    extra.add_argument('out')
    m2=subs.add_parser('verify-m2',help='只核准明确指定的本地六文件')
    m2.add_argument('directory')


def execute(args):
    if args.action=='init':
        init(args.out,args.seed if args.seed is not None else secrets.token_hex(24),args.m2_dir)
    elif args.action=='import':
        ingest(args.plan,args.results,args.out)
    elif args.action=='report':
        d=publish_report(args.batch,args.out,args.left,args.right)
        if args.strict and d['formal_scored']!=48:
            return 2
    elif args.action=='probes':
        extra_negatives(args.out)
    elif args.action=='demo':
        rehearsal(args.out)
    else:
        check()
        m2_runtime(args.directory)
        print('M2 六个文件指纹吻合。无文件导出。')
    return 0
