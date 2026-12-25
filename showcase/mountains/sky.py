"""Camera-visible sunset on the unit sphere. Colors are scene-linear RGB."""

from math import exp, radians, sin


def build(tree, ray, radius, connect, op):
    """Return the world color for an outward ray and its chord distance to the sun."""

    def mul(a, b):
        return op(tree, "MULTIPLY", a, b)

    def add(a, b):
        return op(tree, "ADD", a, b)

    def fade(value, start, end):
        node = connect(tree, "MapRange", Value=value, **{"From Min": start, "From Max": end})
        node.interpolation_type = "SMOOTHSTEP"
        return node.outputs[0]

    def mix(a, b, amount):
        return connect(tree, "MixRGB", Fac=amount, **{"1": a, "2": b}).outputs[0]

    def field(x, z, offset, detail):
        uv = connect(tree, "CombineXYZ", X=x, Y=z, Z=offset)
        return connect(
            tree, "TexNoise", Vector=uv.outputs[0], Scale=1, Detail=detail, Roughness=0.54
        ).outputs["Fac"]

    x, _, z = connect(tree, "SeparateXYZ", Vector=ray).outputs
    # Above the dense amber layer, the cool sky starts to show through.
    haze = mix((0.93, 0.372, 0.083, 1), (0.615, 0.232, 0.113, 1), fade(z, 0.02, 0.099))
    sky = mix(haze, (0.374, 0.249, 0.303, 1), fade(z, 0.073, 0.158))

    # Wind shear bends the long filaments. Smaller eddies pull some tails
    # apart while pinching others together into denser folds.
    wind = field(mul(x, 15), mul(z, 34), 3.41, 2.4)
    height = add(add(z, mul(x, 0.035)), mul(wind, 0.011))
    eddies = field(mul(x, 64), mul(height, 104), 4.27, 3.1)
    height = add(height, mul(add(eddies, -0.5), 0.0029))

    def ice(u, v):
        veil = field(mul(u, 11), mul(v, 151), 7.18, 4.2)
        wisps = field(mul(u, 72), mul(v, 367), 0.82, 3.3)
        return add(veil, mul(add(wisps, -0.5), 0.84))

    threads = field(mul(x, 231), mul(height, 973), 5.68, 2.5)
    density = add(ice(x, height), mul(add(threads, -0.5), 0.57))
    density = add(density, mul(add(wind, -0.5), 0.38))
    cover = mul(fade(density, 0.546, 0.758), fade(radius, 0.018, 0.108))

    streak = field(mul(x, 29), mul(height, 105), 5.6, 6.1)
    tint = mix((1, 0.637, 0.292, 1), (0.268, 0.133, 0.139, 1), fade(streak, 0.38, 0.69))
    front = field(mul(x, 5.6), mul(height, 28.5), 44.1, 4.7)
    moisture = fade(add(front, mul(wind, 0.44)), 0.66, 0.89)
    clouds = mul(moisture, add(mul(cover, 0.52), mul(0.36, fade(wind, 0.4, 0.75))))
    sky = mix(sky, tint, clouds)

    # Wide forward scattering through dust, then the much smaller aureole.
    # Blend towards finite radiances to keep the warm channels below clipping.
    def falloff(rate):
        return op(tree, "POWER", exp(1), mul(radius, -rate))

    turbulence = add(mul(density, 0.68), mul(streak, 0.32))
    sky = mix(sky, (1.63, 0.802, 0.266, 1), mul(falloff(17.5), add(0.62, mul(0.62, turbulence))))
    sky = mix(sky, (1.54, 0.903, 0.385, 1), falloff(122))

    # The angular limb falls halfway through the optical blur. Use chord
    # distance here too, so no acos precision is lost near the solar axis.
    limb = 2 * sin(radians(0.533) / 4)
    disk = mix((7, 4.2, 1.72, 1), (4.2, 2.9, 1.24, 1), fade(radius, 0, limb))
    horizon = mix(disk, sky, fade(radius, limb - 0.00028, limb + 0.00028))
    # One thin bank extends across the solar limb. Its optical thickness
    # modulates emitted radiance as well as the warm surrounding light.
    filament = field(mul(x, 14), mul(z, 534), 25, 6.5)
    ripples = field(mul(x, 89), mul(height, 1160), 25, 3.1)
    bank = mul(fade(z, 0.041, 0.052), fade(z, 0.065, 0.052))
    drift = mul(bank, fade(add(filament, mul(0.48, ripples)), 0.49, 0.905))
    return mix(horizon, (0.962, 0.411, 0.145, 1), mul(0.62, drift))
