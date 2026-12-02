#!/usr/bin/env python3
"""Exercise the actual dialog hook and active-sketch placement contract."""
import json, math, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/'placement-0.1.2'
OUT.mkdir(parents=True,exist_ok=True)
def cli(*args):
 p=subprocess.run(['solidcraft-cli',*map(str,args)],capture_output=True,text=True,timeout=180)
 if p.returncode:raise RuntimeError(p.stderr)
 return p.stdout
package=ROOT/'sketched-gears-sc'
approval=json.loads(cli('exec','plugin.inspect',json.dumps({'path':str(package)})))['approval']
c=lambda cmd,**params:{'command':cmd,'params':params}
checks=[]
for kind in ['gear','belt','pulley','internal']:
 # Point is deliberately away from the origin. Belt also tests a free centre.
 steps=[c('sketch.create',plane='XY',name='UserSketch'),c('sketch.point',id='chosen_centre',point=[-38,5])]
 if kind!='belt':steps.append(c('sketch.constraint.fix',entity='chosen_centre',fixed=True))
 steps.extend([c('select.set',items=[{'type':'sketch_point','id':'chosen_centre'}]),
  c('plugin.run',path=str(package),approval=approval,entry=kind,params={}),
  c('document.inspect'),c('storage.get',plugin='sketched-gears-sc'),c('sketch.inspect',sketch=1)])
 script=OUT/f'{kind}.json';script.write_text(json.dumps(steps,indent=2))
 result=OUT/f'{kind}-results.json';cli('run',script,'--results','--json-out',result)
 r=json.loads(result.read_text());doc=r[-3];storage=r[-2];sketch=r[-1]
 assert doc['active_sketch']==1 and len(doc['sketches'])==1
 obj=next(iter(storage['document']['objects'].values()))
 assert obj['anchor']=='chosen_centre' and obj['sketch']==1
 assert not set(obj['params'])&{'sketch','plane','center_x','center_y','angle'}
 point=next(p for p in sketch['points'] if p['id']=='chosen_centre')
 assert math.dist(point['at'],[-38,5])<1e-7,point
 assert sketch['status']=='solved'
 checks.append({'entry':kind,'active_sketch':1,'anchor':obj['anchor'],'centre':point['at'],'free_centre':kind=='belt'})
 print('PASS',kind,'preselection, same active sketch, exact chosen centre',flush=True)
report={'host':cli('--version').strip(),'passed':len(checks),'checks':checks}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
