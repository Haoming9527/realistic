extends RefCounted
## Godot 4.5. Place nodes in an active world, using metres and global coordinates.
## Light strengths assume project defaults (physical light units disabled).

static func _up(direction: Vector3) -> Vector3:
	return Vector3.FORWARD if absf(direction.normalized().y) > 0.999 else Vector3.UP


static func camera(parent: Node3D, eye: Vector3, target: Vector3,
		focal_mm := 42.0, gate_height_mm := 20.25, far_m := 250.0) -> Camera3D:
	assert(eye.distance_to(target) > 0.0001 and focal_mm > 0 and gate_height_mm > 0)
	var view := Camera3D.new()
	view.keep_aspect = Camera3D.KEEP_HEIGHT
	view.fov = rad_to_deg(2.0 * atan(0.5 * gate_height_mm / focal_mm))
	view.near = 0.05
	view.far = far_m
	parent.add_child(view)
	view.look_at_from_position(eye, target, _up(target - eye))
	view.make_current()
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
