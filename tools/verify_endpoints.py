#!/usr/bin/env python3
"""Verify reopening an existing sketch and using either line endpoint."""
import json, math, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/'endpoints-0.1.5'
OUT.mkdir(parents=True,exist_ok=True)
def cli(*args):
 p=subprocess.run(['solidcraft-cli',*map(str,args)],capture_output=True,text=True,timeout=180)
 if p.returncode:raise RuntimeError(p.stderr)
 return p.stdout
package=ROOT/'sketched-gears-sc'
approval=json.loads(cli('exec','plugin.inspect',json.dumps({'path':str(package)})))['approval']
c=lambda cmd,**params:{'command':cmd,'params':params}
checks=[]
for state, end in [('active','start'),('finished','start'),('finished','end')]:
 kind=f'{state}-{end}'
 point_id=f'l1.{end}'
 expected=[-38,5] if end=='start' else [-10,5]
 steps=json.loads((package/'tests'/'fixtures'/f'endpoint-{state}.json').read_text())
 steps.extend([c('select.set',items=[{'type':'sketch_point','id':point_id}] if state=='active' else [{'type':'external_sketch_point','sketch':1,'id':point_id}]),
  c('plugin.run',path=str(package),approval=approval,entry='gear',params={}),
  c('document.inspect'),c('storage.get',plugin='sketched-gears-sc'),c('sketch.inspect',sketch=1)])
 script=OUT/f'{kind}.json';script.write_text(json.dumps(steps,indent=2))
 result=OUT/f'{kind}-results.json';cli('run',script,'--results','--json-out',result)
 r=json.loads(result.read_text());doc=r[-3];storage=r[-2];sketch=r[-1]
 assert doc['active_sketch']==1 and len(doc['sketches'])==1
 obj=next(iter(storage['document']['objects'].values()))
 assert obj['anchor']==point_id and obj['sketch']==1
 assert not set(obj['params'])&{'sketch','plane','center_x','center_y','angle'}
 point=next(p for p in sketch['points'] if p['id']==point_id)
 assert math.dist(point['at'],expected)<1e-7,point
 assert sketch['status']=='solved'
 assert any(curve['id']=='l1' for curve in sketch['curves'])
 checks.append({'entry':kind,'active_sketch':1,'anchor':obj['anchor'],'centre':point['at'],'existing_line': 'l1'})
 print('PASS',kind,'preselection, same active sketch, exact chosen centre',flush=True)
report={'host':cli('--version').strip(),'passed':len(checks),'checks':checks}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
