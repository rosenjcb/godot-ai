extends SceneTree
## Renders a mock-up layout to a PNG. Run through tools/mockup (needs a window: headless can't render).
##   godot --path . --resolution 1600x900 --script res://tools/mockup_scene/mockup.gd -- <layout.json> <out.png>
## Spec: docs/pilot.spec.md


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var scene := MockupBuilder.build(MockupBuilder.load_layout(args[0]))
	root.add_child(scene)
	await process_frame
	MockupBuilder.freeze(scene)
	(scene.get_node("Camera") as Camera2D).make_current()
	for i in 6:
		await process_frame
	root.get_texture().get_image().save_png(args[1])
	print("mockup: wrote ", args[1])
	quit()
