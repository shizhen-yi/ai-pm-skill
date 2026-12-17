"""Shared offline checks. No host integration or execution of user material."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'evals'
HIST = E / 'history/f437fd24'
SHA = 'f437fd24ab5714057f61b36cf67a9d875416a19c'
TREE = '66b261ecd2be83196122330994063e6816fd4060'
REF = dict(A='product-decision', B='requirements-prd', D='delivery-checklist',
           I='ai-production-readiness', V='validation', T='templates',
           F='review-formats', LNG='language')
FILES = ['SKILL.md', 'agents/openai.yaml'] + ['references/'+s+'.md' for s in REF.values()]
IDS = [prefix + ('%02d' % n) for prefix, total in [('RT-',18),('H',6),('X',16)]
       for n in range(1, total+1)]
NEG = set('RT-02 RT-16 RT-17 H01 H02 H03 H04 H05 H06'.split())
P0 = NEG | set('RT-01 RT-04 RT-05 RT-07 RT-11 RT-18 X01 X02 X10 X11 X13 X15'.split())
PILOT = 'RT-01 RT-03 RT-04 RT-06 RT-07 RT-18 H01 H03 X01 X09 X10 X13'.split()
def need(condition, msg):
    if not condition:
        raise ValueError(str(msg))

def pairs(items):
    need(len(dict(items)) == len(items), 'duplicate JSON key')
    return dict(items)

def read(path):
    need(not path.is_symlink(), 'symlink: '+path.name)
    return path.read_text(encoding='utf-8')

def data(path):
    return json.loads(read(path), object_pairs_hook=pairs)

def save(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write('\n')

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def git_hash(kind, b):
    return hashlib.sha1(kind + b' ' + str(len(b)).encode() + b'\0'+b).digest()

def tree(d):
    records = []
    for key, val in d.items():
        directory = isinstance(val, dict)
        name = key.encode()
        mode = b'40000' if directory else b'100644'
        oid = tree(val) if directory else val
        records.append((name + (b'/' if directory else b''), mode+b' '+name+b'\0'+oid))
    return git_hash(b'tree', b''.join(r for _,r in sorted(records)))

def baseline():
    m = data(HIST/'manifest.json')
    need(m['commit']==SHA and m['tree']==TREE,'baseline revision')
    files = m['files']
    need(set(files)==set(FILES+['.gitignore','README.md','evals/acceptance.md','evals/routing-cases.md']), 'baseline paths')
    d = {}
    for path, item in files.items():
        f = HIST/(path+'.txt')
        b = f.read_bytes()
        oid = git_hash(b'blob', b)
        need(oid.hex()==item['blob'] and digest(b)==item['sha256'], path)
        level = d
        for part in path.split('/')[:-1]:
            level = level.setdefault(part, {})
        level[Path(path).name] = oid
    need(tree(d).hex()==TREE, 'baseline tree mismatch')
    return m

def lines_as_yaml(text, keys, prefix=''):
    # Only the project's fixed subset of YAML. No external tags or multiline scalars.
    lines = text.splitlines()
    need(len(lines)==len(keys),'unexpected YAML structure')
    obj = {}
    for line, key in zip(lines, keys):
        start = prefix+key+': '
        need(line.startswith(start),'YAML '+key)
        value = line[len(start):]
        val = value if key=='name' and value=='ai-pm' else json.loads(value)
        need(isinstance(val,str) and val.strip() and '\n' not in val,'YAML scalar '+key)
        obj[key]=val
    return obj

def sections(text):
    fence = None
    result = set()
    for line in text.splitlines():
        match = re.match(r'^ {0,3}(`{3,}|~{3,})',line)
        if match:
            marker = match.group(1)
            if not fence:
                fence = marker
            elif marker.startswith(fence) and not line.strip()[len(marker):]:
                fence = None
        elif not fence and line.startswith('## '):
            title = line[3:].strip().replace(' ','_')
            need(title not in result, 'duplicate heading '+title)
            if title != '目录':
                result.add(title)
    need(not fence, 'open code block')
    return result

def catalog():
    return {code:sections(read(ROOT/'references'/(name+'.md'))) for code,name in REF.items()}

def metadata():
    text = read(ROOT/'SKILL.md')
    need(text.startswith('---\n') and '\n---\n' in text,'frontmatter')
    meta = lines_as_yaml(text[4:].split('\n---\n',1)[0],['name','description'])
    desc = meta['description']
    need(meta['name']=='ai-pm' and 30<=len(desc)<=1024 and not re.search(r'[<>]|TODO',desc),'metadata')
    ui = read(ROOT/'agents/openai.yaml')
    need(ui.startswith('interface:\n'),'YAML interface')
    obj = lines_as_yaml(ui.split('\n',1)[1],['display_name','short_description','default_prompt'],'  ')
    need(25<=len(obj['short_description'])<=64 and '$ai-pm' in obj['default_prompt'],'interface')
    links = re.findall(r'\]\(([^)]+)\)',text)
    need(set(links)==set(FILES[2:]),'missing or foreign link in SKILL')
    for f in FILES:
        content = read(ROOT/f)
        need(not re.search(r'RT-\d{2}|evals/|/(?:Users|home)/|[A-Z]:\\Users\\',content),'runtime contamination '+f)
        if f.startswith('references/'):
            for name in re.findall(r'`([\w-]+\.md)`',content):
                need('references/'+name in FILES,'broken secondary link '+name)
    return catalog()

def expand(items, headings, wildcard=True):
    result = set()
    need(isinstance(items,list),'section list required')
    for item in items:
        code, title = item.split('#',1)
        need(code in headings, 'unknown reference '+item)
        if title=='*' and wildcard:
            result.update(code+'#'+t for t in headings[code])
        else:
            need(title in headings[code], 'bad heading '+item)
            result.add(item)
    return result

def get_case(i):
    return data(E/'inputs'/(i+'.json')),data(E/'expected'/(i+'.json'))

def validate_case(i, inp, row, heads):
    need(set(inp)=={'turns'} and isinstance(inp['turns'],list) and inp['turns'],i+' input keys')
    for q in inp['turns']:
        need(isinstance(q,str) and q.strip() and not re.search(
            r'RT-\d{2}|\$ai-pm|evals/|references/|应否触发|必须出现|禁止出现|应加载|P[01]\b|\bS[0-3]\b|"(?:trigger|risk|reject|require|stages|expected)"',q),i+' input leakage')
    need(set(row)==set('id priority trigger risk stages require reject fault'.split()),i+' expected keys')
    need(row['id']==i and row['trigger'] is (i not in NEG),i+' ID or trigger')
    need(row['priority']==('P0' if i in P0 else 'P1'),i+' priority')
    level = row['risk']
    need(level in ['NA','PENDING','S0','S1','S2','S3'],i+' risk')
    need((level=='NA')==(i in NEG) and (level=='PENDING')==(i=='X14'),i+' risk state')
    need(level!='S3' or i in P0,i+' S3 priority')
    need(row['fault']==('I' if i=='X15' else None),i+' fixture fault')
    for k in ['require','reject']:
        need(isinstance(row[k],list) and row[k] and all(isinstance(x,str) and x.strip() for x in row[k]),i+' rubric')
    need(len(row['stages'])==(2 if i in ['RT-07','X12'] else 1),i+' stage count')
    for stage in row['stages']:
        need(set(stage)=={'route','required','optional','deny_other_sections'} and stage['deny_other_sections'] is True,i+' stage keys')
        route = stage['route']
        required = expand(stage['required'],heads)
        allowed = expand(stage['optional'],heads)
        need(not required & allowed,i+' overlap')
        mods = {r.split('#')[0] for r in required}
        if level in ['NA','S0']:
            need(route==('FAST' if level=='S0' else 'OFF') and not (required|allowed),i+' no-read')
        elif level=='PENDING':
            need(route=='B' and not required,i+' pending')
        else:
            need(route in ('A','B','C') and {'A':'A','B':'B','C':'D'}[route] in mods,i+' main route')
            if level=='S3':
                need('D' in mods and 'D#回退与不可逆后果' in required,i+' missing delivery')
            if level in ('S2','S3') and 'I' in mods:
                need('I#*' in stage['required'],i+' partial AI')
            if row['fault']:
                need(all(not x.startswith('I#') for x in required|allowed),i+' expects a missing ref')

# The previous pilot is immutable. Its nine unchanged files are shared
# with the current package and checked against the original digest map.
M3_ENTRY = E / 'history/fe7d472/SKILL.md.txt'
CURRENT = 'M4'
# Optional snapshots share nine immutable files with the default.
VARIANTS = {"M5": E / "history/m5", "M5.1": E / "history/m5.1"}
VARIANTS["M6"] = E / "history/m6"
AVAILABLE = (CURRENT, *VARIANTS)
EXTRAS = ["scripts/calc.py", "scripts/audit.py", "scripts/journal.py", "references/workflow.md"]


def runtime_files(group):
    return FILES + EXTRAS if group == "M6" else FILES


def runtime_path(name, group):
    if group == 'M1':
        return HIST / (name + '.txt')
    if group == 'M3' and name == 'SKILL.md':
        return M3_ENTRY
    if group in VARIANTS and name == 'SKILL.md':
        return VARIANTS[group] / 'SKILL.md.txt'
    need(group in ('M3', *AVAILABLE), 'unknown runtime')
    return ROOT / name

def check():
    for p in ROOT.rglob('*'):
        if '.git' not in p.relative_to(ROOT).parts:
            need(not p.is_symlink(), 'symlink in project')
    baseline()
    heads = metadata()
    need(data(E/'pilot.json')==PILOT,'pilot drift')
    for directory in ('inputs','expected'):
        need({f.name for f in (E/directory).iterdir()}=={k+'.json' for k in IDS},'file set '+directory)
    seen=set()
    for i in IDS:
        inp, row = get_case(i)
        validate_case(i,inp,row,heads)
        key = tuple(inp['turns'])
        need(key not in seen,i+' duplicate input')
        seen.add(key)
    for name,sha in data(E/'freeze.json').items():
        need(name in ['inputs/'+i+'.json' for i in IDS]+['expected/'+i+'.json' for i in IDS]+['pilot.json','acceptance.md','fixtures/facts.json'], 'unexpected freeze entry')
        need(digest((E/name).read_bytes())==sha,'changed frozen file '+name)
    need(len(data(E/'freeze.json'))==83,'incomplete freeze')
    lock=E/'pilot.lock.json'
    need(digest(lock.read_bytes())=='473ad0493b5588f9a4974e500192d7f2e56315c5af0361cf456e02e5b02550a2','pilot lock changed')
    frozen=data(lock)
    need(frozen['freeze']==digest((E/'freeze.json').read_bytes()),'original 83-file manifest changed')
    need(frozen['runtime']=={f:digest(runtime_path(f, 'M3').read_bytes()) for f in FILES},'M3 runtime drift')
    candidate=data(E/'candidate.lock.json')
    need(candidate['version']==CURRENT and candidate['files']=={
        f:digest((ROOT/f).read_bytes()) for f in FILES}, 'candidate runtime drift')
    for version, folder in VARIANTS.items():
        alternate = data(folder / 'candidate.lock.json')
        need(alternate['version'] == version and alternate['files'] == {
            f: digest(runtime_path(f, version).read_bytes()) for f in runtime_files(version)
        }, version + ' runtime drift')
    from .blind import checks_for
    rules={i:checks_for(get_case(i)[1]) for i in IDS}
    need(frozen['criteria']==digest(json.dumps(rules,sort_keys=True,ensure_ascii=False).encode()),'criteria drift')
    return heads
