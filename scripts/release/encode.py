"""The wallpaper file. encode.py RAW.yuv OUT.mp4 [CRF] [RAMP] [BEST]
Any H.264 file starts with a freshly coded frame, whose compression error differs from that of the last frame, so fine texture shifts at each restart.
Here the last RAMP frames are coded ever more finely, down to quantiser BEST, and the first frames start there: almost no error is left on either
side of the restart, and it comes and goes too slowly to see. Only the compression strength varies. No blending, repeated frame or change of speed."""
import subprocess, sys, pathlib
RAW, OUT = sys.argv[1], pathlib.Path(sys.argv[2])
CRF, RAMP, BEST = [int(x) for x in (sys.argv[3:] + ["12", "12", "4"][len(sys.argv) - 3:])]
assert pathlib.Path(RAW).stat().st_size == 150 * 1920 * 1080 * 3 // 2, "exactly 150 frames"
Z = [f"{f},{f},q={BEST + 2 * f}" for f in range(1, 5)]                                # frame 0 ignores zones; ipratio sets it, and it is the only key frame
Z += [f"{150 - RAMP + i},{150 - RAMP + i},q={round(14 + (BEST - 14) * min(1, (i + 1) / (RAMP - 1)))}" for i in range(RAMP)]
X = f"mbtree=0:ipratio={2 ** ((CRF - BEST) / 6):.3f}:pbratio=1:keyint=600:min-keyint=1:scenecut=0:qpmin=0:zones=" + "/".join(Z)
T = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "30", *T, "-i", RAW, "-map_metadata", "-1", "-an", "-c:v", "libx264", "-preset", "medium",
                "-profile:v", "high", "-level", "4.1", "-crf", str(CRF), "-x264-params", X, "-pix_fmt", "yuv420p", *T, "-movflags", "+faststart", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-video_track_timescale", "30000", str(OUT)], check=True)
print("ENCODED", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
