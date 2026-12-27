"""Aerosol along sightlines to rock and volumetric cloud in the valley."""

import bpy

from .shaders import operations

# Linear reflectances. Let the western light supply most of the orange.
SKYLIGHT = (0.043, 0.086, 0.159, 1)
DUST = (1.66, 0.567, 0.14, 1)


def haze(tree, connect, op, depth, geo, z, surface):
    """Mix the rock surface with the light scattered into the camera ray."""
    add, mul, remap, mix = operations(tree, connect, op)

    # Incoming points back to the lens. Compare it to the reversed solar
    # direction to get the chord length, including directly over the disk.
    angle = connect(
        tree,
        "VectorMath",
        **{
            "0": geo["Incoming"],
            "1": (-0.00872, -0.99854, -0.05334),
        },
    )
    angle.operation = "DISTANCE"
    chord = angle.outputs["Value"]
    chord2 = mul(chord, chord)

    # Peak-normalized Henyey-Greenstein lobes for dust and finer aerosol.
    def lobe(g):
        return op(tree, "POWER", add(1, mul(chord2, g / (1 - g) ** 2)), -1.5)

    # Aerosol in the mountain shadow scatters diffuse skylight. Only
    # the directly sunlit fraction of the column sees the solar disc.
    fraction = connect(tree, "Attribute")
    fraction.attribute_name = "Sunlit path"
    lit = fraction.outputs["Fac"]
    halo = add(
        mul(mul(1.23, lit), lobe(0.98)), mul(add(0.22, mul(0.41, lit)), lobe(0.949))
    )
    view = connect(tree, "CameraData").outputs["View Distance"]
    # The haze grows denser into the basin, then thickens again beyond
    # the pass. Integrate each linear density ramp along the ray. Sample
    # its vertical exponential at the ramp's density-weighted midpoint.
    path = mul(view, 1 / 5300)
    far = op(tree, "MAXIMUM", add(path, -0.90), 0)
    height = op(tree, "EXPONENT", mul(z, -2 / (3 * 540)), 0)
    # The distant peaks rise above the inversion. The air becomes
    # clearer at the head of the cirques than at the foot of the walls.
    # A higher suspended layer hangs over the eastern cirque. Limit
    # it to the air beyond the main pass to keep the nearer face clear.
    layer = remap(z, 50, 355, 1.0, 0.68 if depth == 7650 else 0.43)
    density = 1.70 if depth == 7650 else 1.21
    dust = add(mul(0.145, mul(path, path)), mul(mul(density, layer), mul(far, far)))
    # Fine suspended droplets above the inversion catch the warm sky
    # across the basin. Integrate the layer only out to the rock.
    inversion = mul(remap(view, 3870, 4760), remap(z, 191, -85))
    dust = add(dust, mul(0.031, inversion))
    tau = add(mul(0.007, path), mul(height, dust))
    weight = op(tree, "SUBTRACT", 1, op(tree, "EXPONENT", mul(-1, tau), 0))
    # Atmospheric scattering is integrated to the surface independently
    # of the illumination of the last few metres inside individual cracks.
    color = mix(SKYLIGHT, DUST, mul(halo, remap(view, 2400, 6900, 0.24, 1.0)))
    color = mix(color, (0.61, 0.251, 0.108, 1), mul(0.037, inversion))
    air = connect(tree, "Emission", Color=color)
    camera = connect(tree, "LightPath").outputs["Is Camera Ray"]
    veil = mul(camera, weight)
    final = connect(
        tree, "MixShader", **{"0": veil, "1": surface.outputs[0], "2": air.outputs[0]}
    )
    connect(tree, "OutputMaterial", Surface=final.outputs[0])


def cloud(scene, connect, op):
    """A single valley inversion. All scattering and occlusion run in Cycles."""
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 3560, 140))
    bank = bpy.context.object
    bank.name = "Valley cloud"
    bank.scale = (1860, 2310, 980)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bank.display_type = "WIRE"
    mat = bpy.data.materials.new("Inversion · water droplets")
    bank.data.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def add(a, b):
        return op(tree, "ADD", a, b)

    def mul(a, b):
        return op(tree, "MULTIPLY", a, b)

    def ramp(a, lo, hi):
        node = connect(tree, "MapRange", Value=a, **{"From Min": lo, "From Max": hi})
        node.interpolation_type = "SMOOTHSTEP"
        return node.outputs[0]

    pos = connect(tree, "NewGeometry").outputs["Position"]
    x, y, z = connect(tree, "SeparateXYZ", Vector=pos).outputs
    coord = connect(
        tree,
        "Mapping",
        Vector=pos,
        Rotation=(0.03, -0.12, 0.36),
        Scale=(0.82, 0.89, 1.51),
    ).outputs[0]

    def plume(size, octaves):
        n = connect(
            tree,
            "TexNoise",
            Vector=coord,
            Scale=1 / size,
            Detail=octaves,
            Roughness=0.62,
        )
        return add(n.outputs["Fac"], -0.5)

    # Rising banks in the lee of the cliffs. The drier air on the near
    # side of the pass clears below the elbows of the foreground rock.
    shear = add(mul(plume(272, 3), 174), mul(plume(110, 4), 117))
    drift = mul(plume(37, 5), 41)
    height = add(-275, mul(112, ramp(y, 3760, 4570)))
    height = add(height, mul(-49, ramp(x, -324, -23)))
    height = add(height, mul(55, ramp(x, 18, 180)))
    height = add(height, mul(-83, ramp(x, 192, 377)))
    height = add(height, mul(49, ramp(x, -210, -404)))
    height = add(height, mul(68, ramp(y, 4500, 4870)))
    bank_top = add(add(height, shear), drift)
    above = op(tree, "SUBTRACT", bank_top, z)
    # Thinning air at the edge of the basin leaves the projecting
    # buttresses dry. An eddy carries one tongue over the western spur.
    front = add(3650, mul(159, ramp(x, -201, 12)))
    front = add(front, mul(604, ramp(x, 80, 288)))
    front = add(front, mul(410, plume(470, 5)))
    mass = mul(ramp(above, -1, 15), ramp(op(tree, "SUBTRACT", y, front), -127, 96))
    # Thermals draw scraps of thinner cloud upward from the left.
    # A nearby layer trails the updraft through the western gap.
    lower = add(add(-201, mul(108, ramp(x, -216, -353))), mul(103, plume(147, 6)))
    wisp = ramp(op(tree, "SUBTRACT", lower, z), 0, 28)
    wisp = mul(wisp, mul(ramp(y, 3200, 3410), ramp(y, 3870, 3650)))
    wisp = mul(wisp, ramp(x, -70, -208))
    mass = add(
        mul(mass, ramp(plume(224, 4), -0.25, -0.021)),
        mul(0.041, mul(wisp, ramp(plume(168, 5), -0.119, 0.062))),
    )
    moisture = ramp(add(shear, drift), -73, 106)
    slot = mul(ramp(x, -208, -96), ramp(x, 108, 26))
    dry = mul(slot, mul(ramp(y, 3330, 3540), ramp(y, 4190, 3980)))
    mass = mul(mass, add(1, mul(-0.86, dry)))
    density = mul(mass, add(0.0021, mul(0.057, moisture)))
    # Low, dry air descends from the near saddle. A thinner layer
    # in the middle leaves space between the cloud fronts.
    lapse = ramp(add(mul(plume(383, 4), 2.73), mul(plume(96, 4), 0.84)), -0.36, 0.35)
    density = mul(density, add(0.15, mul(1.58, lapse)))
    # A cold pool under the drifting cap extends to the valley floor.
    # Limit its width to the sheltered basin. Where the wind picks
    # up across the shoulders, the remaining vapour separates into wisps.
    basin = mul(ramp(x, -284, -105), ramp(x, 273, 165))
    pool = mul(basin, mul(ramp(y, 3920, 4230), ramp(y, 4800, 4550)))
    level = add(-238, add(mul(0.68, shear), mul(0.36, drift)))
    level = add(level, mul(58, ramp(y, 4110, 4460)))
    fog = mul(ramp(op(tree, "SUBTRACT", level, z), -4, 31), pool)
    density = add(density, mul(0.020, fog))
    # Only the lower basin can sustain condensed water.
    ceiling = add(25, mul(8, ramp(x, -227, -421)))
    density = mul(density, ramp(op(tree, "SUBTRACT", ceiling, z), 0, 54))
    droplets = connect(
        tree,
        "VolumeScatter",
        Density=density,
        Color=(0.956, 0.984, 0.998, 1),
        Anisotropy=0.24,
    )
    # Skip turbulence samples where neither the rear bank nor the
    # foreground tongues can contain water. Keep the same step length.
    wet = mul(op(tree, "GREATER_THAN", y, 3000), op(tree, "LESS_THAN", z, 40))
    cloud = connect(tree, "MixShader", **{"0": wet, "2": droplets.outputs[0]})
    connect(tree, "OutputMaterial", Volume=cloud.outputs[0])
    scene.cycles.volume_bounces = 3
    scene.cycles.volume_max_steps = 380
    scene.cycles.volume_step_rate = 2.45
