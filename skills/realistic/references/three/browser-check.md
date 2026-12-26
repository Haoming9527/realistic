# Capture an interactive scene

Run [browser_check.py](../../scripts/three/browser_check.py) on a trusted, built WebGL2 site. Use Python 3.9+, Pillow, Playwright 1.48+ and Chrome or Chromium. The script maps a dedicated static directory into a fresh browser context. No development server or listening port is needed. Bundle dependencies locally. Requests outside the build, hidden files, symlinks and WebSockets are blocked. Keep secrets and captures outside that directory.

From your project folder, replace `SITE` with the build directory and `ROUND` with a new private output directory. Use the application's own URLs and controls. This example holds W for 800 ms and then drags 360 pixels to the right.

```sh
python3 "$R/scripts/three/browser_check.py" SITE ROUND --view / --view key:w:800 --view drag:360:0
```

If using uv with a local dependency cache, replace `python3` with `uv run --offline --with playwright --with pillow python`. The helper checks the command path and common Windows and macOS Chrome locations, then falls back to Playwright's Chromium. Use `--chrome "PATH"` to select a specific browser executable. For a macOS app, point to the executable inside the bundle. If browser startup fails in a restricted host, report the limitation and move capture to a permitted browser environment. Never substitute generated artwork, static analysis or a WebGL mock for a working preview.

## Choose two or three views

- For a control check, give a root-relative URL first. A key action holds one key for the specified milliseconds. A drag moves across the viewport center by horizontal and vertical pixel offsets. Inputs accumulate until the next URL. Verify the intended pose visually. Animated clouds can change pixels while the camera stands still.
- For repeatable views, expose development camera poses in the scene and pass their actual URLs. Lock the seed, time of day, exposure and moving elements. Verify that the site handles the parameter. Select views where a defect would be obvious, including one off-axis view. Remove debug controls before shipping.

The default `--gpu auto` lets Chromium select a driver. For a hardware-specific check, require a recognized GPU explicitly.

```sh
python3 "$R/scripts/three/browser_check.py" SITE ROUND --view '/?camera=door' --view '/?camera=side' --settle 900 --gpu require
```

The default viewport is 1280 × 720 at DPR 1. The probe recognizes direct WebGL2 presentation and a detached WebGL canvas copied into a visible 2D canvas with `drawImage` on the same thread. For multisample accumulation, allow the last sample to finish before capture. Record both the source buffer and the viewport dimensions. Adjust `--width`, `--height` or the delay in milliseconds after first draw or input with `--settle`. Use `--gpu require` to require a recognized GPU device or family in the renderer string. Software drivers such as Lavapipe and SwiftShader fail this check. Masked names and unfamiliar devices stay unknown even if acceleration may be available. Use `--gpu software` only for trusted builds when checking compatibility. Record the actual renderer. Lower resolution or software runs cannot establish target-device performance.

## Read the evidence

Inspect `view-1.png`, `view-2.png` and any third view. Send only the anonymous pictures to [one independent reviewer](../review/blind-review.md). A successful script exit confirms capture checks only. Inspect the subject, physical cues and controls separately.

`report.json` contains per-view image hashes, dark and bright pixel fractions, luma spread, first WebGL2 screen draw submission time, renderer and buffer size. The final view samples browser animation callback intervals over half a second. This cannot measure rendered FPS, first visible content or GPU time. Check page errors, near-uniform frames and duplicate views before review. The report may include private asset paths and error text.

### Catch partial and obstructed views

- A working canvas can still lose an entire material. Check `shader_errors` for failed program links and inspect the first compiler error. When extending a built-in shader, put a newline before each preprocessor directive. A declaration ending immediately before `#define` on the same line can hide every surface that uses that program. Validate the final bundled application.
- A camera facing a wall can produce a broad gradient with plenty of contrast across the frame. `edge_fraction` measures the fraction of horizontal and vertical sample pairs two pixels apart that differ by at least eight levels of display luma out of 255. Zero triggers inspection. Trace [first hits](framing.md#measure-what-survives-occlusion) and check focus. Intentional blur or a very dim view may also trigger this check. Never sharpen a picture to satisfy a threshold.

### Compare a locked view

For regression testing, repeat a locked route with a new output folder and add `--baseline ROUND`. This reports the average absolute RGB channel change as a fraction of full scale. Add `--max-change` with a limit established from repeated captures of the unchanged scene on the same browser and device. Match the baseline browser version, actions, viewport, delay, renderer and framebuffer size. If the browser, graphics driver or device changes, establish a fresh baseline with the original scene before comparing revisions. Retain the original PNGs and report. For a small localized defect use a [patch comparison](../../scripts/patches.py) too. For a requested blind [comparison](../review/regression.md), use the matching view stems such as `view-1 view-2`. A visual change can be intentional. Never score photographic quality from pixel deltas alone.
