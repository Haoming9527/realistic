extends SceneTree
## Run as the main script of an empty project with the intended rendering method.
## A red panel behind the camera is visible only by reflection in a metal sphere.
const Kit = preload("kit.gd")

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	if DisplayServer.get_name() == "headless":
		printerr("A drawn viewport needs a display. Headless mode only checks imports.")
		quit(2)
		return
	root.size = Vector2i(160, 120)
	var stage := Node3D.new()
	root.add_child(stage)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	stage.add_child(world)
	Kit.camera(stage, Vector3(0, 0, 3), Vector3.ZERO, 40)
	var mirror := MeshInstance3D.new()
	mirror.mesh = SphereMesh.new()
	mirror.material_override = Kit.surface(Color.WHITE, 0.08, 1.0)
	mirror.layers = 2
	stage.add_child(mirror)
	var panel := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(7, 7, 0.1)
	panel.mesh = box
	panel.position.z = 4
	var red := Kit.surface(Color.RED, 1.0)
	red.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	panel.material_override = red
	stage.add_child(panel)
	await RenderingServer.frame_post_draw
	var before := sample_red()
	var probe := Kit.room_probe(stage, Vector3(0, 0, 0.75), Vector3(10, 10, 10))
	probe.cull_mask = 3
	var after := 0.0
	var frames := 0
	for i in 48:
		await RenderingServer.frame_post_draw
		frames += 1
		after = sample_red()
		if after - before > 0.15:
			break
	var passed := after - before > 0.15
	print(JSON.stringify({"engine": Engine.get_version_info().string,
		"renderer": RenderingServer.get_current_rendering_method(),
		"adapter": RenderingServer.get_video_adapter_name(), "frames": frames,
		"before": before, "after": after, "probe_visible": passed}))
	if not passed:
		printerr("No reflected panel. Check the renderer, capture layers and probe support before relying on chrome.")
	quit(0 if passed else 3)

func sample_red() -> float:
	var frame := root.get_texture().get_image()
	var total := 0.0
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			var pixel := frame.get_pixel(frame.get_width() / 2 + dx, frame.get_height() / 2 + dy)
			total += pixel.r - maxf(pixel.g, pixel.b)
	return total / 25.0
