# Fractal branching for trees and lightning

Use recursive forks when the silhouette repeats at several scales. Start with the largest gap in a crown or the main path of a strike. For a specific tree or bolt, place the defining forks from reference before filling in smaller branches.

In Blender 4+, put the installed skill's `scripts` folder on the Python path. [branching.py](../../scripts/branching.py) uses [parts.py](../../scripts/parts.py) to link one editable 3D curve per call. Coordinates and base radius are in metres. The two calls below illustrate independent examples. Use only the branching behavior that fits the subject.

```python
import branching
import parts

bark = parts.mat("Bark", (0.09, 0.055, 0.03), rough=0.8)
tree = branching.branch("Bare tree", (0, 0, 0), (0.6, 0, 7), 0.16, bark,
                        kind="tree", levels=3, seed=17)

channel = parts.mat("Flash", (0.72, 0.84, 1.0), glow=80)
bolt = branching.branch("Strike", (20, 110, 160), (8, 110, 0), 0.06, channel,
                        kind="lightning", levels=2, seed=11)
```

The first spline joins the supplied endpoints. Every smaller spline starts on a parent point and tapers. `levels=0` gives just the lead path. Raise it up to 4 to add generations without changing existing paths. Hold the seed fixed across a shot. Check [projected detail](../scene/detail.md) before adding fine forks.

- **Trees.** The root-to-leader direction biases new growth. Adjust the larger limbs for prevailing wind, weight and gaps in the canopy. These are intersecting tubes. For close shots, build collars and continuous bark at visible unions as in [the olive shoot](../../scripts/window_study/sprig.py). When bending a parent, move the attached roots with it. Check for floating twigs from a second angle.
- **Lightning.** Repeated midpoint displacement gives the channel sharp bends at several scales. Side channels stop short of a plane perpendicular to the main axis at the strike. Check them against actual terrain and nearby objects. Tune the illustrative width and emission for the lens and exposure. Keep the main strike readable with glare disabled and check that the flash lights a cloud or nearby surface. For a moving shot, pulse emission on a stable path. This constructs a visual effect without simulating electrical discharge.
