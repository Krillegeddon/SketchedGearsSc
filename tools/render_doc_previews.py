"""Regenerate README illustrations from the frozen reference mathematics.

Run: python3 tools/render_doc_previews.py
These are mathematical diagrams, not SolidCraft screenshots.
"""

"""Generate the vector documentation preview from the actual tooth model."""

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reference.geometry import build_tooth


def render_gear():
    gear = build_tooth(24, 4/24, .015)
    pts = [gear.xy(p) for p in gear.points]
    def full(p):
        return (250+p[0]*92, 270-p[1]*92)
    def detail(p):
        return (750+(p[0]-1.4)*500, 245-(p[1]-1.4)*500)
    def poly(points, mapper):
        return " ".join(f"{x:.3f},{y:.3f}" for x, y in map(mapper, points))
    outline = []
    for i in range(24):
        c, s = math.cos(i*math.pi/12), math.sin(i*math.pi/12)
        outline.extend((x*c-y*s, x*s+y*c) for x, y in pts[:-1])
    wedge = [gear.xy(p) for p in gear.wedge]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="540" viewBox="0 0 1040 540">
<rect width="1040" height="540" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="30" y="36" font-size="22">SketchedGears — mathematical preview</text>
<text x="30" y="62" font-size="14">24 teeth · Pitch diameter 40 mm · Root fillet 0.15 mm · Pressure angle 20°</text>
<text x="155" y="510" font-size="16">Full circular pattern</text><text x="660" y="510" font-size="16">Master tooth (enlarged)</text></g>
<polygon points="{poly(outline, full)}" fill="#e2e8f0" stroke="#334155" stroke-width="1.2"/>
<circle cx="250" cy="270" r="184" fill="none" stroke="#d97706" stroke-dasharray="5 4"/>
<polyline points="{poly(pts, full)}" fill="none" stroke="#2563eb" stroke-width="3"/>
<g stroke="#d97706" stroke-dasharray="5 4" fill="none">
<polyline points="{poly([wedge[0], (0,0), wedge[1]], full)}"/>
</g><circle cx="250" cy="270" r="3" fill="#d97706"/>
<line x1="510" y1="100" x2="510" y2="470" stroke="#cbd5e1"/>
<polyline points="{poly(pts, detail)}" fill="none" stroke="#2563eb" stroke-width="2.2"/>
<g fill="#2563eb">{''.join(f'<circle cx="{detail(p)[0]:.3f}" cy="{detail(p)[1]:.3f}" r="2"/>' for p in pts)}</g>
<g font-family="sans-serif" font-size="13" fill="#475569"><text x="575" y="440">Normal geometry: sampled involute + root rounding</text>
<text x="575" y="462">Construction: pitch circle + sector boundaries</text></g>
</svg>'''
    target = Path(__file__).resolve().parents[1] / "docs" / "gear-preview.svg"
    target.write_text(svg, encoding="utf-8")
    print(target)



"""Draw the documented rack example from the actual rack contour."""

from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reference.rack_geometry import build_rack,rack_frame


def render_rack():
    rack = build_rack(6,.1,.4)
    frame = rack_frame((-.1,0),(2,0),(0,0),(.35,.4))
    pitch = rack.values[rack.name("linear_pitch")]
    seed = [rack.xy(p) for p in rack.points]
    contour = [(x+i*pitch,y) for i in range(6) for x,y in seed[:-1]]
    contour += [rack.xy(rack.back_points[-1]),rack.xy(rack.back_points[1]),rack.xy(rack.back_points[0])]
    def point(local):
        x,y = frame.world(local)
        return (95+450*x,305-450*y)
    def points(locals):
        return " ".join(f"{x:.3f},{y:.3f}" for x,y in map(point,locals))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="480" viewBox="0 0 1120 480">
<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#475569"/></marker></defs>
<rect width="1120" height="480" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="28" y="34" font-size="22">Sketched Rack — mathematical preview</text>
<text x="28" y="60" font-size="14">6 teeth · Module 1 mm · Pressure angle 20° · Sharp roots</text></g>
<polygon points="{points(contour)}" fill="#e2e8f0" stroke="#334155" stroke-width="1.5"/>
<line x1="35" y1="305" x2="1040" y2="305" stroke="#d97706" stroke-dasharray="7 5"/>
<polyline points="{points(seed)}" fill="none" stroke="#2563eb" stroke-width="3"/>
<circle cx="95" cy="305" r="5" fill="#2563eb"/>
<circle cx="252.5" cy="125" r="5" fill="#059669"/>
<g font-family="sans-serif" font-size="15"><text x="180" y="103" fill="#047857">Back Point (right + above)</text>
<text x="36" y="396" fill="#1d4ed8">Start Point: first flank crosses pitch line</text>
<text x="935" y="290" fill="#b45309">Pitch Line</text>
<text x="435" y="438" fill="#475569">Travel right</text><text x="975" y="368" fill="#475569">Teeth down</text></g>
<line x1="94" y1="381" x2="95" y2="314" stroke="#2563eb"/>
<line x1="545" y1="433" x2="660" y2="433" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
<line x1="1020" y1="315" x2="1020" y2="344" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
</svg>'''
    target = Path(__file__).resolve().parents[1]/"docs"/"rack-preview.svg"
    target.write_text(svg,encoding="utf-8")
    print(target)



"""Actual internal and external involute contours at nominal centre distance."""
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reference.internal_geometry import build_internal_gear
from reference.geometry import build_tooth


def internal_outline(gear,z,phase=0,offset=(0,0)):
    points = []
    for i in range(z):
        a = i*2*math.pi/z+phase-math.pi/4
        c,s = math.cos(a),math.sin(a)
        for p in gear.points[:-1]:
            x,y = gear.xy(p)
            points.append((offset[0]+x*c-y*s,offset[1]+x*s+y*c))
    return points


def render_internal():
    ring = build_internal_gear(64,.1,.015)
    spur = build_tooth(24,.1,.004)
    # Set one ideal involute flank of each gear through the pitch contact point.
    inner = internal_outline(ring,64,math.pi/(2*64))
    pinion = internal_outline(spur,24,-math.pi/(2*24),(2,0))
    def points(contour):
        return ' '.join(f'{430+x*100:.3f},{425-y*100:.3f}' for x,y in contour)
    outer = ring.values[ring.name('outer_radius')]*100
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="850" viewBox="0 0 860 850">
<rect width="860" height="850" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033"><text x="24" y="32" font-size="22">Sketched Internal Gear — mathematical preview</text>
<text x="24" y="57" font-size="14">64 / 24 teeth · Module 1 mm · Pressure angle 20° · Centre distance 20 mm</text></g>
<circle cx="430" cy="425" r="{outer}" fill="#cbd5e1" stroke="#334155" stroke-width="1.5"/>
<polygon points="{points(inner)}" fill="#f8fafc" stroke="#334155" stroke-width="1.3"/>
<polygon points="{points(pinion)}" fill="#bfdbfe" stroke="#1d4ed8" stroke-width="1.3"/>
<g fill="none" stroke="#d97706" stroke-dasharray="6 5"><circle cx="430" cy="425" r="320"/>
<circle cx="630" cy="425" r="120"/></g>
<g fill="#2563eb"><circle cx="430" cy="425" r="4"/><circle cx="630" cy="425" r="4"/></g>
<text x="24" y="824" font-family="sans-serif" font-size="14" fill="#475569">Involute flanks · Sampled roots and tips · Not a SolidCraft screenshot · Physical fit remains unverified</text>
</svg>'''
    target = Path(__file__).resolve().parents[1]/'docs'/'internal-gear-preview.svg'
    target.write_text(svg,encoding='utf-8')
    print(target)



"""Show actual timing belt and matching wheel contours, at different scales."""
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reference.belt_geometry import build_belt,build_timing_wheel


def outline(shape,z):
    points=[]
    for i in range(z):
        a=i*2*math.pi/z;c,s=math.cos(a),math.sin(a)
        for p in shape.points[:-1]:
            x,y=shape.xy(p);points.append((x*c-y*s,x*s+y*c))
    return points


def render_timing():
    belt=build_belt(64,.2,.2,.12)
    definitions=[(belt,64,275,300,32,'64T Timing Belt'),
                 (build_timing_wheel(12,.01,.2,.2,.12),12,690,265,80,'12T Timing Cogwheel'),
                 (build_timing_wheel(200,.01,.2,.2,.12),200,1055,300,9,'200T Timing Cogwheel')]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1310" height="620" viewBox="0 0 1310 620">',
         '<rect width="1310" height="620" fill="#f8fafc"/>',
         '<g font-family="sans-serif" fill="#172033"><text x="24" y="32" font-size="22">Matched timing family — mathematical preview</text>',
         '<text x="24" y="58" font-size="14">Pitch 6.283 mm · Thickness 2 mm · Tooth height 1.2 mm · Wheels: clearance 0.1 mm</text></g>']
    for shape,z,cx,cy,scale,label in definitions:
        if shape is belt:
            r=shape.values[shape.name('outer_radius')]*scale
            svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#cbd5e1" stroke="#334155"/>')
        points=' '.join(f'{cx+x*scale:.3f},{cy-y*scale:.3f}' for x,y in outline(shape,z))
        svg.append(f'<polygon points="{points}" fill="'+('#f8fafc' if shape is belt else '#bfdbfe')+'" stroke="#334155" stroke-width="1.3"/>')
        r=shape.values[shape.name('rp')]*scale
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#d97706" stroke-dasharray="6 5"/>')
        svg.append(f'<text x="{cx}" y="555" text-anchor="middle" font-family="sans-serif" font-size="17">{label}</text>')
    svg.append('<text x="24" y="598" font-family="sans-serif" font-size="14" fill="#475569">Different display scales · Orange: shared pitch-line convention · Physical TPU fit remains unverified</text></svg>')
    target=Path(__file__).resolve().parents[1]/'docs'/'timing-preview.svg'
    target.write_text('\n'.join(svg),encoding='utf-8');print(target)




def render_distance():
    from reference.distance_geometry import distance_from_inputs
    # Use millimetres consistently for this diagram.
    module = 5/math.pi
    centre = distance_from_inputs((module, 64, 12, 24)).centre
    scale = 4
    x1, cy = 120, 205
    x2 = x1 + centre * scale
    r1, r2 = module*6 * scale, module*12 * scale
    delta = (r2-r1)/(x2-x1)
    tangent = math.sqrt(1-delta*delta)
    ax, ay = x1-r1*delta, cy-r1*tangent
    bx, by = x2-r2*delta, cy-r2*tangent
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="430" viewBox="0 0 920 430">
<rect width="920" height="430" fill="#f8fafc"/>
<g font-family="sans-serif" fill="#172033">
<text x="24" y="32" font-size="22">Timing Distance Line — nominal pitch geometry</text>
<text x="24" y="58" font-size="14">Pitch 5 mm · Belt 64T · Pulleys 12T / 24T · Centre distance {centre:.6f} mm</text>
</g>
<path d="M {ax},{ay} L {bx},{by} A {r2},{r2} 0 1 1 {bx},{2*cy-by} L {ax},{2*cy-ay} A {r1},{r1} 0 0 1 {ax},{ay}" fill="none" stroke="#d97706" stroke-width="3"/>
<g fill="#dbeafe" fill-opacity="0.6" stroke="#2563eb" stroke-dasharray="6 5">
<circle cx="{x1}" cy="{cy}" r="{r1}"/><circle cx="{x2}" cy="{cy}" r="{r2}"/>
</g>
<line x1="{x1}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="#0f766e" stroke-width="3"/>
<g fill="#0f766e"><circle cx="{x1}" cy="{cy}" r="4"/><circle cx="{x2}" cy="{cy}" r="4"/></g>
<g font-family="sans-serif" font-size="15" fill="#172033">
<text x="{x1}" y="{cy+22}" text-anchor="middle">12T</text>
<text x="{x2}" y="{cy+22}" text-anchor="middle">24T</text>
<text x="{(x1+x2)/2}" y="{cy-15}" text-anchor="middle">Selected line: centre to centre</text>
<text x="24" y="370">Orange: belt pitch path · Blue: pulley pitch circles · Green: Distance Line</text>
<text x="24" y="399" font-size="14" fill="#475569">Mathematical diagram, not a SolidCraft screenshot · No stretch, idlers or pretension</text>
</g></svg>'''
    target = Path(__file__).resolve().parents[1] / 'docs' / 'distance-preview.svg'
    target.write_text(svg, encoding='utf-8')
    print(target)


if __name__ == '__main__':
    render_gear()
    render_rack()
    render_internal()
    render_timing()
    render_distance()
