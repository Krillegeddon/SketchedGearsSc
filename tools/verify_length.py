#!/usr/bin/env python3
"""Verify native length dimensions against the frozen Fusion formula."""
import json
import math
from pathlib import Path
from verify_host import run, plugin, command, OUTPUT
from reference.length_geometry import centre_distance

LINE = [{'type': 'external_sketch_curve', 'sketch': 1, 'id': 'drive'}]
def setup():
    return [command('sketch.create', plane='XY'),
            command('sketch.line', points=[[10,20],[50,50]], ids=['drive'], construction=True),
            command('sketch.constraint.fix', entity='drive.start')]
def length(inspect):
    c=next(c for c in inspect['curves'] if c['id']=='drive')
    return math.dist(c['start_at'],c['end_at'])
def check(inspect, values):
    expected=centre_distance(values)
    assert math.isclose(length(inspect),expected,abs_tol=1e-7), (length(inspect),expected)
    assert len(inspect['curves'])==1 and len(inspect['points'])==3
    assert inspect['curves'][0]['construction'] is True
    assert inspect['curves'][0]['start_at']==[10.,20.]
    assert len([c for c in inspect['constraints'] if c.get('param')])==1
    assert inspect['status']=='solved'

def main():
    report=[]
    r=run('length-native',setup()+[
        command('parameters.add',name='DrivePitch',expression='5 mm'),
        command('parameters.add',name='Slack',expression='-0.5 mm'),
        plugin('length',line=LINE,pitch='DrivePitch',adjustment='Slack'),
        command('sketch.inspect'),plugin('objects'),
        command('parameters.change',changes={'DrivePitch':'6 mm','Slack':'0.5 mm'}),
        command('sketch.inspect'),
        plugin('length',line=LINE,pitch='DrivePitch',adjustment='-1 mm'),
        command('sketch.inspect'),
    ])
    check(r[6],(5.,64,12,24,-.5));check(r[9],(6.,64,12,24,.5));check(r[11],(6.,64,12,24,-1.))
    assert r[5]['result']['dimension']==r[10]['result']['dimension']
    assert r[10]['result']['reused'] is True
    assert not r[7]['result']
    reopened=run('length-reopen',[command('sketch.inspect',sketch=1)],OUTPUT/'length-native.sc',False)
    check(reopened[0],(6.,64,12,24,-1.))
    report.append({'test':'one dimension, signed adjustment, shared expressions, reuse, no metadata, save/reopen','passed':True})
    for entities in (['drive'],['drive.end','drive.start']):
        r=run('length-existing-'+str(len(entities)),setup()+[
            command('sketch.dimension',entities=entities,type='length' if len(entities)==1 else 'distance',value='50 mm'),
            plugin('length',line=LINE),command('sketch.inspect')])
        assert r[4]['result']['reused'] is True
        check(r[5],(5.,64,12,24,0))
    report.append({'test':'reuse ordinary line and reversed endpoint dimensions','passed':True})
    r=run('length-finished',setup()+[command('sketch.finish'),plugin('length',line=LINE),command('sketch.inspect')])
    check(r[5],(5.,64,12,24,0))
    report.append({'test':'finished sketch reopens with original geometry','passed':True})
    r=run('length-counts',setup()+[plugin('length',line=LINE,belt_teeth='1000',wheel_one_teeth='4',wheel_two_teeth='4'),command('sketch.inspect')])
    check(r[4],(5.,1000,4,4,0))
    report.append({'test':'positive integer counts beyond profile-generation limits','passed':True})
    path=Path(__file__).resolve().parents[1]/'test-output'/'length-report-0.1.8.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
