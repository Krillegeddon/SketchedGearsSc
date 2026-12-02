#!/usr/bin/env python3
"""Native regression: unnamed creates allocate separate identities and edit picks resolve."""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/'identity-0.1.4';OUT.mkdir(parents=True,exist_ok=True)
def cli(*args,success=True):
 p=subprocess.run(['solidcraft-cli',*map(str,args)],capture_output=True,text=True,timeout=180)
 if success and p.returncode:raise RuntimeError(p.stderr+'\n'+p.stdout)
 return p
package=ROOT/'sketched-gears-sc'
approval=json.loads(cli('exec','plugin.inspect',json.dumps({'path':str(package)})).stdout)['approval']
c=lambda cmd,**params:{'command':cmd,'params':params}
run=lambda entry,**params:c('plugin.run',path=str(package),approval=approval,entry=entry,params=params)
ref=lambda id:{'type':'external_sketch_point','sketch':1,'id':id}
steps=[c('sketch.create',plane='XY'),c('sketch.point',id='first',point=[0,0]),
 c('sketch.point',id='second',point=[40,0]),c('sketch.constraint.fix',entity='second',fixed=True),
 run('gear',center=[ref('first')]),run('gear',center=[ref('second')]),
 c('storage.get',plugin='sketched-gears-sc'),c('parameters.list',filter='user'),c('document.inspect')]
script=OUT/'create.json';script.write_text(json.dumps(steps,indent=2))
results=OUT/'create-results.json';design=OUT/'objects.sc'
cli('run',script,'--results','--json-out',results,'--save',design)
r=json.loads(results.read_text());a,b=r[4]['result'],r[5]['result']
assert a['name']=='Gear01' and b['name']=='Gear02'
objects=r[6]['document']['objects'];assert len(objects)==2
assert objects['Gear01']['anchor']=='first' and objects['Gear02']['anchor']=='second'
assert set(objects['Gear01']['geometry']['master_curves']).isdisjoint(objects['Gear02']['geometry']['master_curves'])
assert {v['param'] for v in objects['Gear01']['inputs'].values()}.isdisjoint(v['param'] for v in objects['Gear02']['inputs'].values())
assert r[7]['count']==0 and r[8]['active_sketch']==1
native={p['name']:p for p in r[8]['params']}
for obj in objects.values():
 for record in obj['inputs'].values():assert record['expression']==native[record['param']]['expression']
print('PASS: two unnamed objects, independent geometry/dimensions, no User Parameters',flush=True)
# A successful selection resolver reaches forms.open. CLI refuses interactive
# forms with interactive_required; invalid_input would mean it failed to identify the object.
case={'entry':'edit','design':'fixtures/editable.sc','params':{'object':[ref('second')]},'expect':{'error':'interactive_required'}}
# Test in a temporary package copy; never add a generated fixture to source.
import tempfile,shutil
with tempfile.TemporaryDirectory() as folder:
 copy=Path(folder)/'sketched-gears-sc';copy.mkdir()
 for name in ['plugin.json','sketched-gears-sc.wasm']:shutil.copy2(package/name,copy/name)
 tests=copy/'tests';(tests/'fixtures').mkdir(parents=True)
 # Use the known CLI load path through a replay of the actual creation steps.
 (tests/'fixtures'/'editable.json').write_text(json.dumps(steps,indent=2))
 case['design']='fixtures/editable.json'
 (tests/'edit-selection.json').write_text(json.dumps(case,indent=2))
 # run() uses the source package inside the fixture to build test data. The edit
 # under test runs in the scratch-installed copy on that same document.
 result=cli('plugin','test',copy,'--json')
 report=json.loads(result.stdout)
 assert all(c['status']=='passed' for c in report['cases'] if c['name']=='edit-selection'),report
print('PASS: editor selects the second object by geometry without a name field',flush=True)
(OUT/'report.json').write_text(json.dumps({'passed':2,'checks':['two unnamed objects have unique IDs and independent geometry/dimensions','editor geometry selection reaches populated form request']},indent=2)+'\n')
