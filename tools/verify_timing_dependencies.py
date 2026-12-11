#!/usr/bin/env python3
"""Check real native geometry after shared-parameter edits, with a free centre.

Native parameter edits and free-centre checks use no plugin callback or repair
solve. Every tooth curve is compared with an independent analytic reference.
The 511-to-512 boundary is checked separately with a constrained centre.
Only isolated CLI documents are changed.
"""
import json
import math
from verify_host import run, plugin, command, ref, OUTPUT, assert_volume
from reference.timing_arc_geometry import profile


def check(sketch, kind, count, pitch=5., thickness=3., fixed=False):
    points = {p['id']: p for p in sketch['points']}
    centre = points['hub']['at']
    assert not points['hub']['fixed'] or fixed
    assert sketch['status'] == 'solved', sketch['status']
    assert sketch['dof'] == (0 if fixed else 2), sketch['dof']
    expected, inside_area, material_area = profile(kind,count,pitch,thickness)
    hits = [0]*4
    maximum_error = 0.
    step = 2*math.pi/count
    curves = [c for c in sketch['curves'] if c['type'] in ('line','arc') and not c['construction']]
    assert len(curves) == 4*count, len(curves)
    assert sum(c['type']=='arc' for c in curves) == 2*count
    assert sum(c['type']=='line' for c in curves) == 2*count
    assert sum(c['type']=='line' and c['construction'] for c in sketch['curves']) == 6
    for curve in curves:
        a,b = [[p[i]-centre[i] for i in (0,1)] for p in (curve['start_at'],curve['end_at'])]
        sector = round((math.atan2(a[1],a[0])-math.pi/4)/step)
        candidates = []
        for k in (sector-1,sector,sector+1):
            co,si = math.cos(-k*step),math.sin(-k*step)
            aa,bb = [[co*x-si*y,si*x+co*y] for x,y in (a,b)]
            for i,(typ,x,y,radius) in enumerate(expected):
                if typ != curve['type']: continue
                error = min(max(math.dist(aa,x),math.dist(bb,y)),max(math.dist(aa,y),math.dist(bb,x)))
                if typ=='arc':
                    error = max(error,math.dist(curve['center_at'],centre),abs(curve['radius']-radius))
                candidates.append((error,i))
        error,i = min(candidates)
        assert error < 2e-5, (kind,count,curve['id'],error)
        hits[i] += 1
        maximum_error = max(maximum_error,error)
    assert hits == [count]*4, hits
    assert len(sketch['profiles']) == (2 if kind=='belt' else 1)
    areas = sorted(p['area_mm2'] for p in sketch['profiles'])
    expected_areas = sorted([inside_area,material_area] if kind=='belt' else [material_area])
    for actual,expected_area in zip(areas,expected_areas):
        assert math.isclose(actual,expected_area,rel_tol=2e-7,abs_tol=2e-5), (actual,expected_area)
    return dict(kind=kind, teeth=count, pitch_mm=pitch, thickness_mm=thickness,
                fixed_centre=fixed, dof=sketch['dof'], curves_checked=len(curves),
                maximum_endpoint_error_mm=maximum_error, sketch_points=len(sketch["points"]), passed=True)


def main():
    report = []
    for kind in ('belt', 'pulley'):
        steps = [command('sketch.create', plane='XY', name='TimingDependencies'),
                 command('sketch.point', id='hub', point=[45, 170]),
                 command('parameters.add', name='Teeth', expression='60', unit=''),
                 command('parameters.add', name='Pitch', expression='5 mm'),
                 command('parameters.add', name='Backing', expression='3 mm'),
                 plugin(kind, center=[ref('point', 'hub')], teeth='Teeth', pitch='Pitch', thickness='Backing')]
        checks = []
        for count in (60, 100, 101, 99, 8, 100, 60):
            steps += [command('parameters.change', name='Teeth', expression=str(count)), command('sketch.inspect')]
            checks.append((len(steps)-1, count, 5., 3.))
        steps += [command('parameters.change', changes={'Pitch':'6 mm', 'Backing':'2 mm'}), command('sketch.inspect')]
        checks.append((len(steps)-1, 60, 6., 2.))
        steps += [command('sketch.move_point', point='hub', to=[-25, 30]), command('sketch.inspect')]
        checks.append((len(steps)-1, 60, 6., 2.))
        replies = run('timing-dependencies-'+kind, steps)
        for index, count, pitch, thickness in checks:
            report.append(check(replies[index], kind, count, pitch, thickness))
        assert math.dist(next(p['at'] for p in replies[-1]['points'] if p['id']=='hub'), [-25,30]) < 2e-5
        reopened = run('timing-dependencies-'+kind+'-reopen', [command('sketch.inspect', sketch=1)],
                       OUTPUT / ('timing-dependencies-'+kind+'.sc'), save=False)
        report.append(check(reopened[0], kind, 60, 6., 2.))
        # Very large free patterns already exceed the host's connected-solver
        # group limit. Exercise the 512-count boundary with a constrained centre.
        large = run('timing-dependencies-'+kind+'-512', [
            command('sketch.create', plane='XY'),
            command('sketch.point', id='hub', point=[45, 170]),
            command('sketch.constraint.fix', entity='hub'),
            command('parameters.add', name='Teeth', expression='511', unit=''),
            plugin(kind, center=[ref('point','hub')], teeth='Teeth', thickness='3 mm'),
            command('parameters.change', name='Teeth', expression='512'),
            command('sketch.inspect')])
        report.append(check(large[-1], kind, 512, fixed=True))
        solid = run('timing-dependencies-'+kind+'-solid', [
            command('sketch.create', plane='XY'),
            command('sketch.point', id='hub', point=[45, 170]),
            command('parameters.add', name='Teeth', expression='60', unit=''),
            plugin(kind, center=[ref('point','hub')], teeth='Teeth', thickness='3 mm'),
            command('parameters.change', name='Teeth', expression='70'),
            command('solid.extrude', profiles=[1 if kind=='belt' else 0], distance='3 mm', operation='new'),
            command('inspect.measure')])
        volume = assert_volume(solid[-1], 3*profile(kind,70)[2])
        report.append(dict(kind=kind, test='extrude contour after native edit', volume_mm3=volume, passed=True))
    path = OUTPUT / 'timing-dependencies-report.json'
    path.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
