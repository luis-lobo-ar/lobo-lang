"""Conformance engine: execute formal/implementation controls and report observed evidence."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
request=json.load(sys.stdin);pin=json.loads((HERE/'toolchain.json').read_text())
lean=Path(os.environ['LOBO_LEAN']).resolve();jar=Path(os.environ['LOBO_TLA2TOOLS']).resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sha(lean)!=pin['lean']['binary_sha256'] or sha(jar)!=pin['tlc']['sha256']:raise ValueError('verification tool hash mismatch')
parent=ROOT/'target/agent-workflow-evidence/conformance';parent.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix='run-',dir=parent))
command=[sys.executable,str(HERE/'check.py'),'--out',str(out/'formal'),'--jar',str(jar),'--lean',str(lean)]
r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=300);(out/'formal-process.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr),indent=2)+'\n')
if r.returncode:raise RuntimeError('formal checks failed: '+str(out))
command=[sys.executable,str(HERE/'mutate.py'),'--out',str(out/'implementation')];r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=600);(out/'mutation-process.json').write_text(json.dumps(dict(command=command,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr),indent=2)+'\n')
if r.returncode:raise RuntimeError('implementation controls failed: '+str(out))
f=json.loads((out/'formal/results.json').read_text())['results'];m=json.loads((out/'implementation/results.json').read_text())['results']
details=dict(models=sum(x.get('model') is not None and x.get('expected') is None and x['ok'] for x in f),model_defects=sum(x.get('model') is not None and x.get('expected') is not None and x['ok'] for x in f),proofs=sum(x.get('proof')=='correct' and x['ok'] for x in f),proof_defects=sum(x.get('proof','').startswith('broken-') and x['ok'] for x in f),spec_challenge=any(x.get('spec_challenge') and x.get('weakened_passes') and x['independent_witness_rejects'] for x in f),implementation_defects=sum(x.get('test') is not None and x['ok'] for x in m),logs=str(out.relative_to(ROOT)),scope='Abstract policy proof plus finite model/real CLI controls; no mechanical filesystem/compiler refinement proof')
if (details['models'],details['model_defects'],details['proofs'],details['proof_defects'],details['implementation_defects'])!=(2,9,1,3,4) or not details['spec_challenge']:raise RuntimeError('incomplete controls')
print(json.dumps(dict(run=request['run'],status='pass',checks=['bounded_models','policy_proofs','negative_controls','spec_challenge','implementation_controls'],details=details)))
