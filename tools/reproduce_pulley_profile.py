#!/usr/bin/env python3
"""Reproduce native profile warnings after ordinary tooth-count dimension edits.
Isolated CLI documents only; no plugin edit callback or repair command is used.
"""
import json
from pathlib import Path
from verify_host import run, plugin, command, contour, assert_volume, OUTPUT


def main():
    steps=[plugin('pulley',teeth=16),command('solid.extrude',profiles=[0],distance='3 mm',operation='new',name='Drive'),
           command('timeline.inspect',feature='Drive')]
    for count in (12,16,15,12):
        # Tooth carrier codec: diameter = 0.1 mm + 0.1 mm * count.
        steps += [command('parameters.change',changes={'d1':f'{0.1+0.1*count:.17g} mm'}),
                  command('document.inspect'),command('inspect.measure'),command('timeline.inspect',feature='Drive')]
    r=run('pulley-native-profile',steps)
    before=r[2]
    report={'host':'SolidCraft CLI 0.58.3','edit_method':'ordinary parameters.change, no Edit Object','checks':[]}
    for i,count in enumerate((12,16,15,12)):
        start=3+4*i
        extrude=next(f for f in r[start+1]['timeline'] if f['id']==before['id'])
        expected=contour('pulley',{'teeth':count})*3
        volume=assert_volume(r[start+2],expected)
        assert extrude['error'] is None
        assert r[start+3]['definition']==before['definition'], 'native edit retains old selector'
        report['checks'].append({'teeth':count,'same_feature':True,'error':extrude['error'],
            'warning':extrude['warning'],'closed_solid':True,'volume_mm3':volume,'expected_volume_mm3':expected})
    assert report['checks'][0]['warning']
    rr=run('pulley-native-profile-reopen',[command('document.inspect'),command('inspect.measure')],OUTPUT/'pulley-native-profile.sc',False)
    assert_volume(rr[1],contour('pulley',{'teeth':12})*3)
    assert any(f['warning'] for f in rr[0]['timeline'])
    report['warning_persists_after_reopen']=True
    # Explicit native reselect updates the same Extrude and clears the warning.
    repaired=run('pulley-native-reselect',[
        command('timeline.edit',feature='Drive',set={'profiles':[0]}),command('document.inspect'),command('inspect.measure')],OUTPUT/'pulley-native-profile.sc')
    assert all(f['warning'] is None and f['error'] is None for f in repaired[1]['timeline'])
    assert_volume(repaired[2],contour('pulley',{'teeth':12})*3)
    report['native_profile_reselect_clears_warning']=True
    path=Path(__file__).resolve().parents[1]/'test-output'/'pulley-native-profile-report.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({**report,'checks':[{k:v for k,v in c.items() if k!='warning'}|{'warning_present':bool(c['warning'])} for c in report['checks']]},indent=2))

if __name__=='__main__':main()
