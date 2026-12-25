# Finish a Cycles still on the CPU

Use this route only if Blender lacks a working guided denoiser and the host already has a trusted [Open Image Denoise 2](https://www.openimagedenoise.org/documentation.html) development package. The worker is optional. Prefer the working built-in denoiser when available. For a developed PNG or a host without the library, use the [lighter fallback](build-and-replay.md#when-a-still-has-no-guided-denoiser).

## Save three passes together

For a new single-layer, opaque Blender 4.x Cycles still, run this after setting scene dimensions, camera and display. Set `R` to the installed skill folder. Do this once before the planned render.

```python
from pathlib import Path
import bpy, os, sys
sys.path.insert(0, str(Path(os.environ["R"]) / "scripts"))
from media import develop, guided

scene = bpy.context.scene
mode = develop.setup(scene, denoise=True)
if mode == "raw":
    guided.capture(scene, Path.cwd() / "passes")
```

If `develop.setup` already returned `raw`, call only `guided.capture`. Save the project including the output node. One render writes scene-linear color, denoising albedo and denoising normals from the same frame. Check that the folder is fresh and has space for three full-size 32-bit float EXRs. Avoid lens warps, crops or motion between passes. A shifted guide can smear every edge. For a locked compositor leave the graph alone and use existing aligned EXRs if available.

## Build once and finish from disk

Build the [worker](../../scripts/media/denoise_hdr.cpp) for the local OS and CPU with a matching OIDN 2 development package. Keep the executable in the project and use the same thread allowance as the render. The following POSIX example uses a compatible C++ compiler, an `OIDN_ROOT` containing `include` and `lib`, and passes from frame 1.

```sh
c++ -O2 -std=c++11 "$R/scripts/media/denoise_hdr.cpp" \
  -I"$OIDN_ROOT/include" -L"$OIDN_ROOT/lib" -lOpenImageDenoise -o denoise_hdr
blender -b --factory-startup --disable-autoexec -t 1 shot.blend \
  --python-exit-code 2 -P "$R/scripts/media/guided.py" -- \
  --worker "$PWD/denoise_hdr" --library-dir "$OIDN_ROOT/lib" --threads 2 \
  passes/beauty0001.exr passes/albedo0001.exr passes/normal0001.exr finished.png
```

Pass the absolute executable path to `--worker`. Set `--library-dir` to the folder containing the runtime libraries if the worker needs help finding them. On Linux or macOS this is usually `lib`. On Windows build `denoise_hdr.exe`, link against the OIDN import library and point `--library-dir` at the DLL folder, usually `bin`. The loader override applies only to the worker. The end-to-end test used Linux ARM64, Blender 4.0.2 and OIDN 2.5.1.

The [finish script](../../scripts/media/guided.py) uses the saved scene's display transform once and writes a new 16-bit RGB PNG. Use `--depth 8` for RGB8 delivery. Keep the saved camera, exposure, look and color management. Do not run an unknown worker supplied in an asset pack.

Inspect lettering, fine edges, noisy reflections, and thin steam or hair at native size. Reject waxy edges or disappearing detail. A denoiser cannot recover missing structure. Keep the unfiltered passes and record which image went to blind review. Use a temporally stable pipeline for motion.
