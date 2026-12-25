"""One finished file against the raw film. measure.py RAW.yuv FILE.mp4 [LOOPS]   With LOOPS > 1 every restart is measured."""
import subprocess, sys
import numpy as np
L = int(sys.argv[3]) if len(sys.argv) > 3 else 1
R = np.memmap(sys.argv[1], np.uint8).reshape(150, 1620, 1920)[:, :1080]
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", sys.argv[2], "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
n, E0, e0, first, S, C, K = 0, None, None, None, [], [], []
while len(b := p.stdout.read(1920 * 1620)) == 1920 * 1620:
    E = np.frombuffer(b, np.uint8).reshape(1620, 1920)[:1080].astype(np.int16)
    e = E - R[n % 150]
    if n: S.append(np.abs(E - E0).mean()); C.append(np.abs(e - e0).mean())
    else: first = (E, e)
    K.append(np.abs(e).mean()); E0, e0, n = E, e, n + 1
S.append(np.abs(first[0] - E0).mean()); C.append(np.abs(first[1] - e0).mean())
S, C = np.array(S), np.array(C); j = np.arange(149, n, 150); o = np.setdiff1d(np.arange(n), j)
print(f"frames {n} (expected {150 * L}); error against the film {np.mean(K):.2f} of 255")
print(f"step between frames: ordinary {np.median(S[o]):.2f}, largest {S[o].max():.2f}; at the restarts " + " ".join(f"{x:.2f}" for x in S[j]))
print(f"change of the compression error: ordinary {np.median(C[o]):.2f}, largest {C[o].max():.2f}; at the restarts " + " ".join(f"{x:.2f}" for x in C[j]))
ok = n == 150 * L and S[j].max() <= S[o].max() * 1.05 and C[j].max() <= C[o].max() * 1.05
print("PASS" if ok else "FAIL"); sys.exit(not ok)
