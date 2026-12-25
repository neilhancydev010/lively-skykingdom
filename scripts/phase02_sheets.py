#!/usr/bin/env python3
"""Assemble the Phase 2 review images from renders/preview/phase02/parts/."""
from phase01_common import *

P = ROOT / "renders/preview/phase02"
I = (source() * 255).round().astype(np.uint8)


def get(n):
    return (load16(P / "parts" / f"{n}.png")[..., :3] * 255).round().astype(np.uint8)


def tile(a, text, w=1100, h=None):
    h = h or round(a.shape[0] * w / a.shape[1])
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).copy()
    for c, t in (((0, 0, 0), 6), ((255, 255, 255), 2)):
        cv2.putText(a, text, (16, 38), cv2.FONT_HERSHEY_SIMPLEX, .85, c, t, cv2.LINE_AA)
    return a


def sheet(name, rows):
    out = np.vstack([np.hstack(r) for r in rows])
    cv2.imwrite(str(P / name), out[..., ::-1])


m = get("match")
cv2.imwrite(str(P / "01-camera-match.png"), m[..., ::-1])
sheet("02-geometry-overview.png", [[tile(get("clay_full"), "camera view, grey clay, side light"), tile(get("depth"), "distance, near = white")],
                                   [tile(get("view_near"), "near ground from off to the side (never seen in the wallpaper)"),
                                    tile(get("view_mid"), "far land from off to the side (never seen in the wallpaper)")]])
sheet("03-wireframe.png", [[tile(get("wire0"), "arches"), tile(get("wire1"), "ledge and bank")],
                           [tile(get("wire2"), "main cliff"), tile(get("wire3"), "castle and mountain")]])
cv2.imwrite(str(P / "03-depth.png"), get("depth")[..., ::-1])
sheet("04-separation.png", [[tile(get("group_far"), "background"), tile(get("group_mid"), "middle ground")],
                            [tile(get("group_near"), "foreground"), tile(m, "all together")]])
sheet("05-displacement.png", [[tile(get("clay_flat"), "no displacement: flat cards"), tile(get("clay_shape"), "distance maps on")],
                              [tile(get("clay_full"), "distance maps + fine relief"), tile(m, "same geometry, painting on")]])
diff = np.clip(np.abs(m.astype(int) - I).max(-1) * 20, 0, 255).astype(np.uint8)
sheet("06-comparison.png", [[tile(I, "original"), tile(m, "Blender camera render")],
                            [tile(np.repeat(diff[..., None], 3, 2), "difference x20"), tile(get("nudge"), "stress test: camera moved 3 cm")]])
rows = []
for x, y in ((430, 40), (20, 230), (690, 600), (1240, 420), (690, 400), (0, 760)):
    c = [cv2.resize(a[y:y + 180, x:x + 320], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC) for a in (I, m, get("nudge"))]
    rows.append([tile(z, t, 960) for z, t in zip(c, ("original", "render", "moved 3 cm"))])
sheet("07-edge-closeups.png", rows)
for n in ("match", "nudge"):
    a = get(n).astype(int)
    print(n, "gap pixels (magenta):", int(((a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 60)).sum()))
