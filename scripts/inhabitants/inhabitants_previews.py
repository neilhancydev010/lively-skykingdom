"""Phase 7.75 review clips and stills. .venv/bin/python scripts/inhabitants/inhabitants_previews.py"""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib"), str(ROOT / "scripts/inhabitants")]
from clips import *
from people_config import *

P = ROOT / "renders/preview/phase07_75"
V, Q = load(P / "frames"), load(ROOT / "renders/preview/phase07_5/frames")
B = json.load(open(ROOT / "assets/inhabitants/boxes.json"))
WHAT = {"arch": "looking out through the ruined arch", "bridge": "two talking on the old bridge", "meadow": "adult and waving child", "river": "resting by the river",
        "hill": "carriers on the hill path", "garden": "working the garden terrace", "terrace": "two on the castle terrace", "balcony": "looking out from the castle"}


def around(g, w=64):
    x0, y0, x1, y1 = B[g]
    h = w * 9 // 16
    return (int(min(W - w, max(0, (x0 + x1) / 2 - w / 2))), (y0 + y1) // 2 - h // 2, w, h)


def grid(names):
    for v in V:
        t = [label(crop(v, around(g, 80 if g == "hill" else 64), 960, 540), WHAT[g]) for g in names]
        yield np.vstack([np.hstack(t[:2]), np.hstack(t[2:])])


def areas():
    A = [((1480, 335, 192, 108), "right-hand ruins and meadow"), ((870, 335, 208, 117), "hill path and castle terrace"), ((1190, 360, 208, 117), "garden terrace and river"), ((860, 200, 812, 457), "the inhabited plateau")]
    for v in V:
        t = [label(crop(v, b, 960, 540), s) for b, s in A]
        yield np.vstack([np.hstack(t[:2]), np.hstack(t[2:])])


def complete():
    """Same settings as Phase 7.5: even quality from first to last frame."""
    f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-x264-params", "mbtree=0:ipratio=1:pbratio=1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", str(P / "04-complete-inhabited.mp4")], stdin=subprocess.PIPE)
    for a in V:
        f.stdin.write(full(a).tobytes())
    f.stdin.close()
    assert f.wait() == 0
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "2", "-i", str(P / "04-complete-inhabited.mp4"), "-c", "copy", str(P / "05-three-loops.mp4")], check=True)
    return "04-complete-inhabited.mp4, 05-three-loops.mp4"


def stills():
    k = 39
    cv2.imwrite(str(P / "complete-still.png"), full(V[k]))
    o = cv2.resize(V[k], None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    for n, c in PEOPLE.items():
        if c["do"] == "walk":
            continue
        p = (int(c["at"][0] * 1.5), int((c["at"][1] - c["tall"] * F / c["d"] / 2) * 1.5))
        cv2.circle(o, p, 13, (255, 255, 255), 1, cv2.LINE_AA)
    x0, y0, x1, y1 = (int(1.5 * q) for q in (898, 380, 946, 396))
    cv2.rectangle(o, (x0, y0), (x1, y1), (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(P / "overview-marked.png"), o)
    rows = []
    for g in GROUPS:                                                                   # grounding and cover: without, with, larger
        b = around(g, 48)
        near = lambda a: cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], (480, 270), interpolation=cv2.INTER_NEAREST)
        rows.append(np.hstack([label(near(Q[k]), "Phase 7.5"), label(near(V[k]), g + f", about {PEOPLE[GROUPS[g]['who'][0]]['d']:.0f} m")]))
    cv2.imwrite(str(P / "grounding-and-scale.png"), np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, 8, 2)]))
    return "stills"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(lambda n=n, g=g: clip(P / n, g)) for n, g in (("01-inhabited-areas.mp4", areas()), ("02-people-close-1.mp4", grid(["arch", "bridge", "meadow", "hill"])), ("03-people-close-2.mp4", grid(["river", "garden", "terrace", "balcony"])))]
        for x in w + [ex.submit(stills), ex.submit(complete)]:
            print(x.result())
