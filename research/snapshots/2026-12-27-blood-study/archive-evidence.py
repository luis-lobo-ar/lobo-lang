"""Close/hash/verify all local raw evidence after all writers and readers finish."""
import argparse,hashlib,json,tarfile
from pathlib import Path
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
 if not (raw/'run/environment-after.json').is_file() or not (raw/'postchecks.json').is_file():raise ValueError('writers/checks not complete')
 if list(raw.rglob('auth.json')) or any(f.is_symlink() for f in raw.rglob('*')):raise ValueError('sensitive or linked evidence requires review')
 sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 files=sorted(f for f in raw.rglob('*') if f.is_file());records=[dict(path=str(f.relative_to(raw)),sha256=sha(f),bytes=f.stat().st_size) for f in files]
 archive=raw.with_name(raw.name+'-raw.tar.gz');manifest=raw.with_name(raw.name+'-raw-manifest.json')
 if archive.exists() or manifest.exists():raise ValueError('never overwrite a closed archive')
 with tarfile.open(archive,'w:gz') as t:
  for f in files:t.add(f,arcname=str(f.relative_to(raw)),recursive=False)
 with tarfile.open(archive,'r:gz') as t:
  if len(t.getmembers())!=len(records):raise ValueError('member count mismatch')
  for r in records:
   b=t.extractfile(r['path']).read()
   if len(b)!=r['bytes'] or hashlib.sha256(b).hexdigest()!=r['sha256']:raise ValueError(r['path'])
 result=dict(format='lobo-blood-raw/1',archive=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,members=len(records),all_member_hashes_verified=True,files=records,limits='Local ignored archive, not off-device backup. Credential home was outside evidence and removed. Registered Lobo compiler remains at its separately pinned path. Final document/index checks are outside the closed archive.')
 manifest.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='files'}))
