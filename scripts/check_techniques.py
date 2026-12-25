#!/usr/bin/env python3
"""Verify that all 29 locked techniques are fully documented and that the matrix agrees."""
import pathlib
import re
import sys

LOCKED = """Displacement mapping|Procedural textures|Alpha masking|Fractal trees|Soft shadows
Planar reflections|Flow map distortion|Particle systems|Ambient occlusion|Volumetric lighting
Shadows|Advanced shading|Ray tracing|Poisson disk sampling|Texture splatting|Turbulence textures
Edge wear|Subsurface scattering|Global illumination|Tile color variation|Peeling paint
Interior mapping|Decal projection|Physically based rendering|Caustics|Atmospheric scattering
Fog|Slight emissive materials|Bioluminescence""".replace("\n", "|").split("|")
FIELDS = ("Purpose", "Target", "Fit", "Implementation", "Dependencies", "Performance",
          "Phase", "Acceptance", "Status")
STATUS = ("Specified", "Prototyped", "Implemented", "Accepted")

docs = pathlib.Path(__file__).resolve().parents[1] / "docs"
reg = (docs / "LOCKED-VISUAL-TECHNIQUES.md").read_text()
mat = (docs / "TECHNIQUE-COVERAGE-MATRIX.md").read_text()
plan = (docs / "PHASED-PRODUCTION-PLAN.md").read_text()
errors = []
sections = {m[2]: m[3] for m in re.finditer(r"^## (\d+)\. (.+?)\n(.*?)(?=^## |\Z)", reg, re.M | re.S)}
rows = {}
for line in mat.splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) == 12 and c[0].isdigit():
        rows[c[1]] = c
if len(LOCKED) != 29 or list(sections) != LOCKED or list(rows) != LOCKED:
    errors.append(f"names or order differ: register {len(sections)}, matrix {len(rows)}, locked {len(LOCKED)}")
for n in LOCKED:
    body, row = sections.get(n, ""), rows.get(n)
    f = dict(re.findall(r"^- \*\*(.+?):\*\* (.+)$", body, re.M))
    errors += [f"{n}: missing {k}" for k in FIELDS if not f.get(k)]
    if row and f.get("Phase"):
        phases = [int(x) for x in re.findall(r"\d+", f["Phase"])]
        if row[2:10].index("M") + 1 != phases[0] or \
                [i + 1 for i, v in enumerate(row[2:10]) if v == "s"] != sorted(phases[1:]):
            errors.append(f"{n}: phase differs between register and matrix")
        if row[11] != f.get("Status") or row[11] not in STATUS:
            errors.append(f"{n}: status differs or is unknown")
        if row[10] != f.get("Fit"):
            errors.append(f"{n}: fit differs")
        part = re.search(rf"^## Phase {phases[0]}:.*?(?=^## |\Z)", plan, re.M | re.S)
        main = re.search(r"Main techniques:\*\* (.+)\.", part[0]) if part else None
        if not main or n not in main[1].split(", "):
            errors.append(f"{n}: not listed as main technique in phase {phases[0]} of the plan")
print("\n".join(errors) if errors else f"PASS: {len(LOCKED)} techniques, all fields present, documents agree")
sys.exit(bool(errors))
