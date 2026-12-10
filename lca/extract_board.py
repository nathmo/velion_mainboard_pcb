"""Read MainBoard.kicad_pcb (read-only) and dump board + footprint data to JSON."""
import json, sys
import pcbnew

pcb_path, out_path = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(pcb_path)
nm = 1e-6  # nm -> mm

# board outline
bbox = b.GetBoardEdgesBoundingBox()
outline_area = None
try:
    poly = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(poly, True)
    outline_area = poly.Area() * nm * nm
except Exception as e:
    print("outline err", e)

cu_layers = b.GetCopperLayerCount()
thick = b.GetDesignSettings().GetBoardThickness() * nm

# copper fill area per layer (zones) for info
zone_area = {}
for z in b.Zones():
    for lid in z.GetLayerSet().Seq():
        name = b.GetLayerName(lid)
        try:
            fp = z.GetFilledPolysList(lid)
            a = fp.Area() * nm * nm
        except Exception:
            a = 0
        zone_area[name] = zone_area.get(name, 0) + a

parts = []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    fields = {f.GetName(): f.GetText() for f in fp.GetFields()}
    # courtyard area (body proxy)
    cy = None
    for side in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            c = fp.GetCourtyard(side)
            if c.OutlineCount() > 0:
                cy = c.Area() * nm * nm
                break
        except Exception:
            pass
    fbb = fp.GetBoundingBox(False)
    # pads bounding box (component footprint on board)
    pads = list(fp.Pads())
    pad_area = sum((p.GetBoundingBox().GetWidth() * nm) * (p.GetBoundingBox().GetHeight() * nm) for p in pads)
    th = sum(1 for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)
    parts.append(dict(
        ref=ref, value=fp.GetValue(), fpid=fp.GetFPIDAsString(),
        side="B" if fp.IsFlipped() else "F",
        dnp=bool(fp.IsDNP()), exclude_bom=bool(fp.IsExcludedFromBOM()),
        board_only=bool(fp.IsBoardOnly()) if hasattr(fp, "IsBoardOnly") else False,
        courtyard_mm2=cy,
        bbox_mm2=(fbb.GetWidth() * nm) * (fbb.GetHeight() * nm),
        n_pads=len(pads), n_tht=th, pad_mm2=pad_area,
        fields={k: v for k, v in fields.items() if k not in ("Reference", "Value", "Footprint")},
    ))

out = dict(
    bbox_w=bbox.GetWidth() * nm, bbox_h=bbox.GetHeight() * nm,
    outline_mm2=outline_area, cu_layers=cu_layers, thickness_mm=thick,
    zone_area_mm2=zone_area, parts=parts,
)
json.dump(out, open(out_path, "w"), indent=1)
print("board", out["bbox_w"], "x", out["bbox_h"], "outline", outline_area, "layers", cu_layers, "thick", thick)
print("parts", len(parts))
