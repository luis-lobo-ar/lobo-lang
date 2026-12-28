"""Independent specification adapter or actual harness policy adapter."""
import importlib.util,json,sys
from pathlib import Path
request=json.load(sys.stdin);actual=sys.argv[1]=='actual'
if actual:
 p=Path(__file__).resolve().parents[1]/'matched-study/context_author.py';spec=importlib.util.spec_from_file_location('evaluated_policy',p);S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
rows=[]
for c in request['cases']:
 tools=c['arm']=='tools';comp=c['phase']=='comprehension';op=c['op'];complete=c['complete']=='true';correct=c['correct']=='true';preserved=c['preserved']=='true';commands=int(c['commands']);requests=int(c['requests'])
 if actual:
  access=S.allowed_operation(c['arm'],c['phase'],op);accepted=S.timely_accept('completed' if complete else 'wall_limit',correct,commands,requests,[] if preserved else ['modified'])
 else:
  access=(op=='check' or tools and op=='context') if comp else (op in ['check','sync'] or tools and op in ['context','author'])
  accepted=complete and correct and preserved and commands<=16 and requests<=6
 rows.append(dict(id=c['id'],actual=[str(access).lower(),str(accepted).lower()]))
print(json.dumps(dict(run=request['run'],rows=rows)))
