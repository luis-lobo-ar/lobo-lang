"""Exercise the real freshly built CLI and inspect source, identity and output effects."""
import json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];request=json.load(sys.stdin)
build=subprocess.run(['cargo','build','--locked','--bin','lobo'],cwd=ROOT,capture_output=True,text=True)
if build.returncode:raise RuntimeError(build.stderr)
binary=ROOT/'target/debug/lobo';rows=[]
def call(folder,args):
 p=subprocess.run([str(binary),*args],cwd=folder,capture_output=True,text=True,timeout=30);return p.returncode,json.loads(p.stdout)
for c in request['cases']:
 with tempfile.TemporaryDirectory(prefix='lobo-conformance-') as temp:
  folder=Path(temp);source=folder/'app.lobo';ids=folder/'app.lobo.ids.json';source.write_text('module app; fn main()->I64 {1}');ids.write_text(json.dumps(dict(format='lobo-identities/0.1',identities=dict(module='app.module',main='app.main'))))
  (folder/'helper.lobo').write_text('module helper; fn value()->I64 {1} identities {module:"helper.module",value:"helper.value"}')
  name='helper.lobo.ids.json' if c['protected']=='true' else 'out'
  destination=folder/name
  code,discovery=call(folder,['context','app.lobo','--source','helper.lobo','--root','app.main']);
  if code:raise RuntimeError(discovery)
  base=discovery['base']
  if c['stale']=='true':source.write_text('module app; fn main()->I64 {1+0}')
  if c['occupied']=='true':(folder/'out').mkdir();(destination/'keep').write_text('existing user data')
  before=source.read_bytes();metadata=ids.read_bytes()
  if c['operation']=='context':
   code,result=call(folder,['context','app.lobo','--source','helper.lobo','--root','app.main','--base',base,'--max-bytes',c['budget']]);outcome='context' if code==0 else 'incomplete' if result['status']=='incomplete' else result['diagnostic']['code'].removeprefix('workflow.')
  elif c['operation']=='author':
   (folder/'edit.json').write_text(json.dumps(dict(format='lobo-edit/0.1',text='module app; fn main()->I64 {'+('2' if c['valid']=='true' else 'true')+'}')))
   code,result=call(folder,['author','app.lobo','--source','helper.lobo','--base',base,'--patch','edit.json','--out',name]);outcome=('checked_draft' if result['checked'] else 'invalid_draft') if 'checked' in result else result['diagnostic']['code'].removeprefix('workflow.')
  else:raise ValueError('unknown operation')
  identity_ok=ids.read_bytes()==metadata and not (folder/'helper.lobo.ids.json').exists()
  draft_ids=destination/'root/app.lobo.ids.json'
  if draft_ids.exists():identity_ok=identity_ok and json.loads(draft_ids.read_text())['identities']['main']=='app.main'
  state='untouched' if (destination/'keep').exists() and (destination/'keep').read_text()=='existing user data' else 'created' if (destination/'receipt.json').is_file() else 'absent' if not destination.exists() else 'incomplete'
  rows.append(dict(id=c['id'],actual=[outcome,'preserved' if source.read_bytes()==before else 'modified','preserved' if identity_ok else 'modified',state]))
print(json.dumps(dict(run=request['run'],rows=rows)))
