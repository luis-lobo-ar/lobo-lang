"""After the registered run: retain final workspaces and hash native artifacts, then remove no workspaces."""
import argparse,hashlib,json,shutil,stat
from pathlib import Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def capture(raw):
 run=raw/'run';assert (run/'environment-after.json').is_file()
 rows=json.loads((run/'results.json').read_text());records=[]
 for row in rows:
  index=row['assignment']['index'];workspace=Path(row['workspace']);out=run/('trial-%02d'%index)/'workspace-final';out.mkdir(exist_ok=False);files=[]
  for p in sorted(workspace.rglob('*')):
   rel=p.relative_to(workspace);destination=out/rel
   if p.is_symlink():files.append(dict(path=str(rel),kind='symlink',target=str(p.readlink()),retained_as_metadata_only=True))
   elif p.is_file():
    if p.name=='auth.json':raise RuntimeError('Unexpected credential-shaped file; do not archive automatically')
    destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,destination);files.append(dict(path=str(rel),kind='file',bytes=p.stat().st_size,sha256=sha(p)))
  artifact=run/('trial-%02d'%index)/'heldout/program';native=None
  if artifact.exists():
   with artifact.open('rb') as f:magic=f.read(4)
   native=dict(bytes=artifact.stat().st_size,sha256=sha(artifact),elf=magic==b'\x7fELF')
   if row['assignment']['language'] in ('blood','lobo','rust'):assert native['elf']
  records.append(dict(index=index,workspace=str(workspace),files=files,native_artifact=native))
 (raw/'workspace-and-artifacts.json').write_text(json.dumps(records,indent=2)+'\n');return records
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args();r=capture(a.raw.resolve());print(json.dumps(dict(workspaces=len(r),native_elf_artifacts=sum(bool(x['native_artifact']) for x in r))))
