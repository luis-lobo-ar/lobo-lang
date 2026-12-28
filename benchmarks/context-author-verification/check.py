"""Fresh subprocess checks and deliberate failures for study admission policy; no agent call."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
LEAN=Path('/home/luis/.cache/lobo-workflow-verification/lean-4.19.0-linux/bin/lean');JAR=Path('/home/luis/.cache/nubing-verification/tla2tools-1.7.4.jar')
def run(out):
 out.mkdir(parents=True,exist_ok=False);rows=[]
 pins=json.loads((ROOT/'verification/agent-workflow/toolchain.json').read_text());assert hashlib.sha256(JAR.read_bytes()).hexdigest()==pins['tlc']['sha256'];assert hashlib.sha256(LEAN.read_bytes()).hexdigest()==pins['lean']['binary_sha256']
 def execute(name,cmd,cwd=None):
  r=subprocess.run(cmd,cwd=cwd or ROOT,text=True,capture_output=True,timeout=90);row=dict(name=name,command=[str(x) for x in cmd],exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr);rows.append(row);(out/(name+'.json')).write_text(json.dumps(row,indent=2)+'\n');return r
 for mode,inv in [(0,'Decision Permission'),(1,'Decision'),(2,'Permission')]:
  with tempfile.TemporaryDirectory(prefix='lobo-study-tlc-') as t:
   p=Path(t);(p/'Study.tla').write_text((HERE/'Study.tla').read_text());(p/'run.cfg').write_text('SPECIFICATION Spec\nCONSTANT Mode = '+str(mode)+'\nINVARIANT '+inv+'\nPROPERTY Termination\nCHECK_DEADLOCK FALSE\n')
   r=execute('model-'+str(mode),['java','-XX:ActiveProcessorCount=1','-Xmx256m','-cp',str(JAR),'tlc2.TLC','-workers','1','-seed','20261228','-config','run.cfg','Study'],p)
   assert (r.returncode==0 and 'No error has been found.' in r.stdout) if mode==0 else (r.returncode!=0 and 'Invariant '+inv+' is violated' in r.stdout),r.stdout+r.stderr
 with tempfile.TemporaryDirectory(prefix='lobo-study-weakened-') as t:
  p=Path(t);code=(HERE/'Study.tla').read_text().replace('Decision == done => (accepted=Expected)','Decision == done => (accepted=(complete /\\ correct /\\ preserved /\\ commands<=16))');(p/'Study.tla').write_text(code);(p/'run.cfg').write_text('SPECIFICATION Spec\nCONSTANT Mode = 1\nINVARIANT Decision Permission\nPROPERTY Termination\nCHECK_DEADLOCK FALSE\n')
  r=execute('weakened-spec',['java','-XX:ActiveProcessorCount=1','-Xmx256m','-cp',str(JAR),'tlc2.TLC','-workers','1','-config','run.cfg','Study'],p);assert r.returncode==0 and 'No error has been found.' in r.stdout
 assert 'requests = 7' in next(r['stdout'] for r in rows if r['name']=='model-1')
 proof=(HERE/'Study.lean').read_text()
 for name,code in [('proof',proof),('broken-requests',proof.replace('decide (requests <= 6)','true')),('broken-control',proof.replace(':= tools',':= true'))]:
  path=out/(name+'.lean');path.write_text(code);r=execute(name,[str(LEAN),str(path)])
  assert (r.returncode==0 and 'sorryAx' not in r.stdout) if name=='proof' else r.returncode!=0
 source=ROOT/'benchmarks/matched-study/context_author.py';code=source.read_text()
 faults=[('skip-request-limit',code.replace('requests<=CHECK_LIMIT','True')),('skip-completion',code.replace("status=='completed' and correct",'correct')),('grant-control-context',code.replace("return op in (('check',)","return True or op in (('check',)"))]
 for name,changed in [('harness-baseline',code),*faults]:
  path=out/(name+'.py.txt');path.write_text(changed)
  program="import sys,unittest;sys.path.insert(0,"+repr(str(source.parent))+");import context_author as S;exec(compile(open("+repr(str(path))+ ").read(),S.__file__,'exec'),S.__dict__);suite=unittest.defaultTestLoader.loadTestsFromName('test_context_author');r=unittest.TextTestRunner().run(suite);raise SystemExit(not r.wasSuccessful())"
  r=execute(name,[sys.executable,'-c',program]);assert r.returncode==0 if name=='harness-baseline' else (r.returncode!=0 and 'FAILED' in r.stderr and 'AssertionError' in r.stderr)
 (out/'results.json').write_text(json.dumps(dict(status='pass',models=1,model_defects=2,proof_modules=1,proof_defects=2,python_policy_defects=3,spec_challenge=True,scope='Finite/abstract admission and permissions; no OS/process/timing refinement proof',runs=rows),indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out.resolve())
