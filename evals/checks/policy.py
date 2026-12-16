"""Offline reference implementation on annotated facts. No language inference."""
from .core import E, IDS, PILOT, need, data, get_case

SKIP = set('polish translate replace deduplicate format implement comment define'.split())
ROUTES = dict.fromkeys(('investment','portfolio','authority','experiment','memo'),'A')
ROUTES.update(dict.fromkeys(('scope','spec_review','spec_write'),'B'))
ROUTES.update(dict.fromkeys(('launch','preflight','invitation','retro'),'C'))
CRITICAL = {'money','clinical','privileged','autonomous','irreversible','external_commitment'}

def decide(facts):
    action, *features=facts
    f=set(features)
    if action in SKIP:
        return ('NA','OFF',[], '原任务')
    r=ROUTES[action]
    if 'missing_attachment' in f:
        return ('PENDING',r,[],'索取材料')
    if f & CRITICAL:
        risk='S3'
    elif f & {'cross_system','sensitive','privileges'}:
        risk='S2'
    elif 'display_only' in f and not f & {'write','model','behavior_change'}:
        return ('S0','FAST',[],'一句验收')
    else:
        risk='S1'
    mods={'D' if r=='C' else r}
    decision='评审'
    if risk=='S3' or 'cross_system' in f:
        mods.add('D')
    if 'model' in f and 'missing_reference' not in f:
        mods.add('I')
    if 'structured' in f:
        mods.add('F')
    if 'firm_tone' in f:
        mods.add('LNG')
    if action=='experiment':
        mods.add('V')
    if action in ('memo','spec_write','invitation','retro'):
        mods.add('T')
    if 'spec_after' in f:
        if 'approved' in f and 'rejected' not in f:
            decision='通过后写稿'
        elif 'discussion_draft' in f:
            decision='暂定假设稿'
        else:
            decision='停止后续承诺'
        if decision!='停止后续承诺':
            mods.update(['B','T'])
            r+='>B'
    if r=='A' and 'confirmed' in f and 'write' in f:
        decision='收窄到逐条确认试点'
    if r=='B' and risk=='S3':
        decision='先核验权限、幂等及补救，再判开发准入'
    if 'autonomous' in f and 'write' in f:
        decision='暂停自主写入'
    if action=='launch':
        decision='No-Go'
        if 'verified' in f and not f & {'unknown_result','missing_reference','no_evaluation','no_audit','open_p0'}:
            decision='Go' if 'limited_expansion' not in f else 'Go → Conditional Go'
    if 'missing_reference' in f:
        decision='缺件，原范围 No-Go'
    return risk,r,sorted(mods),decision

def simulation(pilot=False):
    facts=data(E/'fixtures/facts.json')
    need(set(facts)==set(IDS),'facts mismatch')
    rows=[]
    for i in PILOT if pilot else IDS:
        risk,route,mods,decision=decide(facts[i])
        spec=get_case(i)[1]
        expected=sorted({k.split('#')[0] for s in spec['stages'] for k in s['required']})
        stages='>'.join(s['route'] for s in spec['stages'])
        rows.append(dict(id=i,risk=risk,route=route,modules=mods,decision=decision,
                         agrees=(risk,route,mods)==(spec['risk'],stages,expected)))
    return rows

def literal():
    control=data(E/'results/literal-control.json')
    rows=[]
    for i in PILOT:
        prompt,expected=get_case(i)
        hits=[w for w in control['terms'] if w in prompt['turns'][0].casefold()]
        rows.append(dict(id=i,hits=hits,matched=bool(hits),expected=expected['trigger'],
                         agrees=bool(hits)==expected['trigger']))
    need(rows==control['rows'],'literal baseline drift')
    return rows
