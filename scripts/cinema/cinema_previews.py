"""Review clips and stills of the cinematic stage. .venv/bin/python scripts/cinema/cinema_previews.py"""
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lib")]
from clips import *

P, P0 = ROOT / "renders/preview/phase08_cinematic", ROOT / "renders/preview/phase08"
V, Q = load(P / "frames"), load(P0 / "frames")


def complete():
    f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "30", "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                          "-x264-params", "mbtree=0:ipratio=1:pbratio=1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-movflags", "+faststart", str(P / "01-cinematic-loop.mp4")], stdin=subprocess.PIPE)
    for a in V:
        f.stdin.write(full(a).tobytes())
    f.stdin.close()
    assert f.wait() == 0 and len(V) == 150
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "2", "-i", str(P / "01-cinematic-loop.mp4"), "-c", "copy", str(P / "02-three-loops.mp4")], check=True)
    return "01-cinematic-loop.mp4, 02-three-loops.mp4"


def both():
    for v, q in zip(V, Q):
        yield np.vstack([label(half(q), "before"), label(half(v), "cinematic")])


def light():
    A = [((60, 60, 800, 450), "sun, beams and islands"), ((872, 360, 800, 450), "great fall and its mist")]
    for v in V:
        yield np.vstack([label(crop(v, b, 1280, 720), s) for b, s in A])


def stills():
    k = 39
    cv2.imwrite(str(P / "cinematic-still.png"), full(V[k]))
    cv2.imwrite(str(P / "before-and-after.png"), np.vstack([label(full(Q[k]), "before"), label(full(V[k]), "cinematic")]))
    r = lambda n: (cv2.imread(str(P / f"ab/{n}.png"), -1)[..., :3] / 257 + .5).astype(np.uint8)
    for n, name, boxes in (("sun", "ab-sunlight", ((60, 40, 640, 360), (900, 150, 640, 360))), ("air", "ab-atmosphere", ((280, 220, 640, 360), (860, 180, 640, 360))), ("water", "ab-water", ((1080, 420, 560, 315), (120, 690, 440, 248))),
                           ("sky", "ab-sky", ((1100, 0, 572, 322), (380, 100, 640, 360))), ("colour", "ab-colour", ((0, 0, 1672, 941),))):
        rows = [np.hstack([label(crop(a, b, 960, 540), w) for a, w in ((Q[k], "before"), (r(n), "only this part"), (V[k], "everything together"))]) for b in boxes]
        cv2.imwrite(str(P / f"{name}.png"), np.vstack(rows))
    return "stills"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        w = [ex.submit(stills), ex.submit(complete), ex.submit(lambda: clip(P / "03-before-above-after.mp4", both())), ex.submit(lambda: clip(P / "04-light-close.mp4", light()))]
        for x in w:
            print(x.result(), flush=True)
