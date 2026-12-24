extends CanvasLayer
## The frame-rate readout (ui/perf_hud.spec.md): F3 shows or hides it, in a debug build, in every scene, and the choice
## is kept in user://debug.cfg, so it stays on across runs while the game is being tested. Top left, one line: the
## frames per second over the last half second, the mean and the worst frame time in it, the physics step's time (the
## game's _physics_process code and the physics engine), the draw calls and the node count. Green at 55 fps or more, amber from 30, red below.
## Run with `-- --fps` it shows from the start and prints every reading too (a scripted run's log, FR-5).
## The autoload `PerfHud`.

const KEY := KEY_F3
const CFG := "user://debug.cfg"
const WINDOW := 0.5            ## s each reading covers
const GOOD := 55.0             ## fps at or above: green
const POOR := 30.0             ## fps below: red; between: amber
const GREEN := Color("#7ee081")
const AMBER := Color("#f2c14e")
const RED := Color("#ff6b5e")
const HEIGHT := 18             ## px the line takes, for readouts placed under it

var label: Label
var shown := false
var log_readings := false      ## print each reading (the `--fps` user argument)
var reading := {}              ## the latest: fps, mean_ms, worst_ms, physics_ms, draws, nodes
var _frames := 0
var _t := 0.0
var _worst := 0.0
var _physics := 0.0


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	label = Label.new()
	label.name = "Fps"
	label.position = Vector2(12, 2)
	label.add_theme_font_size_override("font_size", 14)
	label.add_theme_color_override("font_outline_color", Color("#14110e"))
	label.add_theme_constant_override("outline_size", 4)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	log_readings = OS.get_cmdline_user_args().has("--fps")
	var cfg := ConfigFile.new()
	var kept := OS.is_debug_build() and cfg.load(CFG) == OK and bool(cfg.get_value("debug", "fps", false))
	set_shown(kept or log_readings, false)


## Show or hide the readout; `keep` writes the choice to user://debug.cfg.
func set_shown(on: bool, keep := true) -> void:
	shown = on
	visible = on
	_frames = 0
	_t = 0.0
	_worst = 0.0
	_physics = 0.0
	label.text = ""
	if keep:
		var cfg := ConfigFile.new()
		cfg.load(CFG)
		cfg.set_value("debug", "fps", on)
		cfg.save(CFG)


## Px a top-left readout starts below, so it doesn't sit under this one.
func offset() -> int:
	return HEIGHT if shown else 0


func _unhandled_input(e: InputEvent) -> void:
	if OS.is_debug_build() and e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY:
		set_shown(not shown)
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if not shown:
		return
	add_frame(delta, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS))


## Count one frame of `delta` s whose physics step took `physics_s`; every WINDOW s the reading is taken and shown.
## (Godot's TIME_PROCESS is the whole frame, vsync wait included, so it says nothing the frame time doesn't.)
func add_frame(delta: float, physics_s: float) -> void:
	_frames += 1
	_t += delta
	_worst = maxf(_worst, delta)
	_physics += physics_s
	if _t < WINDOW - 1e-6:
		return
	reading = {
		"fps": _frames / _t, "mean_ms": _t * 1000.0 / _frames, "worst_ms": _worst * 1000.0,
		"physics_ms": _physics * 1000.0 / _frames, "nodes": int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
		"draws": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
	}
	label.text = text(reading)
	if log_readings:
		print("[fps] ", label.text)
	label.add_theme_color_override("font_color", colour(reading["fps"]))
	_frames = 0
	_t = 0.0
	_worst = 0.0
	_physics = 0.0


static func text(r: Dictionary) -> String:
	return "%d fps   %.1f ms (worst %.1f)   physics %.1f ms   %d draws   %d nodes" % [
		roundi(r["fps"]), r["mean_ms"], r["worst_ms"], r["physics_ms"], r.get("draws", 0), r["nodes"]]


static func colour(fps: float) -> Color:
	return GREEN if fps >= GOOD else (AMBER if fps >= POOR else RED)
