# Local checks

Run examples from the installed skill directory, or use the full path of the helper with file arguments relative to your working directory. Python 3.9+ suffices for planning and receipts. The other commands use local FFmpeg and ffprobe. These tools never install dependencies or contact a service.

## Time a shoot

```sh
python3 scripts/world.py plan --seconds 20 --fps 24 --ends 120 216 312 480 --rate 48000
python3 scripts/world.py plan --seconds 1001/100 --fps 24000/1001 --cold 5 --warm 1.3 1.5 1.8 --batch 60
```

Shot ends are 1-based, inclusive. Audio offsets count from zero. Exact decimals or rational values avoid rounding away a frame. For fractional rates, choose a duration that lands on a frame boundary. Use the optional projection only with observed seconds per frame. Cold includes setup and the first completed picture of each batch. The range uses min/max warm timings, assumes fixed batch size across the timeline and excludes any unmeasured finishing work.

## Measure the controlled intervention

```sh
python3 scripts/world.py compare blue.png red.png --receiver 10 30 80 60 --control 120 30 80 60 --expect red --threshold 3
```

Use registered, lossless SDR stills at identical exposure. Each rectangle is x, y, width, height in pixels from the top left. Pick a matte patch in shade and a separate, unaffected control away from edges. Read the two raw deltas before interpreting their difference. A red test measures the change in red minus the mean change in green and blue after subtracting the control's change. A brighter/darker test uses a signed weighted change in displayed RGB. Set the threshold above the measured noise floor of a no-change pair. This is a screen-space diagnostic, not a radiometer. Expect exit 1 for a missed signal and 2 for invalid input. Omit `--expect` to report only.

## Check a final film

```sh
python3 scripts/world.py verify final.mp4 --seconds 20 --fps 24 --size 1920 1080 --audio --rate 48000 --channels 2
```

For a constant-rate movie with a zero-based timeline, one video and optionally one audio stream. Reads every video frame's size and presentation time, decodes the mix and compares the stream duration with the nearest sample clock. Requires explicit duration metadata on the audio stream. Reports any extra AAC tail padding separately. Omit `--audio` for an optional mix. Success checks timing and decoding. Still inspect the picture and listen to the sound for cuts, drift and clipping.

## Resume a batch

Use [receipts.py](../scripts/receipts.py) from a rendering script with this skill's `scripts` directory on the Python import path. Keep expensive input hashes outside the frame loop. Example for a project that provides its own renderer and decoder:

```python
from receipts import identity, produce

scene_key = identity({"engine": engine_version, "device": backend}, source_files)
for i in frames:
    key = identity({"scene": scene_key, "frame": i, "evaluated": settings_at(i)}, {})
    produce(raw_path(i), key, lambda path: render(i, path), valid_raw)
    look = identity(grade_settings, {"raw": raw_path(i), "filter": filter_path})
    produce(final_path(i), look, lambda path: grade(raw_path(i), path), valid_final)
```

Map logical names to all input files. Validators must return a boolean after checking decoding and expected shape or channels. Writers receive a temporary path with the real extension. The helper expects one writer per target and a single file per stage. Keep immutable versions in separate folders if a revision must survive. The sidecar verifies identity and content. It cannot infer a missing dependency or judge a picture.
