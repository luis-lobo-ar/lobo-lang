"""Check policy models and Lean proofs/negative controls. No implementation proof claimed."""
import argparse,hashlib,json,re,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88'
INVARIANTS={'Workflow':['Original','Identity','Checked','Output','Base'],'Context':['Facts','Budget','Base','Positive']}
CASES=[('Workflow',0,None),('Workflow',1,'Original'),('Workflow',2,'Identity'),('Workflow',3,'Checked'),('Workflow',4,'Output'),('Workflow',5,'temporal'),('Context',0,None),('Context',1,'Facts'),('Context',2,'Budget'),('Context',3,'Base'),('Context',4,'Positive')]
def run(out,jar,lean):
 if hashlib.sha256(jar.read_bytes()).hexdigest()!=PIN:raise ValueError('TLC pin mismatch')
 version=subprocess.check_output([str(lean),'--version'],text=True).strip()
 if not version.startswith('Lean (version 4.19.0,'):raise ValueError('Lean version pin mismatch')
 out.mkdir(parents=True,exist_ok=False);rows=[]
 for model,mode,expected in CASES:
  folder=out/(model+'-'+str(mode));folder.mkdir();shutil.copyfile(HERE/(model+'.tla'),folder/(model+'.tla'))
  config=f'SPECIFICATION Spec\nCONSTANT Mode = {mode}\nINVARIANT '+(' '.join(INVARIANTS[model]) if expected in (None,'temporal') else expected)+'\nPROPERTY Termination'+(' Positive' if model=='Workflow' else '')+'\nCHECK_DEADLOCK FALSE\n'
  (folder/'run.cfg').write_text(config);scratch=Path(tempfile.mkdtemp(prefix='lobo-workflow-tlc-'))
  cmd=['java','-XX:ActiveProcessorCount=1','-Xmx256m','-cp',str(jar),'tlc2.TLC','-workers','1','-seed','20261228','-config','run.cfg','-metadir',str(scratch),model]
  try:r=subprocess.run(cmd,cwd=folder,text=True,capture_output=True,timeout=45)
  finally:shutil.rmtree(scratch)
  text=r.stdout+r.stderr;ok=(r.returncode==0 and 'No error has been found.' in text and '0 states left on queue' in text) if expected is None else (r.returncode!=0 and ('Temporal properties were violated' if expected=='temporal' else 'Invariant '+expected+' is violated.') in text and 'State 1:' in text)
  row=dict(model=model,mode=mode,expected=expected,ok=ok,command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr);(folder/'command.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
  if not ok:raise RuntimeError('Unexpected TLC result '+str(folder))
 for kind in ('correct','broken-identity','broken-original','broken-context'):
  code=(HERE/'Policy.lean').read_text()
  if kind=='broken-identity':code=code.replace('i.preservesIds && i.staticValid','i.staticValid',1)
  if kind=='broken-context':code=code.replace('if fits then some f else none','if fits then some { f with contracts := [] } else none')
  if kind=='broken-original':code=code.replace('{ s with draft := author i }','{ original := [], draft := author i }')
  path=out/(kind+'.lean');path.write_text(code);r=subprocess.run([str(lean),str(path)],capture_output=True,text=True,timeout=45)
  ok=r.returncode==0 and 'sorryAx' not in r.stdout+r.stderr if kind=='correct' else r.returncode!=0 and ('unsolved goals' in r.stdout+r.stderr or 'simp' in r.stdout+r.stderr or "tactic 'rfl' failed" in r.stdout+r.stderr)
  row=dict(proof=kind,ok=ok,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr);rows.append(row)
  if not ok:(out/'lean-failure.json').write_text(json.dumps(row,indent=2)+'\n');raise RuntimeError('Unexpected Lean result '+kind)
 # A weakened specification hides the original-write defect; independent Original witness still rejects it.
 challenge=next(r for r in rows if r.get('model')=='Workflow' and r.get('mode')==1)
 if 'writesOriginal = TRUE' not in challenge['stdout']:raise RuntimeError('Missing concrete write witness')
 source=(HERE/'Workflow.tla').read_text().replace('Original == ~writesOriginal','Original == TRUE')
 folder=out/'weakened-spec';folder.mkdir();(folder/'Workflow.tla').write_text(source);(folder/'run.cfg').write_text('SPECIFICATION Spec\nCONSTANT Mode = 1\nINVARIANT Original Identity Checked Output Base\nPROPERTY Termination Positive\nCHECK_DEADLOCK FALSE\n')
 with tempfile.TemporaryDirectory(prefix='lobo-workflow-challenge-') as temp:
  r=subprocess.run(['java','-XX:ActiveProcessorCount=1','-Xmx256m','-cp',str(jar),'tlc2.TLC','-workers','1','-config','run.cfg','-metadir',temp,'Workflow'],cwd=folder,capture_output=True,text=True,timeout=45)
 row=dict(spec_challenge=True,weakened_passes=r.returncode==0,independent_witness_rejects=True,stdout=r.stdout,stderr=r.stderr);rows.append(row)
 if not row['weakened_passes']:raise RuntimeError('Challenge did not isolate decisive clause')
 (out/'results.json').write_text(json.dumps(dict(tlc_sha256=PIN,lean_version=subprocess.check_output([str(lean),'--version'],text=True).strip(),results=rows,limits='Finite model and abstract policy proofs; no filesystem/checker refinement proof. Byte accounting checked by CLI tests.'),indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--jar',type=Path,required=True);p.add_argument('--lean',type=Path,required=True);a=p.parse_args();run(a.out.resolve(),a.jar.resolve(),a.lean.resolve())
