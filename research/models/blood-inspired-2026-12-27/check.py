#!/usr/bin/env python3
"""Finite proposal checks only. Deliberate defects must violate the named rule."""
import argparse,hashlib,json,re,shutil,subprocess,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88'
CASES=[('ResourceScope',0,None),('ResourceScope',1,'ExitDrained'),('ResourceScope',2,'Lifo'),('ProviderAuthority',0,None),('ProviderAuthority',1,'NoMint'),('ProviderAuthority',2,'DeclaredNativeCalls'),('ProviderAuthority',3,'PositiveService'),('EvidenceBase',0,None),('EvidenceBase',1,'ValidFootprint'),('EvidenceBase',2,'ValidFootprint'),('EvidenceBase',3,'RequestBound'),('EvidenceBase',4,'PositiveReuse')]
INVARIANTS={'ResourceScope':['NoDuplicateAttempt','Lifo','ExitDrained','CloseErrorPrecedence'],'ProviderAuthority':['NoMint','DeclaredNativeCalls','AuthorizedNativeCalls','PositiveService'],'EvidenceBase':['ValidFootprint','RequestBound','PositiveReuse','PublishBase']}
def expected_result(record,invariant):
 text=record['stdout']+record['stderr']
 if invariant is None:return record['exit_code']==0 and 'Model checking completed. No error has been found.' in text and '0 states left on queue' in text
 return record['exit_code'] not in (None,0) and 'Invariant '+invariant+' is violated.' in text and 'State 1:' in text

def run(out,jar):
 if hashlib.sha256(jar.read_bytes()).hexdigest()!=PIN:raise ValueError('unreviewed TLC jar')
 out.mkdir(parents=True,exist_ok=False);rows=[]
 for model,mode,invariant in CASES:
  target=out/(model+'-'+str(mode));target.mkdir();shutil.copyfile(HERE/(model+'.tla'),target/(model+'.tla'))
  config='SPECIFICATION Spec\nCONSTANT Mode = '+str(mode)+'\nINVARIANT '+(' '.join(INVARIANTS[model]) if invariant is None else invariant)+'\nPROPERTY Termination\nCHECK_DEADLOCK FALSE\n'
  (target/'run.cfg').write_text(config);scratch=Path(tempfile.mkdtemp(prefix='lobo-proposal-tlc-'));start=time.monotonic()
  command=['java','-XX:ActiveProcessorCount=1','-Xmx256m','-cp',str(jar),'tlc2.TLC','-workers','1','-seed','20261227','-config','run.cfg','-metadir',str(scratch),model]
  try:
   r=subprocess.run(command,cwd=target,capture_output=True,text=True,timeout=45);record=dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr,seconds=time.monotonic()-start)
  except subprocess.TimeoutExpired as e:record=dict(command=command,exit_code=None,stdout=str(e.stdout or ''),stderr=str(e.stderr or ''),seconds=time.monotonic()-start)
  finally:shutil.rmtree(scratch)
  (target/'command.json').write_text(json.dumps(record,indent=2)+'\n');(target/'tlc.txt').write_text(record['stdout']+record['stderr'])
  row=dict(model=model,mode=mode,expected_invariant=invariant,as_expected=expected_result(record,invariant),exit_code=record['exit_code'],seconds=record['seconds'],states=[m.group(0) for m in re.finditer(r'\d+ states generated, \d+ distinct states found, \d+ states left on queue\.',record['stdout'])]);rows.append(row)
  (out/'results.json').write_text(json.dumps(dict(tlc_sha256=PIN,results=rows,claim='Bounded abstract proposal safety/liveness and negative-control traces; no implementation refinement or general proof.'),indent=2)+'\n')
  print(row,flush=True)
  if not row['as_expected']:raise RuntimeError('Unexpected TLC result; preserve and inspect '+str(target))
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--jar',type=Path,required=True);a=p.parse_args();run(a.out.resolve(),a.jar.resolve())
