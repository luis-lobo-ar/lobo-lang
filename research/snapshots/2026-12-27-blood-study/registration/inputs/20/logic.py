from model import Job,Summary

def ready(job,done):
 return all(x in done for x in job.deps)

def fits(cost,remaining):
 return cost<=remaining

def choose(jobs,done,remaining):
 best=None
 for item in jobs:
  if item.id not in done and ready(item,done) and fits(item.cost,remaining):
   if best is None or item.id<best.id:best=item
 return best

def run(jobs,budget):
 done=[];remaining=budget
 while True:
  job=choose(jobs,done,remaining)
  if job is None:break
  done.append(job.id);remaining-=job.cost
 return Summary(done,budget-remaining,len(jobs)-len(done))
