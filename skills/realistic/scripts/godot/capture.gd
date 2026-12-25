extends SceneTree
## godot --fixed-fps 60 --script res://capture.gd -- res://scene.tscn view.png [frames] [seed]

func _initialize() -> void:
	_run.call_deferred()


func _fail(reason: String) -> void:
	printerr("Capture failed: ", reason)
	quit(2)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2 or args.size() > 4 or not args[1].ends_with(".png"):
		return _fail("Expected scene.tscn view.png [frames] [seed]")
	if DisplayServer.get_name() == "headless":
		return _fail("Use a display or virtual display to draw the scene.")
	if args.size() > 2 and (not args[2].is_valid_int() or int(args[2]) < 1):
		return _fail("Frames must be a positive integer.")
	if args.size() > 3 and not args[3].is_valid_int():
		return _fail("Seed must be an integer.")
	var frames := int(args[2]) if args.size() > 2 else 4
	var scene_seed := int(args[3]) if args.size() > 3 else 17
	# Godot resource and file APIs use forward slashes, including on Windows.
	var scene_path := args[0].replace("\\", "/")
	var path := args[1].replace("\\", "/")
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".json"):
		return _fail("Choose an unused output name.")
	seed(scene_seed)
	var packed := load(scene_path) as PackedScene
	if not packed:
		return _fail("Unable to load scene.")
	var scene := packed.instantiate()
	if not scene:
		return _fail("Unable to instantiate scene.")
	root.add_child(scene)
	current_scene = scene
	for frame in range(frames):
		await RenderingServer.frame_post_draw
	var view := root.get_camera_3d()
	if not view:
		return _fail("Root viewport has no active 3D camera.")
	var image := root.get_texture().get_image()
	if not image or image.is_empty():
		return _fail("No rendered pixels.")
	var low := 1.0
	var high := 0.0
	for y in range(0, image.get_height(), maxi(1, image.get_height() / 90)):
		for x in range(0, image.get_width(), maxi(1, image.get_width() / 160)):
			var value := image.get_pixel(x, y).get_luminance()
			low = minf(low, value)
			high = maxf(high, value)
	if high - low < 0.01:
		return _fail("Frame appears blank. Check camera, geometry and exposure.")
	if image.save_png(path) != OK:
		return _fail("Cannot write PNG. Check output directory.")
	var metadata := FileAccess.open(path + ".json", FileAccess.WRITE)
	if not metadata:
		return _fail("Cannot write metadata.")
	metadata.store_string(JSON.stringify({
		"engine": Engine.get_version_info().string,
		"renderer": RenderingServer.get_current_rendering_method(),
		"scene": scene_path, "seed": scene_seed, "frames": frames,
		"camera": str(view.get_path()), "transform": str(view.global_transform),
		"fov": view.fov, "width": image.get_width(), "height": image.get_height(),
		"sampled_luma": [low, high], "sha256": FileAccess.get_sha256(path)
	}, "\t") + "\n")
	metadata.close()
	quit()
