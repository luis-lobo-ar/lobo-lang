"""Post-run command projection and checked-entry type audit, never changes primary scores."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];RAW=ROOT/'benchmarks/private-evidence/context-author-20261228/run';LOG=ROOT/'target/context-author-study-evidence'
rows=json.loads((RAW/'results.json').read_text());audit=[];typed=[]
for row in rows:
 i=row['assignment']['index'];trial=RAW/('trial-%02d'%i);items={}
 for line in (trial/'events.jsonl').read_text().splitlines():
  try:e=json.loads(line)
  except ValueError:continue
  v=e.get('item',{})
  if v.get('id'):items[v['id']]=v
 commands=[v for v in items.values() if v.get('type')=='command_execution'];flags=[]
 for v in commands:
  c=v.get('command','')
  if any(x in c for x in ['curl ','wget ','ssh ','codex exec','auth.json','clang ','rustc ','/home/luis/dev/lobo-ar/lobo-lang','../']):flags.append(c)
 audit.append(dict(index=i,commands=[v.get('command') for v in commands],flagged=flags,item_types=sorted({v.get('type') for v in items.values()}),requests=[r.get('request') for r in row['requests']]))
 if row['assignment']['phase']=='comprehension':
  print('COMPREHENSION',i)
  for v in commands:print(v.get('command'))
 else:
  source=trial/'heldout/source';dest=trial/'entry-type-audit-final.loboc';compiler=ROOT/'benchmarks/private-evidence/context-author-20261228/freeze/lobo'
  p=subprocess.run([str(compiler),'compile',str(source/'logic.lobo'),'--source',str(source/'policy.lobo'),'--emit','checked','-o',str(dest)],capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr
  checked=json.loads(dest.read_text());entry=next(f for f in checked['program']['functions'] if f['id']=='pilot.'+row['assignment']['family']+'.run');typed.append(dict(index=i,entry=entry,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()));assert entry['output']=='I64' and [v['ty'] for v in entry['parameters']]==['I64']*3,entry
(LOG/'command-audit.json').write_text(json.dumps(audit,indent=2)+'\n');(LOG/'type-audit.json').write_text(json.dumps(typed,indent=2)+'\n');print('Audit flagged:',[(x['index'],x['flagged']) for x in audit if x['flagged']]);print('Typed native entries:',len(typed))
