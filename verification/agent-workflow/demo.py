"""Native before/after tooling example plus checked-artifact equivalence with frozen1.11.2."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];FIX=Path(__file__).resolve().parent/'fixtures'
def run(out,compiler,frozen):
 out.mkdir(parents=True,exist_ok=False);calls=[]
 def call(args,expected=0):
  p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,text=True,timeout=60);row=dict(command=[str(x) for x in args],exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr);calls.append(row)
  (out/'commands.json').write_text(json.dumps(calls,indent=2)+'\n')
  if p.returncode!=expected:raise RuntimeError(row)
  return json.loads(p.stdout)
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in FIX.iterdir() if p.is_file()}
 ctx=call([compiler,'context',FIX/'app.lobo','--source',FIX/'math.lobo','--root','tooling.demo.main','--include','signature,actions,contracts,callees,callers,types'])
 edit=call([compiler,'author',FIX/'app.lobo','--source',FIX/'math.lobo','--base',ctx['base'],'--patch',FIX/'edit.json','--out',out/'draft'])
 root=Path(edit['root']);sources=[]
 for source in edit['sources']:sources+=['--source',source]
 for tool,label in ((compiler,'current'),(frozen,'frozen')):call([tool,'compile',root,*sources,'--emit','checked','-o',out/(label+'.loboc')])
 if json.loads((out/'current.loboc').read_text())!=json.loads((out/'frozen.loboc').read_text()):raise RuntimeError('checked program differs from frozen compiler')
 for backend in ('c','llvm'):
  program=out/('native-'+backend);call([compiler,'compile',root,*sources,'--backend',backend,'-o',program]);value=call([program,'--entry','tooling.demo.main','--arg','I64:21'])
  if value.get('value')!={'type':'I64','value':'43'}:raise RuntimeError('wrong native result')
 if any(hashlib.sha256(Path(path).read_bytes()).hexdigest()!=h for path,h in before.items()):raise RuntimeError('fixture changed')
 result=dict(status='pass',base=ctx['base'],draft=edit,checked_equivalent_to_frozen=True,native_backends=['c','llvm'],expected_output=43,original_fixtures_unchanged=True,frozen_compiler_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),compiler_sha256=hashlib.sha256(compiler.read_bytes()).hexdigest());(out/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True);p.add_argument('--frozen',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.out.resolve(),a.compiler.resolve(),a.frozen.resolve())))
