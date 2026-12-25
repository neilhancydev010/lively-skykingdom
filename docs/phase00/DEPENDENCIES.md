# Phase 1 dependencies

Installed 2026-12-25 inside the project only. No sudo, no CUDA, no system Python change, no cloud inference.

| Item | Version | Licence | Location |
|---|---|---|---|
| Python environment | 3.14.10 (uses the system interpreter) | - | `.venv`, 358 MB |
| OpenCV headless | 5.1.0.95 | Apache-2.0 | `.venv` |
| SciPy | 1.18.1 | BSD-3-Clause | `.venv` |
| Pillow | 13.0.0 | MIT-CMU | `.venv` |
| NumPy (needed by the above) | 2.5.5 | BSD-3-Clause | `.venv` |
| Depth Anything V2 Small, ONNX | commit `4472b736` | Apache-2.0 | `models/depth-anything-v2-small`, 95 MB |

Model source: `onnx-community/depth-anything-v2-small` on Hugging Face. Licence read from the model page, size 99 MB checked before download, SHA-256 matched after it. OpenCV runs it directly, so ONNX Runtime and PyTorch are not needed. Test: 924x518 input, 1.4 s on CPU, 632 MB peak memory.

Rebuild: `uv venv --python /usr/bin/python3.14 .venv && uv pip install --python .venv/bin/python -r requirements.txt`
Test: `.venv/bin/python scripts/tests/test_depth_model.py <outdir>`

A virtual environment does not survive being moved. Recreate it if the project folder moves. The finished wallpaper does not need it.
