# Check a finished export

## Match the approved views

Deliver the [approved photograph](../review/review-log.md#one-photograph) with its exact pixels. If a higher resolution is requested for the photograph, use it for the finished picture in review. Keep any resized copy labeled as a derivative.

For a film approved on lower-resolution stills, render the sequence once at delivery resolution. Use the corresponding frames from that export. For an [interactive release](interactive.md#check-the-release-build), revisit the recorded poses.

Compare each view at its reviewed size and crop. Check landmark positions, material scale and the display transform. If a glow looks smaller, check whether its radius stayed fixed in pixels as resolution increased. Inspect native pixels for seams, sharpening halos and missing fine edges. Watch the movement for flicker or sudden changes in detail.

These checks verify delivery and cannot grant approval. Keep the verdict tied to the reviewed pictures. Fix packaging from cached masters. Recover only missing or invalid frames.

## Find black flashes

Run [delivery.py](../../scripts/media/delivery.py) from your project folder with Python 3.9+, FFmpeg and ffprobe. It reads existing local files with one video stream. It creates no new media. Set `MASTER` to the film you actually delivered.

```sh
python3 "$R/scripts/media/delivery.py" "$MASTER"
```

Scan once without exceptions. Inspect every flagged passage and its neighbors at playback speed. For intentional fades, pass `--allow-black FIRST LAST` for each approved range from the edit. Allowed passages stay in the report. The scanner counts decoded pictures from 1, even when the project timeline starts at 0. Ranges include both ends. Times in seconds mark the presentation starts of the first and last flagged pictures.

By default a single picture qualifies when at least 98% of its pixels fall below 16 on FFmpeg's 8-bit gray scale. Adjust `--percent` and `--threshold` only against known examples. Dark scenes and letterboxing can trigger the test. A bright overlay can hide a dropout. Review HDR separately.

## Check a derivative against its master

Set `DERIVATIVE` to the copy being checked. Add an audio mode only when it matches the delivery requirements.

```sh
python3 "$R/scripts/media/delivery.py" "$DERIVATIVE" --master "$MASTER"
```

The first file gets the black scan. Use `--master` for the same edit at the same cadence, including a resize. The check compares decoded frame counts and absolute presentation times in order. It also compares video stream durations if both are available. A null `duration_delta_s` means the last frame's end was unverified. The default tolerance is zero. If a container rounds to milliseconds, allow a measured rounding error such as `--pts-tolerance 1/2000` seconds. Matching times alone cannot detect substituted pictures.

Omit `--audio` for picture checks alone. Both audio modes require one timestamped mix in each file and report both comparisons.

- **copy** requires identical codec, codec configuration when present, ordered packet payloads, packet presentation times, reported packet durations and decoded samples. The packet digest hashes the sequence of binary SHA-256 payload hashes. Repacketizing or rounding timestamps can fail this strict check even when the samples match.
- **pcm** requires matching sample rate, channel count, layout and SHA-256 of the decoded 64-bit floating-point samples. Unlabeled one- and two-channel tracks are treated as mono and stereo. This mode allows lossless codec changes. It ignores packet timing, so a shifted track can pass. Check sync separately. Lossy re-encoding and differences in padding can change the samples.

Exit 0 means the requested checks passed. Exit 1 reports unexpected black frames or a comparison mismatch in JSON. Exit 2 means the check could not run reliably. Use [world.py verify and cadence](../tools.md) to check the planned runtime, held pictures and any audio mix length. Watch the delivered file. If it includes sound, listen for sync and continuity through any cuts.
