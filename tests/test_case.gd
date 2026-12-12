class_name TestCase
extends "res://tests/game_test_case.gd"
## Base class for tests run by tests/run_tests.gd. The game's own cleanup and helpers go in
## tests/game_test_case.gd, which this extends (this file is the template's: never edit it in a game).
## Each `func test_*()` is one test. Put its spec tag on the line above:
##   ## [TC-....] Given ..., when ..., then ...   (the id from the spec's QA table)
## Tests may `await`. Nodes made with spawn() are freed after each test.

var failures: Array[String] = []


func before_each() -> void:
	pass


func after_each() -> void:
	for a in InputMap.get_actions():
		if not String(a).begins_with("ui_"):
			Input.action_release(a)
	for c in get_children():
		c.queue_free()
	get_tree().paused = false
	# Global state a test may leave behind: every autoload with a reset() gets it called. A new autoload
	# that keeps state (inventory, quest log, save data) gets a reset() and is cleaned up here for free.
	for n in get_tree().root.get_children():
		if ProjectSettings.has_setting("autoload/" + n.name) and n.has_method("reset"):
			n.reset()
	# UI screens a test opened at the root (shops, dialogs, menus) are freed too: give them this group.
	for n in get_tree().get_nodes_in_group("free_after_test"):
		n.queue_free()
	game_after_each()
	await physics_frames(2)


# --- helpers -----------------------------------------------------------------

## Scenes loaded by spawn()/scene(), kept for the whole run. Without this, freeing the last instance
## drops the PackedScene from Godot's resource cache and the next test reloads it and its textures
## and SpriteFrames from disk (about 0.3 s for the player, every test).
static var _scenes := {}


## A PackedScene, loaded once per run.
func scene(path: String) -> PackedScene:
	if not _scenes.has(path):
		_scenes[path] = load(path)
	return _scenes[path]


func spawn(path: String, pos := Vector2.ZERO) -> Node:
	var n: Node = scene(path).instantiate()
	if n is Node2D:
		n.position = pos
	add_child(n)
	return n


func add(n: Node) -> Node:
	add_child(n)
	return n


func physics_frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, true).timeout


# --- assertions --------------------------------------------------------------

func check(cond: bool, msg: String) -> void:
	if not cond:
		failures.append(msg)


func eq(actual: Variant, expected: Variant, msg := "") -> void:
	if actual != expected:
		failures.append("%s: expected %s, got %s" % [msg, str(expected), str(actual)])


func near(actual: float, expected: float, tol: float, msg := "") -> void:
	if absf(actual - expected) > tol:
		failures.append("%s: expected %s ±%s, got %s" % [msg, expected, tol, actual])


func vnear(actual: Vector2, expected: Vector2, tol: float, msg := "") -> void:
	if actual.distance_to(expected) > tol:
		failures.append("%s: expected %s ±%s, got %s" % [msg, expected, tol, actual])


func cnear(actual: Color, expected: Color, tol: float, msg := "") -> void:
	var d := maxf(maxf(absf(actual.r - expected.r), absf(actual.g - expected.g)), maxf(absf(actual.b - expected.b), absf(actual.a - expected.a)))
	if d > tol:
		failures.append("%s: expected %s ±%s, got %s" % [msg, expected, tol, actual])
