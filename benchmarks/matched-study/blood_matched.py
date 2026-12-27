#!/usr/bin/env python3
"""New four-language pilot. Frozen studies/product are imported, never edited."""
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
PRIVATE=ROOT/'benchmarks/private-evidence/blood-matched-20261227'
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
D=load('blood_isolated_development',HERE/'development.py');B=D.B;C=load('blood_corpus',HERE/'blood_corpus.py')
LANGUAGES=('blood','lobo','rust','python');MODEL=D.MODEL;sha=D.sha
BLOOD=PRIVATE/'setup/toolchain/blood'
OLD_GUIDE=B.guide;OLD_EDITABLE=B.editable;OLD_BUILD=B.build;OLD_EXECUTE=B.execute;OLD_INTEGRITY=B.integrity;OLD_POLICY=B.policy;OLD_GRADE=B.grade_comprehension
EXCLUDE=('app.','TASK.','GUIDE.','check.','AGENTS.','package.')
BLOOD_GUIDE='''Blood 0.0.25 compact task guide. namespace study applies to all files; no imports. Use fully qualified std names or prelude names Vec, Option. Functions: pub fn run(xs:Vec<i64>)->i64 { let sum:i64=0; for x in xs { sum += x }; sum }. let is mutable; no let mut. Semicolons are optional. A block's last expression is its value. Use if/else, while, for, match; return/break/continue work. Structs: pub struct A { pub n:i64 }; construct A { n:1 }. @derive(Copy) for scalar enums. Enum expressions .Credit(3), .Lock when Event is expected, otherwise Event.Credit(3); patterns .Credit(n), .Lock. No Rust :: notation. Option expressions .Some(x), .None with expected Option type; match .Some(v)/.None. Constructor names cannot be bare expressions. Integers have explicit conversions .to_i64(), .to_u64(), .to_u8(); no as cast. Vec length/index use u64; [] creates an empty Vec when type is known. v[i] borrows; v.push(x), v.pop() ?? default, v.slice(from,to) (exclusive end), v.clone(), v.len(). for x in xs reads xs. Function parameters borrow by default: you can call step(state,event) repeatedly; clone records/vectors when constructing an owned copy from a borrow. Mutating a parameter requires mut in declaration and call, moving requires move; locals can mutate normally. For all these tasks read-borrow inputs and return an owned Summary. Do not add needs/fails or IO to logic. Standard library helpers are available through the compiler's bundled store. The fixed adapter handles JSON/stdin/stdout; frames are Vec<Vec<u8>>, normalized to lowercase hex by the grader. The package entry is study.main.\n'''

DOMAIN='''Closed input domain (shared across languages): input is exactly one object with only the stated keys. ledger: {initial,events}, initial integer 0..1000000, at most32 events; each event exactly [kind,amount], integer kind0=Credit,1=Debit,2=Lock,3=Unlock; amount integer -1000000..1000001, ignored for locks. Change adds kind4=Undo, its amount ignored. scheduler: {jobs,budget}, budget integer0..512; at most24 jobs, each exactly {id,cost,deps}, IDs are unique0..n-1 in arbitrary order, cost integer0..64; deps list of valid IDs, may repeat/cycle/self; change adds required priority integer -1000..1000. frames: {data,limit}, data even-length hex representing at most512 bytes (upper/lowercase input accepted), limit integer0..64. No extra keys. JSON booleans are not integers. Output Summary fields are exactly those in model; integer fields use JSON numbers (not strings), sequences preserve order; frames use lowercase hex strings, including "" for empty payload. These are the only admissible witness/counterexample inputs in comprehension, which uses BASE, not change, domain.\n'''
SCHEMA={'keys':['predictions','witness','direct_calls','impacted','fault_location','counterexample'],'predictions':'array of exactly six full Summary objects, in input order','witness':'one BASE input object','direct_calls':'array of unique plain function names','impacted':'array of unique plain function names','fault_location':'one plain function name string','counterexample':'one BASE input object','encoding':'one bare JSON object, no extra keys, no Markdown fences'}

def schedule():
 rows=[]
 for f,family in enumerate(B.FAMILIES):
  for p,phase in enumerate(B.PHASES):
   offset=(f+p)%4
   for language in LANGUAGES[offset:]+LANGUAGES[:offset]:rows.append(dict(index=len(rows),repeat=0,family=family,phase=phase,language=language,reasoning='high'))
 return rows

def editable(language):return ['logic.blood'] if language=='blood' else OLD_EDITABLE(language)
def fixtures(row):
 f,l,p=row['family'],row['language'],row['phase'];changed=p=='change'
 files=C.files(f,changed,starter=changed) if l=='blood' else B.sources(f,l,changed,starter=changed)
 if p=='construction':files.update({'logic.blood':C.stub(f)} if l=='blood' else B.stub(f,l))
 if p=='comprehension':files['ANSWER_SCHEMA.json']=json.dumps(SCHEMA,indent=2)+'\n'
 return files

def guide(language):
 common='''Only declared algorithm files are editable; scratch/ is disposable for probes. Preserve supplied models, adapters and Lobo stable IDs. Do not inspect other directories/trials, real repository, compiler binaries or external skill homes; compiler execution for authoring/checking is allowed. No network/dependencies/IO/native calls in algorithms. Use python3 check.py for at most6 visible checks; builds/checks count within120s/16 command items. No delegation. Fixed wrappers implement input/output only. For comprehension no tools/execution, answer the stated questions using source and the BASE closed domain.\n'''
 body=BLOOD_GUIDE if language=='blood' else {'lobo':B.LOBO_GUIDE,'rust':B.RUST_GUIDE,'python':B.PYTHON_GUIDE}[language]
 if language=='lobo':body+='\n'+str(B.COMPILER)+' identities sync logic.lobo --source model.lobo --source util.lobo\n'
 if language=='blood':body+='\nDirect compilation (optional, still counts): BLOOD_TOOLCHAIN=local BLOOD_OFFLINE=1 BLOOD_CACHE_DIR=/tmp/lobo-blood-agent-UNIQUE '+str(BLOOD)+' build study.main -o scratch/program\nUse a unique cache outside the checkout; no shared cache across trials. python3 check.py works without this command.\n'
 return common+body

def task_text(row):
 f,l,p=row['family'],row['language'],row['phase']
 text='Task family: '+f+'. Phase: '+p+'.\n'+B.BASE_REQUIREMENTS[f]+'\n\n'+DOMAIN
 text+='\nRequired signature: run('+(C.signature(f) if l=='blood' else B.signature(f,l))+') -> Summary.\n'
 if p=='change':text+='\n'+B.CHANGE_REQUIREMENTS[f]+'\nThe supplied logic is the correct BASE algorithm. Fixed DTOs already expose the new case/field; completing the new enum case may be necessary for static exhaustiveness.\n'
 if p=='comprehension':
  text+='\n'+B.comprehension_questions(f)+'\nImpact means a different return value for identical well-typed direct arguments satisfying each helper precondition, including internal states not reachable from run. Ignore constructor/builtin/standard-library calls and util.reverse. Predictions use the original source as written, not the mutant.\nResponse contract: '+json.dumps(SCHEMA)+'\nUse NO tools. End with ONLY that bare JSON object.\n'
 else:text+='\nEditable files: '+', '.join(editable(l))+'. scratch/ probes are permitted but not graded. Run python3 check.py. All other supplied files are read-only.\n'
 return text

def comprehension_prompt(row):
 files=fixtures(row)
 return 'Source-only comprehension. Do not use tools.\n'+task_text(row)+'\n'+guide(row['language'])+'\n'+'\n'.join('FILE '+name+'\n'+text for name,text in files.items() if '.ids.' not in name and not name.startswith(EXCLUDE))

def grade_comprehension(family,answer):
 result=OLD_GRADE(family,answer)
 shape=isinstance(answer,dict) and set(answer)==set(SCHEMA['keys'])
 result['response_shape']=shape;result['accepted']=result['accepted'] and shape
 return result

def parse_answer(text):
 try:return json.loads(text)
 except (ValueError,TypeError):return None

def normalize_blood(family,value):
 if family=='frames':
  if not isinstance(value,dict) or not isinstance(value.get('frames'),list):raise ValueError('invalid frames Summary')
  frames=[]
  for frame in value['frames']:
   if not isinstance(frame,list) or any(type(b) is not int or not 0<=b<=255 for b in frame):raise ValueError('invalid frame bytes')
   frames.append(bytes(frame).hex())
  return value|{'frames':frames}
 return value

def build(directory,language,destination):
 if language!='blood':return OLD_BUILD(directory,language,destination)
 cache=Path(tempfile.mkdtemp(prefix='lobo-blood-compile-'))
 env=dict(os.environ,BLOOD_TOOLCHAIN='local',BLOOD_OFFLINE='1',BLOOD_CACHE_DIR=str(cache))
 command=[str(BLOOD),'build','study.main','-o',str(destination)]
 try:
  p=subprocess.run(command,cwd=directory,env=env,capture_output=True,text=True,timeout=35)
  return dict(ok=p.returncode==0,command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,cache='fresh external temporary; removed after build')
 finally:shutil.rmtree(cache)

def execute(directory,language,family,args,binary):
 if language!='blood':return OLD_EXECUTE(directory,language,family,args,binary)
 p=subprocess.run([str(binary)],input=json.dumps(args),cwd=directory,capture_output=True,text=True,timeout=10)
 if p.returncode:raise ValueError(json.dumps(dict(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))[:4096])
 return normalize_blood(family,json.loads(p.stdout))

def integrity(folder,fixed,language):
 # Every supplied fixed byte and stable ID is checked by the frozen validator.
 issues=[x for x in OLD_INTEGRITY(folder,fixed,language) if x not in ('unexpected:scratch','unexpected:__pycache__')]
 for p in folder.rglob('*'):
  n=str(p.relative_to(folder))
  if p.is_symlink():issues.append('symlink:'+n)
  elif p.is_file() and n.startswith('__pycache__/') and not n.endswith('.pyc'):issues.append('unexpected:'+n)
 return sorted(set(issues))

def policy(code,language):
 if language!='blood':return OLD_POLICY(code,language)
 # Scope check, not a security sandbox. Fixed native adapter alone owns IO.
 clean=re.sub(r'//[^\n]*','',code)
 return ['forbidden:'+word for word in ('std.sys.','std.os.','extern','unsafe') if word in re.sub(r'\s+','',clean)]

def assess(folder,fixed,row,out,hidden=False):
 out.mkdir(parents=True,exist_ok=False);language=row['language'];issues=integrity(folder,fixed,language)
 name=editable(language)[0];code=(folder/name).read_text() if (folder/name).is_file() else '';issues+=policy(code,language)
 files=dict(fixed)
 for name in editable(language):
  p=folder/name
  if p.is_file() and not p.is_symlink() and p.stat().st_size<=65536:files[name]=p.read_text()
 B.save_sources(out/'source',files);cases=B.cases(row['family'],row['phase']=='change',hidden)
 result=dict(issues=issues,build=None,cases=[],accepted=False,total=len(cases),passed=0)
 if not issues:
  try:
   compiled=build(out/'source',language,out/'program');result['build']=compiled
   if compiled['ok']:
    for args in cases:
     expected=B.oracle(row['family'],args,row['phase']=='change')
     try:actual=execute(out/'source',language,row['family'],args,out/'program');error=None
     except Exception as exc:actual=None;error=str(exc)[:4096]
     result['cases'].append(dict(input=args,expected=expected,actual=actual,error=error,ok=B.equal(expected,actual)))
   result['accepted']=len(result['cases'])==len(cases) and all(c['ok'] for c in result['cases'])
  except Exception as exc:result['infrastructure_error']=repr(exc)
 result['passed']=sum(c['ok'] for c in result['cases']);B.write_json(out/'result.json',result);return result

def configure():
 B.editable=editable;B.fixtures=fixtures;B.guide=guide;B.task_text=task_text;B.assess=assess;B.grade_comprehension=grade_comprehension;B.parse_answer=parse_answer

def trial_function():
 # Narrow in-memory deduplication of the old comprehension generator. Old file stays frozen.
 def patch(code):
  return code.replace(co_consts=tuple(patch(x) if isinstance(x,types.CodeType) else EXCLUDE if x=='app.' else x for x in code.co_consts))
 return types.FunctionType(patch(B.run_trial.__code__),B.__dict__)

def validate(out):
 out.mkdir(parents=True,exist_ok=False);rows=[];configure()
 for family in B.FAMILIES:
  for language in LANGUAGES:
   for changed in (False,True):
    for kind in ('reference','mutant'):
     key='-'.join((family,language,'change' if changed else 'base',kind));folder=out/key
     files=C.files(family,changed) if language=='blood' else B.sources(family,language,changed)
     if kind=='mutant':files[editable(language)[0]]=C.mutant(family,changed) if language=='blood' else B.mutant(family,language,changed)
     B.save_sources(folder,files);result=assess(folder,files,dict(family=family,language=language,phase='change' if changed else 'construction'),out/(key+'-check'),True)
     row=dict(key=key,family=family,language=language,changed=changed,kind=kind,result=result);rows.append(row);B.write_json(out/'results.json',rows)
     print(key,result['build'] and result['build']['ok'],result['accepted'],result['passed'],flush=True)
     if not result['build'] or not result['build']['ok'] or result['accepted']!=(kind=='reference'):raise ValueError(key+' failed calibration')
 return rows

def extras(row):
 return {'TASK.txt':task_text(row),'GUIDE.txt':guide(row['language']),'check.py':B.CHECK_CLIENT,'AGENTS.md':'This is an isolated matched experiment. Follow TASK.txt and GUIDE.txt. Only the declared algorithm files are editable. Do not inspect other directories.\n'}

def register(out,validation):
 values=json.loads(validation.read_text());assert len(values)==48
 assert all(v['result']['build']['ok'] and v['result']['accepted']==(v['kind']=='reference') for v in values)
 out.mkdir(parents=True,exist_ok=False);inputs={};configure()
 for row in schedule():
  files=fixtures(row)|extras(row);B.save_sources(out/'inputs'/('%02d'%row['index']),files)
  prompt=comprehension_prompt(row) if row['phase']=='comprehension' else D._PROMPT_COMMON
  (out/('prompt-%02d.txt'%row['index'])).write_text(prompt)
  inputs[str(row['index'])]=dict(files=D.hashed(files),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
 names=('blood_matched.py','blood_corpus.py','blood_report.py','test_blood_matched.py','test_blood_report.py','study.py','luna.py','development.py','development_corpus.py')
 old=json.loads((PRIVATE/'development/prior-paper-index.json').read_text())
 paths=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
 protected={p:sha(ROOT/p) for p in paths if p and (p.startswith(('src/','spec/','libraries/','editors/','examples/','tests/','verification/','.agents/skills/','benchmarks/matched-study/')) or p in ('README.md','VISION.md','Cargo.toml','Cargo.lock'))}
 toolchain={str(p.relative_to(BLOOD.parent)):sha(p) for p in BLOOD.parent.rglob('*') if p.is_file()}
 env=D.L.environment();release=json.loads((PRIVATE/'setup/release.json').read_text())
 manifest=dict(format='lobo-blood-matched-study/1',registered_on_utc='2026-12-27',model=MODEL,reasoning='high',scheduled=36,schedule=schedule(),inputs=inputs,code={str((HERE/n).relative_to(ROOT)):sha(HERE/n) for n in names},protected=protected,compiler_sha256=sha(B.COMPILER),blood=dict(version='0.0.25',release_commit=release['target_commitish'],archive_sha256=sha(PRIVATE/'setup/blood-0.0.25-linux-x86_64.tar.gz'),toolchain_files=toolchain,cache='fresh outside checkout for each graded compile; no inter-trial reuse; bundled immutable standard store allowed'),validation_sha256=sha(validation),prior_paper_index_sha256=sha(PRIVATE/'development/prior-paper-index.json'),limits=dict(deadline_s=120,command_tool_items=16,visible_checks=6,build_s=35,check_client_s=40,hard_token_cap=None),environment=env,compiler_regression=dict(reused=True,passed=312,path='benchmarks/results/2026-11-24-learning-verification.json',sha256=sha(ROOT/'benchmarks/results/2026-11-24-learning-verification.json')),failure_policy='One source-free availability canary; no retries, replacements or fallback. Stop after3 consecutive infrastructure failures, retain unknown usage and all unattempted assignments.',primary='Timely completion AND full final acceptance AND source/ID integrity within common limits. Candidate correctness, 11 comprehension items and per-case coverage separate.',analysis='Report every assignment, phase/language success, candidate correctness, executed cases, all-known/unknown usage and complete paired total(input+output) token ratios vs Lobo. All failed usage included, missing never zero. No significance/superiority claim from3 families.',limitations=['Exploratory small public3-family pilot, one repetition; no blind/unseen task claim;36 attempts are not36 independent tasks','Fresh matched cohort; do not merge historical Sol/Luna results or attribute differences to one construct','Whole language/toolchain plus task-specific compact guide, not isolated syntax or skill treatment; language pretraining familiarity unknown','No per-language skill installed; same explicit schema/domain and deduplicated comprehension wrapper, distinct guided syntax bytes reported','120s includes builds/checks; final grading outside window; late public controller may drain without additional agent usable time','CLI exposes model alias, not immutable weights/hidden host instructions; no enforceable hard token cap or billing estimate','Fixed native JSON/CLI adapters excluded from logic editing and comprehension; Blood frames normalized numeric bytes to common hex','Blood release0.0.25 differs from previously reviewed dev revision; source/version pins remain distinct','Common check harness does not isolate full semantic-store/LSP/property/provider benefits; changes to Lobo are proposals only','Cold per-graded-build Blood cache prevents inter-trial leakage; Rust/sysroot/Lobo runtime and Blood bundled store are immutable, OS caches not flushed','Raw wall time is task-completion cost on a shared host, not language runtime or compiler speed benchmark','Closed-input and response policy explicitly disclosed; pure functions only, no network/DB/security/production readiness inference'])
 B.write_json(out/'manifest.json',manifest);return manifest

def verify_registration(reg):
 assert all(sha(ROOT/p)==h for p,h in reg['code'].items())
 assert all(sha(ROOT/p)==h for p,h in reg['protected'].items())
 assert sha(B.COMPILER)==reg['compiler_sha256']
 assert all(sha(BLOOD.parent/p)==h for p,h in reg['blood']['toolchain_files'].items())
 for row in reg['schedule']:
  files=fixtures(row)|extras(row);assert D.hashed(files)==reg['inputs'][str(row['index'])]['files']
  prompt=comprehension_prompt(row) if row['phase']=='comprehension' else D._PROMPT_COMMON
  assert hashlib.sha256(prompt.encode()).hexdigest()==reg['inputs'][str(row['index'])]['prompt_sha256']

def run(out,registration):
 reg=json.loads(registration.read_text());verify_registration(reg);configure();out.mkdir(parents=True,exist_ok=False)
 B.write_json(out/'environment-before.json',D.L.environment());rows=[];previous=os.environ.get('CODEX_HOME')
 with tempfile.TemporaryDirectory(prefix='lobo-blood-home-') as parent:
  os.environ['CODEX_HOME']=str(D.isolated_home(Path(parent)))
  try:
   availability=D.L.canary(B,'high',out/'availability');print('CANARY',availability['available'],flush=True);streak=0;trial=trial_function()
   for row in reg['schedule'] if availability['available'] else []:
    print('START',row,flush=True);value=trial(row,out);rows.append(value);B.write_json(out/'results.json',rows)
    assert sha(out/('trial-%02d'%row['index'])/'prompt.txt')==reg['inputs'][str(row['index'])]['prompt_sha256']
    print('END',row['index'],value['status'],value['accepted'],value['grading']['passed'],value['usage'],flush=True)
    streak=streak+1 if D.L.infrastructure_failure(value) else 0
    if streak>=3:break
   attempted={r['assignment']['index'] for r in rows};B.write_json(out/'results.json',rows);B.write_json(out/'unattempted.json',[r for r in reg['schedule'] if r['index'] not in attempted])
  finally:
   if previous is None:os.environ.pop('CODEX_HOME',None)
   else:os.environ['CODEX_HOME']=previous
 B.write_json(out/'environment-after.json',D.L.environment());print('FINISHED',len(rows),flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['validate','register','run']);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--validation',type=Path,default=PRIVATE/'validation/results.json');parser.add_argument('--registration',type=Path,default=PRIVATE/'registration/manifest.json');a=parser.parse_args()
 if a.operation=='validate':validate(a.out.resolve())
 elif a.operation=='register':register(a.out.resolve(),a.validation.resolve())
 else:run(a.out.resolve(),a.registration.resolve())
