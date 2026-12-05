#!/usr/bin/env python3
"""Check timing pitch creation and editing in temporary native host documents."""
import json
import math
from pathlib import Path
from verify_host import run, plugin, command
from reference.distance_geometry import distance_from_inputs


def main():
    report = []
    for kind, name in (('belt', 'Belt01'), ('pulley', 'Pulley01'), ('distance', 'Distance01')):
        replies = run('pitch-'+kind, [
            command('parameters.add', name='DrivePitch', expression='5 mm'),
            plugin(kind, pitch='DrivePitch'), plugin('objects'),
            plugin(kind, object_id=name, pitch='6 mm'), plugin('objects'),
            # Existing API callers can still explicitly edit module.
            plugin(kind, object_id=name, module='5 mm / PI'), plugin('objects'),
        ])
        for index, pitch in ((2, 5.), (4, 6.), (6, 5.)):
            obj = replies[index]['result'][name]
            geom = obj['geometry']
            if kind == 'distance':
                expected = distance_from_inputs((pitch/math.pi,64,12,24)).centre
                assert math.isclose(geom['centre_distance_mm'], expected, rel_tol=1e-10)
            else:
                teeth = 64 if kind=='belt' else 12
                assert math.isclose(geom['pitch_diameter_mm'], pitch*teeth/math.pi, rel_tol=1e-10)
        # Ensure source linkage survives creation; no numerical snapshot replaces it.
        assert replies[2]['result'][name]['params']['pitch'] == 'DrivePitch'
        report.append({'kind':kind, 'create_pitch':5, 'edit_pitch':6, 'legacy_module_edit':True, 'passed':True})
    path=Path(__file__).resolve().parents[1]/'test-output'/'pitch-report.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
