"""Phase 7.5 review clips and stills. .venv/bin/python scripts/wildlife/ecology_previews.py"""
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib")]
from clips import *

P, P7 = ROOT / "renders/preview/phase07_5", ROOT / "renders/preview/phase07"
V, Q = load(P / "frames"), load(P7 / "frames")
src = cv2.imread(str(ROOT / "assets/source/source.png"))


def grid(cells):
    for v in V:
        t = [label(crop(v, b, 960, 540), s) for b, s in cells]
        yield np.vstack([np.hstack(t[i:i + 2]) for i in range(0, len(t), 2)])


def pool():
    b = (185, 760, 107, 60)
    for v, q in zip(V, Q):
        yield np.hstack([label(cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], (960, 540), interpolation=cv2.INTER_NEAREST), s) for a, s in ((q, "before: Phase 7"), (v, "after: Phase 7.5"))])


def complete():
    """Even picture quality from first to last frame, so the compressor does not pulse where the loop starts again."""
    f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-x264-params", "mbtree=0:ipratio=1:pbratio=1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", str(P / "04-complete-ecology.mp4")], stdin=subprocess.PIPE)
    for a in V:
        f.stdin.write(full(a).tobytes())
    f.stdin.close()
    assert f.wait() == 0 and len(V) == 150
    return "04-complete-ecology.mp4"


def stills():
    n = lambda a, b, w, h: cv2.resize(a[b[1]:b[1] + b[3], b[0]:b[0] + b[2]], (w, h), interpolation=cv2.INTER_NEAREST)
    b = (185, 760, 107, 60)
    rows = [np.hstack([label(n(a, b, 640, 360), s) for a, s in ((src, "original painting"), (Q[f], f"before, frame {f + 1}"), (V[f], f"after, frame {f + 1}"))]) for f in (0, 37, 74, 112)]
    cv2.imwrite(str(P / "pool-before-and-after.png"), np.vstack(rows))
    cv2.imwrite(str(P / "complete-still.png"), full(V[74]))
    f = lambda a, t: label(half(a), t)
    cv2.imwrite(str(P / "first-middle-end.png"), np.vstack([np.hstack([f(V[0], "frame 1"), f(V[75], "frame 76, mid-loop")]), np.hstack([f(V[149], "frame 150"), f(Q[75], "frame 76, Phase 7")])]))
    return "stills"


if __name__ == "__main__":
    J = [("01-birds-close.mp4", lambda: grid([((470, 225, 400, 225), "storks circling over the valley"), ((700, 90, 440, 248), "storks on their way to the castle"), ((860, 540, 400, 225), "stork along the cliff, left part"), ((1240, 520, 432, 243), "stork along the cliff, right part")])),
         ("02-butterflies-close.mp4", lambda: grid([((20, 715, 160, 90), "white flower: rests, then flies"), ((108, 780, 160, 90), "over the near flowers"), ((250, 795, 96, 54), "blue flower: resting, wings fanning"), ((50, 470, 224, 126), "flower slope")])),
         ("03-pool-repair.mp4", pool)]
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(lambda n=n, g=g: clip(P / n, g())) for n, g in J] + [ex.submit(stills), ex.submit(complete)]
        for x in w:
            print(x.result())
    # three loops in a row, the same encoded loop joined without re-encoding, as a wallpaper player shows it
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "2", "-i", str(P / "04-complete-ecology.mp4"), "-c", "copy", str(P / "05-three-loops.mp4")], check=True)
    print("05-three-loops.mp4")
