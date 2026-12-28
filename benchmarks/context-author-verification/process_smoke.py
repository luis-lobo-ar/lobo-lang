"""Actual process/mailbox/controller probes, using synthetic agents, not participant models."""
import importlib.util,json,tempfile,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];path=ROOT/'benchmarks/matched-study/context_author.py';spec=importlib.util.spec_from_file_location('smoke_driver',path);S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def run(out):
 out.mkdir(parents=True,exist_ok=False);rows=[]
 with tempfile.TemporaryDirectory(prefix='lobo-study-probe-') as t:
  temp=Path(t);fake=temp/'fake.py';reference=S.logic('parcel');patch=json.dumps(dict(format='lobo-edit/0.1',text=reference))
  for mode,arm,phase in [('tools','tools','construction'),('requests','control','construction'),('commands','control','construction'),('timeout','control','construction')]:
   code='''import json,sys,subprocess,time
from pathlib import Path
root=Path(sys.argv[1]);last=Path(sys.argv[2]);mode=sys.argv[3]
def tool(req):
 p=subprocess.run([sys.executable,'tools.py',json.dumps(req)],cwd=root,capture_output=True,text=True,check=True);return json.loads(p.stdout)
def event(i):print(json.dumps({'type':'item.completed','item':{'id':str(i),'type':'command_execution','command':'synthetic process smoke','exit_code':0}}),flush=True)
'''
   if mode=='tools':code+="ctx=tool({'op':'context','args':['--root','pilot.parcel.run','--max-bytes','16000']});event(0)\n(root/'edit.json').write_text("+repr(patch)+")\na=tool({'op':'author','base':ctx['base'],'patch':'edit.json','out':'draft-one'});event(1)\nresult=tool({'op':'check','file':str(Path(a['root']).relative_to(root))});assert result['status']=='pass';event(2)\nlast.write_text(json.dumps({'candidate':str(Path(a['root']).relative_to(root))}))\n"
   else:
    code+="(root/'logic.lobo').write_text("+repr(reference)+")\n"
    if mode=='requests':code+="responses=[tool({'op':'sync'}) for _ in range(7)];assert responses[-1]['status']=='budget_exceeded';event(0)\n"
    if mode=='commands':code+="for i in range(17):event(i)\n"
    if mode=='timeout':code+='time.sleep(10)\n'
    code+="last.write_text(json.dumps({'candidate':'logic.lobo'}))\n"
   fake.write_text(code);S.B.command=lambda folder,row,last:[sys.executable,str(fake),str(folder),str(last),mode,'-m','synthetic'];S.DEADLINE=.2 if mode=='timeout' else 120
   result=S.run_trial(dict(index=len(rows),task='parcel-construction',family='parcel',phase=phase,arm=arm),out,temp)
   assert result['accepted']==(mode=='tools'),result
   if mode=='tools':assert result['compiler_requests']==3 and result['command_tool_items']==3 and not result['original_integrity']
   if mode=='requests':assert result['compiler_requests']==7
   if mode=='commands':assert result['command_tool_items']==17
   if mode=='timeout':assert result['status']=='wall_limit'
   rows.append(dict(mode=mode,status=result['status'],accepted=result['accepted'],grading=result['grading']['accepted'],requests=result['compiler_requests'],commands=result['command_tool_items']))
 (out/'results.json').write_text(json.dumps(dict(status='pass',synthetic_no_model=True,scope='Real runner/Popen/mailbox; timeout probe sets isolated deadline0.2s; scored limit remains120s',results=rows),indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
