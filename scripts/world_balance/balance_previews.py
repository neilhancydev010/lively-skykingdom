"""Phase 8 review clips and stills. .venv/bin/python scripts/world_balance/balance_previews.py"""
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib")]
from clips import *

P, P0 = ROOT / "renders/preview/phase08", ROOT / "renders/preview/phase07_75"
V, Q = load(P / "frames"), load(P0 / "frames")
src = cv2.imread(str(ROOT / "assets/source/source.png"))


def pairs(cells):
    """Left column before, right column after."""
    for v, q in zip(V, Q):
        yield np.vstack([np.hstack([label(crop(a, b, 960, 540), f"{s}, {w}") for a, w in ((q, "before"), (v, "after"))]) for b, s in cells])


def grid(cells):
    for v in V:
        t = [label(crop(v, b, 960, 540), s) for b, s in cells]
        yield np.vstack([np.hstack(t[:2]), np.hstack(t[2:])])


def wipe():
    """Whole picture, before above after."""
    for v, q in zip(V, Q):
        yield np.vstack([label(half(q), "before: Phase 7.75"), label(half(v), "after: Phase 8")])


def complete():
    f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-x264-params", "mbtree=0:ipratio=1:pbratio=1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", str(P / "04-complete-world.mp4")], stdin=subprocess.PIPE)
    for a in V:
        f.stdin.write(full(a).tobytes())
    f.stdin.close()
    assert f.wait() == 0 and len(V) == 150
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "2", "-i", str(P / "04-complete-world.mp4"), "-c", "copy", str(P / "05-three-loops.mp4")], check=True)
    return "04-complete-world.mp4, 05-three-loops.mp4"


def stills():
    k = 39
    cv2.imwrite(str(P / "complete-still.png"), full(V[k]))
    cv2.imwrite(str(P / "before-and-after.png"), np.vstack([label(full(Q[k]), "before: Phase 7.75"), label(full(V[k]), "after: Phase 8")]))
    A = [((0, 230, 480, 270), "left ruins, islands and rays"), ((1100, 480, 480, 270), "foot of the great fall")]
    cv2.imwrite(str(P / "light-and-air.png"), np.vstack([np.hstack([label(crop(a, b, 800, 450), f"{s}: {w}") for a, w in ((src, "painting"), (Q[k], "before"), (V[k], "after"))]) for b, s in A]))
    N = lambda a, b: full(a)[b[1]:b[1] + b[3], b[0]:b[0] + b[2]].copy()                      # native desktop size, nothing enlarged
    r = []
    for f in (4, 39, 74, 114):
        for b in ((500, 190, 640, 240), (0, 850, 640, 220)):
            r.append(np.hstack([label(N(a[f], b), f"{w}, frame {f + 1}") for a, w in ((Q, "before"), (V, "after"))]))
    cv2.imwrite(str(P / "wildlife-native-size.png"), np.vstack(r))
    return "stills"


if __name__ == "__main__":
    J = [("01-birds-before-after.mp4", lambda: pairs([((455, 165, 340, 191), "storks over the valley"), ((1240, 520, 432, 243), "stork along the cliff")])),
         ("02-butterflies-before-after.mp4", lambda: pairs([((20, 725, 160, 90), "flowers by the pool"), ((270, 735, 160, 90), "over the dark water")])),
         ("03-wildlife-close.mp4", lambda: grid([((455, 165, 340, 191), "circling and banking"), ((900, 580, 320, 180), "along the cliff"), ((86, 740, 96, 54), "amber butterfly: rests, then flies"), ((14, 760, 80, 45), "blue butterfly on the purple flower")])),
         ("06-whole-picture-before-after.mp4", wipe)]
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(lambda n=n, g=g: clip(P / n, g())) for n, g in J] + [ex.submit(stills), ex.submit(complete)]
        for x in w:
            print(x.result(), flush=True)
