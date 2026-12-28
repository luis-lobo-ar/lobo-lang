"""Fixed descriptive summaries for the registered paired pilot; missing usage stays unknown."""
import argparse,json,statistics
from pathlib import Path

def tokens(row):
 u=row.get('usage')
 return u['input_tokens']+u['output_tokens'] if isinstance(u,dict) and all(type(u.get(k))is int for k in ['input_tokens','output_tokens']) else None

def summarize(rows):
 arms={};phases={};exposure={op+'_'+kind:0 for op in ['context','author'] for kind in ['attempted','ok']};groups={};development=dict(planned=0,executed=0,passed=0);comprehension=dict(planned=0,passed=0)
 for r in rows:
  a=r['assignment'];g=r.get('grading',{});key=a['arm'];groups.setdefault(a['task'],{})[key]=r
  for block in [arms.setdefault(key,dict(attempted=0,completed=0,accepted=0,known_usage=0,final_grading_pass=0)),phases.setdefault(a['phase']+'/'+key,dict(attempted=0,completed=0,accepted=0,known_usage=0,final_grading_pass=0))]:
   block['attempted']+=1;block['completed']+=r['status']=='completed';block['accepted']+=bool(r['accepted']);block['known_usage']+=tokens(r)is not None;block['final_grading_pass']+=bool(g.get('accepted'))
  if a['phase']=='comprehension':comprehension['planned']+=g.get('total',9);comprehension['passed']+=g.get('passed',0)
  else:development['planned']+=g.get('total',0);development['executed']+=len(g.get('cases',[]));development['passed']+=g.get('passed',0)
  for request in r.get('requests',[]):
   op=request.get('request',{}).get('op');response=request.get('response',{})
   if op in ['context','author']:
    exposure[op+'_attempted']+=1;exposure[op+'_ok']+=response.get('format')=='lobo-'+op+'/0.1' and response.get('status')=='ok'
 pairs=[]
 for task,arms_for_task in sorted(groups.items()):
  c=arms_for_task.get('control');t=arms_for_task.get('tools');ct=tokens(c) if c else None;tt=tokens(t) if t else None
  pair=dict(task=task,control_accepted=c['accepted'] if c else None,tools_accepted=t['accepted'] if t else None,token_ratio_tools_control=tt/ct if tt is not None and ct else None,wall_ratio_tools_control=t['agent_wall_s']/c['agent_wall_s'] if c and t and c['agent_wall_s'] else None,control_tokens=ct,tools_tokens=tt,control_commands=c['command_tool_items'] if c else None,tools_commands=t['command_tool_items'] if t else None,control_compiler_requests=c['compiler_requests'] if c else None,tools_compiler_requests=t['compiler_requests'] if t else None)
  pairs.append(pair)
 ratios=[p['token_ratio_tools_control'] for p in pairs if p['token_ratio_tools_control']is not None]
 return dict(attempted=len(rows),known_usage=sum(tokens(r)is not None for r in rows),unknown_usage=sum(tokens(r)is None for r in rows),arms=arms,phases=phases,pairs=pairs,complete_token_pairs=len(ratios),median_paired_token_ratio=statistics.median(ratios) if ratios else None,exposure=exposure,development=development,comprehension=comprehension)

def report(raw,registration):
 rows=json.loads((raw/'results.json').read_text());reg=json.loads(registration.read_text());result=summarize(rows);result.update(format='lobo-context-author-study-results/0.1',registered_schedule=reg['schedule'],registration=str(registration),model=reg['model'],reasoning=reg['reasoning'],limits=reg['limits'],availability=json.loads((raw/'availability-result.json').read_text()),unattempted=json.loads((raw/'unattempted.json').read_text()),scope=reg['treatment'],limitations=reg['limitations']);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--registration',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.write_text(json.dumps(report(a.raw,a.registration),indent=2)+'\n')
