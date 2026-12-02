#!/usr/bin/env python3
"""Integration checks against the installed SolidCraft host, not an API mock.
Runs in temporary documents and never installs in the user's plugin directory.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from reference.geometry import build_tooth
from reference.rack_geometry import build_rack
from reference.internal_geometry import build_internal_gear
from reference.belt_geometry import build_belt, build_timing_wheel
from reference.distance_geometry import distance_from_inputs

PACKAGE=ROOT/'sketched-gears-sc'
OUTPUT=ROOT/'test-output'/'integration'
OUTPUT.mkdir(parents=True,exist_ok=True)

def cli(*args):
    p=subprocess.run(['solidcraft-cli',*map(str,args)],capture_output=True,text=True,timeout=240)
    if p.returncode: raise RuntimeError(p.stderr+'\n'+p.stdout[-3000:])
    return p.stdout

def command(command_id,**params): return {'command':command_id,'params':params}
APPROVAL=json.loads(cli('exec','plugin.inspect',json.dumps({'path':str(PACKAGE)})))['approval']
def plugin(entry,**params):
    for key in ('teeth','module','fillet','pressure_angle','backlash','back_thickness','thickness','tooth_height','clearance','height','belt_teeth','wheel_one_teeth','wheel_two_teeth'):
        if key in params:params[key]=str(params[key])
    return command('plugin.run',path=str(PACKAGE),approval=APPROVAL,entry=entry,params=params)
def run(name,commands,source=None,save=True):
    # Build user reference geometry explicitly; production plugin never creates
    # sketches or placement points. Legacy scenario coordinates are fixture data.
    prepared=[];indices=[];active=False;created=False
    for step in commands:
        cmd=step['command'];p=step.get('params',{})
        if cmd in ('sketch.create','sketch.edit'):active=True;created=True
        if cmd=='sketch.finish':active=False
        if cmd=='plugin.run' and p['entry'] in ('gear','rack','internal','belt','pulley','distance'):
            kind=p['entry'];v=p['params']
            if not v.get('object_id') and not any(v.get(k) for k in ('center','pitch_line','line')):
                if not created:
                    prepared.append(command('sketch.create',plane='XY',name='SketchedGears_Gear01'));created=True
                elif not active:prepared.append(command('sketch.edit',sketch=1))
                active=True
                x=v.pop('center_x',0);y=v.pop('center_y',0);v.pop('sketch',None);v.pop('plane',None);v.pop('angle',None)
                obj=v.get('name',kind)
                if kind=='rack':
                    depth=float(v.pop('height',4))
                    prepared.extend([command('sketch.line',points=[[x,y],[x+40,y]],ids=[obj+'_pitch'],construction=True),
                        command('sketch.point',id=obj+'_start',point=[x,y]),command('sketch.point',id=obj+'_back',point=[x+10,y-depth])])
                    v.update(pitch_line=[ref('curve',obj+'_pitch')],start=[ref('point',obj+'_start')],back=[ref('point',obj+'_back')])
                elif kind=='distance':
                    prepared.extend([command('sketch.line',points=[[x,y],[x+100,y]],ids=[obj+'_line'],construction=True),
                                     command('sketch.constraint.fix',entity=obj+'_line.start')])
                    v['line']=[ref('curve',obj+'_line')]
                else:
                    prepared.append(command('sketch.point',id='chosen_hub_'+obj,point=[x,y]))
                    prepared.append(command('sketch.constraint.fix',entity='chosen_hub_'+obj,fixed=True))
                    v['center']=[ref('point','chosen_hub_'+obj)]
        if cmd=='solid.extrude' and active:
            prepared.append(command('sketch.finish'));active=False
        indices.append(len(prepared));prepared.append(step)
    script=OUTPUT/f'{name}-commands.json';script.write_text(json.dumps(prepared,indent=2))
    result=OUTPUT/f'{name}-results.json';args=['run',script,'--results','--json-out',result]
    if save:args+=['--save',OUTPUT/f'{name}.sc']
    if source:args+=['--in',source]
    cli(*args)
    replies=json.loads(result.read_text())
    return [replies[i] for i in indices]

def contour(kind,p):
    z=p.get('teeth',{'gear':24,'rack':8,'internal':64,'belt':64,'pulley':12}[kind]); m=p.get('module',1 if kind in ('gear','rack','internal') else 5/math.pi)/10
    a=math.radians(p.get('pressure_angle',20));b=p.get('backlash',0)/10
    if kind=='gear':g=build_tooth(z,m,p.get('fillet',.15)/10,pressure_angle=a,backlash=b)
    elif kind=='rack':g=build_rack(z,m,p.get('height',4)/10,pressure_angle=a,backlash=b)
    elif kind=='internal':g=build_internal_gear(z,m,p.get('fillet',.15)/10,a,b,p.get('back_thickness',2)/10)
    elif kind=='belt':g=build_belt(z,m,p.get('thickness',2)/10,p.get('tooth_height',1.2)/10)
    else:g=build_timing_wheel(z,p.get('clearance',.1)/10,m,p.get('thickness',2)/10,p.get('tooth_height',1.2)/10)
    master=[g.xy(pair) for pair in g.points]
    points=[]
    for i in range(z):
        if kind=='rack':points.extend((x+math.pi*m*i,y) for x,y in master[:-1])
        else:
            angle=i*2*math.pi/z;c=math.cos(angle);s=math.sin(angle)
            points.extend((c*x-s*y,s*x+c*y) for x,y in master[:-1])
    if kind=='rack':points.extend([g.xy(g.back_points[2]),g.xy(g.back_points[1]),g.xy(g.back_points[0])])
    area=abs(sum(x*y2-y*x2 for (x,y),(x2,y2) in zip(points,points[1:]+points[:1])))/2
    if kind in ('belt','internal'):area=math.pi*g.values[g.name('outer_radius')]**2-area
    return area*100

def assert_volume(result,expected):
    assert result['body_count']==1,result
    actual=result['total']['volume_mm3']
    assert math.isclose(actual,expected,rel_tol=2e-8,abs_tol=1e-6),(actual,expected)
    assert result['bodies'][0]['closed'] is True
    return actual

def test_solids():
    for kind in ['gear','rack','internal','belt','pulley']:
        name={'gear':'Gear01','rack':'Rack01','internal':'Ring01','belt':'Belt01','pulley':'Pulley01'}[kind]
        edited={'gear':{'teeth':25,'module':1.1,'fillet':.16,'pressure_angle':22,'backlash':.03},
                'rack':{'teeth':9,'module':1.1,'pressure_angle':22,'backlash':.03},
                'internal':{'teeth':66,'module':1.1,'fillet':.16,'pressure_angle':22,'backlash':.03,'back_thickness':2.5},
                'belt':{'teeth':65,'module':1.7,'thickness':2.2,'tooth_height':1.3},
                'pulley':{'teeth':13,'module':1.7,'thickness':2.2,'tooth_height':1.3,'clearance':.15}}[kind]
        steps=[plugin(kind),command('solid.extrude',distance='3 mm',operation='new',name='Extrude'),command('inspect.measure'),command('parameters.list',filter='user'),
               plugin(kind,object_id=name,**edited),command('inspect.measure'),command('parameters.list',filter='user'),command('document.inspect'),plugin('objects')]
        r=run(kind,steps)
        before=assert_volume(r[2],contour(kind,{})*3); after=assert_volume(r[5],contour(kind,edited)*3)
        assert r[3]['count']==0 and r[6]['count']==0
        assert all(t['error'] is None for t in r[7]['timeline'])
        if kind!='rack':assert math.isclose(r[8]['result'][name]['geometry']['pitch_diameter_mm'],edited['module']*edited['teeth'],rel_tol=1e-10)
        reopened=run(kind+'-reopen',[command('inspect.measure')],OUTPUT/f'{kind}.sc',False)
        assert_volume(reopened[0],contour(kind,edited)*3)
        yield {'test':f'{kind}: create, extrude, edit all inputs, reopen','volume_before_mm3':before,'volume_after_mm3':after}

def test_distance():
    p={'module':2,'belt_teeth':64,'wheel_one_teeth':12,'wheel_two_teeth':24,'center_x':30,'center_y':20}
    q={'module':1.8,'belt_teeth':72,'wheel_one_teeth':16,'wheel_two_teeth':28}
    r=run('distance',[plugin('distance',**p),command('sketch.inspect',sketch=1),plugin('distance',object_id='Distance01',**q),command('sketch.inspect',sketch=1)])
    for result,inspect,values in [(r[0],r[1],p),(r[2],r[3],q)]:
        points={p['id']:p['at'] for p in inspect['points']}
        curve=next(c for c in inspect['curves'] if c['type']=='line')
        a,b=points[curve['start']],points[curve['end']]
        distance=math.dist(a,b)
        expected=distance_from_inputs([values['module'],values['belt_teeth'],values['wheel_one_teeth'],values['wheel_two_teeth']]).centre
        assert math.isclose(distance,expected,rel_tol=1e-9),(distance,expected)
        assert a==[30.,20.],a
    yield {'test':'distance: offset placement and edit four inputs','centre_distance_mm':distance}

def test_user_parameter():
    # Native expressions must rebuild the solid without invoking the plugin again.
    r=run('shared-parameter',[command('parameters.add',name='DriveModule',expression='1 mm'),plugin('gear',module='DriveModule'),
        command('solid.extrude',distance='3 mm',operation='new'),command('parameters.change',name='DriveModule',expression='1.2 mm'),
        command('inspect.measure'),command('parameters.list',filter='user')])
    actual=assert_volume(r[4],contour('gear',{'module':1.2})*3)
    assert r[5]['count']==1
    yield {'test':'shared user parameter rebuilds Extrude without plugin','volume_mm3':actual}

def ref(kind,id):return {'type':'external_sketch_'+kind,'sketch':1,'id':id}

def test_references():
    # The pitch line and both points are ordinary pre-existing sketch geometry.
    steps=[command('sketch.create',plane='XY',name='References'),
           command('sketch.line',points=[[0,0],[40,0]],construction=True),
           command('sketch.constraint.fix',entity='l1'),
           command('sketch.point',id='start',point=[0,0]),
           command('sketch.point',id='back',point=[10,-4]),
           plugin('rack',pitch_line=[ref('curve','l1')],start=[ref('point','start')],back=[ref('point','back')]),
           command('sketch.finish'),command('solid.extrude',distance='3 mm',operation='new'),command('inspect.measure'),
           command('sketch.edit',sketch=1),command('sketch.move_point',point='back',to=[10,-5]),command('sketch.finish'),command('inspect.measure'),
           plugin('rack',object_id='Rack01',module='1.1 mm',teeth='9'),command('inspect.measure')]
    r=run('rack-references',steps)
    assert_volume(r[8],contour('rack',{})*3)
    assert_volume(r[12],contour('rack',{'height':5})*3)
    assert_volume(r[14],contour('rack',{'height':5,'module':1.1,'teeth':9})*3)
    yield {'test':'rack: existing pitch/start/back references, move Back Point, edit preserves link'}
    steps=[command('sketch.create',plane='XY',name='DistanceReference'),command('sketch.line',points=[[30,20],[100,20]],construction=True),
           plugin('distance',line=[ref('curve','l1')],module='2 mm'),command('sketch.inspect',sketch=1)]
    r=run('distance-reference',steps)
    ins=r[-1];ps={p['id']:p['at'] for p in ins['points']};line=next(c for c in ins['curves'] if c['id']=='l1')
    expected=distance_from_inputs([2,64,12,24]).centre
    assert math.isclose(math.dist(ps[line['start']],ps[line['end']]),expected,rel_tol=1e-9)
    yield {'test':'distance: dimension existing sketch line'}
    steps=[command('sketch.create',plane='XY',name='GearReference'),command('sketch.point',id='hub',point=[30,20]),
           plugin('gear',center=[ref('point','hub')]),command('sketch.finish'),command('solid.extrude',distance='3 mm',operation='new'),command('inspect.measure')]
    r=run('gear-reference',steps)
    assert_volume(r[-1],contour('gear',{})*3)
    com=r[-1]['bodies'][0]['center_of_mass'];assert math.isclose(com[0],30,abs_tol=1e-7) and math.isclose(com[1],20,abs_tol=1e-7),com
    yield {'test':'gear: existing centre point and active sketch'}

def test_native_edit():
    r=run('native-edit',[plugin('gear'),command('solid.extrude',distance='3 mm',operation='new'),
        command('parameters.change',name='d2',expression='0.212 mm'),plugin('gear',object_id='Gear01',teeth='25'),command('inspect.measure')])
    assert_volume(r[-1],contour('gear',{'module':1.2,'teeth':25})*3)
    yield {'test':'editor preserves a module changed directly in native sketch dimensions'}

def test_multiple_objects():
    r=run('multiple-objects',[plugin('gear'),plugin('gear',name='Second',sketch='SketchedGears_Gear01',center_x=40,teeth='16'),
        command('solid.extrude',distance='3 mm',operation='new'),command('inspect.measure'),
        plugin('gear',object_id='Second',module='1.1 mm'),command('inspect.measure')])
    for result,second in [(r[3],{'teeth':16}),(r[5],{'teeth':16,'module':1.1})]:
        assert result['body_count']==2
        expected=3*(contour('gear',{})+contour('gear',second))
        assert math.isclose(result['total']['volume_mm3'],expected,rel_tol=2e-8),(result,expected)
    yield {'test':'two independent gears in one sketch; edit one after Extrude'}

def test_rack_frames():
    for index,(angle,bx,by) in enumerate([(90,10,-4),(37,10,-4),(0,-10,-4),(0,10,4)]):
        c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        rotate=lambda x,y:[10+c*x-s*y,20+s*x+c*y]
        r=run(f'rack-frame-{index}',[command('sketch.create',plane='XY'),command('sketch.line',points=[rotate(0,0),rotate(40,0)],construction=True),
            command('sketch.constraint.fix',entity='l1'),command('sketch.point',id='start',point=rotate(0,0)),command('sketch.point',id='back',point=rotate(bx,by)),
            plugin('rack',pitch_line=[ref('curve','l1')],start=[ref('point','start')],back=[ref('point','back')],teeth='5'),command('sketch.finish'),
            command('solid.extrude',distance='3 mm',operation='new'),command('inspect.measure')])
        assert_volume(r[-1],contour('rack',{'teeth':5})*3)
        yield {'test':f'rack frame {index}: angle {angle}, Back Point {bx}/{by}'}

def test_rack_one_edit():
    r=run('rack-one-edit',[plugin('rack',teeth='1'),command('solid.extrude',distance='3 mm',operation='new'),
        plugin('rack',object_id='Rack01',teeth='5'),command('inspect.measure')])
    assert_volume(r[-1],contour('rack',{'teeth':5})*3)
    yield {'test':'rack: edit native pattern from one tooth to five after Extrude'}

def test_distance_reuse():
    r=run('distance-reuse',[command('sketch.create',plane='XY'),command('sketch.line',points=[[0,0],[100,0]],construction=True),
        plugin('distance',line=[ref('curve','l1')]),command('sketch.inspect',sketch=1),
        plugin('distance',line=[ref('curve','l1')],belt_teeth='72'),command('sketch.inspect',sketch=1),command('storage.get',plugin='sketched-gears-sc')])
    assert len(r[3]['curves'])==len(r[5]['curves'])
    assert len(r[-1]['document']['objects'])==1
    yield {'test':'distance: rerun on marked line reuses dimensions and definition'}

def main():
    reports=[];start=time.time()
    for test in [test_solids,test_distance,test_user_parameter,test_references,test_native_edit,test_multiple_objects,test_rack_frames,test_rack_one_edit,test_distance_reuse]:
        for report in test():
            reports.append(report);print('PASS',report['test'],flush=True)
    result={'passed':len(reports),'seconds':round(time.time()-start,2),'checks':reports}
    (OUTPUT/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
