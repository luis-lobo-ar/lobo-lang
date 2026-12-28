"""Compile controlled CLI faults in an isolated source copy and require regression failures."""
import argparse,difflib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def run(out):
 out.mkdir(parents=True,exist_ok=False);rows=[]
 with tempfile.TemporaryDirectory(prefix='lobo-workflow-mutants-') as temp:
  work=Path(temp)
  for name in ('src','vendor'):shutil.copytree(ROOT/name,work/name)
  for name in ('Cargo.toml','Cargo.lock'):shutil.copyfile(ROOT/name,work/name)
  (work/'tests').mkdir();shutil.copyfile(ROOT/'tests/agent_workflow.rs',work/'tests/agent_workflow.rs');(work/'benchmarks').mkdir();shutil.copyfile(ROOT/'benchmarks/compare.rs',work/'benchmarks/compare.rs')
  path=work/'src/agent_workflow.rs';original=path.read_text();env=dict(os.environ,CARGO_TARGET_DIR=str(ROOT/'target/agent-workflow-mutant-build'))
  def exercise(kind,code,test=None):
   path.write_text(code);cmd=['cargo','test','--locked','--test','agent_workflow']+([test] if test else [])+['--','--test-threads=2']+(['--exact'] if test else [])
   r=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=180);text=r.stdout+r.stderr
   ok=r.returncode==0 and 'test result: ok.' in text if test is None else r.returncode!=0 and 'test result: FAILED.' in text and 'could not compile' not in text and test in text
   row=dict(kind=kind,test=test,command=cmd,ok=ok,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr);(out/(kind+'.json')).write_text(json.dumps(row,indent=2)+'\n');(out/(kind+'.diff')).write_text(''.join(difflib.unified_diff(original.splitlines(True),code.splitlines(True),fromfile='good',tofile=kind)));rows.append(row)
   if not ok:raise RuntimeError('Unexpected mutation result '+kind)
  exercise('baseline',original)
  needle='snapshot.guard(o.base.as_deref())?;'
  if original.count(needle)!=1:raise ValueError('base-guard marker drift')
  exercise('ignore-base',original.replace(needle,''),'context_rejects_stale_bytes_even_when_the_declaration_id_is_unchanged')
  code,count=re.subn(r'"checked"\s*:\s*problem\.is_none\(\)','"checked":true',original)
  if count!=1:raise ValueError('checked marker drift')
  exercise('false-checked',code,'failed_author_retains_the_draft_diagnostic_and_original_identity_bindings')
  needle='if output == *reserved'
  if original.count(needle)!=1:raise ValueError('overlap marker drift')
  exercise('overlap-original-namespace',original.replace(needle,'if false && output == *reserved'),'output_cannot_occupy_an_originals_absent_identity_sidecar_or_lock_slot')
  start=original.index('fn author(');end=original.index('pub fn execute(');part=original[start:end];needle='let result = (|| {'
  if part.count(needle)!=1:raise ValueError('draft marker drift')
  changed=part.replace(needle,needle+'\nfs::write(&snapshot.inputs[0].source.name, edit.text.as_bytes()).map_err(|e|error("workflow.output_write",e))?;',1)
  exercise('write-original',original[:start]+changed+original[end:],'author_edits_syncs_and_checks_a_new_compilable_draft_preserving_original_ids')
 (out/'results.json').write_text(json.dumps(dict(results=rows,scope='Actual CLI tests; four compiled faults killed; synthetic temp sources only; no live/frozen source changes.'),indent=2)+'\n');return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out.resolve())
