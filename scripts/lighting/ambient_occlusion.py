"""Contact shade, in two separate parts:
fixed  - the painting already shows it, so the picture may gain at most 2% (technique 9), and only in true crevices
moving - plants that sway open and close small gaps; this part has no mean, so it adds no darkness overall
The values come from EEVEE's ambient occlusion pass on the solid shapes, averaged over the loop, never from the depth of flat sheets."""
import numpy as np

FIXED_LIMIT = .02


def fixed(ao, blur):
    """ao: loop-mean occlusion 0..1. Compared with its surroundings, so broad surfaces keep their painted level."""
    d = ao - blur(ao, 14)
    return np.clip(1 + .12 * np.minimum(d, 0), 1 - FIXED_LIMIT, 1)
