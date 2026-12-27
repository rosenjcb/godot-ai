extends Node
## Autoload "Sfx": sound effects, each played once over the game (a door, a button, a bark). An effect is a file in
## sound/effects/ named for what it is (open_door.wav) and played by that name: `Sfx.play("open_door")`. Several sound
## at once on their own "Effects" bus; the same one asked for twice in one frame plays once. They play over the paused
## game too (a menu's click). A game may give every click on a control (a button, a list's row, a menu's item) one
## effect (`click`, from the project setting `sfx/control_click`). The game's effects and where each plays:
## sound/effects/sfx.game.spec.md; how to add one: sound/effects/README.md.
## Spec: sound/effects/sfx.spec.md

const BUS := "Effects"
const DIR := "res://sound/effects/"
const EXTENSIONS := ["wav", "ogg", "mp3"]   ## looked for in this order (FR-2)
const VOICES := 8           ## effects that can sound at once; one more cuts the one started longest ago (FR-3)
const VOLUME_DB := 0.0      ## an effect at its file's own volume
const HISTORY := 16         ## names kept in `played`
const CLICK_SETTING := "sfx/control_click"   ## project setting: the effect a click on a control sounds (FR-7)
const OWN := "sfx"          ## a control's meta: its own effect for a click instead of `click` ("" for none) (FR-7)

var players: Array[AudioStreamPlayer] = []
var played: Array[String] = []   ## the effects started since reset(), oldest first (the last HISTORY): tests read it
var _streams := {}               ## name -> AudioStream, or null for a name with no file
var _started := {}               ## name -> the frame it last started on
var _count := 0                  ## effects started: each player keeps the count it started at
## The effect every click on a control sounds (FR-7): a button pressed (mouse, key or pad), a list's row clicked, a
## menu's item chosen. "" (the default) sounds none. Set from `sfx/control_click` at start; set it before the controls
## are made (the ones made while it is "" stay quiet).
var click := "":
	set(v):
		click = v
		if is_inside_tree() and v != "" and not get_tree().node_added.is_connected(_hook):
			get_tree().node_added.connect(_hook)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS   # a paused game (a menu, a dialog) still clicks (FR-1)
	if AudioServer.get_bus_index(BUS) < 0:
		AudioServer.bus_count += 1   # never add_bus(): a web build plays nothing through it (music.spec.md FR-7)
		AudioServer.set_bus_name(AudioServer.bus_count - 1, BUS)
		AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = BUS
		add_child(p)
		players.append(p)
	click = String(ProjectSettings.get_setting(CLICK_SETTING, ""))


## Play effect `effect` once (its name in sound/effects/, or a res:// path), `volume_db` louder or softer than the file
## and at `pitch` (1 = as recorded). Returns the player it plays on, or null when it plays nothing (an unknown name,
## or the same effect again in the same frame) (FR-2, FR-3, FR-4).
func play(effect: String, volume_db := 0.0, pitch := 1.0) -> AudioStreamPlayer:
	var s := stream(effect)
	if s == null:
		return null
	var frame := Engine.get_process_frames()
	if int(_started.get(effect, -1)) == frame:
		return null
	_started[effect] = frame
	var p := _free_player()
	_count += 1
	p.set_meta("started", _count)
	p.stream = s
	p.volume_db = VOLUME_DB + volume_db
	p.pitch_scale = pitch
	p.play()
	played.append(effect)
	if played.size() > HISTORY:
		played.pop_front()
	return p


## The stream of effect `effect`, set to play once; null (and one warning) when there is no such file (FR-4).
func stream(effect: String) -> AudioStream:
	if not _streams.has(effect):
		var path := Sfx.path_of(effect)
		if path == "":
			push_warning("Sfx: no effect '%s' (a file %s%s.wav, .ogg or .mp3)" % [effect, DIR, effect])
			_streams[effect] = null
		else:
			_streams[effect] = Sfx.once(load(path) as AudioStream)
	return _streams[effect]


## Stop every effect and forget what played (between tests) (FR-6).
func reset() -> void:
	for p in players:
		p.stop()
	played.clear()
	_started.clear()


## The res:// path of effect `effect`: a res:// path as it is, else the first of sound/effects/<effect>.wav, .ogg,
## .mp3 that exists; "" when there is none (FR-2).
static func path_of(effect: String) -> String:
	if effect.begins_with("res://"):
		return effect if ResourceLoader.exists(effect) else ""
	for e: String in EXTENSIONS:
		var p := "%s%s.%s" % [DIR, effect, e]
		if ResourceLoader.exists(p):
			return p
	return ""


## The stream set to play once, whatever its format or import settings (FR-2).
static func once(s: AudioStream) -> AudioStream:
	if s is AudioStreamMP3:
		(s as AudioStreamMP3).loop = false
	elif s is AudioStreamOggVorbis:
		(s as AudioStreamOggVorbis).loop = false
	elif s is AudioStreamWAV:
		(s as AudioStreamWAV).loop_mode = AudioStreamWAV.LOOP_DISABLED
	return s


## A control entered the tree: its clicks sound `click` (FR-7). Hooked once, however often it enters.
func _hook(n: Node) -> void:
	if click == "" or not (n is BaseButton or n is ItemList or n is PopupMenu) or n.has_meta("sfx_hooked"):
		return
	n.set_meta("sfx_hooked", true)
	if n is BaseButton:
		(n as BaseButton).pressed.connect(clicked.bind(n))
	elif n is ItemList:
		(n as ItemList).item_clicked.connect(func(_i: int, _at: Vector2, button: int) -> void:
			if button == MOUSE_BUTTON_LEFT:
				clicked(n))
	else:
		(n as PopupMenu).id_pressed.connect(func(_id: int) -> void: clicked(n))


## Control `n` was clicked: its own effect (meta `sfx`; "" for none), else `click` (FR-7).
func clicked(n: Node) -> void:
	var e := String(n.get_meta(OWN, click))
	if e != "":
		play(e)


## A player that is free, else the one started longest ago (FR-3).
func _free_player() -> AudioStreamPlayer:
	for p in players:
		if not p.playing:
			return p
	var oldest := players[0]
	for p in players:
		if int(p.get_meta("started", 0)) < int(oldest.get_meta("started", 0)):
			oldest = p
	return oldest
