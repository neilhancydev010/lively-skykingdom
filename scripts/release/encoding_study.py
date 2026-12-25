"""Where the restart shift comes from, and which setting removes it. encoding_study.py RAW.yuv WORKDIR [OUT.json]
For each setting: size, error against the raw film, and how much the compression error itself changes between frames, ordinary against restart.
At the restart the decoder jumps from the last frame of a chain of predicted frames to a freshly coded one; if the two carry different error, detail shifts."""
import json, pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
RAW, W = sys.argv[1], pathlib.Path(sys.argv[2])
IN = ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "30", "-i", RAW]
X = {"default crf12": ["-crf", "12"],
     "earlier previews": ["-crf", "12", "-x264-params", "mbtree=0:ipratio=1:pbratio=1"],
     "no b-frames crf12": ["-crf", "12", "-x264-params", "mbtree=0:ipratio=1:bframes=0"],
     "gop 15 crf12": ["-crf", "12", "-x264-params", "mbtree=0:ipratio=1:pbratio=1:keyint=15:min-keyint=15:scenecut=0"],
     "gop 5 no-b crf12": ["-crf", "12", "-x264-params", "mbtree=0:ipratio=1:bframes=0:keyint=5:min-keyint=5:scenecut=0"],
     "all key crf12": ["-crf", "12", "-x264-params", "keyint=1"],
     "all key crf16": ["-crf", "16", "-x264-params", "keyint=1"],
     "all key crf18": ["-crf", "18", "-x264-params", "keyint=1"],
     "earlier, crf8": ["-crf", "8", "-x264-params", "mbtree=0:ipratio=1:pbratio=1"]}
R = np.memmap(RAW, np.uint8).reshape(150, 1620, 1920)[:, :1080].astype(np.int16)
def run(it):
    n, o = it
    p = W / (n.replace(" ", "_").replace(",", "") + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "3", *IN, "-an", "-c:v", "libx264", "-preset", "medium", *o, "-pix_fmt", "yuv420p", str(p)], check=True)
    d = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE, check=True).stdout
    E = np.frombuffer(d, np.uint8).reshape(-1, 1620, 1920)[:, :1080].astype(np.int16)
    assert len(E) == 150
    e = E - R
    c = np.array([np.abs(e[(i + 1) % 150] - e[i]).mean() for i in range(150)])
    s = np.array([np.abs(E[(i + 1) % 150] - E[i]).mean() for i in range(150)])
    k = np.array([np.abs(a).mean() for a in e])
    return n, dict(MB=p.stat().st_size / 1e6, Mbps=p.stat().st_size * 8 / 5e6, error=float(k.mean()), error_first=float(k[0]), error_last=float(k[-1]), error_change=float(np.median(c[:-1])), error_change_max=float(c[:-1].max()), error_change_restart=float(c[-1]), step=float(np.median(s[:-1])), step_max=float(s[:-1].max()), step_restart=float(s[-1]))
s = np.array([np.abs(R[(i + 1) % 150] - R[i]).mean() for i in range(150)])
out = {"raw": dict(step=float(np.median(s[:-1])), step_max=float(s[:-1].max()), step_restart=float(s[-1]))}
print("raw film: step", out["raw"])
with ThreadPoolExecutor(3) as ex:
    for n, r in ex.map(run, X.items()):
        out[n] = r
        print(f"{n:20s} {r['Mbps']:6.1f} Mbit/s  error {r['error']:.2f} (first {r['error_first']:.2f} last {r['error_last']:.2f})  error change {r['error_change']:.2f} max {r['error_change_max']:.2f} restart {r['error_change_restart']:.2f}  step {r['step']:.2f} max {r['step_max']:.2f} restart {r['step_restart']:.2f}", flush=True)
if len(sys.argv) > 3:
    json.dump(out, open(sys.argv[3], "w"), indent=1)
