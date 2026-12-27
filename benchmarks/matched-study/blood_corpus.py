"""Pure Blood adapters for the original matched task contracts; no product changes."""

def models(family,changed=False):
 prefix='namespace study\n'
 if family=='ledger':
  return prefix+'@derive(Copy)\npub enum Event { Credit(i64), Debit(i64), Lock, Unlock'+(', Undo' if changed else '')+' }\n@derive(std.Json)\npub struct Summary { pub balance:i64, pub rejected:i64, pub peak:i64, pub audit:Vec<i64> }\n'
 if family=='scheduler':
  return prefix+'@derive(std.Json)\npub struct Job { pub id:i64, pub cost:i64, pub deps:Vec<i64>'+(', pub priority:i64' if changed else '')+' }\n@derive(std.Json)\npub struct Summary { pub order:Vec<i64>, pub spent:i64, pub blocked:i64 }\n'
 return prefix+'@derive(std.Json)\npub struct Summary { pub frames:Vec<Vec<u8>>, pub consumed:i64, pub error:i64 }\n'

def reference(family,changed=False):
 if family=='ledger':
  return '''namespace study
priv struct State { balance:i64, rejected:i64, peak:i64, locked:bool, audit:Vec<i64> HISTORY }
priv fn valid_amount(value:i64)->bool { value >= 0 && value<=1000000 }
priv fn step(state:State,event:Event)->State {
 let next = state.clone()
 match event {
  .Lock => { next.locked = true },
  .Unlock => { next.locked = false },
  .Credit(amount) => {
   if !valid_amount(amount) { next.rejected += 1 }
   else { PUSH next.balance += amount }
  },
  .Debit(amount) => {
   if !valid_amount(amount) || next.locked || amount > next.balance { next.rejected += 1 }
   else { PUSH next.balance -= amount }
  },
  UNDO
 }
 if next.balance > next.peak { next.peak = next.balance }
 next.audit.push(next.balance)
 next
}
pub fn run(events:Vec<Event>,initial:i64)->Summary {
 let state = State { balance:initial, rejected:0, peak:initial, locked:false, audit:[] INIT }
 for event in events { state = step(state,event) }
 Summary { balance:state.balance, rejected:state.rejected, peak:state.peak, audit:state.audit.clone() }
}
'''.replace('HISTORY',',history:Vec<i64>' if changed else '').replace('PUSH','next.history.push(next.balance)\n' if changed else '').replace('INIT',',history:[]' if changed else '').replace('UNDO','.Undo => { if next.locked || next.history.len() == 0 { next.rejected += 1 } else { next.balance = next.history.pop() ?? 0 } },' if changed else '')
 if family=='scheduler':
  return '''namespace study
priv fn contains(items:Vec<i64>,value:i64)->bool {
 for item in items { if item == value { return true } }
 false
}
priv fn ready(job:Job,done:Vec<i64>)->bool {
 for dep in job.deps { if !contains(done,dep) { return false } }
 true
}
priv fn fits(cost:i64,remaining:i64)->bool { cost<=remaining }
priv fn choose(jobs:Vec<Job>,done:Vec<i64>,remaining:i64)->Option<Job> {
 let best:Option<Job> = .None
 for item in jobs {
  if !contains(done,item.id) && ready(item,done) && fits(item.cost,remaining) {
   match best {
    .None => { best = .Some(item.clone()) },
    .Some(previous) => { if BETTER { best = .Some(item.clone()) } },
   }
  }
 }
 best
}
pub fn run(jobs:Vec<Job>,budget:i64)->Summary {
 let done:Vec<i64> = []
 let remaining = budget
 let stopped = false
 while !stopped {
  match choose(jobs,done,remaining) {
   .None => { stopped = true },
   .Some(job) => { done.push(job.id); remaining -= job.cost },
  }
 }
 Summary { order:done.clone(), spent:budget-remaining, blocked:jobs.len().to_i64()-done.len().to_i64() }
}
'''.replace('BETTER','item.priority > previous.priority || (item.priority == previous.priority && item.id < previous.id)' if changed else 'item.id < previous.id')
 return '''namespace study
priv struct Header { length:i64, payload:i64, error:i64 }
priv fn read_header(data:Vec<u8>,start:i64)->Header {
 let prefix = data[start.to_u64()].to_i64()
 HEADER
 Header { length:prefix, payload:start+1, error:0 }
}
priv fn fits(length:i64,limit:i64)->bool { length<=limit }
priv fn checksum(data:Vec<u8>)->i64 {
 let total:i64 = 0
 for b in data { total += b.to_i64() }
 total % 256
}
pub fn run(data:Vec<u8>,limit:i64)->Summary {
 let frames:Vec<Vec<u8>> = []
 let cursor:i64 = 0
 let error:i64 = 0
 while cursor < data.len().to_i64() && error == 0 {
  let header = read_header(data,cursor)
  if header.error != 0 { error = header.error }
  PADDINGelse if !fits(header.length,limit) { error = 3 }
  else if data.len().to_i64()-header.payload < header.length+1 { error = 1 }
  else {
   let value = data.slice(header.payload.to_u64(),(header.payload+header.length).to_u64())
   if checksum(value) != data[(header.payload+header.length).to_u64()].to_i64() { error = 2 }
   else { frames.push(value); cursor = header.payload+header.length+1 }
  }
 }
 Summary { frames:frames, consumed:cursor, error:error }
}
'''.replace('HEADER','''if prefix == 255 { return Header { length:-1, payload:start+1, error:0 } }
 if prefix == 254 {
  if data.len().to_i64()-start < 3 { return Header { length:0, payload:start, error:1 } }
  return Header { length:data[(start+1).to_u64()].to_i64()+256*data[(start+2).to_u64()].to_i64(), payload:start+3, error:0 }
 }''' if changed else '').replace('PADDING','else if header.length < 0 { cursor = header.payload }\n  ' if changed else '')

def signature(family):
 return {'ledger':'events:Vec<Event>,initial:i64','scheduler':'jobs:Vec<Job>,budget:i64','frames':'data:Vec<u8>,limit:i64'}[family]

def stub(family):
 value={'ledger':'balance:initial, rejected:0, peak:initial, audit:[]','scheduler':'order:[], spent:0, blocked:jobs.len().to_i64()','frames':'frames:[], consumed:0, error:0'}[family]
 return 'namespace study\npub fn run('+signature(family)+')->Summary { Summary { '+value+' } }\n'

def app(family,changed=False):
 shape={'ledger':'initial:i64,events:Vec<Vec<i64>>','scheduler':'jobs:Vec<Job>,budget:i64','frames':'data:str,limit:i64'}[family]
 mapping={'ledger':'''let events:Vec<Event> = []
 for pair in input.events {
  let event:Event = match pair[0] { 0 => .Credit(pair[1]), 1 => .Debit(pair[1]), 2 => .Lock, 3 => .Unlock, OTHER }
  events.push(event)
 }
 let result = run(events,input.initial)'''.replace('OTHER','_ => .Undo' if changed else '_ => .Unlock'),
 'scheduler':'let result = run(input.jobs,input.budget)',
 'frames':'''let data:Vec<u8> = []
 let bytes = std.bytes.of_str(input.data)
 let index:u64 = 0
 while index < bytes.len() {
  data.push(nibble(bytes[index])*16+nibble(bytes[index+1]))
  index += 2
 }
 let result = run(data,input.limit)'''}[family]
 helper='''priv fn nibble(b:u8)->u8 {
 if b >= '0' && b <= '9' { b-'0' }
 else if b >= 'a' && b <= 'f' { b-'a'+10 }
 else { b-'A'+10 }
}
''' if family=='frames' else ''
 return 'namespace study\n@derive(std.Json)\npriv struct Input { '+shape+' }\n'+helper+'''pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError, std.json.Bad, std.Malformed } {
 let text = std.sys.Stdio.read_all_bytes(1048576)?.to_str()?
 let input:Input = std.json.decode<Input>(text)?
 MAPPING
 std.sys.Stdio.write_out(std.json.encode(result))?
}
'''.replace('MAPPING',mapping)

def files(family,changed=False,starter=False):
 return {'package.blood':'Package { name:"study", version:"0.1.0", entry:"study.main" }\n','model.blood':models(family,changed),'logic.blood':reference(family,False if starter else changed),'app.blood':app(family,changed)}

def mutant(family,changed=False):
 text=reference(family,changed)
 return text.replace('<=1000000','<1000000') if family=='ledger' else text.replace('<=remaining','<remaining') if family=='scheduler' else text.replace('<=limit','<limit')
