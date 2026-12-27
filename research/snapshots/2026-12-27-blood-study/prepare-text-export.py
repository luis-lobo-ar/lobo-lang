"""Retain generated grader bytecode outside source-only exports; never edit source or scores."""
import argparse,hashlib,json,re,shutil
from pathlib import Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--raw',type=Path,required=True);parser.add_argument('--partial-export',type=Path,required=True);a=parser.parse_args();raw=a.raw.resolve()
 if not (raw/'run/environment-after.json').exists():raise RuntimeError('run still active')
 receipts=[]
 for trial in sorted((raw/'run').glob('trial-*')):
  source=trial/'heldout/source';cache=source/'__pycache__'
  if not cache.exists():continue
  for p in sorted(cache.iterdir()):
   if p.is_symlink() or not re.fullmatch(r'(app|model|logic)\.cpython-312\.pyc',p.name):raise RuntimeError('unexpected cache artifact; review')
   dest=raw/'generated-bytecode'/trial.name/p.name;dest.parent.mkdir(parents=True,exist_ok=True)
   before=sha(p);logical=str(p.relative_to(raw));shutil.move(p,dest)
   if sha(dest)!=before:raise RuntimeError('bytecode changed during relocation')
   receipts.append(dict(original_path=logical,retained_path=str(dest.relative_to(raw)),sha256=before,bytes=dest.stat().st_size))
  cache.rmdir()
 partial=a.partial_export.resolve()
 if partial.exists():
  dest=raw/'failed-public-export'
  if dest.exists():raise RuntimeError('never overwrite failed export')
  shutil.move(partial,dest)
 (raw/'text-export-preparation.json').write_text(json.dumps(dict(scope='Post-score artifact layout only; registered report/grading code and every source/prompt/result unchanged',relocated=receipts,failed_export_retained='failed-public-export'),indent=2)+'\n');print('Retained bytecode files:',len(receipts))
