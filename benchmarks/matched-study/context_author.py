"""Fresh matched context/author availability pilot; old product and studies are read-only."""
import argparse,hashlib,importlib.util,json,os,random,selectors,shutil,signal,subprocess,tempfile,threading,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
D=load('context_author_development',HERE/'development.py');B=D.B
MODEL='gpt-5.6-luna';DEADLINE=120;TOOL_LIMIT=16;CHECK_LIMIT=6
PRIVATE=ROOT/'benchmarks/private-evidence/context-author-20261228';COMPILER=PRIVATE/'freeze/lobo'
TASKS=tuple(f+'-'+p for p in ('construction','comprehension','change') for f in ('parcel','reservation'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
write=B.write_json

def schedule():
 rows=[]
 for i,task in enumerate(TASKS):
  for arm in (('control','tools') if i%2==0 else ('tools','control')):rows.append(dict(index=len(rows),task=task,family=task.split('-')[0],phase=task.split('-')[1],arm=arm))
 return rows

def oracle(f,args,changed=False):
 a,b,c=args
 if f=='parcel':
  if a<=0:return -1
  if b not in (1,2):return -2
  if c<0:return -3
  insurance=3 if c>20 else 0
  if changed:insurance=0 if b==1 else insurance*2
  return a*b+5+insurance-(4 if a>=10 and b==2 else 0)
 if a<0:return -1
 if b<=0:return -2
 if c not in (0,1):return -3
 if b>a+(2 if changed and c==1 else 0):return 0
 cost=b*(c+1)
 return cost if cost>=(3 if c==1 else 1) else 0

POLICY={
'parcel':'''module policy;
fn transport(weight:I64,zone:I64)->I64 requires {weight>0 && (zone==1 || zone==2)} {weight*zone+5}
fn insurance(declared:I64)->I64 requires {declared>=0} {if declared>20 {3} else {0}}
fn discount(weight:I64,zone:I64)->I64 {if weight>=10 && zone==2 {4} else {0}}
fn unused(x:I64)->I64 {x+99}
identities {module:"pilot.parcel.policy",transport:"pilot.parcel.transport",insurance:"pilot.parcel.insurance",discount:"pilot.parcel.discount",unused:"pilot.parcel.unused"}
''',
'reservation':'''module policy;
fn units(requested:I64,priority:I64)->I64 requires {requested>0 && (priority==0 || priority==1)} {requested*(priority+1)}
fn minimum(priority:I64)->I64 {if priority==1 {3} else {1}}
fn unused(x:I64)->I64 {x+99}
identities {module:"pilot.reservation.policy",units:"pilot.reservation.units",minimum:"pilot.reservation.minimum",unused:"pilot.reservation.unused"}
'''}

def logic(f,changed=False,stub=False):
 if f=='parcel':
  head='module logic; use policy {transport,insurance,discount};\nfn run(weight:I64,zone:I64,declared:I64)->I64 '
  body='''{if weight<=0 {-1} else {if zone!=1 && zone!=2 {-2} else {if declared<0 {-3} else {
let charge=insurance(declared);transport(weight,zone)+CHARGE-discount(weight,zone)
}}}}'''.replace('CHARGE','(if zone==1 {0} else {charge*2})' if changed else 'charge')
 else:
  head='module logic; use policy {units,minimum};\nfn run(seats:I64,requested:I64,priority:I64)->I64 '
  body='''{if seats<0 {-1} else {if requested<=0 {-2} else {if priority!=0 && priority!=1 {-3} else {
let capacity=CAPACITY;if requested>capacity {0} else {let cost=units(requested,priority);if cost>=minimum(priority) {cost} else {0}}
}}}}'''.replace('CAPACITY','seats+(if priority==1 {2} else {0})' if changed else 'seats')
 return head+('{0}' if stub else body)+'\n'

def ids(f):
 names=['transport','insurance','discount'] if f=='parcel' else ['units','minimum']
 return json.dumps(dict(format='lobo-identities/0.1',identities={'module':'pilot.'+f+'.logic','run':'pilot.'+f+'.run'}|{'policy.'+n:'pilot.'+f+'.'+n for n in names}),indent=2)+'\n'

def cases(f,hidden=False):
 out=([[0,0,-1],[1,1,0],[10,2,20],[10,2,21],[2,1,21]] if f=='parcel' else [[0,1,0],[1,1,1],[2,2,1],[1,3,1],[-1,0,9]])
 if hidden:
  rng=random.Random(20261228 if f=='parcel' else 20261229)
  out+=([[rng.randrange(-2,31),rng.randrange(0,4),rng.randrange(-2,41)] for _ in range(75)] if f=='parcel' else [[rng.randrange(-2,16),rng.randrange(-2,18),rng.randrange(-1,3)] for _ in range(75)])
  out+=([[w,z,d] for w in (1,9,10) for z in (1,2) for d in (19,20,21)] if f=='parcel' else [[s,r,p] for s in (0,1,2) for r in (1,2,3,4) for p in (0,1)])
 return out

def predictions(f):return ([[0,0,-1],[1,3,-1],[10,2,20],[10,2,21],[9,2,21],[2,1,0]] if f=='parcel' else [[-1,0,2],[0,1,0],[1,1,1],[2,1,0],[3,2,1],[1,3,1]])
def answer(f):
 return dict(predictions=[oracle(f,x) for x in predictions(f)],direct_calls=['pilot.'+f+'.'+n for n in (['transport','insurance','discount'] if f=='parcel' else ['units','minimum'])],impacted=['pilot.'+f+'.'+n for n in (['insurance','run'] if f=='parcel' else ['minimum','run'])],helper_contract=({'weight_min':1,'zones':[1,2]} if f=='parcel' else {'requested_min':1,'priorities':[0,1]}))
def grade_comprehension(f,value):
 expected=answer(f);shape=type(value)is dict and set(value)==set(expected);checks={}
 for i,x in enumerate(expected['predictions']):checks['prediction_'+str(i)]=shape and type(value['predictions'])is list and len(value['predictions'])==6 and type(value['predictions'][i])is int and value['predictions'][i]==x
 for key in ['direct_calls','impacted']:
  v=value.get(key) if shape else None;checks[key]=type(v)is list and len(v)==len(expected[key]) and all(type(x)is str for x in v) and set(v)==set(expected[key])
 contract=value.get('helper_contract') if shape else None;wanted=expected['helper_contract']
 checks['helper_contract']=type(contract)is dict and set(contract)==set(wanted) and all((type(contract[k])is int and contract[k]==v) if type(v)is int else (type(contract[k])is list and len(contract[k])==len(v) and all(type(x)is int for x in contract[k]) and set(contract[k])==set(v)) for k,v in wanted.items())
 return dict(accepted=shape and all(checks.values()),shape=shape,checks=checks,passed=sum(checks.values()),total=len(checks))

CLIENT='''import json,sys,time,uuid
from pathlib import Path
request=json.loads(sys.argv[1]);mail=Path('.tool-io');mail.mkdir(exist_ok=True);key=uuid.uuid4().hex
(mail/(key+'.request.json')).write_text(json.dumps(request));response=mail/(key+'.response.json');end=time.monotonic()+45
while not response.exists() and time.monotonic()<end:time.sleep(.02)
if not response.exists():raise SystemExit('controller timeout')
print(response.read_text())
'''
def tool_help(arm):
 common='''Tools: invoke python3 tools.py 'JSON_REQUEST'. Common operations: {"op":"check","file":"logic.lobo"} runs static+five public native cases for development, static only for comprehension. {"op":"sync","file":"logic.lobo"} synchronizes stable IDs (development only). Each request, including context/author, uses one of SIX shared compiler-backed submissions; every shell command also uses the16 command budget. Do not call compiler binaries or execute source through another route. Tools are synchronous; inspect their returned JSON.\n'''
 if arm=='tools':common+='''Additional available operations call the actual frozen Lobo CLI: {"op":"context","file":"logic.lobo","args":["--root","STABLE_ID","--include","signature,actions,contracts,callees,types,body","--max-bytes","16000"]}. Root may be any supplied declaration ID; without --root it inventories the root module. Carry returned base. {"op":"author","file":"logic.lobo","base":"RETURNED_BASE","patch":"edit.json","out":"draft-one"}. edit.json is {"format":"lobo-edit/0.1","text":"FULL ROOT SOURCE"}. Author copies the closure to a NEW directory, preserves IDs, synchronizes/checks, and returns root/sources/receipt paths. Failed drafts remain inspectable. You can iterate from returned root or use ordinary edits/sync/check. Convert absolute returned root paths to workspace-relative paths for final submission. Context is read-only, checked facts/static edges only, unknown targets/omissions explicit. Author/sync unavailable in comprehension.\n'''
 return common

def task_text(task):
 f,p=task.split('-')
 text='Task '+task+'. Implement/read only the supplied modules. All inputs are I64; arithmetic fits.\n'
 if f=='parcel':text+='run(weight,zone,declared) validates in order: weight<=0 gives -1; zone outside1,2 gives -2; declared<0 gives -3. Otherwise transport(weight,zone)=weight*zone+5, insurance(declared)=3 iff declared>20 else0, discount(weight,zone)=4 iff weight>=10 and zone==2 else0. Return transport+insurance-discount. Domain: weight[-2,30],zone[0,3],declared[-2,40].\n'
 else:text+='run(seats,requested,priority) validates in order: seats<0 gives -1; requested<=0 gives -2; priority outside0,1 gives -3. If requested>seats return0. Otherwise cost=units(requested,priority)=requested*(priority+1); minimum(priority)=3 for priority1,1 otherwise. Return cost if cost>=minimum,else0. Domain seats[-2,15],requested[-2,17],priority[-1,2].\n'
 if p=='change':text+='Change ONLY '+('insurance charge policy in run: zone1 pays no insurance; zone2 pays twice the existing insurance amount. Other pricing/validation unchanged.' if f=='parcel' else 'capacity policy in run: priority1 may request up to seats+2 inclusive; priority0 may not overbook. Original cost/minimum/validation unchanged.')+' The supplied base is correct. policy.lobo is fixed; adapt run.\n'
 if p=='comprehension':
  text+='Analyze BASE source as written, without executing it. Reading files and static tools is allowed. Return exactly one bare JSON object with keys predictions,direct_calls,impacted,helper_contract. predictions: six integers for '+json.dumps(predictions(f))+'. direct_calls: stable IDs of application functions directly called by run; exclude builtins. impacted: supplied function IDs whose return can change for identical direct arguments if '+('insurance changes declared>20 to declared>=20' if f=='parcel' else 'minimum changes priority1 minimum3 to2')+'. Include the changed helper itself; ignore reachability-only effects. helper_contract: '+('transport requires expressed as {"weight_min":integer,"zones":[integers]}' if f=='parcel' else 'units requires expressed as {"requested_min":integer,"priorities":[integers]}')+'. Use arrays without duplicates. No extra keys or Markdown. All supplied program files are read-only; do not execute, translate, simulate or probe the supplied program. Only file reading and static tools are permitted.\n'
 else:text+='Only logic.lobo and its identities are editable; pure helpers may be added with new IDs. policy.lobo, tools.py, task/docs are read-only. Keep every old ID. Optional new draft/scratch paths are allowed. Finish with ONLY {"candidate":"RELATIVE/PATH.lobo"} selecting the actual final root, whether original or author draft. Missing candidate selection is a failure.\n'
 return text

def materials(task,arm):
 f,p=task.split('-');source=logic(f,stub=p=='construction')
 return {'logic.lobo':source,'logic.lobo.ids.json':ids(f),'policy.lobo':POLICY[f],'TASK.txt':task_text(task),'GUIDE.txt':B.LOBO_GUIDE+'\nAll supplied files are in your workspace. No dependency installation/network/other trials, compiler inspection, delegation or global skill reads. Use only tools.py for compiler/native checks. No arbitrary runtime IO/actions.\n','TOOLS.txt':tool_help(arm),'tools.py':CLIENT,'AGENTS.md':'Isolated matched study. Follow TASK.txt, GUIDE.txt and TOOLS.txt. All six compiler-backed requests share one budget. Preserve fixed files and existing IDs. No outside-directory reads, model delegation, binary inspection or alternative native execution.\n'}

def safe(root,name):
 path=Path(name)
 if path.is_absolute() or '..' in path.parts:raise ValueError('workspace-relative path required')
 out=root/path
 if any(p.is_symlink() for p in [out,*out.parents] if p==root or root in p.parents):raise ValueError('symlink path rejected')
 if not out.resolve().is_relative_to(root.resolve()):raise ValueError('path escape')
 return out

def candidate(root,last):
 v=json.loads(last)
 if type(v)is not dict or set(v)!={'candidate'} or type(v['candidate'])is not str:raise ValueError('invalid candidate response')
 path=safe(root,v['candidate'])
 if path.suffix!='.lobo' or not path.is_file():raise ValueError('candidate must be existing .lobo source')
 return path

def integrity(folder,fixed,row,root=None):
 issues=['symlink:'+str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_symlink()];development=row['phase']!='comprehension'
 for name,text in fixed.items():
  if development and name in ('logic.lobo','logic.lobo.ids.json'):continue
  p=folder/name
  if p.is_symlink() or not p.is_file() or p.read_text()!=text:issues.append('changed_fixed:'+name)
 if root is not None:
  try:
   bindings=json.loads(Path(str(root)+'.ids.json').read_text())['identities'];old=json.loads(fixed['logic.lobo.ids.json'])['identities']
   issues+=['changed_identity:'+k for k,v in old.items() if bindings.get(k)!=v]
  except Exception:issues.append('invalid_identities')
 return issues

def assess(folder,fixed,row,out,root,hidden=False):
 out.mkdir(parents=True,exist_ok=False);issues=integrity(folder,fixed,row,root);result=dict(issues=issues,accepted=False,passed=0,total=len(cases(row['family'],hidden)),cases=[])
 try:
  if not issues:
   dest=out/'source';dest.mkdir();(dest/'logic.lobo').write_bytes(root.read_bytes());(dest/'logic.lobo.ids.json').write_bytes(Path(str(root)+'.ids.json').read_bytes());(dest/'policy.lobo').write_text(fixed['policy.lobo'])
   code=root.read_text()
   if 'Native::' in code or 'actions' in code or 'extern' in code:raise ValueError('runtime authority outside task scope')
   cmd=[str(COMPILER),'compile',str(dest/'logic.lobo'),'--source',str(dest/'policy.lobo'),'-o',str(out/'program')]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=30);result['build']=dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
   if r.returncode==0:
    for args in cases(row['family'],hidden):
     cmd=[str(out/'program'),'--entry','pilot.'+row['family']+'.run']
     for x in args:cmd+=['--arg','I64:'+str(x)]
     r=subprocess.run(cmd,capture_output=True,text=True,timeout=3)
     try:v=json.loads(r.stdout);actual=int(v['value']['value']) if v['status']=='ok' else None
     except Exception:actual=None
     expected=oracle(row['family'],args,row['phase']=='change');result['cases'].append(dict(input=args,expected=expected,actual=actual,ok=r.returncode==0 and actual==expected,stderr=r.stderr))
    result['passed']=sum(x['ok'] for x in result['cases']);result['accepted']=result['passed']==result['total']
 except Exception as e:result['error']=repr(e)
 write(out/'result.json',result);return result

def allowed_operation(arm,phase,op):
 return op in (('check',) if arm=='control' else ('check','context')) if phase=='comprehension' else op in (('check','sync') if arm=='control' else ('check','sync','context','author'))

def timely_accept(status,correct,commands,requests,issues):
 return status=='completed' and correct and commands<=TOOL_LIMIT and requests<=CHECK_LIMIT and not issues

def serve(folder,fixed,row,request,out):
 op=request.get('op');name=request.get('file','logic.lobo');file=safe(folder,name)
 if not allowed_operation(row['arm'],row['phase'],op):
  raise ValueError('read-only comprehension' if row['phase']=='comprehension' and op in ('sync','author') else 'unavailable operation')
 if op=='check' and row['phase']!='comprehension':
  result=assess(folder,fixed,row,out,file)
  return dict(status='pass' if result['accepted'] else 'fail',issues=result['issues'],passed=result['passed'],total=result['total'],failures=[x for x in result['cases'] if not x['ok']][:3],diagnostic=result.get('build',{}).get('stdout'),error=result.get('error'))
 if op=='context':
  args=request.get('args',[])
  if type(args)is not list or len(args)%2 or any(type(x)is not str for x in args) or any(args[i] not in ('--root','--include','--max-bytes','--base') for i in range(0,len(args),2)):raise ValueError('invalid context args')
  cmd=[str(COMPILER),'context',str(file),'--source',str(folder/'policy.lobo'),*args]
 elif op=='author':
  patch=safe(folder,request['patch']);dest=safe(folder,request['out']);cmd=[str(COMPILER),'author',str(file),'--source',str(folder/'policy.lobo'),'--base',request['base'],'--patch',str(patch),'--out',str(dest)]
 elif op=='sync':cmd=[str(COMPILER),'identities','sync',str(file),'--source',str(folder/'policy.lobo')]
 elif op=='check':cmd=[str(COMPILER),'check',str(file),'--source',str(folder/'policy.lobo')]
 else:raise ValueError('unknown operation')
 r=subprocess.run(cmd,cwd=folder,capture_output=True,text=True,timeout=30);write(out.with_suffix('.json'),dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr))
 return json.loads(r.stdout)

PROMPT='Complete TASK.txt using GUIDE.txt and TOOLS.txt. Budget:120 seconds,16 command-execution tool items,6 shared compiler-backed tool requests. All tool/build/check time counts. Do not delegate. Finish in the exact response format specified by TASK.txt.'

def run_trial(row,out,home):
 trial=out/('trial-%02d'%row['index']);trial.mkdir();folder=Path(tempfile.mkdtemp(prefix='lobo-context-author-'));fixed=materials(row['task'],row['arm'])
 for name,text in fixed.items():(folder/name).write_text(text)
 shutil.copytree(folder,trial/'initial');mail=folder/'.tool-io';mail.mkdir();last=trial/'last-message.txt'
 args=B.command(folder,{'phase':'construction'},last);args[args.index('-m')+1]=MODEL
 env=dict(os.environ,CODEX_HOME=str(home));env.pop('CODEX_THREAD_ID',None);env.pop('CODEX_INTERNAL_ORIGINATOR_OVERRIDE',None)
 write(trial/'command.json',args);(trial/'prompt.txt').write_text(PROMPT)
 start=time.monotonic();stop=threading.Event();requests=[];seen=set()
 def controller():
  while not stop.is_set():
   for path in sorted(mail.glob('*.request.json')):
    if path.name in seen:continue
    seen.add(path.name);entry=dict(index=len(requests),start_s=time.monotonic()-start);requests.append(entry)
    try:
     req=json.loads(path.read_text());entry['request']=req
     response=serve(folder,fixed,row,req,trial/('tool-%02d'%entry['index'])) if len(requests)<=CHECK_LIMIT else {'status':'budget_exceeded'}
    except Exception as e:response={'status':'request_error','error':repr(e)}
    entry['response']=response;entry['end_s']=time.monotonic()-start;write(trial/'tool-requests.json',requests);write(mail/path.name.replace('.request.json','.response.json'),response)
   stop.wait(.02)
 thread=threading.Thread(target=controller,daemon=True);thread.start();events=[];tools={};result=dict(assignment=row,status='unknown',started_unix=time.time(),load_before=os.getloadavg());reason=None
 try:
  with (trial/'events.jsonl').open('w') as log,(trial/'stderr.txt').open('w') as err:
   process=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,cwd=folder,env=env,text=True,start_new_session=True,bufsize=1);process.stdin.write(PROMPT);process.stdin.close();selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ)
   while True:
    if time.monotonic()-start>DEADLINE:reason='wall_limit';break
    if len(tools)>TOOL_LIMIT:reason='tool_limit';break
    if selector.select(.05):
     line=process.stdout.readline()
     if not line and process.poll()is not None:break
     if not line:continue
     log.write(line);log.flush()
     try:event=json.loads(line);events.append(event)
     except ValueError:continue
     item=event.get('item',{})
     if item.get('type')=='command_execution':tools[item.get('id')]=item
    elif process.poll()is not None:break
   if process.poll()is None:
    os.killpg(process.pid,signal.SIGTERM)
    try:process.wait(timeout=3)
    except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
   for line in process.stdout:
    log.write(line)
    try:events.append(json.loads(line))
    except ValueError:pass
   result.update(status=reason or ('completed' if process.returncode==0 else 'agent_error'),exit_code=process.returncode)
 except Exception as e:result.update(status='infrastructure_error',error=repr(e))
 finally:
  result['agent_wall_s']=time.monotonic()-start;stop.set();thread.join(timeout=45)
  terminal=last.read_text() if last.exists() else '';shutil.copytree(folder,trial/'workspace-final',symlinks=True)
  items={e['item']['id']:e['item'] for e in events if e.get('item',{}).get('id')};tools={k:v for k,v in items.items() if v.get('type')=='command_execution'}
  result.update(usage=B.usage(events),command_tool_items=len(tools),compiler_requests=len(requests),requests=requests,load_after=os.getloadavg(),original_integrity=integrity(folder,fixed,row))
  if row['phase']=='comprehension':
   try:answer_value=json.loads(terminal)
   except ValueError:answer_value=None
   result['grading']=grade_comprehension(row['family'],answer_value)
  else:
   try:root=candidate(folder,terminal);result['candidate']=str(root.relative_to(folder));result['grading']=assess(folder,fixed,row,trial/'heldout',root,True)
   except Exception as e:result['grading']=dict(accepted=False,error=repr(e),passed=0,total=len(cases(row['family'],True)))
  result['accepted']=timely_accept(result['status'],result['grading']['accepted'],len(tools),len(requests),result['original_integrity'])
  result['workspace_retained']=str(trial/'workspace-final');write(trial/'result.json',result);shutil.rmtree(folder)
 return result

def validate(out):
 out.mkdir(parents=True,exist_ok=False);rows=[]
 for f in ('parcel','reservation'):
  for changed in (False,True):
   for kind in ('reference','mutant'):
    task=f+'-'+('change' if changed else 'construction');row=dict(task=task,family=f,phase=task.split('-')[1],arm='control');fixed=materials(task,'control');fixed['logic.lobo']=logic(f,changed)
    if kind=='mutant':fixed['logic.lobo']=fixed['logic.lobo'].replace('weight<=0','weight<0') if f=='parcel' else fixed['logic.lobo'].replace('requested>capacity','requested>=capacity')
    folder=out/(task+'-'+kind);folder.mkdir()
    for n,t in fixed.items():(folder/n).write_text(t)
    result=assess(folder,fixed,row,out/(task+'-'+kind+'-check'),folder/'logic.lobo',True);rows.append(dict(task=task,kind=kind,result=result));write(out/'results.json',rows)
    if result['accepted']!=(kind=='reference') or not result.get('build') or result['build']['exit_code']!=0:raise ValueError('calibration failed '+task+' '+kind)
 return rows

def register(out,validation):
 out.mkdir(parents=True,exist_ok=False);inputs={}
 for row in schedule():
  dest=out/'inputs'/row['task']/row['arm'];dest.mkdir(parents=True)
  for name,text in materials(row['task'],row['arm']).items():(dest/name).write_text(text)
  inputs[row['task']+'/'+row['arm']]={p.name:sha(p) for p in dest.iterdir()}
 old=json.loads((ROOT/'research/local-evidence.json').read_text());write(out/'prior-paper-index.json',old)
 protected={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'Cargo.toml',ROOT/'Cargo.lock',*sorted((ROOT/'src').rglob('*')),*sorted((ROOT/'editors/vscode/src').rglob('*'))] if p.is_file()}
 for e in old['entries']:
  for p in e['files']:protected[p['path']]=p['sha256']
 frozen=ROOT/'benchmarks/private-evidence/matched-study-20261123/freeze/lobo';protected[str(frozen.relative_to(ROOT))]=sha(frozen)
 for p in (ROOT/'.agents/skills').rglob('*'):
  if p.is_file():protected[str(p.relative_to(ROOT))]=sha(p)
 manifest=dict(format='lobo-context-author-study/0.1',date='2026-12-28',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),model=MODEL,reasoning='high',environment=D.L.environment(),schedule=schedule(),scheduled=12,inputs=inputs,driver_sha256=sha(__file__),tests_sha256=sha(HERE/'test_context_author.py'),compiler_sha256=sha(COMPILER),validation_sha256=sha(validation),protected=protected,prompt=PROMPT,limits=dict(wall_s=DEADLINE,command_tool_items=TOOL_LIMIT,shared_compiler_requests=CHECK_LIMIT,hard_token_cap=None),primary='Timely completed exact-shape final answer/candidate, complete heldout native or strict comprehension acceptance, fixed input/ID and budget integrity.',secondary=['Per-item correctness and final candidate correctness regardless of timeout','Command/shared compiler requests and actual context/author usage','Paired reported input+output/cached tokens and agent wall time including failures'],failure_policy='One excluded source-free availability canary; no retries/replacements or fallback. Stop after3 consecutive infrastructure/model errors. Retain unattempted assignments and unknown usage.',treatment='Same1.11.3 executable, source/tasks/docs and budgets. Tools arm adds context/author proxy operations and their instructions; control has check/sync. Optional availability+instruction treatment, not separate command causal effects. All compiler-backed operations share6 submissions.',limitations=['Six task pairs, two fresh small scalar domains; exploratory, not powered or representative of complex software','Author/context bundle and instructions tested together; comprehension uses only context','Shared controller scope restrictions audited, not an adversarial filesystem sandbox','No hard token cap; same wall/command/compiler budgets only. Provider cached tokens included in input; billed and parent development usage unknown','Model alias and backend weights/host instructions not immutable. Common isolated HOME excludes global skills/config, without promising all provider instructions known','No outcomes may change tasks/docs/scoring; report exposure, format and budget failures separately','Full334 compiler and182editor receipts reused with unchanged product SHA; new harness/calibration/research checks fresh'])
 write(out/'manifest.json',manifest);return manifest

def run(out,registration):
 reg=json.loads(registration.read_text());assert reg['driver_sha256']==sha(__file__) and reg['compiler_sha256']==sha(COMPILER)
 for p,h in reg['protected'].items():assert sha(ROOT/p)==h,p
 for row in reg['schedule']:
  for name,h in reg['inputs'][row['task']+'/'+row['arm']].items():assert hashlib.sha256(materials(row['task'],row['arm'])[name].encode()).hexdigest()==h
 out.mkdir(parents=True,exist_ok=False);rows=[]
 with tempfile.TemporaryDirectory(prefix='lobo-context-author-home-') as tmp:
  home=D.isolated_home(Path(tmp));previous=os.environ.get('CODEX_HOME');os.environ['CODEX_HOME']=str(home)
  try:
   B.MODEL=MODEL;canary=D.L.canary(B,'high',out/'availability');write(out/'availability-result.json',canary)
   availability_folder=Path(canary['command'][canary['command'].index('-C')+1])
   assert availability_folder.name.startswith('luna-availability-') and availability_folder.parent==Path(tempfile.gettempdir())
   shutil.rmtree(availability_folder)
   if canary['available']:
    streak=0
    for row in reg['schedule']:
     print('START',row,flush=True);result=run_trial(row,out,home);rows.append(result);write(out/'results.json',rows);print('END',row['index'],result['status'],result['accepted'],result.get('usage'),flush=True)
     streak=streak+1 if result['status'] in ('infrastructure_error','agent_error') else 0
     if streak>=3:break
   write(out/'results.json',rows);attempted={r['assignment']['index'] for r in rows};write(out/'unattempted.json',[r for r in reg['schedule'] if r['index']not in attempted])
  finally:
   if previous is None:os.environ.pop('CODEX_HOME',None)
   else:os.environ['CODEX_HOME']=previous
 for p,h in reg['protected'].items():assert sha(ROOT/p)==h,p
 return rows

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('command',choices=['validate','register','run']);p.add_argument('--out',type=Path,required=True);p.add_argument('--validation',type=Path);p.add_argument('--registration',type=Path);a=p.parse_args()
 if a.command=='validate':validate(a.out.resolve())
 elif a.command=='register':register(a.out.resolve(),a.validation.resolve())
 else:run(a.out.resolve(),a.registration.resolve())
