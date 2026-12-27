"""After-run diagnostics only: retain primary scores and distinguish content/format/cost coverage."""
import importlib.util,json,hashlib,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('blood_posthoc',ROOT/'benchmarks/matched-study/blood_matched.py');S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def audit():
 raw=S.PRIVATE;run=raw/'run';rows=json.loads((run/'results.json').read_text());assert (run/'environment-after.json').exists();details=[];item_types=collections.Counter();cache_commands=[]
 for row in rows:
  a=row['assignment'];folder=run/('trial-%02d'%a['index']);items={}
  for line in (folder/'events.jsonl').read_text().splitlines():
   try:e=json.loads(line)
   except ValueError:continue
   item=e.get('item',{})
   if item.get('id'):items[item['id']]=item
  item_types.update(i.get('type') for i in items.values())
  for i in items.values():
   if i.get('type')=='command_execution' and 'BLOOD_CACHE_DIR' in i.get('command',''):cache_commands.append(dict(index=a['index'],command=i['command']))
  if a['phase']!='comprehension':continue
  text=(folder/'last-message.txt').read_text() if (folder/'last-message.txt').exists() else '';answer=S.parse_answer(text);grade=row['grading'];overlimit=[];maximum=0
  for key in ('witness','counterexample'):
   args=answer.get(key) if isinstance(answer,dict) else None
   if a['family']=='scheduler' and isinstance(args,dict) and isinstance(args.get('jobs'),list):
    for i,j in enumerate(args['jobs']):
     if isinstance(j,dict) and isinstance(j.get('deps'),list):
      n=len(j['deps']);maximum=max(maximum,n)
      if n>24:overlimit.append(dict(field=key,job_index=i,dependency_entries=n))
  predictions=answer.get('predictions') if isinstance(answer,dict) else None
  differences=[]
  for i,args in enumerate(S.B.prediction_inputs(a['family'])):
   actual=predictions[i] if isinstance(predictions,list) and len(predictions)>i else None;expected=S.B.oracle(a['family'],args)
   if not S.B.equal(actual,expected):differences.append(dict(index=i,input=args,actual=actual,expected=expected))
  correct=grade['passed']==grade['total'];timely=row['status']=='completed' and row['command_tool_items']<=16 and row['check_requests']<=6 and all(i.get('type') in ('agent_message','reasoning') for i in items.values())
  details.append(dict(assignment=a,primary_accepted=row['accepted'],content_items_correct=correct,timely_content_only=correct and timely,response_shape=grade['response_shape'],extra_keys=sorted(set(answer)-set(S.SCHEMA['keys'])) if isinstance(answer,dict) else None,failed_content_items=[k for k,v in grade['checks'].items() if not v],prediction_differences=differences,maximum_observed_dependency_entries=maximum,undisclosed_limit_violations=overlimit))
 groups=[]
 for l in S.LANGUAGES:
  selected=[d for d in details if d['assignment']['language']==l];groups.append(dict(language=l,attempted=len(selected),primary_accepted=sum(d['primary_accepted'] for d in selected),timely_content_only=sum(d['timely_content_only'] for d in selected),response_shape_valid=sum(d['response_shape'] for d in selected)))
 result=dict(format='lobo-blood-posthoc-audit/1',label='Secondary diagnostics after outcomes; no primary regrading or replacements',comprehension=groups,details=details,omitted_scheduler_dependency_limit=dict(limit=24,disclosed_before_calls=False,registered_primary_unchanged=True,observed_violations=sum(len(d['undisclosed_limit_violations']) for d in details)),schema_metadata_note='The schema-description object has a keys metadata member; actual responses must have only its listed six fields. An extra keys field is a primary format failure. Possible priming is untested, not a language-semantics attribution.',event_item_types=dict(item_types),observed_explicit_blood_cache_commands=cache_commands,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 if item_types.get('reasoning'):raise RuntimeError('Review/redact reasoning items before publishing event streams; keep raw private.')
 (raw/'posthoc-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':print(json.dumps(audit()['comprehension']))
