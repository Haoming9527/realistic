# Fractal branching for trees and lightning

Use recursive forks when the silhouette repeats at several scales. Start with the largest gap in a crown or the main path of a strike. For a specific tree or bolt, place the defining forks from reference before filling in smaller branches.

In Blender 4+, put the installed skill's `scripts` folder on the Python path. [branching.py](../../scripts/branching.py) uses [parts.py](../../scripts/parts.py) to link one editable 3D curve per call.

Supply world coordinates and base radius in metres. `branch` converts them to Blender units using the active scene's `unit_settings.scale_length` and leaves the object scale at one. If the root or strike misses its mark, check the input units. Multiply coordinates read from Blender's world matrix by `scale_length` once to get metres. Leave measurements already in metres unchanged. Check both ends of the first spline against the intended anchors before adjusting the forks.

These optional examples use the project's anchors, radii, materials and seed. Choose the call that fits the subject.

```python
import branching

tree = branching.branch(tree_name, root_m, leader_m, trunk_radius_m, bark,
                        kind="tree", levels=generations, seed=seed)
bolt = branching.branch(bolt_name, cloud_m, strike_m, channel_radius_m, flash,
                        kind="lightning", levels=generations, seed=seed)
```

The first spline joins the supplied endpoints. Every smaller spline starts on a parent point and tapers. `levels=0` gives just the lead path. Raise it up to 4 to add generations without changing existing paths. Hold the seed fixed across a shot. Check [projected detail](../scene/detail.md) before adding fine forks.

- **Trees.** The root-to-leader direction biases new growth. Adjust the larger limbs for prevailing wind, weight and gaps in the canopy. These are intersecting tubes. For close shots, build collars and continuous bark at visible unions as in [the olive shoot](../../scripts/window_study/sprig.py). When bending a parent, move the attached roots with it. Check for floating twigs from a second angle.
- **Lightning.** Repeated midpoint displacement gives the channel sharp bends at several scales. Side channels stop short of a plane perpendicular to the main axis at the strike. Check them against actual terrain and nearby objects. Tune the illustrative width and emission for the lens and exposure. Keep the main strike readable with glare disabled and check that the flash lights a cloud or nearby surface. For a moving shot, pulse emission on a stable path. This constructs a visual effect without simulating electrical discharge.
