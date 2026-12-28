"""Independent policy oracle for synthetic scenario inputs, not candidate output."""
import json,sys
request=json.load(sys.stdin);rows=[]
for c in request['cases']:
 stale=c['stale']=='true';occupied=c['occupied']=='true';valid=c['valid']=='true';protected=c['protected']=='true'
 if c['operation']=='context':
  result='base_conflict' if stale else 'incomplete' if int(c['budget'])==512 else 'context';output='absent'
 elif c['operation']=='author':
  result='base_conflict' if stale else 'output_overlap' if protected else 'output_exists' if occupied else 'checked_draft' if valid else 'invalid_draft';output='untouched' if occupied else 'absent' if stale or protected else 'created'
 else:raise ValueError('unknown operation')
 rows.append(dict(id=c['id'],actual=[result,'preserved','preserved',output]))
print(json.dumps(dict(run=request['run'],rows=rows)))
