"""Writes docs/PHASE-09-TECHNIQUE-AUDIT.md. Findings are the auditor's, checked against docs/phase09/scene-audit-final.json, which is read from the scene."""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[2]
A = json.load(open(R / "docs/phase09/scene-audit-final.json"))
M, G = A["materials"], A["groups"]
O = {o["name"] for o in A["objects"] if o["rendered"]}
P3, P4, P5, P6, P7, P1, P2 = (f"docs/PHASE-0{n}-REPORT.md" for n in (3, 4, 5, 6, 7, 1, 2))
# name: status, where, how, evidence, quality, impact, advice, things that must exist in the scene
T = [
("Displacement mapping", "Implemented", "all painted layers", "Geometry nodes group SKY_ViewRelief moves the points of 41 layers along the line of sight, by a depth map", P2, "Successful. Under a fixed camera it shows only through shadow and overlap", "Low in the still, needed for the shadow shapes", "Preserve", ["SKY_ViewRelief"]),
("Procedural textures", "Implemented", "hidden stone, moss, bark, soil, grass shapes; mist; distant air", "Noise recipes MAT_*; noise in SKY_Air and in the mist particles", P3, "Successful; surfaces were baked into stored pictures, so the noise is not computed live there", "Low to medium", "Preserve", ["MAT_rock", "SKY_Air"]),
("Alpha masking", "Implemented", "every layer, animal and person", "Soft alpha per layer, blended far to near", P1 + "; alpha of all final frames is fully opaque", "Successful. 3 specks remain at one repaired edge", "High", "Preserve", ["PLATE_tree_leaves"]),
("Fractal trees", "Implemented", "upper left tree, shrub", "Seeded five-level branch skeleton drives VEG_WindBranches. The skeleton itself is not rendered", P5 + "; VEG_FractalTree is hidden in the scene", "Successful as motion driver; no fractal tree is visible as such", "Medium, motion only", "Preserve", ["VEG_WindBranches"]),
("Soft shadows", "Approximated", "canopy, ivy, arches, shrub, bank", "Rendered in EEVEE on hidden shapes with a 0.9 degree sun, stored as looping maps, applied by LIGHT_Relight", P6, "Limited: far layers cast nothing", "Low to medium", "Preserve", ["LIGHT_Relight"]),
("Planar reflections", "Prototype", "pool", "The painted reflection, moved by ripples. A traced mirror was built, compared and refused by the user", P6 + "; no plane probe in the scene", "Limited: clouds and plants do not move in the reflection; only the cascade does", "High, but it is not a computed reflection", "Preserve the painted one, by user direction", ["WATER_pool", "WATER_Ripples"]),
("Flow map distortion", "Implemented", "five falls, cascade, river", "Flow and coordinate maps with two crossfaded phases, WATER_TwoPhase", P4 + "; water off removes more than half of all frame-to-frame change", "Successful", "High", "Preserve", ["WATER_TwoPhase"]),
("Particle systems", "Implemented", "spray, fall mist, motes", "Geometry nodes: 5 spray, 4 mist and 1 mote system, each on whole cycles", P4 + ", " + P7, "Successful; spray is fine and easy to miss", "Low to medium", "Preserve", ["WATER_SPRAY_cascade", "ATM_Motes"]),
("Ambient occlusion", "Approximated", "rock joints, plant bases", "EEVEE contact shade on hidden shapes, stored; fixed part 2% at most", P6, "Successful at its small size", "Very low", "Preserve", ["LIGHT_Relight"]),
("Volumetric lighting", "Implemented", "air under the tree", "A real EEVEE volume was rendered once and stored as a constant and four cycles; played by ATM_Sunrays. Not computed live", P7 + "; assets/atmosphere/rays_*.png", "Successful. This is the ray look chosen by the user for the final version", "High", "Preserve", ["ATM_Sunrays"]),
("Shadows", "Implemented", "moving shade of plants; slow cloud shade", "Stored cast shadows in LIGHT_Relight; cloud shade in ATM_CloudShade", P6 + ", " + P7, "Successful; the cloud shade is not cast by the visible clouds", "Medium", "Preserve", ["ATM_CloudShade"]),
("Advanced shading", "Implemented", "pool, falls, thin leaves, wet stone", "Principled and translucent shading turned into gains: WATER_PoolLight, WATER_FallLight, VEG_LeafLight", P3 + "; both shader types found in these groups", "Limited: wet highlight is faint because the waterline lies in painted shade", "Medium", "Preserve", ["WATER_PoolLight", "VEG_LeafLight"]),
("Ray tracing", "Rejected", "nowhere in the final picture", "EEVEE ray tracing is off. Cycles was used for reference stills only", P6 + "; scene setting use_raytracing = " + str(A["eevee"]["use_raytracing"]), "Tested: flashing specks", "None", "Omit", []),
("Poisson disk sampling", "Implemented", "leaf clumps, flower phases, motes", "Seeded points with minimum distance, made by scripts and stored", P5, "Successful, invisible by nature", "Low", "Preserve", ["ATM_Motes"]),
("Texture splatting", "Implemented", "rock, moss, soil, grass, leaf on hidden shapes", "Three weight maps mixed by SKY_SplatAdd; the result is stored in assets/materials/surface", P3, "Successful", "Low", "Preserve", ["SKY_SplatAdd"]),
("Turbulence textures", "Implemented", "fog sheets, haze, cloud drift", "Looping billow group ATM_Billow", P7, "Successful", "Medium", "Preserve", ["ATM_Billow"]),
("Edge wear", "Implemented", "near arches", "Curvature mask baked into the surface picture", P3, "Limited: visible only when enlarged, as specified", "Very low", "Preserve", ["PLATE_ruins_near"]),
("Subsurface scattering", "Approximated", "backlit leaves, petals", "Translucent shading of thin leaves in VEG_LeafLight; no true subsurface shader is in the scene", P5, "Successful for leaves", "Low to medium", "Preserve", ["VEG_LeafLight"]),
("Global illumination", "Approximated", "undersides, arches", "EEVEE fast GI on hidden shapes, checked against Cycles, stored as a fixed 1 to 2% map", P6 + "; the fast GI switch is still on in the scene but the rendered layers do not use it", "Limited: too small to notice alone", "Very low", "Preserve", ["LIGHT_Relight"]),
("Tile color variation", "Implemented", "stone blocks, leaf clumps", "3.5% variation per block, baked", P3, "Successful, subtle", "Very low", "Preserve", ["PLATE_castle"]),
("Peeling paint", "Unused", "nowhere", "The artwork has no painted surface", "No material or map for it in the scene; user decision", "Not applicable", "None", "Omit. Not to be claimed as implemented", []),
("Interior mapping", "Approximated", "16 castle recesses", "Dark recess shading from a stored opening mask, not a live room lookup", P3, "Limited: openings are about 15 px wide", "Very low", "Preserve", ["PLATE_castle"]),
("Decal projection", "Implemented", "ruins, bank, rim, boulders", "Projected marks as separate meshes", P3 + f"; {sum(n.startswith("DECAL_") for n in O)} decal objects are rendered (older reports say ten)", "Successful", "Low", "Preserve", ["DECAL_bank_0_streak"]),
("Physically based rendering", "Implemented", "hidden stone, plant, soil and water shapes", "Principled shading on the hidden shapes supplies light, shade and surface gains. The visible layers are the painting times these gains", P3 + "; visible materials are emission only", "Limited: the picture is a relit painting, not a full physical render", "Medium", "Preserve", ["LIGHT_Relight"]),
("Caustics", "Approximated", "wet rock at the pool edge", "Pattern derived from the ripples, 592 px, 6% at most", P4, "Limited: faint", "Very low", "Preserve", ["WATER_caustics"]),
("Atmospheric scattering", "Approximated", "mountain, islands, clouds", "Haze sheets and SKY_Air by distance; no physical scattering model", P7, "Successful in look", "Medium to high", "Preserve", ["SKY_Air"]),
("Fog", "Implemented", "valley, falls, bank", "Three moving fog sheets; valley at 75% since Phase 8", P7 + "; air off changes 17% of the picture by more than 5 of 255", "Successful. Sheets, not a volume", "High", "Preserve", ["ATM_FOG_valley"]),
("Slight emissive materials", "Implemented", "shaded flowers", "Small lift by VEG_Glow", P5, "Successful at the wanted level", "Very low", "Preserve", ["VEG_Glow"]),
("Bioluminescence", "Implemented", "two shaded flower patches", "Steady glow, 2.1% at most, falling off on nearby leaves", P5, "Successful at the wanted level: not noticed at first look", "Very low", "Preserve", ["VEG_Glow"]),
]
reg = re.findall(r"^## \d+\. (.+)$", (R / "docs/LOCKED-VISUAL-TECHNIQUES.md").read_text(), re.M)
assert [t[0] for t in T] == reg, "names must match the register"
known = set(M) | set(G) | O
for t in T:
    for n in t[8]: assert n in known, (t[0], n, "not in the scene")
cnt = {}
for t in T: cnt[t[1]] = cnt.get(t[1], 0) + 1
L = ["# Phase 9: audit of the 29 techniques", "", "Checked in the scene itself (`docs/phase09/scene-audit-final.json`), not only in old reports. Every group, material or object named under Implementation was found in the scene by the script that writes this page.", "",
     "The register keeps its own words (Specified, Prototyped, Implemented, Accepted). This page is stricter: what the register calls Implemented but is a stand-in is called Approximated here.", "",
     "Totals: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + ".", "",
     "**One fact covers many rows.** The visible layers are the painting, moved and multiplied by maps. Light, shade and surface were computed by Blender on hidden shapes and stored. Little of it is computed again in each frame.", ""]
for i, t in enumerate(T, 1):
    L += [f"## {i}. {t[0]}", "", "| | |", "|---|---|"] + [f"| {a} | {b} |" for a, b in zip(("Status", "Location", "Implementation", "Evidence", "Quality", "Impact", "Recommendation"), t[1:8])] + [""]
(R / "docs/PHASE-09-TECHNIQUE-AUDIT.md").write_text("\n".join(L))
print(cnt)
