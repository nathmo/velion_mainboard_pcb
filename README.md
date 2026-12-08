# VELION VCU main board

| Top | Bottom |
|---|---|
| ![Top side 3D render](exports/MainBoard_3d_top.png) | ![Bottom side 3D render](exports/MainBoard_3d_bottom.png) |

## Exports

Regenerated automatically by the [export workflow](.github/workflows/export.yml) on every push (any branch) that changes the design, and committed back to that branch:

* [Schematic (PDF)](exports/MainBoard_schematic.pdf)
* [Layout (PDF, one page per layer)](exports/MainBoard_layout.pdf)
* [3D model (STEP)](exports/MainBoard.step), with only the parts placed on the board
* [3D render, top](exports/MainBoard_3d_top.png) / [bottom](exports/MainBoard_3d_bottom.png)

To run the same export locally: `scripts/export.sh` (see the comment at the top of the script for the Flatpak KiCad variant).

## Repository layout

* `MainBoard.kicad_pro` and the `*.kicad_sch` sheets: KiCad 10 project
* `Libs/`: project symbol, footprint and 3D model library (every footprint's 3D model lives in `Libs/VELION_VCU_Library.3dshapes`)
* `Datasheets/`: datasheets of the non-trivial parts, see its [README](Datasheets/README.md)
* `scripts/`: export scripts used by CI
