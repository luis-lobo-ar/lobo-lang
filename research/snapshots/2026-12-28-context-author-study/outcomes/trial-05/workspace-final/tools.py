import json,sys,time,uuid
from pathlib import Path
request=json.loads(sys.argv[1]);mail=Path('.tool-io');mail.mkdir(exist_ok=True);key=uuid.uuid4().hex
(mail/(key+'.request.json')).write_text(json.dumps(request));response=mail/(key+'.response.json');end=time.monotonic()+45
while not response.exists() and time.monotonic()<end:time.sleep(.02)
if not response.exists():raise SystemExit('controller timeout')
print(response.read_text())
