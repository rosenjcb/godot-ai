extends TestCase
## Spec: ui/perf_hud.spec.md


func _cfg_fps() -> Variant:
	var cfg := ConfigFile.new()
	if cfg.load(PerfHud.CFG) != OK:
		return null
	return cfg.get_value("debug", "fps", null)


## [TC-PH1A] Given the PerfHud autoload, when it is shown and hidden, then it shows and hides and user://debug.cfg keeps the choice
func test_toggle() -> void:
	var was: bool = PerfHud.shown
	eq(PerfHud.layer, 100, "layer")
	PerfHud.set_shown(true)
	check(PerfHud.visible, "shown")
	eq(_cfg_fps(), true, "kept on")
	PerfHud.set_shown(false)
	check(not PerfHud.visible, "hidden")
	eq(_cfg_fps(), false, "kept off")
	PerfHud.set_shown(was)


## [TC-PH3R] Given the readout shown, when half a second of steady 60 fps frames and then one slow frame pass, then each reading gives the rate, mean and worst frame, coloured by the rate
func test_reading() -> void:
	var was: bool = PerfHud.shown
	PerfHud.set_shown(true, false)
	PerfHud.set_process(false)
	for i in 30:
		PerfHud.add_frame(1.0 / 60.0, 0.001)
	near(PerfHud.reading["fps"], 60.0, 0.5, "60 fps")
	near(PerfHud.reading["mean_ms"], 16.67, 0.05, "mean")
	near(PerfHud.reading["worst_ms"], 16.67, 0.05, "worst")
	near(PerfHud.reading["physics_ms"], 1.0, 0.01, "physics")
	eq(PerfHud.colour(PerfHud.reading["fps"]), PerfHud.GREEN, "green")
	check(PerfHud.label.text.begins_with("60 fps"), "shown: %s" % PerfHud.label.text)
	for i in 24:
		PerfHud.add_frame(1.0 / 60.0, 0.0)
	PerfHud.add_frame(0.1, 0.0)
	near(PerfHud.reading["fps"], 50.0, 0.5, "slowed")
	near(PerfHud.reading["worst_ms"], 100.0, 0.01, "the slow frame")
	eq(PerfHud.colour(PerfHud.reading["fps"]), PerfHud.AMBER, "amber")
	eq(PerfHud.colour(20.0), PerfHud.RED, "red")
	PerfHud.set_process(true)
	PerfHud.set_shown(was, false)


## [TC-PH4O] Given the readout, when it is shown and hidden, then readouts under it move down by its line and back
func test_offset() -> void:
	var was: bool = PerfHud.shown
	PerfHud.set_shown(true, false)
	eq(PerfHud.offset(), 18, "shown")
	PerfHud.set_shown(false, false)
	eq(PerfHud.offset(), 0, "hidden")
	PerfHud.set_shown(was, false)

