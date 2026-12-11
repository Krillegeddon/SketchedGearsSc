#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def expr(title,default,description=''):
    return {'type':'string','title':title,'default':str(default),'description':description or 'Number or SolidCraft parameter expression. Lengths in mm; angles in degrees.'}
def pick(title,kind):
    return {'type':'array','title':title,'minItems':1,'maxItems':1,'x-solidcraft-selection':{'version':1,'accept':[kind]}}
base={}
fields={
 'pitch':expr('Pitch','5 mm'), 'adjustment':expr('Length Adjustment','0 mm','Signed change to centre distance: negative adds slack, positive increases the required belt path length.'),
 'teeth':expr('Number Of Teeth',24), 'module':expr('Module',1),
 'fillet':expr('Root Fillet Radius',.15), 'pressure_angle':expr('Pressure Angle',20),
 'backlash':expr('Backlash',0), 'back_thickness':expr('Back Thickness',2),
 'thickness':expr('Belt Thickness',2), 'tooth_height':expr('Tooth Height',1.2),
 'clearance':expr('Clearance',.1), 'height':expr('Back Depth (without Back Point)',4),
 'angle':{'type':'number','title':'Rack Angle (without references)','default':0,'unit':'deg'},
 'belt_teeth':expr('Belt Number Of Teeth',64), 'wheel_one_teeth':expr('Pulley 1 Number Of Teeth',12), 'wheel_two_teeth':expr('Pulley 2 Number Of Teeth',24),
}
config={
 'gear':('Cogwheel','Gear01',['teeth','module','fillet','pressure_angle','backlash']),
 'rack':('Rack','Rack01',['teeth','module','pressure_angle','backlash']),
 'internal':('Internal Gear','Ring01',['teeth','module','fillet','pressure_angle','backlash','back_thickness']),
 'belt':('Timing Belt','Belt01',['teeth','module','thickness','tooth_height']),
 'length':('Length Constraint','Length01',['pitch','belt_teeth','wheel_one_teeth','wheel_two_teeth','adjustment']),
 'pulley':('Timing Pulley','Pulley01',['teeth','module','thickness','tooth_height','clearance']),
}
entries=[]
for kind,(title,name,keys) in config.items():
    props={k:dict(v) for k,v in base.items()}
    if kind=='rack': props.update(pitch_line=pick('Pitch Line','sketch_curve'),start=pick('Start Point','sketch_point'),back=pick('Back Point','sketch_point'))
    elif kind=='length': props['line']=pick('Line','sketch_curve')
    else: props['center']=pick('Centre Point','sketch_point')
    for key in keys: props[key]=dict(fields[key])
    if kind in ('belt','pulley'):
        props = {('pitch' if k=='module' else k): (expr('Pitch','5 mm','Distance between teeth along the pitch line. Match belt and pulley pitch.') if k=='module' else v) for k,v in props.items()}
    if kind=='belt': props['teeth']['default']='64'
    if kind=='pulley': props['teeth']['default']='12'
    if kind=='internal': props['teeth']['default']='64'
    if kind=='rack': props['teeth']['default']='8'
    placement=['pitch_line','start','back'] if kind=='rack' else ['line'] if kind=='length' else ['center']
    for key in placement:
        props[key]['description']='Select a reference in the sketch to use. When no sketch is being edited, its existing sketch will be opened automatically.'
    entries.append({'name':kind,'effect':'edit','dialog_hook':True,'input_schema':{'type':'object','additionalProperties':True,'title':title,'x-solidcraft-field-order':'declared','required':placement,'properties':props},'slots':[{'kind':'ribbon','name':'Sketch'}]})
entries.append({'name':'edit','effect':'read','dialog_hook':True,'input_schema':{'type':'object','title':'Edit Object','required':['object'],'properties':{'object':dict(pick('Object','sketch_point'), **{'x-solidcraft-selection':{'version':1,'accept':['sketch_point','sketch_curve']},'description':"Select the object's centre/start point or master contour in the active sketch before opening Edit."})}},'slots':[{'kind':'ribbon','name':'Sketch'}]})
entries.append({'name':'objects','effect':'read','input_schema':{'type':'object','title':'List Objects','properties':{}}})
for entry in entries:
    entry['model_group']=False
    for slot in entry.get('slots',[]):
        slot.update(label=entry['input_schema']['title'],model_group=False)
manifest={'id':'sketched-gears-sc','name':'SketchedGears','version':'0.1.13','min_host_version':'0.58.3',
 'description':'Involute gears, racks, internal gears, custom trapezoidal timing belts, pulleys and centre-distance lines as native parametric sketches.',
 'capabilities':['commands@0.2','storage@0.1','forms@0.1','dialog@0.1'],
 'runtime':{'module':'sketched-gears-sc.wasm','data_format':1,
 'commands':['expr.evaluate','document.inspect','sketch.edit','sketch.arc.center_point','sketch.point','sketch.line','sketch.circle.center','sketch.dimension','sketch.pattern.circular','sketch.pattern.rectangular','sketch.inspect','sketch.solve','parameters.change','storage.get','storage.set'],
 'entries':entries,'limits':{'fuel':1000000000,'memory_mib':64,'deadline_ms':30000}}}
(ROOT/'sketched-gears-sc/plugin.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
print('Manifest bytes:',(ROOT/'sketched-gears-sc/plugin.json').stat().st_size)
