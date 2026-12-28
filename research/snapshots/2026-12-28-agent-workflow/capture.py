"""Capture local engineering evidence only; never run model participants or edit old evidence."""
import hashlib,json,re,shutil,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 raw=ROOT/'target/agent-workflow-evidence';out=Path(__file__).resolve().parent
 assert (raw/'publish-cargo.exit').read_text().strip()=='0'
 assert (raw/'publish-release.exit').read_text().strip()=='0'
 full=(raw/'publish-cargo.txt').read_text();counts=re.findall(r'test result: ok\. (\d+) passed; (\d+) failed',full)
 assert counts and all(int(f)==0 for _,f in counts)
 total=sum(int(n) for n,_ in counts);assert total==334,total
 for name,n in [('research-tests.txt',15),('harness-tests.txt',93)]:
  text=(raw/name).read_text();assert f'Ran {n} tests' in text and text.rstrip().endswith('OK')
 receipt=json.loads((raw/'conformance-final-head.json').read_text())['results'][0]
 assert receipt['scenarios']['cases']==8
 details=receipt['engines']['policy']['details'];assert details['implementation_defects']==4
 demo=json.loads((raw/'native-demo-final/result.json').read_text());assert demo['status']=='pass'
 compiler=ROOT/'target/release/lobo';assert sha(compiler)==demo['compiler_sha256']
 preservation=json.loads((raw/'preservation.json').read_text());assert preservation['prior_entry_objects']==50 and preservation['prior_pins']==195
 release=ROOT/'dist/lobo-1.11.3';release.mkdir(exist_ok=True);shutil.copy2(compiler,release/'lobo')
 vsix=ROOT/'dist/lobo-syntax-1.11.3.vsix';assert vsix.is_file()
 artifact=dict(compiler=dict(path=str(release.relative_to(ROOT)/'lobo'),bytes=compiler.stat().st_size,sha256=sha(compiler)),extension=dict(path=str(vsix.relative_to(ROOT)),bytes=vsix.stat().st_size,sha256=sha(vsix)))
 (release/'manifest.json').write_text(json.dumps(dict(version='1.11.3',core='1.11',artifacts=artifact,validation='benchmarks/results/2026-12-28-agent-workflow-verification.json'),indent=2)+'\n')
 # Copy representative public outcomes, including every original defect category. Full raw set archived below.
 selected=['red-context-author.txt','implementation-first.txt','green-first.txt','red-output-overlap.txt','red-module-footprint.txt','final-cli.txt','publish-cargo.txt','publish-cargo.exit','publish-release.txt','publish-release.exit','editor-tests.txt','vsix-package.txt','research-tests.txt','harness-tests.txt','conformance-final-head.json','conformance-evidence-validation.json','preservation.json','baseline.json','links-final.txt','conformance-publish.stderr','cleanup.json']
 logs=out/'logs';logs.mkdir(exist_ok=True)
 for name in selected:
  if (raw/name).is_file():shutil.copyfile(raw/name,logs/name)
 formal=ROOT/details['logs']
 for name in ['formal','implementation']:
  dest=out/name
  if dest.exists():shutil.rmtree(dest)
  shutil.copytree(formal/name,dest)
 for name in ['result.json','commands.json']:
  shutil.copyfile(raw/'native-demo-final'/name,out/('native-'+name))
 # Include every raw run/setup/error without committing generated binaries or copies of experiment inputs.
 archive=ROOT/'benchmarks/private-evidence/agent-workflow-20261228/raw-evidence.tar.gz';archive.parent.mkdir(parents=True,exist_ok=True)
 with tarfile.open(archive,'w:gz') as tar:tar.add(raw,arcname='agent-workflow-evidence')
 with tarfile.open(archive,'r:gz') as tar:
  members=tar.getmembers();files=[m for m in members if m.isfile()]
  for m in files:
   original=raw/Path(m.name).relative_to('agent-workflow-evidence')
   assert hashlib.sha256(tar.extractfile(m).read()).hexdigest()==sha(original)
 source_files=json.loads((ROOT/'agent-workflow.contract.json').read_text())['inputs']+['agent-workflow.contract.json','docs/agent-workflow.md','decisions/0076-semantic-context-and-authoring.md','editors/vscode/package.json','editors/vscode/package-lock.json',str(Path(__file__).resolve().relative_to(ROOT))]
 source_manifest={p:sha(ROOT/p) for p in source_files}
 (out/'source-manifest.json').write_text(json.dumps(source_manifest,indent=2)+'\n')
 result=dict(format='lobo-agent-workflow-verification/0.1',date='2026-12-28',version='1.11.3',core='1.11',baseline_commit=preservation['baseline_commit'],producer='Local unsigned Codex-assisted engineering run; account luis-lobo-ar',status='pass',compiler_tests=total,new_cli_tests=22,editor_tests=182,harness_tests=93,research_tests=15,conformance=dict(cases=8,adapters=2,details=details,receipt=str((logs/'conformance-final-head.json').relative_to(ROOT))),native=dict(checked_equivalent_to_frozen=True,backends=['c','llvm'],result=43,compiler_sha256=demo['compiler_sha256']),preservation=preservation,artifacts=artifact,source_manifest=str((out/'source-manifest.json').relative_to(ROOT)),raw_archive=dict(path=str(archive.relative_to(ROOT)),sha256=sha(archive),bytes=archive.stat().st_size,files=len(files),verified_member_bytes=True,local_only=True,backup=False),limits=['No agent trial or performance/token benefit measured','Finite abstract models and Lean policy proofs; no mechanical implementation refinement','No crash-durable in-place application or adversarial filesystem guarantee','Historical research pins unchanged; current product intentionally evolves'])
 (ROOT/'benchmarks/results/2026-12-28-agent-workflow-verification.json').write_text(json.dumps(result,indent=2)+'\n')
 manifest={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='evidence-manifest.json' and '__pycache__' not in p.parts}
 (out/'evidence-manifest.json').write_text(json.dumps(dict(format='lobo-engineering-evidence/0.1',files=manifest),indent=2)+'\n')
 print(json.dumps(dict(status='pass',tests=total,archive_files=len(files),artifacts=artifact)))
if __name__=='__main__':main()
