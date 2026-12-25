"""Writes a picture (height, width, RGBA; linear light, colour already multiplied by coverage) and reads it back the way the scene does.
Blender's own Image.save changes such pictures; that once turned every person white.
blender -b --factory-startup --python-exit-code 1 -P scripts/inhabitants/exr_out.py   rewrites all files from the checked .npy data."""
import pathlib

import bpy
import numpy as np
import OpenImageIO as oiio


def write(path, a):
    a = np.asarray(a, np.float32)
    spec = oiio.ImageSpec(a.shape[1], a.shape[0], 4, "half")
    spec.channelnames, spec.alpha_channel = ("R", "G", "B", "A"), 3
    spec.attribute("compression", "zip")
    out = oiio.ImageOutput.create(str(path))
    assert out.open(str(path), spec) and out.write_image(np.ascontiguousarray(a)) and out.close(), oiio.geterror()
    im = bpy.data.images.load(str(path))
    im.alpha_mode = "CHANNEL_PACKED"
    im.colorspace_settings.name = "Linear Rec.709"
    b = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(b)
    bpy.data.images.remove(im)
    e = np.abs(b.reshape(a.shape)[::-1] - a).max()
    assert e < 2e-3, (str(path), float(e))
    return float(e)


if __name__ == "__main__":
    D = pathlib.Path(__file__).resolve().parents[2] / "assets/inhabitants/seq"
    print("EXR largest difference after reading back:", max(write(D / p.stem / f"{k + 1:04d}.exr", a) for p in sorted(D.glob("*.npy")) for k, a in enumerate(np.load(p))))
