# Check cloth stretch and attachment

Use [fabric.py](../../scripts/fabric.py) to check a flag, curtain, sail or garment before rendering. The helper reads vertex positions and never requests pictures. Pick a rest shape with known material lengths. A pre-stretched reference hides that initial stretch. Keep vertex indices and faces stable.

## Sample a Blender mesh

Run from your project folder with a trusted scene. For simulated cloth use a current cache covering the requested times. Include a loaded pose, a reversal and a subframe between keys. The example limits are illustrative. Choose tolerances from the actual textile, its expected load, the mesh resolution and the attachment.

```sh
blender -b rig.blend --python-exit-code 2 --python "$R/scripts/fabric.py" -- \
  --object Flag --rest-frame 1 --frames 2 12.5 36 \
  --pin-group Pinned --max-stretch-pct 1 --max-compression-pct 1 --max-pin 0.001
```

The script reads evaluated world positions, fixes triangulation at the rest frame, checks polygon connectivity at each sample and restores the original time. It uses weight 1 vertices in the named group. Pins default to fixed world positions. For a moving pole add `--anchor Pole` to carry their rest offsets with that object. Omit the pin group and pin limit for an unattached piece. Distances are in Blender world units.

## Check exported geometry

Python 3.9+ needs only the standard library. Save this example as `cloth.json`.

```json
{
  "rest": [[0,0,0], [1,0,0], [0,1,0]],
  "triangles": [[0,1,2]],
  "pins": [0,2],
  "samples": [
    {"frame": 8.5, "vertices": [[0,0,0], [1.005,0,0], [0,1,0]]}
  ]
}
```

```sh
python3 "$R/scripts/fabric.py" cloth.json --max-stretch-pct 1 --max-pin 0.001
```

Use zero-based indices, finite XYZ triples in one unit system and distinct numeric frame times. Each sample inherits the rest triangles. Supplying `triangles` again checks exact connectivity. For moving attachments supply each sample’s `pin_targets` as XYZ triples in pin order. The example gives 0.5% stretch with zero compression and pin drift.

## Interpret the worst locations

Two edge vectors define a local plane on each triangle. The singular values of the map from rest to sample give the largest and smallest length ratios over all in-plane directions. A rigid fold preserves both ratios. Shear can change both even when individual edge checks look acceptable.

The JSON reports the worst positive extension and shortening in percent, plus maximum pin drift when applicable. Each includes a frame and a triangle or vertex index. Omit limits for a report alone. Exit 0 means reported or within limits, 1 means a supplied limit was exceeded and 2 indicates invalid input, including collapsed triangles.

Check the flagged triangle against its neighbors. For an inextensible flag, rotate each strip about a shared fold and carry its rest lengths along the cloth. For pin drift, check the anchor space, weights and update order. Retest the same times. A pass covers only sampled times and says nothing about collision, self-intersection or the realism of the wind.


## When motion is sound but the cloth still looks stiff

Follow the cloth from its supports. Where does it pull taut, compress or hang free? On a bent knee the front stretches and folds gather behind it. A curtain may hang straight below a tie and bunch tightly at the attachment. Compare the loaded and slack areas at the same scale. Evenly spaced ridges across both can make cloth look rigid.

If the crease exists, [project its width through the shutter](../scene/detail.md). Check which side of each lip faces the key and which side can actually see it. A large fill can give both sides the same value. If lighting can change, test a plausible raking light with [paths to the visible cloth](lightpath.md). Check that nearby surfaces keep their tone. If the whole contour is wrong, check the cut and support before adjusting the light.
