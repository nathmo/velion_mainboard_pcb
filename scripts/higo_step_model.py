"""Higo Z209BM..Z609BM panel connector (PCB tail version) as a coloured STEP.
Dimensions from the Higo drawings, scaled per sheet (see redline). Origin: connector
axis on the rear seating face; +Z toward the mating face; keyway on +Y.
Not dimensioned on the drawings (estimated): mating cavity depth, insert recess,
contact recess, latch tab width, O-ring section position."""
import math, sys, os
import cadquery as cq

OUT = sys.argv[1]
R3 = math.sqrt(3)
POS = {"a": (-R3, 1.0), "b": (R3, 1.0), "c": (R3, -1.0), "d": (0.0, -2.0), "e": (-R3, -1.0), "f": (0.0, 0.0)}
VARIANTS = {
    "Z209BM": ("ce", (0.80, 0.08, 0.08), "red"),
    "Z309BM": ("abd", (0.98, 0.80, 0.08), "yellow"),
    "Z409BM": ("abce", (0.10, 0.30, 0.80), "blue"),
    "Z509BM": ("abcde", (0.10, 0.58, 0.22), "green"),
    "Z609BM": ("abcdef", (0.50, 0.18, 0.65), "purple"),
}
GOLD = (0.86, 0.69, 0.27)
BLACK = (0.06, 0.06, 0.06)

# ---- key dimensions (mm) --------------------------------------------------
Z_SHOULDER = 0.60      # rear shoulder O6.80
Z_THREAD = 5.60        # M8 x 1.0, O8.00 / root O7.00
Z_FLANGE = 7.10        # 7.10 from rear face to body
Z_TAPER0 = 14.20       # body O10.40 ends (7.10 + 1.50 + 5.60)
Z_TAPER1 = 15.60       # O9.00 starts
Z_END = 21.10          # 7.10 + 14.00
RIBS = (17.75, 19.555)  # O9.50 ribs, 1.55 from end to rib 2 centre
TAIL_L = 3.20
TAIL_D = 1.00
CAV_D, STEP_D, INSERT_D = 8.09, 7.09, 5.95
Z_CAV = 17.10          # cavity floor (estimated)
Z_STEP = 17.60         # top of O7.09 step (estimated)
Z_INSERT = 20.60       # insert face, 0.5 below front (estimated)
HOLE_D = 0.80
Z_SOCKET_TOP = 19.80   # socket contact top, 0.8 below insert face (estimated)


def housing_profile():
    pts = [(0, 0), (3.40, 0), (3.40, Z_SHOULDER), (3.50, Z_SHOULDER)]
    z = Z_SHOULDER
    while z < Z_THREAD - 1e-6:
        pts += [(4.00, z + 0.45), (4.00, z + 0.55), (3.50, z + 1.0)]
        z += 1.0
    pts += [(4.30, Z_THREAD), (4.30, Z_FLANGE), (5.20, Z_FLANGE),
            (5.20, 8.55), (5.10, 8.55), (5.10, 8.65), (5.20, 8.65),
            (5.20, Z_TAPER0), (4.50, Z_TAPER1)]
    for zc in RIBS:
        for i in range(0, 13):
            t = math.pi * i / 12
            pts.append((4.50 + 0.25 * math.sin(t), zc - 0.25 * math.cos(t)))
    pts += [(4.50, Z_END), (CAV_D / 2, Z_END), (CAV_D / 2, Z_CAV), (STEP_D / 2, Z_CAV),
            (STEP_D / 2, Z_STEP), (INSERT_D / 2, Z_STEP), (INSERT_D / 2, Z_INSERT), (0, Z_INSERT)]
    # dedupe consecutive
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    return out


def make_housing(letters):
    prof = housing_profile()
    body = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
    # latch tab on top (+Y): 4.64 long, 0.2 proud
    tab = cq.Workplane("XY").box(2.8, 0.45, 13.72 - 9.08, centered=(True, False, False)).translate((0, 4.95, 9.08))
    body = body.union(tab)
    # small catch block underneath (-Y), "H" feature of the drawing
    blk = cq.Workplane("XY").box(1.6, 0.4, 12.60 - 10.27, centered=(True, False, False)).translate((0, -5.36, 10.27))
    body = body.union(blk)
    # keyway: 1.10 wide, round bottom tangent at 1.85 from the axis
    key = (cq.Workplane("XY").workplane(offset=Z_STEP)
           .center(0, 1.85 + 0.55 + 1.0).slot2D(2.0 + 1.1, 1.1, angle=90).extrude(Z_END - Z_STEP + 0.1))
    body = body.cut(key)
    # contact holes in the insert face
    for L in letters:
        x, y = POS[L]
        h = cq.Workplane("XY").workplane(offset=Z_SOCKET_TOP).center(x, y).circle(HOLE_D / 2).extrude(Z_INSERT - Z_SOCKET_TOP + 0.1)
        body = body.cut(h)
    return body


def make_contact(x, y):
    tail = (cq.Workplane("XY").workplane(offset=-TAIL_L).center(x, y).circle(TAIL_D / 2).extrude(TAIL_L + 0.6)
            .faces("<Z").edges().fillet(0.3))
    shank = cq.Workplane("XY").workplane(offset=0.6).center(x, y).circle(HOLE_D / 2).extrude(Z_SOCKET_TOP - 0.6)
    c = tail.union(shank)
    bore = cq.Workplane("XY").workplane(offset=Z_SOCKET_TOP - 1.2).center(x, y).circle(0.25).extrude(1.3)
    return c.cut(bore)


def make_oring():
    zc = (Z_THREAD + Z_FLANGE) / 2
    return cq.Workplane("XY").add(cq.Solid.makeTorus(5.05, 0.75, pnt=cq.Vector(0, 0, zc), dir=cq.Vector(0, 0, 1)))


def build(name):
    letters, col, cname = VARIANTS[name]
    housing = make_housing(letters)
    contacts = [make_contact(*POS[L]) for L in letters]
    for c in contacts:
        housing = housing.cut(c)
    assy = cq.Assembly(name=f"Higo_{name}")
    assy.add(housing, name="housing", color=cq.Color(*col))
    assy.add(make_oring(), name="o_ring", color=cq.Color(*BLACK))
    for L, c in zip(letters, contacts):
        assy.add(c, name=f"contact_{L}", color=cq.Color(*GOLD))
    fn = os.path.join(OUT, f"Higo_{name}.step")
    assy.save(fn, exportType="STEP")
    # also a single-colour-per-solid STL set for quick previews
    return fn, assy


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in VARIANTS:
        fn, assy = build(n)
        bb = assy.toCompound().BoundingBox()
        print(fn, "bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
