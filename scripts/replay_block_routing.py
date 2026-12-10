"""Replay the internal routing of each logical block from a snapshot board onto the
re-placed board, following each block wherever it was moved or rotated.

Run with KiCad's Python (it needs pcbnew):

    "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/replay_block_routing.py \
        SNAPSHOT.kicad_pcb TARGET.kicad_pcb OUT.kicad_pcb [options]

    SNAPSHOT  board that holds the routing (branch routingScratch:
              git show routingScratch:MainBoard.kicad_pcb > snap.kicad_pcb)
    TARGET    board with the blocks in their new places (MainBoard.kicad_pcb)
    OUT       where to write the result (may equal TARGET; close the board in KiCad first)

Options:
    --blocks FILE   block table (default docs/block-routing/blocks.json)
    --only A,B      replay only the named blocks (names as in blocks.json / the KiCad groups)
    --skip A,B      replay everything except these blocks
    --margin MM     how far outside the block's footprints a track, via or pour may reach (default 1.0)
    --planes        also copy the board-level plane zones (GND, +3.3V, +12V, BAT+/BAT-, ...) unchanged;
                    re-draw their outlines afterwards for the new board shape
    --fill          refill all zones before saving
    --dry-run       report only, write nothing
    --max-stub MM   leave out copper touching one pad only that reaches farther than MM from it
    --report FILE   per-block statistics as JSON (track length per layer/width, vias, pours, nets)

What gets copied for a block: every track, arc, via and copper pour of the snapshot that
  * lies inside the block (its footprints' bounding boxes + margin),
  * is on a net of one of the block's pads, and
  * belongs to a connected piece of copper that touches a pad of the block and no pad of
    any other part.
So escapes, decoupling vias and local pours come back; trunks between blocks do not.

A block moves as one rigid body: the transform is taken from its anchor footprint (the
one with most pads). A footprint the user moved on its own inside the block is reported
as "moved separately" and the copper touching it is left out.

A block may take its routing from another block ("template" + "refmap" in blocks.json):
Heater CH4 output is replayed from CH1, with nets mapped pad by pad ("zonemap" renames
the copied pours, HT1_* -> HT4_*).
"""
import argparse, json, math, os, sys, collections
import pcbnew

ap = argparse.ArgumentParser()
ap.add_argument("snapshot"); ap.add_argument("target"); ap.add_argument("out")
ap.add_argument("--blocks", default=os.path.join(os.path.dirname(__file__), "..", "docs", "block-routing", "blocks.json"))
ap.add_argument("--only"); ap.add_argument("--skip")
ap.add_argument("--margin", type=float, default=1.0)
ap.add_argument("--planes", action="store_true"); ap.add_argument("--fill", action="store_true")
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--max-stub", type=float, help="leave out copper that touches a single pad and reaches farther than this many mm from it "
                "(old escapes toward trunks that no longer exist); plane vias and short fan-outs stay")
ap.add_argument("--report", help="write per-block statistics (layers, widths, vias, pours) as JSON")
a = ap.parse_args()

import re
S = pcbnew.LoadBoard(a.snapshot)
T = pcbnew.LoadBoard(a.target)
if S is None or T is None:
    sys.exit("could not load the boards (the file names must end in .kicad_pcb)")
BL = json.load(open(a.blocks))["blocks"]
byname = {b["name"]: b for b in BL}
only = set(a.only.split(",")) if a.only else None
skip = set(a.skip.split(",")) if a.skip else set()
for n in (only or set()) | skip:
    if n not in byname:
        sys.exit(f"unknown block {n!r}")

SF = {f.GetReference(): f for f in S.GetFootprints()}
TF = {f.GetReference(): f for f in T.GetFootprints()}
TOL = pcbnew.FromMM(0.02)
MARGIN = pcbnew.FromMM(a.margin)
keep = []                                       # keep SWIG wrappers alive


def key(p):
    return (int(round(p.x / 1000.0)), int(round(p.y / 1000.0)))   # 1 um grid


def rot(x, y, deg):
    """KiCad screen rotation (y down, positive = counter-clockwise on screen)."""
    r = math.radians(deg)
    return x * math.cos(r) + y * math.sin(r), -x * math.sin(r) + y * math.cos(r)


def xform(sa, ta):
    """transform mapping the snapshot anchor footprint onto the target anchor"""
    d = ta.GetOrientationDegrees() - sa.GetOrientationDegrees()
    sp, tp = sa.GetPosition(), ta.GetPosition()

    def f(p):
        x, y = rot(p.x - sp.x, p.y - sp.y, d)
        return pcbnew.VECTOR2I(int(round(x + tp.x)), int(round(y + tp.y)))
    return d, sp, tp, f


# snapshot copper, indexed
S_items = [t for t in S.GetTracks()]
S_zones = [z for z in S.Zones() if not z.GetIsRuleArea()]
S_pads_by_net = collections.defaultdict(list)
for f in S.GetFootprints():
    for p in f.Pads():
        S_pads_by_net[p.GetNetCode()].append(p)


def boxes(refs, fps):
    out = []
    for r in refs:
        bb = fps[r].GetBoundingBox(False)
        out.append((bb.GetLeft() - MARGIN, bb.GetTop() - MARGIN, bb.GetRight() + MARGIN, bb.GetBottom() + MARGIN))
    return out


def inside(p, bx):
    return any(x0 <= p.x <= x1 and y0 <= p.y <= y1 for x0, y0, x1, y1 in bx)


def item_points(it):
    if it.GetClass() == "PCB_VIA":
        return [it.GetPosition()]
    return [it.GetStart(), it.GetEnd()]


def pad_hits(it, pts):
    """pads (snapshot) touched by a track/via end"""
    hits = []
    for p in S_pads_by_net[it.GetNetCode()]:
        for q in pts:
            if it.GetClass() == "PCB_VIA":
                ok = any(p.IsOnLayer(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu))
            else:
                ok = p.IsOnLayer(it.GetLayer())
            if ok and p.HitTest(q):
                hits.append(p)
                break
    return hits


def zone_pad_hits(z):
    hits = []
    for p in S_pads_by_net[z.GetNetCode()]:
        if any(p.IsOnLayer(l) for l in z.GetLayerSet().Seq()) and z.Outline().Contains(p.GetPosition()):
            hits.append(p)
    return hits


used_zone_ids = set()
copied_ids = set()
report = []
STATS = {}
copied_total = 0
for b in BL:
    name = b["name"]
    if (only and name not in only) or name in skip:
        continue
    src_block = byname[b["template"]] if b.get("template") else b
    src_refs = src_block["refs"]
    if b.get("template"):
        pat, rep = b["refmap"]
        rmap = {r: re.sub(pat, rep, r) for r in src_refs}
    else:
        rmap = {r: r for r in src_refs}
    missing = [r for r in src_refs if r not in SF] + [rmap[r] for r in src_refs if rmap[r] not in TF]
    if missing:
        report.append(f"{name}: skipped, footprints missing {missing}")
        continue
    def misfits(anchor, pool):
        """footprints of pool that did not move with this anchor, and the transform"""
        sa, ta = SF[anchor], TF[rmap[anchor]]
        tr = xform(sa, ta)
        out = set()
        for r in pool:
            sfp, tfp = SF[r], TF[rmap[r]]
            if sfp.IsFlipped() != tfp.IsFlipped() or sa.IsFlipped() != ta.IsFlipped():
                out.add(r); continue
            tpads = collections.defaultdict(list)
            for p in tfp.Pads():
                tpads[p.GetNumber()].append(p.GetPosition())
            for p in sfp.Pads():
                q = tr[3](p.GetPosition())
                if not any(abs(q.x - t.x) <= TOL and abs(q.y - t.y) <= TOL for t in tpads.get(p.GetNumber(), [])):
                    out.add(r); break
        return out, tr

    def clusters():
        """split the block into rigid clusters: footprints that moved together. The
        largest cluster first; each remaining part forms its own cluster(s)."""
        pool = set(src_refs)
        while pool:
            best = None
            for r in sorted(pool):
                bad, tr = misfits(r, pool)
                score = (len(pool) - len(bad), len(SF[r].Pads()), r)
                if best is None or score > best[0]:
                    best = (score, r, bad, tr)
            _, anchor, bad, tr = best
            if pool != set(src_refs) and len(pool) - len(bad) < 2:
                return          # a part moved alone: its old stubs would point nowhere
            yield anchor, set(pool) - bad, tr
            pool = bad
    # net map snapshot -> target through the pads
    nmap, conflict = {}, set()
    for r in src_refs:
        tp_by_num = collections.defaultdict(set)
        for p in TF[rmap[r]].Pads():
            tp_by_num[p.GetNumber()].add(p.GetNetname())
        for p in SF[r].Pads():
            for tn in tp_by_num.get(p.GetNumber(), ()):
                sn = p.GetNetname()
                if nmap.get(sn, tn) != tn:
                    conflict.add(sn)
                nmap[sn] = tn
    bx = boxes(src_refs, SF)
    block_nets = {p.GetNetCode() for r in src_refs for p in SF[r].Pads() if p.GetNetCode() > 0}
    blk_fp_ids = {SF[r].m_Uuid.AsString(): r for r in src_refs}
    cand = [it for it in S_items if it.GetNetCode() in block_nets and all(inside(q, bx) for q in item_points(it))]
    zc = [z for z in S_zones if z.GetNetCode() in block_nets
          and all(inside(z.Outline().CVertex(i), bx) for i in range(z.Outline().TotalVertices()))]
    # union-find over candidate items and zones
    n = len(cand) + len(zc)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i

    def join(i, j):
        i, j = find(i), find(j)
        if i != j:
            par[i] = j
    ends = collections.defaultdict(list)
    for i, it in enumerate(cand):
        for q in item_points(it):
            ends[(it.GetNetCode(), key(q))].append(i)
    for lst in ends.values():
        for x in range(len(lst)):
            for y in range(x + 1, len(lst)):
                ci, cj = cand[lst[x]], cand[lst[y]]
                if ci.GetClass() == "PCB_VIA" or cj.GetClass() == "PCB_VIA" or ci.GetLayer() == cj.GetLayer():
                    join(lst[x], lst[y])
    for zi, z in enumerate(zc):
        for i, it in enumerate(cand):
            if it.GetNetCode() != z.GetNetCode():
                continue
            lays = z.GetLayerSet()
            for q in item_points(it):
                if (it.GetClass() == "PCB_VIA" or lays.Contains(it.GetLayer())) and z.Outline().Contains(q):
                    join(i, len(cand) + zi); break
    touch = collections.defaultdict(list)
    for i, it in enumerate(cand):
        touch[find(i)] += pad_hits(it, item_points(it))
    for zi, z in enumerate(zc):
        touch[find(len(cand) + zi)] += zone_pad_hits(z)
    comps = collections.defaultdict(list)
    for i in range(n):
        comps[find(i)].append(i)
    # copper of the snapshot that already shorts two nets is not replayed
    shorting = set()
    others = [p for r in src_refs for p in SF[r].Pads()] + cand
    grid = collections.defaultdict(list)
    G = pcbnew.FromMM(2)
    for o in others:
        bb = o.GetBoundingBox()
        for gx in range(bb.GetLeft() // G, bb.GetRight() // G + 1):
            for gy in range(bb.GetTop() // G, bb.GetBottom() // G + 1):
                grid[(gx, gy)].append(o)
    for i, it in enumerate(cand):
        bb = it.GetBoundingBox()
        near = {id(o): o for gx in range(bb.GetLeft() // G, bb.GetRight() // G + 1)
                for gy in range(bb.GetTop() // G, bb.GetBottom() // G + 1) for o in grid[(gx, gy)]}
        for o in near.values():
            if o.GetNetCode() == it.GetNetCode() or o.GetNetCode() <= 0 or not o.GetBoundingBox().Intersects(bb):
                continue
            via_i, via_o = it.GetClass() == "PCB_VIA", o.GetClass() == "PCB_VIA"
            if via_i:
                lays = [l for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu) if o.IsOnLayer(l)]
            else:
                lays = [it.GetLayer()] if o.IsOnLayer(it.GetLayer()) else []
            if any(it.GetEffectiveShape(l).Collide(o.GetEffectiveShape(l), 0) for l in lays):
                shorting.add(find(i)); break
    n_ok = n_skip_bad = n_skip_ext = n_skip_none = n_skip_net = n_skip_short = n_skip_stub = 0
    sub = []
    out_items = []
    st = None
    for ci, (anchor, members_fp, (d, sp, tp, f)) in enumerate(clusters()):
        o = f(pcbnew.VECTOR2I(0, 0))
        mv = (round(d % 360, 3), o.x // 1000, o.y // 1000)      # same item, same rigid placement = duplicate
        if ci == 0:
            d0 = d
            st = STATS[name] = dict(tracks=collections.Counter(), vias=collections.Counter(), pours=[], nets=set(),
                                    source=b.get("template", name), anchor=anchor, rotation=d, clusters=[])
        st["clusters"].append(dict(anchor=rmap[anchor], parts=sorted(rmap[r] for r in members_fp), rotation=d))
        n_here = 0
        for root, members in comps.items():
            pads = touch[root]
            owners = {p.GetParentFootprint().m_Uuid.AsString() for p in pads}
            if ci == 0:
                if not pads:
                    n_skip_none += len(members); continue
                if root in shorting:
                    n_skip_short += len(members); continue
                if any(o_ not in blk_fp_ids for o_ in owners):
                    n_skip_ext += len(members); continue
            if not pads or root in shorting or any(o_ not in blk_fp_ids for o_ in owners):
                continue
            if not all(blk_fp_ids[o_] in members_fp for o_ in owners):
                continue
            if a.max_stub is not None and len({id(p) for p in pads}) == 1:
                pc = pads[0].GetPosition()
                lim = pcbnew.FromMM(a.max_stub)
                far = False
                for i in members:
                    it = cand[i] if i < len(cand) else zc[i - len(cand)]
                    pts = item_points(it) if i < len(cand) else [it.Outline().CVertex(k) for k in range(it.Outline().TotalVertices())]
                    if any(math.hypot(q.x - pc.x, q.y - pc.y) > lim for q in pts):
                        far = True; break
                if far:
                    if ci == 0:
                        n_skip_stub += len(members)
                    continue
            members = [i for i in members if ((cand[i] if i < len(cand) else zc[i - len(cand)]).m_Uuid.AsString(), mv) not in copied_ids]
            if not members:
                continue
            sn = (cand[members[0]] if members[0] < len(cand) else zc[members[0] - len(cand)]).GetNetname()
            if sn not in nmap or sn in conflict:
                n_skip_net += len(members); continue
            for i in members:
                out_items.append((cand[i] if i < len(cand) else zc[i - len(cand)], nmap[sn], d, sp, tp, mv))
            n_here += len(members)
        n_ok += n_here
        if ci:
            sub.append(f"{'+'.join(sorted(rmap[r] for r in members_fp))} {n_here}" + (f" ({d:+.0f} deg)" if d else ""))
    # copper joining parts of different clusters cannot be replayed
    placed = {id(x[0]) for x in out_items}
    for root, members in comps.items():
        pads = touch[root]
        owners = {p.GetParentFootprint().m_Uuid.AsString() for p in pads}
        if pads and root not in shorting and all(o_ in blk_fp_ids for o_ in owners):
            if not any(id(cand[i] if i < len(cand) else zc[i - len(cand)]) in placed for i in members):
                if not all(((cand[i] if i < len(cand) else zc[i - len(cand)]).m_Uuid.AsString()) in {u for u, _ in copied_ids} for i in members):
                    n_skip_bad += len(members)
    d = d0
    bad = set(src_refs) - set(st["clusters"][0]["parts"]) if not b.get("template") else {r for r in src_refs if rmap[r] not in st["clusters"][0]["parts"]}
    st["left_out"] = sorted(rmap[r] for r in bad)
    for it, tn, d_, sp_, tp_, mv_ in out_items:
        lay = S.GetLayerName(it.GetLayer()) if it.GetClass() != "ZONE" else ""
        if it.GetClass() == "PCB_VIA":
            st["vias"][f"{pcbnew.ToMM(it.GetWidth(pcbnew.F_Cu)):.2f}/{pcbnew.ToMM(it.GetDrillValue()):.2f}"] += 1
        elif it.GetClass() == "ZONE":
            st["pours"].append(f"{it.GetZoneName() or '(unnamed)'} {it.GetNetname().split('/')[-1]} "
                               f"{','.join(S.GetLayerName(l) for l in it.GetLayerSet().Seq())}")
        else:
            st["tracks"][f"{lay} {pcbnew.ToMM(it.GetWidth()):.2f}"] += pcbnew.ToMM(it.GetLength())
        st["nets"].add(it.GetNetname())
        copied_ids.add((it.m_Uuid.AsString(), mv_))
        if it.GetClass() == "ZONE":
            used_zone_ids.add(it.m_Uuid.AsString())
        if a.dry_run:
            continue
        c = it.Duplicate()
        c = c.Cast() if hasattr(c, "Cast") else c
        keep.append(c)
        if d_:
            c.Rotate(sp_, pcbnew.EDA_ANGLE(d_, pcbnew.DEGREES_T))
        c.Move(pcbnew.VECTOR2I(tp_.x - sp_.x, tp_.y - sp_.y))
        net = T.FindNet(tn)
        if net is None:
            continue
        c.SetNet(net)
        if it.GetClass() == "ZONE" and b.get("zonemap"):
            c.SetZoneName(re.sub(b["zonemap"][0], b["zonemap"][1], it.GetZoneName()))
        T.Add(c)
    copied_total += n_ok
    msg = f"{name}: copied {n_ok}"
    if b.get("template"):
        msg += f" (from {b['template']})"
    if d:
        msg += f", rotated {d:+.0f} deg"
    extra = []
    if bad:
        extra.append(f"moved separately: {' '.join(sorted(rmap[r] for r in bad))}"
                     + (f" -> replayed as sub-groups: {', '.join(sub)}" if sub else "")
                     + (f"; {n_skip_bad} items joining sub-groups left out" if n_skip_bad else ""))
    if n_skip_ext:
        extra.append(f"{n_skip_ext} items run to other blocks")
    if n_skip_net:
        extra.append(f"{n_skip_net} items with unmappable nets")
    if n_skip_stub:
        extra.append(f"{n_skip_stub} items of long stubs left out")
    if n_skip_short:
        extra.append(f"{n_skip_short} items left out because they short another net in the snapshot")
    report.append(msg + ("; " + "; ".join(extra) if extra else ""))

if a.planes:
    np_ = 0
    for z in S_zones:
        if z.m_Uuid.AsString() in used_zone_ids:
            continue
        bb = z.GetBoundingBox()
        if a.dry_run:
            np_ += 1; continue
        net = T.FindNet(z.GetNetname())
        c = z.Duplicate()
        c = c.Cast() if hasattr(c, "Cast") else c
        keep.append(c)
        if net is not None:
            c.SetNet(net)
        T.Add(c); np_ += 1
    report.append(f"planes: copied {np_} board-level zones unchanged")

print("\n".join(report))
if a.report:
    for st in STATS.values():
        st["tracks"] = {k: round(v, 2) for k, v in sorted(st["tracks"].items())}
        st["vias"] = dict(st["vias"]); st["nets"] = sorted(st["nets"])
    json.dump(STATS, open(a.report, "w"), indent=1)
print(f"total {copied_total} items")
if not a.dry_run:
    if a.fill:
        pcbnew.ZONE_FILLER(T).Fill(T.Zones())
    T.Save(a.out)
    print("saved", a.out)
