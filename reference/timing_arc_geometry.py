"""Independent numeric oracle for the approved four-curve timing profile.

Lengths are mm. This intentionally replaces the sampled bent flanks with
straight chords; the land and tooth/groove-floor are exact concentric arcs.
"""
import math


def profile(kind, teeth, pitch=5., thickness=3., height=1.2, clearance=.1):
    rp = teeth * pitch / (2 * math.pi)
    relief = clearance if kind == 'pulley' else 0.
    root = rp - thickness/2 - relief
    tip = root - height
    half_root = .53*pitch/2 + relief
    half_tip = (.53*pitch - 2*height*math.tan(math.radians(20)))/2 + relief
    step = 2*math.pi/teeth
    angles = [math.pi/4-half_root/rp, math.pi/4-half_tip/rp,
              math.pi/4+half_tip/rp, math.pi/4+half_root/rp,
              math.pi/4+step-half_root/rp]
    radii = [root, tip, tip, root, root]
    points = [[r*math.cos(a),r*math.sin(a)] for r,a in zip(radii,angles)]
    curves = [('line',points[0],points[1],None),
              ('arc',points[1],points[2],tip),
              ('line',points[2],points[3],None),
              ('arc',points[3],points[4],root)]
    cross = lambda a,b: a[0]*b[1]-a[1]*b[0]
    inside_area = teeth/2*(cross(points[0],points[1]) +
                          tip**2*(angles[2]-angles[1]) +
                          cross(points[2],points[3]) +
                          root**2*(angles[4]-angles[3]))
    material_area = math.pi*(rp+thickness/2)**2-inside_area if kind=='belt' else inside_area
    return curves, inside_area, material_area
