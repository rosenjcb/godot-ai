extends TestCase
## Tests for sound/effects/sfx.spec.md

const BEEP := "res://tests/fixtures/sfx_beep.wav"
const SKIP := ["res://tools", "res://tests", "res://addons", "res://.godot"]


## [TC-SX1P] Given a fixture wav that loops, when it is played by its path, then it plays once on a voice on the Effects bus and is listed; reset stops it
func test_play() -> void:
	var looping := load(BEEP) as AudioStreamWAV
	looping.loop_mode = AudioStreamWAV.LOOP_FORWARD
	eq((Sfx.once(looping) as AudioStreamWAV).loop_mode, AudioStreamWAV.LOOP_DISABLED, "once() takes the loop off")
	looping.loop_mode = AudioStreamWAV.LOOP_FORWARD
	Sfx._streams.erase(BEEP)
	var p := Sfx.play(BEEP)
	check(p != null and p.playing, "it plays")
	eq(p.bus, Sfx.BUS, "on the Effects bus")
	eq((p.stream as AudioStreamWAV).loop_mode, AudioStreamWAV.LOOP_DISABLED, "once, not looped")
	eq(Sfx.played, [BEEP] as Array[String], "listed in played")
	eq(Sfx.process_mode, Node.PROCESS_MODE_ALWAYS, "it plays over the paused game")
	Sfx.reset()
	check(Sfx.players.all(func(v: AudioStreamPlayer) -> bool: return not v.playing), "reset stops every voice")
	eq(Sfx.played.size(), 0, "and clears played")


## [TC-SX2G] Given an effect, when it is asked for twice in one frame, again the next, then 9 times a frame apart, then it sounds once, then again; 8 voices sound and the 9th cuts the 1st
func test_frame_and_voices() -> void:
	check(Sfx.play(BEEP) != null, "the first plays")
	eq(Sfx.play(BEEP), null, "the same effect again this frame doesn't")
	await physics_frames(1)
	check(Sfx.play(BEEP) != null, "the next frame it plays again")
	Sfx.reset()
	var first: AudioStreamPlayer = null
	var last: AudioStreamPlayer = null
	for i in Sfx.VOICES + 1:
		await physics_frames(1)
		last = Sfx.play(BEEP)
		if i == 0:
			first = last
		if i == Sfx.VOICES - 1:
			check(Sfx.players.all(func(v: AudioStreamPlayer) -> bool: return v.playing), "all 8 voices sound")
	check(last == first, "the 9th takes the voice the 1st started on")


## [TC-SX3N] Given an effect name with no file, when it is played, then nothing plays and the game goes on
func test_unknown() -> void:
	eq(Sfx.path_of("no_such_effect"), "", "no file")
	eq(Sfx.path_of(BEEP), BEEP, "a res:// path as it is")
	eq(Sfx.play("no_such_effect"), null, "nothing plays")
	eq(Sfx.played.size(), 0, "nothing listed")


## [TC-SX4L] Given every script, when its Sfx.play("<name>") literals are read, then each names an effect that exists
func test_every_named_effect_exists() -> void:
	var re := RegEx.create_from_string("Sfx\\.play\\(\\s*\"([^\"]+)\"")
	var missing: Array[String] = []
	for path: String in _scripts("res://"):
		for line in FileAccess.get_file_as_string(path).split("\n"):
			if line.strip_edges().begins_with("#"):
				continue   # a comment (a doc's example) plays nothing
			for m in re.search_all(line):
				if Sfx.path_of(m.get_string(1)) == "":
					missing.append("%s: %s" % [path, m.get_string(1)])
	eq(missing, [] as Array[String], "effects named in scripts with no file in sound/effects/")


## [TC-SX5C] Given a click effect, when a button is pressed, a quiet button pressed, a list's row clicked with the left and the right button and a menu's item chosen, then the button, the left click and the menu item sound it; cleared, a new button is quiet
func test_control_click() -> void:
	var before := Sfx.click
	Sfx.click = BEEP
	var b := Button.new()
	add(b)
	b.pressed.emit()
	eq(Sfx.played, [BEEP] as Array[String], "a button")
	await physics_frames(1)
	var quiet := Button.new()
	quiet.set_meta(Sfx.OWN, "")
	add(quiet)
	quiet.pressed.emit()
	eq(Sfx.played.size(), 1, "a button with its own sound, none")
	var list := ItemList.new()
	add(list)
	list.item_clicked.emit(0, Vector2.ZERO, MOUSE_BUTTON_RIGHT)
	eq(Sfx.played.size(), 1, "a right click on a row: quiet")
	list.item_clicked.emit(0, Vector2.ZERO, MOUSE_BUTTON_LEFT)
	eq(Sfx.played.size(), 2, "a left click on a row")
	await physics_frames(1)
	var menu := PopupMenu.new()
	add(menu)
	menu.id_pressed.emit(0)
	eq(Sfx.played.size(), 3, "a menu's item")
	Sfx.click = ""
	await physics_frames(1)
	var later := Button.new()
	add(later)
	later.pressed.emit()
	eq(Sfx.played.size(), 3, "cleared: a new button is quiet")
	Sfx.click = before


func _scripts(dir: String) -> Array:
	var out := []
	var da := DirAccess.open(dir)
	if da == null:
		return out
	for f in da.get_files():
		if f.ends_with(".gd"):
			out.append(dir.path_join(f))
	for sub in da.get_directories():
		var p := dir.path_join(sub)
		if sub.begins_with(".") or p in SKIP:
			continue
		out.append_array(_scripts(p))
	return out
