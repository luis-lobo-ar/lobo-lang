#!/usr/bin/env python3
"""Strict raw-event/fixture/oracle audit and unknown-inclusive four-language report."""
import importlib.util,json,statistics,shutil
from pathlib import Path
spec=importlib.util.spec_from_file_location('blood_reporting_driver',Path(__file__).with_name('blood_matched.py'));S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def total(row):
 u=row.get('usage')
 return u['input_tokens']+u['output_tokens'] if isinstance(u,dict) and type(u.get('input_tokens')) is int and type(u.get('output_tokens')) is int else None

def account(rows):
 known=[r for r in rows if total(r) is not None]
 return dict(records=len(rows),known=len(known),unknown=len(rows)-len(known),reported_tokens=sum(total(r) for r in known) if known else None,input_tokens=sum(r['usage']['input_tokens'] for r in known) if known else None,output_tokens=sum(r['usage']['output_tokens'] for r in known) if known else None,cached_input_tokens=sum(r['usage'].get('cached_input_tokens',0) for r in known) if known else None)

def aggregate(rows):
 cases=[c for r in rows for c in r['grading'].get('cases',[])]
 return account(rows)|dict(attempted=len(rows),timely_accepted=sum(r['accepted'] for r in rows),candidate_correct=sum(r['grading']['accepted'] for r in rows),items_passed=sum(r['grading']['passed'] for r in rows),items_total=sum(r['grading']['total'] for r in rows),executed_cases=sum(c['error'] is None for c in cases),planned_cases=sum(r['grading']['total'] for r in rows if r['assignment']['phase']!='comprehension'),median_agent_wall_s=statistics.median(r['agent_wall_s'] for r in rows) if rows else None,statuses={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})})

def contrast(rows,language):
 base={(r['assignment']['family'],r['assignment']['phase']):r for r in rows if r['assignment']['language']=='lobo'}
 other={(r['assignment']['family'],r['assignment']['phase']):r for r in rows if r['assignment']['language']==language}
 pairs=[(base[k],other[k]) for k in sorted(base.keys()&other.keys())];ratios=[total(b)/total(a) for a,b in pairs if total(a) not in (None,0) and total(b) is not None]
 return dict(baseline='lobo',language=language,matched_pairs=len(pairs),complete_token_pairs=len(ratios),median_token_ratio=statistics.median(ratios) if ratios else None,token_ratios=ratios,fail_to_pass=sum(not a['accepted'] and b['accepted'] for a,b in pairs),pass_to_fail=sum(a['accepted'] and not b['accepted'] for a,b in pairs),candidate_correct_difference=sum(b['grading']['accepted']-a['grading']['accepted'] for a,b in pairs),pair_keys=[dict(family=a['assignment']['family'],phase=a['assignment']['phase'],lobo_tokens=total(a),other_tokens=total(b),lobo_accepted=a['accepted'],other_accepted=b['accepted']) for a,b in pairs])

def publish():
 p=S.PRIVATE;run=p/'run';reg=json.loads((p/'registration/manifest.json').read_text());S.verify_registration(reg);S.configure()
 rows=json.loads((run/'results.json').read_text());unattempted=json.loads((run/'unattempted.json').read_text());assert len(rows)+len(unattempted)==36
 target=S.ROOT/'benchmarks/fixtures/blood-study-20261227';target.mkdir(exist_ok=False);audits=[];details=[]
 for row in rows:
  a=row['assignment'];folder=run/('trial-%02d'%a['index']);assert a==reg['schedule'][a['index']]
  initial={str(f.relative_to(folder/'initial')):f.read_text() for f in (folder/'initial').rglob('*') if f.is_file()};pin=reg['inputs'][str(a['index'])]
  assert S.D.hashed(initial)==pin['files'];assert S.sha(folder/'prompt.txt')==pin['prompt_sha256']
  events=[]
  for line in (folder/'events.jsonl').read_text().splitlines():
   try:events.append(json.loads(line))
   except ValueError:pass
  assert S.B.usage(events)==row['usage'];items={e['item']['id']:e['item'] for e in events if isinstance(e.get('item'),dict) and 'id' in e['item']};commands=[i for i in items.values() if i.get('type')=='command_execution'];assert len(commands)==row['command_tool_items']
  grade=row['grading'];answer=(folder/'last-message.txt').read_text() if (folder/'last-message.txt').exists() else ''
  if a['phase']=='comprehension':
   assert grade==S.grade_comprehension(a['family'],S.parse_answer(answer));final=None
  else:
   assert grade==json.loads((folder/'heldout/result.json').read_text());assert grade['passed']==sum(c['ok'] for c in grade['cases'])
   planned=S.B.cases(a['family'],a['phase']=='change',True);assert grade['total']==len(planned)
   for i,c in enumerate(grade['cases']):
    # JSON arrays replace tuple event pairs when the raw receipt is loaded.
    assert c['input']==json.loads(json.dumps(planned[i]));assert c['expected']==S.B.oracle(a['family'],c['input'],a['phase']=='change');assert c['ok']==S.B.equal(c['expected'],c['actual'])
   final={str(f.relative_to(folder/'heldout/source')):f.read_text() for f in (folder/'heldout/source').rglob('*') if f.is_file()}
  accepted=row['status']=='completed' and grade['accepted'] and row['command_tool_items']<=16 and row['check_requests']<=6 and (a['phase']!='comprehension' or all(x.get('type') in ('agent_message','reasoning') for x in items.values()))
  assert accepted==row['accepted']
  detail=dict(index=a['index'],assignment=a,commands=[dict(command=c.get('command'),exit_code=c.get('exit_code'),output=c.get('aggregated_output')) for c in commands],last_message=answer,late_visible_checks=[c['index'] for c in row['checks'] if c['end_s']>120],changed_algorithm_files=[n for n in S.editable(a['language']) if final and final[n]!=initial[n]],failing_items=[k for k,v in grade.get('checks',{}).items() if not v]);details.append(detail)
  S.B.write_json(target/(folder.name+'.json'),dict(result=row,detail=detail,prompt=(folder/'prompt.txt').read_text(),final_sources=final,raw_file_hashes={str(f.relative_to(folder)):dict(sha256=S.sha(f),bytes=f.stat().st_size) for f in folder.rglob('*') if f.is_file()}))
  shutil.copyfile(folder/'events.jsonl',target/(folder.name+'-events.jsonl'))
  audits.append(dict(index=a['index'],prompt_fixture_usage_command_count_grading_acceptance_agree=True))
 canary=json.loads((run/'availability/result.json').read_text());groups=[]
 for phase in (None,*S.B.PHASES):
  for language in S.LANGUAGES:
   selected=[r for r in rows if r['assignment']['language']==language and (phase is None or r['assignment']['phase']==phase)];groups.append(dict(phase=phase,language=language,**aggregate(selected)))
 result=dict(format='lobo-blood-matched-results/1',model=reg['model'],reasoning=reg['reasoning'],scheduled=36,attempted=len(rows),unattempted=unattempted,limits=reg['limits'],groups=groups,contrasts=[dict(phase=phase,**contrast([r for r in rows if phase is None or r['assignment']['phase']==phase],language)) for phase in (None,*S.B.PHASES) for language in S.LANGUAGES if language!='lobo'],trials=rows,details=details,audits=audits,scored_usage=account(rows),all_participant_usage=account(rows+[canary]),availability=canary,registration_sha256=S.sha(p/'registration/manifest.json'),limitations=reg['limitations'],raw_evidence=str(p))
 S.B.write_json(S.ROOT/'benchmarks/results/2026-12-27-blood-study.json',result);print(json.dumps(dict(groups=groups,usage=result['all_participant_usage'])));return result
if __name__=='__main__':publish()
