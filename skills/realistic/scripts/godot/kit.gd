extends RefCounted
## Godot 4.5. Place nodes in an active world, using metres and global coordinates.
## Light strengths assume project defaults (physical light units disabled).

static func _up(direction: Vector3) -> Vector3:
	return Vector3.FORWARD if absf(direction.normalized().y) > 0.999 else Vector3.UP


static func _vertical_fov(focal_mm: float, gate_height_mm: float) -> float:
	return rad_to_deg(2.0 * atan(0.5 * gate_height_mm / focal_mm))


static func camera(parent: Node3D, eye: Vector3, target: Vector3,
		focal_mm := 42.0, gate_height_mm := 20.25, far_m := 250.0) -> Camera3D:
	assert(eye.distance_to(target) > 0.0001 and focal_mm > 0 and gate_height_mm > 0)
	var view := Camera3D.new()
	view.keep_aspect = Camera3D.KEEP_HEIGHT
	view.fov = _vertical_fov(focal_mm, gate_height_mm)
	view.near = 0.05
	view.far = far_m
	parent.add_child(view)
	view.look_at_from_position(eye, target, _up(target - eye))
	view.make_current()
	return view


static func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(value)


static func _integer(value: Variant) -> bool:
	# JSON.parse_string reads even whole numbers as floats.
	return _number(value) and value == floorf(value)


static func _track_vector(value: Variant) -> Vector3:
	if value is not Array or value.size() != 3 or not value.all(_number):
		return Vector3.INF
	return Vector3(value[0], value[2], -value[1])


static func _track_error(reason: String) -> Camera3D:
	push_error("Camera track: " + reason)
	return null


## Add one exact projection.py pose in global metres. The viewport must match the
## track's aspect ratio. Invalid inputs return null without changing the camera.
static func camera_from_track(parent: Node3D, track: Variant, frame: Variant) -> Camera3D:
	if not parent or not parent.is_inside_tree():
		return _track_error("Parent must be in the scene tree.")
	if track is not Dictionary or track.get("frames") is not Array or not _integer(frame) or frame < 0:
		return _track_error("Expected a track and a nonnegative integer frame.")
	var pose := {}
	var previous := -1.0
	for key in track.frames:
		if key is not Dictionary or not _integer(key.get("frame")) or key.frame <= previous:
			return _track_error("Use increasing nonnegative integer frame numbers.")
		previous = key.frame
		if key.frame == frame:
			pose = key
	if pose.is_empty():
		return _track_error("Expected one exact frame.")

	if _track_vector(pose.get("up", [0, 0, 1])) != Vector3.UP:
		return _track_error("Only Z-up tracks without roll are supported.")
	var eye := _track_vector(pose.get("eye"))
	var target := _track_vector(pose.get("target"))
	var direction := target - eye
	if not is_finite(direction.length()) or direction.length() <= 0.0001:
		return _track_error("Expected distinct finite eye and target coordinates.")
	var forward := direction.normalized()
	var right := forward.cross(Vector3.UP).normalized()
	if right == Vector3.ZERO:
		return _track_error("Sight line is parallel to up.")

	var size = track.get("size")
	if size is not Array or size.size() != 2 or not size.all(_integer) or size.min() <= 0:
		return _track_error("Expected positive integer width and height.")
	var viewport := parent.get_viewport().get_visible_rect().size
	if viewport.y <= 0 or not is_equal_approx(viewport.x * size[1], viewport.y * size[0]):
		return _track_error("Viewport aspect ratio must match the track.")
	var sensor = track.get("sensor_width_mm")
	var lens = pose.get("lens_mm")
	if not _number(sensor) or sensor <= 0 or not _number(lens) or lens <= 0:
		return _track_error("Expected positive sensor_width_mm and lens_mm.")
	var gate_height: float = float(sensor) * size[1] / size[0]
	var fov := _vertical_fov(lens, gate_height)
	if fov < 1 or fov > 179:
		return _track_error("Godot requires a vertical FOV between 1 and 179 degrees.")

	var view := camera(parent, eye, target, lens, gate_height)
	# Preserve the track horizon even on a steep shot, where camera() changes its default up.
	view.global_basis = Basis(right, right.cross(forward), -forward)
	return view


static func daylight(parent: Node3D, toward_sun: Vector3, energy := 2.0,
		fill := 0.45, tint := Color("fff1d6"), shadow_m := 80.0) -> DirectionalLight3D:
	assert(toward_sun.length_squared() > 0.0001)
	var env := Environment.new()
	var sky := Sky.new()
	sky.sky_material = ProceduralSkyMaterial.new()
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = fill
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = env
	parent.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_color = tint
	sun.light_energy = energy
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = shadow_m
	parent.add_child(sun)
	sun.look_at(sun.global_position - toward_sun, _up(toward_sun))
	return sun


static func spot(parent: Node3D, source: Vector3, target: Vector3, tint: Color,
		energy: float, reach_m: float, half_angle_deg := 35.0) -> SpotLight3D:
	assert(reach_m > source.distance_to(target) and not source.is_equal_approx(target))
	var light := SpotLight3D.new()
	light.light_color = tint
	light.light_energy = energy
	light.spot_range = reach_m
	light.spot_angle = half_angle_deg
	light.shadow_enabled = true
	parent.add_child(light)
	light.look_at_from_position(source, target, _up(target - source))
	return light


static func surface(tint: Color, roughness: float, metalness := 0.0,
		repeat := Vector2.ONE, albedo: Texture2D = null,
		rough: Texture2D = null, normal: Texture2D = null) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.albedo_texture = albedo
	mat.roughness = roughness
	mat.roughness_texture = rough
	mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	mat.metallic = metalness
	mat.uv1_scale = Vector3(repeat.x, repeat.y, 1.0)
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if normal:
		mat.normal_enabled = true
		mat.normal_texture = normal
	return mat


## Closed rounded cuboid in metres. Share the returned mesh across repeated parts.
static func rounded_box(size_m: Vector3, radius_m: float, steps := 3) -> ArrayMesh:
	assert(radius_m > 0.0 and radius_m * 2.0 < size_m[size_m.min_axis_index()])
	assert(steps >= 1 and steps <= 16)
	var half_size := size_m * 0.5
	var core := half_size - Vector3.ONE * radius_m
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var width := 2 * (steps + 1)
	var base := 0
	for axis in 3:
		var u := (axis + 1) % 3
		var v := (axis + 2) % 3
		for side in [-1.0, 1.0]:
			for j in width:
				for i in width:
					var p := Vector3.ZERO
					p[axis] = half_size[axis] * side
					p[u] = _edge_sample(i, steps, core[u], radius_m) * side
					p[v] = _edge_sample(j, steps, core[v], radius_m)
					var q := p.clamp(-core, core)
					var n := (p - q).normalized()
					st.set_normal(n)
					st.set_uv(Vector2(0.5 + side * p[u] / size_m[u], 0.5 - p[v] / size_m[v]))
					st.add_vertex(q + radius_m * n)
					if i > 0 and j > 0:
						var k := base + j * width + i
						for index in [k-width-1, k-1, k, k-width-1, k, k-width]:
							st.add_index(index)
			base += width * width
	st.generate_tangents()
	return st.commit()


static func _edge_sample(i: int, steps: int, core: float, r: float) -> float:
	if i <= steps:
		return -core - r * float(steps - i) / steps
	return core + r * float(i - steps - 1) / steps


## Generate one tile in object space. Reuse its textures for a material family.
## pitch_m is the physical tile size per axis on an unscaled mesh.
static func finish(tint: Color, rough: float, metal: float, pitch_m: Vector3,
		variation := 0.12, relief := 0.5, pattern_seed := 17) -> StandardMaterial3D:
	assert(pitch_m[pitch_m.min_axis_index()] > 0.0 and variation >= 0.0 and variation <= 1.0)
	assert(rough >= 0.0 and rough <= 1.0 and metal >= 0.0 and metal <= 1.0 and relief >= 0.0)
	var noise := FastNoiseLite.new()
	noise.seed = pattern_seed
	noise.frequency = 0.035
	noise.fractal_octaves = 5
	var height := noise.get_seamless_image(256, 256)
	var rough_map := Image.create(256, 256, false, Image.FORMAT_L8)
	for y in 256:
		for x in 256:
			var r := clampf(rough + (height.get_pixel(x, y).r * 2.0 - 1.0) * variation, 0.0, 1.0)
			rough_map.set_pixel(x, y, Color(r, r, r))
	rough_map.generate_mipmaps()
	var result := surface(tint, 1.0, metal, Vector2.ONE, null, ImageTexture.create_from_image(rough_map))
	result.uv1_triplanar = true
	result.uv1_scale = Vector3.ONE / pitch_m
	if relief > 0.0:
		height.bump_map_to_normal_map(relief)
		height.generate_mipmaps()
		result.normal_enabled = true
		result.normal_texture = ImageTexture.create_from_image(height)
	return result


## Fit one static capture to a room. Call after building its visible surroundings.
static func room_probe(parent: Node3D, center: Vector3, size_m: Vector3) -> ReflectionProbe:
	assert(size_m[size_m.min_axis_index()] > 0.0)
	var probe := ReflectionProbe.new()
	probe.size = size_m
	probe.box_projection = true
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.enable_shadows = true
	parent.add_child(probe)
	probe.global_position = center
	return probe


## Batch repeated straight rails, braces, pipes or conductors in parent-local metres.
## Each consecutive pair is one independent segment. Reuse a finish across a batch.
static func members(parent: Node3D, ends: PackedVector3Array, radius_m: float,
		material: Material, sides := 12) -> MultiMeshInstance3D:
	assert(not ends.is_empty() and ends.size() % 2 == 0 and radius_m > 0 and sides >= 3)
	var tube := CylinderMesh.new()
	tube.radial_segments = sides
	tube.rings = 0
	tube.height = 1.0
	tube.top_radius = radius_m
	tube.bottom_radius = radius_m
	tube.material = material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = tube
	batch.instance_count = ends.size() >> 1
	for i in batch.instance_count:
		var a := ends[2 * i]
		var b := ends[2 * i + 1]
		var axis := b - a
		assert(axis.length_squared() > 1e-12)
		var x := axis.cross(_up(axis)).normalized()
		var z := x.cross(axis).normalized()
		batch.set_instance_transform(i, Transform3D(Basis(x, axis, z), (a + b) * 0.5))
	var node := MultiMeshInstance3D.new()
	node.multimesh = batch
	parent.add_child(node)
	return node
