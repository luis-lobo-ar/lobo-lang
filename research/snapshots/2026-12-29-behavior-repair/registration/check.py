from pathlib import Path
import uuid,time
key=uuid.uuid4().hex
Path(key+'.req').touch()
response=Path(key+'.reply')
for i in range(1000):
    if response.is_file():
        print(response.read_text())
        break
    time.sleep(.05)
else:
    raise SystemExit('check timeout')
