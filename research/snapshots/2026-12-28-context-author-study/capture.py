"""Retain exact registered pilot outcomes and raw archive; never invoke a participant model."""
import hashlib,json,shutil,subprocess,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;RAW=ROOT/'benchmarks/private-evidence/context-author-20261228';LOG=ROOT/'target/context-author-study-evidence'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def capture():
 assert (LOG/'run.exit').read_text().strip()=='0'
 reg=json.loads((HERE/'registration/manifest.json').read_text());rows=json.loads((RAW/'run/results.json').read_text());assert len(rows)+len(json.loads((RAW/'run/unattempted.json').read_text()))==12
 for p,h in reg['protected'].items():assert sha(ROOT/p)==h,p
 assert reg['driver_sha256']==sha(ROOT/'benchmarks/matched-study/context_author.py')
 assert (HERE/'registration/manifest.json').read_bytes()==subprocess.check_output(['git','show','ddcb056:research/snapshots/2026-12-28-context-author-study/registration/manifest.json'],cwd=ROOT)
 old=json.loads((HERE/'registration/prior-paper-index.json').read_text());assert json.loads((ROOT/'research/local-evidence.json').read_text())==old
 outcomes=HERE/'outcomes';outcomes.mkdir(exist_ok=True)
 for row in rows:
  index=row['assignment']['index'];trial=RAW/'run'/('trial-%02d'%index);dest=outcomes/trial.name;dest.mkdir(exist_ok=True)
  for name in ['result.json','command.json','prompt.txt','last-message.txt','stderr.txt','tool-requests.json']:
   if (trial/name).exists():shutil.copyfile(trial/name,dest/name)
  for name in ['initial','workspace-final','heldout']:
   source=trial/name
   if source.exists():
    target=dest/name
    if target.exists():shutil.rmtree(target)
    shutil.copytree(source,target,ignore=shutil.ignore_patterns('program','*.pyc','__pycache__'),symlinks=True)
  events=[]
  for line in (trial/'events.jsonl').read_text().splitlines():
   try:e=json.loads(line)
   except ValueError:continue
   if e.get('item',{}).get('type')=='command_execution' or e.get('type')=='turn.completed':
    if 'SKILL.md' in e.get('item',{}).get('command','') and e.get('item',{}).get('aggregated_output'):
     content=e['item']['aggregated_output'];e['item']['aggregated_output']='[Incidental out-of-scope skill output withheld; exact raw event retained locally.]';e['item']['withheld_output_sha256']=hashlib.sha256(content.encode()).hexdigest()
    events.append(e)
  (dest/'command-and-usage-events.json').write_text(json.dumps(events,indent=2)+'\n')
 for name in ['results.json','unattempted.json','availability-result.json']:shutil.copyfile(RAW/'run'/name,outcomes/name)
 validation=HERE/'validation';validation.mkdir(exist_ok=True)
 receipt=json.loads((LOG/'conformance-frozen.json').read_text())['results'][0]
 for name in ['red.txt','red-boundaries.txt','red-contract-order.txt','red-report.txt','harness-tests-delivery.txt','research-tests.txt','green-report.txt','conformance-frozen.json','conformance-evidence-validation.json','process-smoke.txt','process-smoke-second.txt','conformance-schema-first.stderr','conformance-schema-second.stderr','cleanup.json','command-audit.json','type-audit.json','skill-exposure-summary.json','type-audit-first-error.json']:
  if (LOG/name).is_file():shutil.copyfile(LOG/name,validation/name)
 for source,label in [(ROOT/receipt['engines']['policy']['details']['logs'],'formal'),(LOG/'process-smoke-final','process-smoke'),(RAW/'calibration-final','native-calibration')]:
  target=validation/label
  if target.exists():shutil.rmtree(target)
  shutil.copytree(source,target,ignore=shutil.ignore_patterns('program','*.pyc','__pycache__'),symlinks=True)
 archive=RAW/'raw-evidence.tar.gz'
 for top in [RAW/'run',RAW/'calibration',RAW/'calibration-final',LOG]:
  assert not any(p.name=='auth.json' for p in top.rglob('*'))
 with tarfile.open(archive,'w:gz') as tar:
  for name in ['run','calibration','calibration-final','freeze']:tar.add(RAW/name,arcname=name)
  tar.add(LOG,arcname='validation-logs')
 with tarfile.open(archive,'r:gz') as tar:
  files=[m for m in tar.getmembers() if m.isfile()]
  for member in files:
   path=Path(member.name);source=(LOG/path.relative_to('validation-logs')) if path.parts[0]=='validation-logs' else RAW/path
   assert hashlib.sha256(tar.extractfile(member).read()).hexdigest()==sha(source)
 native=[]
 for row in rows:
  p=RAW/'run'/('trial-%02d'%row['assignment']['index'])/'heldout/program'
  if p.exists():assert p.read_bytes()[:4]==b'\x7fELF';native.append(dict(index=row['assignment']['index'],bytes=p.stat().st_size,sha256=sha(p)))
 result=dict(format='lobo-context-author-study-verification/0.1',date='2026-12-28',status='pass',registration_commit='ddcb056',protected_files=len(reg['protected']),protected_hashes_unchanged=True,prior_entry_objects=len(old['entries']),prior_pins=sum(len(e['files']) for e in old['entries']),compiler_sha256=sha(RAW/'freeze/lobo'),frozen_baseline_sha256=sha(ROOT/'benchmarks/private-evidence/matched-study-20261123/freeze/lobo'),registered_driver_unchanged=True,registration_unchanged=True,harness_tests=109,research_tests=15,calibration_references=4,calibration_defects=4,conformance=receipt['engines']['policy']['details'],native_artifacts=native,archive=dict(path=str(archive.relative_to(ROOT)),sha256=sha(archive),bytes=archive.stat().st_size,files=len(files),member_hashes_verified=True,local_only=True,backup=False),limits=['Unsigned local evidence','Bounded/abstract formal checks; no process/OS refinement proof','334compiler/182editor results reused, not rerun; product sources/binary unchanged','No retries/replacements/additional model calls; raw events retained locally; public event projection contains only command/usage events and withholds incidental global-skill output'])
 (ROOT/'benchmarks/results/2026-12-28-context-author-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 manifest={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(HERE.rglob('*')) if p.is_file() and p.name!='evidence-manifest.json' and '__pycache__' not in p.parts}
 (HERE/'evidence-manifest.json').write_text(json.dumps(dict(format='lobo-context-author-evidence/0.1',files=manifest),indent=2)+'\n');print(json.dumps(dict(archive=result['archive'],native_artifacts=len(native),prior_entries=len(old['entries']))))
if __name__=='__main__':capture()
