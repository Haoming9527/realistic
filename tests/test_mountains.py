"""Check terrain inputs and the doorway without invoking Blender or downloading terrain."""

import importlib.util
import unittest
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("PIL"), "Pillow required for the ridge check"
)
class Doorway(unittest.TestCase):
    def test_mist_maps_cover_the_valley(self):
        from PIL import Image

        media = Path(__file__).resolve().parents[1] / "web/media"
        for suffix, scale in [("", 1), ("-4k", 2)]:
            with (
                self.subTest(suffix=suffix),
                Image.open(media / f"mountains-depth{suffix}.png") as depth,
            ):
                self.assertEqual(depth.mode, "L")
                self.assertEqual(depth.size, (1920 * scale, 1460 * scale))
                self.assertIsNone(
                    depth.crop((0, 0, depth.width, 590 * scale)).getbbox()
                )
                # The valley must have solid rock behind the mist, including
                # near crags in front of the first volume sample at 3160 m.
                near, far = depth.crop((0, 955 * scale, *depth.size)).getextrema()
                self.assertGreater(near, 0)
                self.assertLess(near * 50, 3160)
                self.assertGreater(far * 50, 5000)
        with Image.open(media / "mountains-sun.png") as sun:
            self.assertEqual(sun.mode, "L")
            self.assertEqual(sun.size, (681, 381))
            low, high = sun.getextrema()
            self.assertLess(low * 690 / 255 - 400, 0)
            self.assertGreater(high * 690 / 255 - 400, 0)
        with Image.open(media / "mountains-wind.png") as wind:
            self.assertEqual(wind.mode, "RGB")
            self.assertEqual(wind.size, sun.size)
            floor, clearance, blocker = wind.getextrema()
            self.assertLess(floor[0], floor[1])
            self.assertGreater(clearance[1], floor[1])
            self.assertEqual(blocker, (0, 255))

    def test_entrance_and_valley_share_one_landscape(self):
        import re
        from PIL import Image

        web = Path(__file__).resolve().parents[1] / "web"
        html = (web / "index.html").read_text(encoding="utf-8")
        tags = re.findall(r'<img\s[^>]*src="media/optimized/ridge-1920\.webp"[^>]*>', html)
        self.assertEqual(len(tags), 2)
        for attr in ("sizes", "srcset"):
            values = [re.search(rf'{attr}="([^"]+)"', tag)[1] for tag in tags]
            self.assertEqual(values[0], values[1])
        candidates = re.search(r'srcset="([^"]+)"', tags[0])[1].split(",")
        self.assertEqual(len(candidates), 4)
        for entry, width in zip(candidates, (960, 1440, 1920, 3840)):
            path, descriptor = entry.split()
            self.assertEqual(descriptor, f"{width}w")
            with Image.open(web / path) as ridge:
                self.assertEqual(ridge.size, (width, width * 1460 // 1920))
        script = (web / "air.js").read_text(encoding="utf-8")
        for kind in ("depth", "depth-4k", "sun", "wind"):
            name = f"media/mountains-{kind}.png"
            self.assertIn(name, script)
            self.assertTrue((web / name).is_file())

    def test_published_landscape_preserves_the_entrance_relief(self):
        from PIL import Image

        from showcase.mountains.check import measure

        media = Path(__file__).resolve().parents[1] / "web/media"
        self.assertLess(
            (media / "mountains-mobile-4k.webp").stat().st_size,
            (media / "mountains-4k.webp").stat().st_size / 2,
        )
        with Image.open(media / "arch.png") as arch:
            for suffix, scale in [("", 1), ("-4k", 2), ("-mobile-4k", 2)]:
                with (
                    self.subTest(suffix=suffix),
                    Image.open(media / f"mountains{suffix}.webp") as scene,
                ):
                    self.assertEqual(scene.size, (1920 * scale, 1460 * scale))
                    self.assertTrue(
                        measure(
                            arch.convert("RGB"), scene.convert("RGB"), match_relief=True
                        )
                    )

    def test_4k_depth_resolves_edges_between_standard_samples(self):
        from PIL import Image, ImageChops

        media = Path(__file__).resolve().parents[1] / "web/media"
        with (
            Image.open(media / "mountains-depth.png") as base,
            Image.open(media / "mountains-depth-4k.png") as detail,
        ):
            # Pixel-center rays should agree on broad surfaces. At a ridge
            # they can strike different slopes, unlike nearest upsampling.
            replicated = base.resize(detail.size, Image.Resampling.NEAREST)
            histogram = ImageChops.difference(detail, replicated).histogram()
            total = sum(histogram)
            self.assertGreater(sum(histogram[:2]), total * 0.98)
            self.assertGreater(sum(histogram[3:]), 100)

    def test_color_changes_can_preserve_ridge_detail(self):
        from PIL import Image

        from showcase.mountains.check import compare_relief

        with Image.open(
            Path(__file__).resolve().parents[1] / "web/media/arch.png"
        ) as source:
            artwork = source.convert("RGB")

        def original(x, y):
            return artwork.getpixel((x, y))

        def cooler(x, y):
            r, g, b = original(x, y)
            return r * 0.72, g * 0.94, b + 14

        self.assertTrue(compare_relief(original, cooler))
        self.assertFalse(compare_relief(original, lambda x, y: (158, 91, 65)))


@unittest.skipUnless(
    importlib.util.find_spec("numpy"), "NumPy required for the terrain builder"
)
class Survey(unittest.TestCase):
    def test_shade_follows_projecting_rock_above_the_snow_surface(self):
        import numpy as np

        from showcase.mountains.cirque import local_shelter

        rows, cols = np.mgrid[:66, :78].astype(float)
        snow = np.stack((cols, rows, 0.25 * cols), axis=-1)
        patch = np.s_[4:-4, 6:-6]
        extent = np.ones(rows[patch].shape)
        self.assertLess(local_shelter(snow, patch, extent).max(), 1e-6)
        snow[:, 40:46, 2] += 10
        near = local_shelter(snow, patch, extent)
        self.assertGreater(near[34, 36], 0.25)
        self.assertLess(near[34, 43], near[34, 36])
        self.assertLess(near[34, 10], 1e-6)
        self.assertLessEqual(near.max(), 1)
        self.assertEqual(near[1, :].max(), 0)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for terrain")
    def test_cliff_maps_require_the_digest_for_the_correct_channel(self):
        from hashlib import sha256
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from showcase.mountains import terrain

        def fetch(url):
            return url.rsplit("/", 1)[-1].encode("ascii")

        files = {
            channel: f"marble_cliff_05_{channel}_1k.jpg"
            for channel in ("ao", "diff", "disp")
        }
        self.assertEqual(files.keys(), terrain.CLIFF_SHA256.keys())
        digests = {k: sha256(fetch(v)).hexdigest() for k, v in files.items()}
        with (
            TemporaryDirectory() as tmp,
            patch.object(terrain, "fetch", fetch),
            patch.object(terrain, "CLIFF_SHA256", digests),
        ):
            folder = Path(tmp)
            terrain.cliff(folder)
            self.assertEqual(
                {f.name: f.read_bytes() for f in folder.iterdir()},
                {name: fetch(name) for name in files.values()},
            )
            # An incorrect but intact channel must not replace the existing file.
            with (
                patch.object(terrain, "fetch", lambda url: fetch(files["ao"])),
                self.assertRaisesRegex(ValueError, files["diff"]),
            ):
                terrain.cliff(folder)
            self.assertEqual(
                (folder / files["diff"]).read_bytes(), fetch(files["diff"])
            )

    def test_close_rock_keeps_its_contact_point_and_resolves_the_broken_edge(self):
        import numpy as np

        from showcase.mountains.blocks import weather

        for diameter in (8, 36, 95):
            vertices, faces = weather(np.random.default_rng(2626), diameter)
            a, b, c = vertices[faces.T]
            # Every face points away from the origin on the parent rock.
            # Each radial ray has one intersection. All edges are shared.
            outward = np.einsum("ij,ij->i", np.cross(b - a, c - a), a)
            self.assertGreater(outward.min(), 0.0)
            pairs = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
            _, uses = np.unique(np.sort(pairs, axis=1), axis=0, return_counts=True)
            self.assertTrue(np.all(uses == 2))
            lengths = np.linalg.norm(a - b, axis=1) * diameter * 0.5
            self.assertLess(np.percentile(lengths, 90), 2.1)

    def test_bedding_cuts_leave_the_heel_and_face_orientation_intact(self):
        import numpy as np

        from showcase.mountains.blocks import bedded, weather

        for span in (8, 24, 64):
            vertices, faces = weather(np.random.default_rng(3750), span)
            intact = vertices.copy()
            bedded(vertices, span)
            if span == 8:
                np.testing.assert_array_equal(vertices, intact)
                continue
            self.assertGreater(np.abs(vertices - intact).max(), 0.01)
            x, y, z = intact.T
            # A cut may wrap under an overhang. Check both the rear
            # heel and the central footprint where the block rests.
            heel = (y >= 0.24) & (z < -0.21)
            sole = (np.abs(x) + 0.75 * np.abs(y) < 0.17) & (z < -0.21)
            for region in (heel, sole):
                self.assertTrue(region.any())
                np.testing.assert_array_equal(vertices[region], intact[region])
            toe = (y < -0.1) & (z < -0.2)
            self.assertGreater(np.abs(vertices[toe] - intact[toe]).max(), 0.01)
            a, b, c = vertices[faces.T]
            outward = np.einsum("ij,ij->i", np.cross(b - a, c - a), a)
            self.assertTrue(np.all(outward > 0))

    def test_chips_break_exposed_faces_but_spare_the_supporting_bed(self):
        import numpy as np

        from showcase.mountains.blocks import weather

        for seed in (3120, 1830):
            xyz, faces = weather(np.random.default_rng(seed), 62)
            # Store the vertices at the precision of a Blender mesh several
            # kilometres from the lens. Thin corners must survive this step.
            world = (xyz * [7, 4, 3] + [145, 3550, -258]).astype(np.float32)
            a, b, c = world[faces.T]
            normal = np.cross(b - a, c - a)
            area = np.linalg.norm(normal, axis=1)
            self.assertGreater(area.min(), 0)
            normal /= area[:, None]

            # Count changes of direction between the two sides of each edge.
            edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
            edges.sort(axis=1)
            order = np.lexsort(edges.T)
            first, second = order.reshape(-1, 2).T // 3
            height = xyz[edges[order[::2]], 2].mean(axis=1)
            dot = np.einsum("ij,ij->i", normal[first], normal[second])
            bent = dot < np.cos(np.radians(4))
            self.assertGreater(bent[height > 0.23].mean(), 0.25)
            self.assertLess(bent[height < -0.5].mean(), 0.10)

    def test_fine_silhouette_features_do_not_extrude_down_the_face(self):
        import numpy as np

        from showcase.mountains.spurs import register

        x = np.arange(200)
        profile = np.full(len(x), 915.0, dtype=np.float32)
        profile[94:99] -= 7
        profile[107:110] += 3
        base = np.broadcast_to(915 + np.arange(500)[:, None], (500, len(x)))
        matched = register(base.astype(np.float32), profile)
        np.testing.assert_allclose(matched[0], profile, atol=0.001)
        self.assertTrue(np.all(np.diff(matched, axis=0) > 0))
        np.testing.assert_allclose(matched[300:], base[300:], atol=0.04)

    def test_close_joints_open_the_rim_and_continue_down_the_face(self):
        import numpy as np

        from showcase.mountains.spurs import joints

        east = np.arange(-100, 100, 0.25, dtype=np.float32)
        along = np.broadcast_to(
            -np.arange(140, dtype=np.float32)[:, None], (140, len(east))
        )
        wall = np.zeros_like(along)
        rim = np.zeros_like(east)
        for name in ("South col", "Near buttress"):
            with self.subTest(name=name):
                cut, top = joints(name, east, along, wall, rim, 0.4)
                # In this flat section the channel and camera-space dip
                # start together. Each joint then follows its own dip.
                # The lower, eroded opening can be wider than its narrow rim.
                self.assertGreater(top.max(), 4)
                self.assertTrue(np.all(cut[0, top > 0] < 0))
                self.assertLessEqual(abs(east[top.argmax()] - east[cut[0].argmin()]), 1)
                self.assertLess(cut[12].min(), -3)
                self.assertFalse(np.array_equal(cut[0] < 0, cut[12] < 0))
                np.testing.assert_array_equal(cut[-1], 0)
        for name in ("Western spur", "High saddle", "East shoulder"):
            rock, line = joints(name, east, along, wall, rim, 0.4)
            np.testing.assert_array_equal(rock, 0)
            np.testing.assert_array_equal(line, 0)

    def test_loose_rock_rests_on_a_shelf_and_clears_the_drop(self):
        import numpy as np

        from showcase.mountains.spurs import deposits

        row, col = np.mgrid[:64, :76].astype(np.float32)
        visible = np.ones_like(col, dtype=bool)
        loose = np.ones_like(row)
        dye = np.zeros_like(row)

        def deposit(slope):
            rock = np.stack((col, row, slope * row), axis=-1)
            return deposits(rock, loose, dye, visible, np.random.default_rng(5), 0.3)

        points, widths, _, axes = deposit(0.5)
        self.assertGreater(len(points), 50)
        self.assertTrue(np.all(np.diff(widths) <= 0.0))
        np.testing.assert_allclose(points[:, 2], 0.5 * points[:, 1])
        # At least one lateral coordinate stays on a measured mesh line.
        on_edge = np.isclose(points[:, :2], np.rint(points[:, :2]))
        self.assertTrue(on_edge.any(axis=1).all())
        np.testing.assert_allclose(np.linalg.det(axes), 1.0, atol=1e-6)
        self.assertEqual(len(deposit(3.0)[0]), 0)

    def test_shadows_limit_the_sunlit_air_before_the_camera(self):
        import numpy as np

        from showcase.mountains import aerial

        # Sun points down the valley. The crest rises 20 m above the
        # camera, shading a low sightline and clearing the high one.
        x = np.arange(-4.0, 4.0, 3.0, dtype=np.float32)
        ridge = np.column_stack((x, np.full_like(x, 1040.0), np.full_like(x, 20.0)))
        sun = (0.0, 1.0, 0.05)
        grid = aerial.integrate(aerial.horizon([ridge], sun), sun, cols=65, rows=33)
        rays = np.array(
            [[0, 800, 0], [0, 800, 40], [0, 400, 0], [80, 800, 0]], np.float32
        )
        low, high, before, clear = aerial.sample(grid, rays)
        self.assertLess(low, 0.82)
        self.assertGreater(low, 0.45)
        self.assertGreater(high, 0.99)
        self.assertGreater(before, 0.99)
        self.assertGreater(clear, 0.95)
        self.assertTrue((grid >= 0.0).all() and (grid <= 1.0001).all())

    def test_shadows_include_only_terrain_beyond_each_air_sample(self):
        import numpy as np

        from showcase.mountains import aerial

        blockers = np.array([[0, 80, 53], [0, 400, 36], [0, 640, 34]], np.float32)
        h, k = aerial.horizon([blockers], (0.0, 1.0, 0.0))
        m = aerial.ACROSS // 2
        np.testing.assert_array_equal(h[[0, 2, 7], m], [53, 36, 34])
        np.testing.assert_array_equal(k[[0, 2, 7], m], [1, 5, 8])
        self.assertLess(h[9, m], -1000)

    def test_tributaries_collect_in_a_fold_and_deepen_downhill(self):
        import numpy as np

        from showcase.mountains.face import _drainage

        row, col = np.mgrid[:400, :420].astype(np.float32)
        trough = 30.0 - 0.33 * np.abs(col - 202)
        water, _, slope = _drainage(col, row, trough, np.ones_like(col))
        self.assertGreater(water[120, 202], water[120, 102] * 3.0)
        self.assertGreater(water[120, 202], water[360, 202] * 3.0)
        self.assertFalse((slope[1:] == 0).any())
        dry, rock, _ = _drainage(col, row, trough, np.zeros_like(col))
        np.testing.assert_array_equal(dry, 0.0)
        np.testing.assert_array_equal(rock, 0.0)

    def test_wind_scours_a_rib_and_leaves_the_adjoining_hollow(self):
        import numpy as np

        from showcase.mountains.deposits import scour

        row, col = np.mgrid[:120, -100:101].astype(np.float32)
        wall = np.stack((col, row, 0.57 * row + 5 * np.cos(col * np.pi / 35)), axis=-1)
        deposit = scour(wall, np.ones_like(row))
        self.assertLess(deposit[65, 100], 0.1)
        self.assertGreater(deposit[65, 135], 0.9)
        np.testing.assert_array_equal(scour(wall, np.zeros_like(row)), 0)

    def test_ravines_join_before_debris_starts_to_settle(self):
        import numpy as np

        from showcase.mountains.face import _drainage, ravines

        level, east = np.mgrid[-180:181, -310:311].astype(np.float32)
        # Two convergent valleys on an inclined rock face, with no
        # prescribed channel positions passed to the erosion solver.
        fold = np.maximum(0.0, level - 12.0) * 0.64
        base = -0.72 * np.abs(np.abs(east) - fold)
        rain = np.ones_like(base)
        zeros = np.zeros_like(east)
        area, settled, slope = _drainage(east, level, base, rain)

        def streams(i):
            return np.count_nonzero(np.diff((area[i] > 350).astype(int)) > 0)

        self.assertEqual(streams(280), 2)
        self.assertEqual(streams(150), 1)
        self.assertAlmostEqual(
            float(area[slope == 0].sum() / rain.sum()), 1.0, places=4
        )
        self.assertAlmostEqual(float(settled[260:].max()), 0.0, places=6)
        self.assertGreater(settled[:80].max(), 1)
        cut, fan = ravines(east, level, zeros, base, rain, zeros)[:2]
        self.assertGreater(cut[150, 310], cut[150, 110] + 11.0)
        # Across the active bed, stronger flow should continue to incise
        # the centre even where both banks have large catchments.
        for bank in (300, 320):
            self.assertGreater(cut[150, 310], cut[150, bank] + 1.0)
        for bank in (285, 335):
            self.assertLess(fan[50, 310], fan[50, bank] - 0.25)
        self.assertGreater(fan[50].max(), 0.7)
        np.testing.assert_array_equal(fan[260:], 0.0)
        np.testing.assert_array_equal(
            ravines(east, level, zeros, base, zeros, zeros)[1], 0.0
        )

    def test_beds_continue_across_ribs_and_break_at_channels(self):
        import numpy as np

        from showcase.mountains.face import limestone

        level, east = np.mgrid[-120:160, -95:96].astype(np.float32)
        bare = np.zeros_like(level)
        channel = (abs(east) < 4).astype(np.float32)
        fan = (level < -65).astype(np.float32)
        plane = (east, level, bare, bare, bare)
        relief, bed = limestone(*plane, bare, bare)
        cut, exposed = limestone(*plane, channel, fan)
        self.assertGreater(np.ptp(relief), 1.0)
        self.assertTrue(np.isfinite(cut).all())
        self.assertTrue(np.all((exposed >= 0) & (exposed <= 1)))
        sheltered = (fan == 0) & (channel == 0)
        np.testing.assert_array_equal(relief[sheltered], cut[sheltered])
        for area in (fan > 0, channel > 0):
            self.assertLess(exposed[area].mean(), 0.4 * bed[area].mean())

    def test_small_notches_in_a_snowy_crest_fade_within_two_wavelengths(self):
        import numpy as np

        from showcase.mountains.cirque import fit_rim

        x = np.arange(997, dtype=np.float32)
        top = 1500 - 0.14 * x + 3 * np.sin(x * 0.04)
        slope = top + 19 + np.arange(150, dtype=np.float32)[:, None]
        notches = np.abs(np.sin(x * np.pi / 8)) ** 6
        target = top + 2.5 * (notches - notches.mean())
        smooth = fit_rim(slope.copy(), top)
        jagged = fit_rim(slope.copy(), target)
        np.testing.assert_allclose(jagged.min(axis=0), target, atol=0.002, rtol=0)
        self.assertGreater(np.diff(jagged, axis=0).min(), 0)
        difference = (jagged - smooth)[:, 100:-100]
        self.assertGreater(difference[0].std(), 0.75)
        self.assertLess(difference[16].std(), 0.02)

    def test_drift_bridges_a_gully_but_leaves_the_rock_rib_exposed(self):
        import numpy as np

        from showcase.mountains.cirque import drift

        y, x = np.mgrid[-80:81, -126:127].astype(np.float32)
        wall = np.zeros_like(x)
        chips = 0.05 * np.cos(0.56 * x + 0.1 * y)
        ridge = 5 * np.exp(-(((x - 15) / 2.2) ** 2))
        gully = -2 * np.exp(-(((x + 15) / 2.2) ** 2))
        rock = chips + ridge + gully
        args = (rock, chips, x[0], y[:, 0])
        bare, _, _, _, dry = drift(wall, np.zeros_like(x), *args)
        surface, cover, _, _, damp = drift(wall, np.full_like(x, 0.5), *args)
        np.testing.assert_array_equal(dry, 0)
        self.assertTrue(np.all((0 <= damp) & (damp <= 1)))
        self.assertGreater(damp.max(), 0.1)
        self.assertEqual(damp[cover > 0.99].max(), 0.0)
        self.assertTrue(np.all(surface >= bare))
        self.assertTrue(np.all((0 <= cover) & (cover <= 1)))
        self.assertGreater(np.min((surface - bare)[x == -15]), 1.0)
        self.assertGreater(np.min(cover[x == -15]), 0.9)
        np.testing.assert_array_equal(surface[x == 15], bare[x == 15])
        np.testing.assert_array_equal(cover[x == 15], 0)

    def test_slides_expose_old_ice_only_where_snow_survives(self):
        import numpy as np

        from showcase.mountains.cirque import avalanche_tracks

        y, x = np.mgrid[-480:210, -197:291].astype(np.float32)
        rock = np.zeros_like(x)
        for depth in (0.0, 6.0):
            bed = rock.copy()
            pack = np.full_like(x, depth)
            exposed = rock.copy()
            avalanche_tracks(bed, pack, rock, rock, x[0], y[:, 0], exposed)
            self.assertTrue(np.all(pack >= 0))
            self.assertTrue(np.all((exposed >= 0) & (exposed <= 1)))
            np.testing.assert_array_equal(exposed[pack == 0], 0)
            if depth == 0:
                np.testing.assert_array_equal(pack, 0)
            else:
                # The cut and its displaced side bank must both be visible.
                self.assertTrue(np.any((exposed > 0.5) & (pack < depth - 0.5)))
                self.assertGreater(pack.max(), depth + 0.5)
                self.assertTrue(np.any((bed > depth) & (pack == 0)))

    def test_thaw_leaves_deep_snow_intact_and_breaks_thin_margins(self):
        import numpy as np

        from showcase.mountains.cirque import spring_thaw

        y, x = np.mgrid[-390:-30, -97:170].astype(np.float32)
        section = np.zeros((3, 3), np.float32)
        rock = np.sin(0.59 * x + 0.21 * y)
        grain = 2 * np.sin(0.28 * x - 0.78 * y)
        for depth in (0.0, 0.62, 6.0):
            bed = np.zeros_like(y)
            pack = np.full_like(y, depth)
            spring_thaw(
                bed, pack, rock, grain, x[0], y[:, 0], section, np.zeros_like(y)
            )
            if depth in (0.0, 6.0):
                np.testing.assert_array_equal(pack, depth)
            else:
                self.assertEqual(pack.min(), 0)
                self.assertGreater(pack.max(), depth)
                self.assertLess(pack.mean(), depth)

    def test_snow_closes_around_exposed_stone(self):
        import numpy as np

        from showcase.mountains.firn import _clip, _shell

        y, x = np.mgrid[-9:10, -13:14].astype(np.float32)
        area = np.maximum(abs(x) - 9, abs(y) - 6)
        field = np.minimum(-area, np.hypot(x, y) - 2.4)
        rock = np.stack((x, y, 0.4 * y), axis=-1)
        supply = np.ones_like(field)
        points, faces, purity, _ = _shell(
            *_clip(rock, field, 1.5 * supply, supply, supply, None, None)
        )
        self.assertTrue(np.isfinite(points).all())
        self.assertGreater(np.ptp(purity), 0.75)
        self.assertGreater((points[:, 2] - 0.4 * points[:, 1]).max(), 1)
        self.assertLess((points[:, 2] - 0.4 * points[:, 1]).min(), -0.2)
        edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
        undirected = np.sort(edges, axis=1)
        _, counts = np.unique(undirected, axis=0, return_counts=True)
        np.testing.assert_array_equal(counts, 2)
        self.assertEqual(len(np.unique(edges, axis=0)), len(edges))

    def test_a_small_drift_needs_support_at_its_foot(self):
        import numpy as np

        from showcase.mountains.firn import _clip, _shell, _supported_patches

        y, x = np.mgrid[-5:6, -6:7].astype(np.float32)
        # Both slopes have a flat step. Only the left one has it at the toe.
        z = 1.6 * np.where(x < 0, np.maximum(y, -1), np.minimum(y, 1))
        ground = np.stack((x, y, z), axis=-1)
        field = np.minimum(1.6 - abs(abs(x) - 3), 3.4 - abs(y))
        layer = np.ones_like(field)
        clipped = _clip(ground, field, layer, layer, layer, None, None)
        kept = _supported_patches(*clipped, field)
        self.assertTrue(np.any(field[x < 0] > 0))
        self.assertFalse(np.any(field[x > 0] > 0))
        # The surviving drape still closes across the clipped rim.
        points, faces, _, _ = _shell(*kept)
        self.assertLess(points[:, 0].max(), 0)
        edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
        self.assertEqual(set(map(tuple, edges)), set(map(tuple, edges[:, ::-1])))

    def test_old_snow_follows_the_sheltered_descent(self):
        import numpy as np

        from showcase.mountains.firn import _gully

        row, col = np.mgrid[:120, :170].astype(np.float32)
        x = col * 0.52
        z = 61 + 0.56 * row
        y = 4990 + 0.71 * row - 0.8 * np.abs(x - 40)
        bed = np.stack((x, y, z), axis=2)
        basin = (z > 115) & (np.abs(x - 40) < 14)
        grade = np.ones_like(z)
        (r, c), _ = _gully(bed, basin - 0.1, basin, grade)
        self.assertTrue(np.all(np.diff(z[r, c]) < 0))
        self.assertGreater(z[r[0], c[0]] - z[r[-1], c[-1]], 40)
        self.assertLess(np.abs(x[r, c] - 40).max(), 1)
        self.assertIsNone(_gully(bed, basin - 0.1, basin, 0 * grade))

    def test_shelter_above_a_terrace_is_directional_and_independent_of_scale(self):
        import numpy as np

        from showcase.mountains.aerial import sky_view

        y, x = np.mgrid[:67, :81].astype(np.float32)
        terrain = np.stack((x, y, 0 * x), axis=-1)
        np.testing.assert_allclose(sky_view(terrain), 1)
        terrain[:, 40:, 2] = 22
        exposed = sky_view(terrain)
        # Beside the wall three of eight transects meet the cliff. The
        # terrace above it still sees the entire sky.
        self.assertLess(exposed[32, 36], 0.68)
        self.assertGreater(exposed[32, 16], exposed[32, 36])
        self.assertEqual(exposed[32, 48], 1)
        self.assertEqual(exposed.shape, x.shape)
        np.testing.assert_allclose(sky_view(terrain * 3), exposed, atol=1e-6)
        np.testing.assert_allclose(
            sky_view(terrain[:, ::-1]), exposed[:, ::-1], atol=1e-6
        )

    def test_ridge_casts_a_shadow_into_the_valley(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        import numpy as np

        from showcase.mountains import depth

        # A 150 m high ridge blocks a light rising 1 m for every 4 m
        # along the valley. At 200 m behind it a ray clears it at 100 m.
        light = SimpleNamespace(
            matrix_world=SimpleNamespace(col=(None, None, (0, 1, 0.25)))
        )
        scene = SimpleNamespace(objects={"Western sky bounce": light})

        class MockEdges(tuple):
            def foreach_get(self, _property, _target):
                pass

        mesh = SimpleNamespace(
            calc_loop_triangles=lambda: None,
            loop_triangles=MockEdges(),
            edges=MockEdges(),
        )
        ridge = np.array([[0.0, 0.0], [3600.0, 3800.0], [10.0, 150.0]])
        with patch.object(depth, "surfaces", return_value=[(mesh, ridge)]):
            wind = depth.wind(scene)
        surface, shadow, distance = wind[100, 340].astype(float) / 255
        self.assertAlmostEqual(surface * 690 - 400, 10, delta=1.5)
        self.assertAlmostEqual(shadow * 690 - 400, 100, delta=1.5)
        self.assertAlmostEqual(distance * 2000, 200, delta=4)

    def test_runoff_converges_down_a_gully(self):
        import numpy as np

        from showcase.mountains.erosion import runoff

        # At each height a recessed gully lies further from the lens.
        u = np.arange(140)[None, :]
        fall = np.broadcast_to(np.linspace(1420, 720, 770)[:, None], (770, 140))
        wall = 0.6 * (900 - fall) - abs(u - 70)
        cut, deposit = runoff(u, fall, np.full_like(u, 720), wall)
        self.assertGreater(cut[:200, 65:75].mean(), 2 * cut[:200, 16:30].mean())
        self.assertGreater(deposit[:200, 65:75].mean(), deposit[-100:, 65:75].mean())
        self.assertTrue(np.isfinite(cut).all())

    def test_dark_snow_preserves_a_narrow_rock_rib(self):
        import numpy as np

        from showcase.mountains.alpine import survey_layers

        elevation = np.zeros((40, 55), dtype=np.float32)
        survey = np.full((*elevation.shape, 3), (108, 131, 156), dtype=np.uint8)
        survey[:, 24:26] = (172, 156, 141)
        cover, grain = survey_layers(elevation, survey)
        self.assertTrue((cover[:, 23] > 0.9).all())
        self.assertTrue((cover[:, 24:26] == 0).all())
        self.assertTrue((cover[:, 26] > 0.9).all())
        self.assertTrue(np.isfinite(grain).all())

    def test_snow_does_not_blanket_a_vertical_cliff(self):
        import numpy as np

        from showcase.mountains.alpine import survey_layers

        elevation = np.tile(np.arange(40, dtype=np.float32) * 10, (40, 1))
        survey = np.full((*elevation.shape, 3), 225, dtype=np.uint8)
        cover, _ = survey_layers(elevation, survey)
        self.assertEqual(cover[:, 4:-4].max(), 0)

    def test_smoothing_never_connects_opposite_edges(self):
        import numpy as np

        from showcase.mountains.alpine import neighbor

        for axis in (0, 1):
            for side in (1, -1):
                grid = np.zeros((68, 80))
                view = np.swapaxes(grid, 0, axis)[::side]
                view[-1] = 100
                for step in (1, 2, 4, 8, 16):
                    grid += 0.25 * (
                        neighbor(grid, step, axis)
                        + neighbor(grid, -step, axis)
                        - 2 * grid
                    )
                self.assertEqual(view[0].max(), 0)
                self.assertGreater(view[-2].min(), 0)

    def test_resistant_beds_project_further(self):
        import numpy as np

        from showcase.mountains.erosion import limestone

        depth, east = np.ogrid[0:240, 0:200]
        ribs, shelf, hardness = limestone(east, depth, 628)
        self.assertTrue(np.isfinite(ribs).all())
        self.assertGreater(
            shelf[hardness > 0.75].mean(), 2 * shelf[hardness < 0.3].mean()
        )

    def test_block_cannot_project_over_a_notch(self):
        import numpy as np

        from showcase.mountains.talus import below_rim

        ground = np.array([[x, 100, 0 if x else -12] for x in range(-10, 11)])
        block = np.array([[-4, 100, -10], [4, 100, -10], [0, 100, -14]])
        blocks = np.array([block, block - [0, 0, 9]])
        self.assertEqual(below_rim(ground, blocks, 100, 100).tolist(), [False, True])

    def test_planar_survey_does_not_add_a_second_slope(self):
        import numpy as np

        from showcase.mountains.erosion import survey_detail

        y, x = np.ogrid[:400, :400]
        incline = 3 * x - 4 * y
        self.assertLess(np.abs(survey_detail(incline)[100:-100, 100:-100]).max(), 0.001)
        incline[180:210, 180:210] += 25
        self.assertGreater(survey_detail(incline)[190, 190], 10)

    def test_oblique_survey_samples_do_not_stretch_the_edge_row(self):
        import numpy as np

        from showcase.mountains.erosion import outcrops

        # The fine transect crosses the southern edge at this bearing.
        # Keep the coarse transect flat to isolate the sampling failure.
        rows = np.arange(2000, dtype=float)
        grid = np.broadcast_to(
            np.where(rows > 1500, np.sin(0.17 * rows) * 30, 0)[:, None], (2000, 3500)
        )
        east = np.linspace(202, 230, 80)
        out = outcrops(grid, east, 34, (808, 2488), 0.38, reflect=True)
        self.assertGreater(np.ptp(out), 1)
        self.assertGreater(np.count_nonzero(np.abs(np.diff(out)) > 0.01), 72)

    def test_fallen_blocks_are_closed_and_contain_their_support_point(self):
        from collections import Counter

        import numpy as np

        from showcase.mountains.talus import fracture

        rng = np.random.default_rng(471)
        for _ in range(16):
            vertices, faces = fracture(rng)
            edges = Counter()
            for face in faces:
                poly = vertices[face]
                normal = np.cross(poly[1] - poly[0], poly[2] - poly[0])
                self.assertGreater(normal @ (poly[0] + [0, 0, 0.38]), 0)
                for a, b in zip(face, np.roll(face, 1), strict=True):
                    edges[tuple(sorted([a, b]))] += 1
            self.assertEqual(set(edges.values()), {2})

    def test_lateral_channels_change_depth_without_moving_the_projection(self):
        import numpy as np

        from showcase.mountains.chutes import carve, escarpment

        v, u = np.mgrid[1020:1400, 1350:1830]
        p = np.stack(
            ((u - 960) * 3650 / 7160, np.full_like(u, 3650), (956 - v) * 3650 / 7160),
            axis=-1,
        ).astype(np.float32)
        cover = np.full_like(u, 0.3, dtype=np.float32)
        grain = np.zeros_like(cover)
        before = p.copy()
        escarpment("High saddle", p, 7160, 956)
        carve("High saddle", p, cover, grain, 7160, 956)
        self.assertTrue(np.array_equal(p[:7], before[:7]))
        self.assertGreater(np.ptp(p[:, :, 1]), 10)
        self.assertGreater(cover.max(), 0.7)
        self.assertLess(cover.min(), 0.2)
        x, y, z = np.moveaxis(p, -1, 0)
        np.testing.assert_allclose(960 + 7160 * x / y, u, atol=0.001)
        np.testing.assert_allclose(956 - 7160 * z / y, v, atol=0.001)

    def test_cliff_cuts_remove_folded_seams_below_the_measured_shoulder(self):
        import numpy as np

        from showcase.mountains.chutes import escarpment

        v, u = np.mgrid[1210:691:-1, 840:1050]
        folded = v + 6 * np.sin(v / 2.5)
        d = np.full_like(v, 4900)
        p = np.stack(
            ((u - 960) * d / 7160, d, (956 - folded) * d / 7160), axis=-1
        ).astype(np.float32)
        before = p.copy()
        escarpment("Ochre ridge", p, 7160, 956)
        self.assertTrue(np.array_equal(p[folded < 790], before[folded < 790]))
        projected = 956 - 7160 * p[..., 2] / p[..., 1]
        self.assertGreater(np.max(np.diff(folded[80:215], axis=0)), 0)
        self.assertLess(np.max(np.diff(projected[80:215], axis=0)), 0)

    def test_fractures_stay_below_both_near_rims(self):
        import numpy as np

        from showcase.mountains.talus import FOREGROUND, split_face

        for name, d in FOREGROUND.items():
            v, u = np.mgrid[0:200, 0:320]
            p = np.stack(
                ((u - 960) * d / 7160, np.full_like(u, d), (956 - v - 1100) * d / 7160),
                axis=-1,
            ).astype(np.float32)
            before = p.copy()
            split_face(name, p, 7160, 956)
            self.assertTrue(np.array_equal(p[:3], before[:3]))
            self.assertGreater(np.std(p[15:, :, 1]), 0.5)
            self.assertGreater((956 - 7160 * p[4:, :, 2] / p[4:, :, 1]).min(), 1100)

    def test_saddle_resampling_shortens_stretched_cells_without_moving_crest(self):
        import numpy as np

        from showcase.mountains.chutes import resample

        v, u = np.mgrid[1020:1350, 1470:1690]
        d = 3650 + 43 * np.tanh((v - 1131) / 4)
        p = np.stack(((u - 960) * d / 7160, d, (956 - v) * d / 7160), axis=-1)
        before = p.copy()
        resample("High saddle", p, np.zeros_like(d), np.zeros_like(d), 7160, 956)
        self.assertTrue(np.array_equal(p[:7], before[:7]))

        def longest_edge(mesh):
            return np.linalg.norm(np.diff(mesh, axis=0), axis=2).max()

        self.assertLess(longest_edge(p), 0.5 * longest_edge(before))

    def test_snow_accumulates_on_wide_benches_but_leaves_the_crest_bare(self):
        import numpy as np

        from showcase.mountains.deposits import drifts

        i, j = np.mgrid[0:100, 0:100].astype(np.float32)
        for rise in (0.26, 3.14):
            p = np.stack((j - 50, 3660 + i, -155 + rise * i), axis=-1)
            before = p.copy()
            cover, grain = np.full_like(i, 0.94), np.full_like(i, 0.44)
            exposed = drifts("Western spur", p.copy(), cover.copy(), grain, 7160, 956)
            self.assertEqual(exposed.max(), 0)
            snow = drifts("Ochre ridge", p, cover, grain, 7160, 956)
            self.assertTrue(np.array_equal(p[-1], before[-1]))
            if rise < 1:
                self.assertGreater(snow.max(), 0.8)
                self.assertGreater(np.max(p[..., 2] - before[..., 2]), 0.3)
            else:
                self.assertEqual(snow.max(), 0)

    def test_frost_retreats_from_the_sunlit_shoulder(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        i, j = np.mgrid[0:250, 0:36].astype(np.float32)
        p = np.stack((j - 18, 4500 + i, -20 + 0.4 * i), axis=-1)
        cover = np.full_like(i, 0.95)
        front = frost_line("Ochre ridge", p, cover, 7160, 956)
        far = frost_line("Far divide", p, cover, 7160, 956)
        self.assertTrue(np.all(front[-40:] == 0))
        self.assertGreater(far.mean(), front.mean())
        self.assertGreater(front[:40].max(), 0)

    def test_snow_bridges_hollows_below_the_outer_skyline(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        i, j = np.mgrid[0:128, 0:90].astype(np.float32)
        z = 182 + 0.4 * i - 2 * np.exp(-((j - 45) ** 2) / 5)
        ground = np.stack((j - 45, 7650 + i, z), axis=-1)
        before = ground.copy()
        snow = frost_line("East arete", ground, np.ones_like(i), 7160, 956)
        np.testing.assert_array_equal(ground[-6:], before[-6:])
        self.assertTrue(np.all((0 <= snow) & (snow <= 1)))
        self.assertGreater(ground[40, 45, 2], before[40, 45, 2])

    def test_eastern_drift_stops_at_the_base_of_a_steep_wall(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        # The coarse survey reports snow over the whole area. The finer
        # grid resolves a ~72 degree wall above the supporting bench.
        row, col = np.mgrid[:190, :64].astype(np.float32)
        z = 75 + 0.4 * row + 2.65 * np.maximum(0, row - 88)
        ground = np.stack((col - 32, 7650 + row, z), axis=-1)
        crest = ground[-1].copy()
        snow = frost_line("East arete", ground, np.ones_like(row), 7160, 956)
        self.assertGreater(snow[25:68, 10:-10].mean(), 0.75)
        self.assertEqual(snow[115:170, 10:-10].max(), 0)
        np.testing.assert_array_equal(ground[-1], crest)

    def test_distant_firn_preserves_measured_bare_rock(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        row, col = np.mgrid[:128, :100].astype(np.float32)
        cover = np.ones_like(row)
        cover[:, 43:53] = 0
        for name in ("East arete", "Far divide"):
            with self.subTest(name=name):
                ground = np.stack((col, 7650 + row, 100 + 0.44 * row), axis=-1)
                snow = frost_line(name, ground, cover.copy(), 7160, 956)
                np.testing.assert_array_equal(snow[cover == 0], 0)
                self.assertGreater(snow[cover == 1].mean(), 0.6)

    def test_saddle_breaks_follow_survey_instead_of_crosshatching_flat_rock(self):
        import numpy as np

        from showcase.mountains.saddle import broken_wall

        # A blank scan with no ledges must not grow a lattice of cracks.
        rise, east = np.mgrid[-275:-205:0.5, -40:40:0.5].astype(np.float32)
        flat = np.zeros_like(rise)
        # Use a sparse source with a single exposed block at the center of
        # one measured section. The other two strikes see unbroken rock.
        scan = np.zeros((1800, 1640), np.float32)
        before = broken_wall(scan, east, rise, flat, flat, flat)
        np.testing.assert_allclose(before, 0, atol=1e-5)
        scan[1706:1718, 1508:1520] = 3
        after = broken_wall(scan, east, rise, flat, flat, flat)
        self.assertGreater(np.abs(after).max(), 1)
        self.assertTrue(np.all(np.abs(after[:, :12]) < 0.01))
        self.assertTrue(np.all(np.abs(after[:, -12:]) < 0.01))

    def test_saddle_ledge_relief_stays_inside_the_rim(self):
        import numpy as np

        from showcase.mountains.bench import ledges

        i, j = np.mgrid[0:180, 0:280].astype(np.float32)
        p = np.stack(
            ((j + 473) * 3750 / 7160, np.full_like(i, 3750), -i * 3750 / 7160), axis=-1
        )
        before = p.copy()
        ledges("High saddle", p, 7160, 956)
        np.testing.assert_array_equal(before[:6], p[:6])
        self.assertTrue(np.all(p[7:, :, 2] < 0))
        delta = p[:, :, 1] - before[:, :, 1]
        self.assertLess(delta.min(), -9)
        self.assertGreater(delta.max(), 9)

    def test_chipping_the_largest_stones_leaves_no_open_edges(self):
        import numpy as np

        from showcase.mountains.talus import fracture, weather_block

        rng = np.random.default_rng(1830)
        vertices, faces = fracture(rng)
        for level in (1, 2):
            chips, triangles = weather_block(vertices, faces, rng, level)
            self.assertGreater(len(chips), len(vertices))
            self.assertTrue(np.isfinite(chips).all())
            # Every directed edge has one and only one reverse edge.
            edges = np.stack(
                (triangles, np.roll(triangles, -1, axis=1)), axis=-1
            ).reshape(-1, 2)
            self.assertEqual(len(edges), len(np.unique(edges, axis=0)))
            self.assertEqual(set(map(tuple, edges)), set(map(tuple, edges[:, ::-1])))

    def test_resampling_preserves_order_and_exposure_across_a_cliff(self):
        import numpy as np

        from showcase.mountains.chutes import resample

        v, u = np.mgrid[750:1410, 800:803]
        depth = 4900 + 62 * np.tanh((v - 814) / 3)
        v[v > 822] += 10
        p = np.stack(
            ((u - 960) * depth / 7160, depth, (956 - v) * depth / 7160), axis=-1
        )
        # A ramp records the original row sampled by each new vertex.
        rows = np.broadcast_to(np.linspace(0, 1, len(v))[:, None], v.shape)
        cover = rows.copy()
        grain = 0.5 * rows
        exposure = 1 - rows
        resample("Ochre ridge", p, cover, grain, 7160, 956, exposure=exposure)
        self.assertGreater(np.max(np.abs(cover - rows)), 0.01)
        self.assertTrue(np.all(np.diff(cover, axis=0) > 0))
        np.testing.assert_array_equal(cover[:40], rows[:40])
        np.testing.assert_allclose(grain, 0.5 * cover)
        np.testing.assert_allclose(exposure, 1 - cover)
