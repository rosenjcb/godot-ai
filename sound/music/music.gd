extends Node
## Autoload "Music": the background music, one looping track at a time on its own "Music" bus, faded in and out.
## A level asks for the track where the player is (`Music.play(path)`; asking for the one already playing does nothing,
## so it may ask every frame) and for silence (`Music.stop()`, in its `_exit_tree`). A level with a layout can mark
## music zones (`"music": [{"track": path, "rect": [c0, r0, c1, r1]}]`) and look them up with `Music.zone_track`.
## Keeps playing over the paused game (dialogs, shops). The game's tracks and how to add one: sound/music/README.md.
## Spec: sound/music/music.spec.md

const BUS := "Music"
const VOLUME_DB := -8.0     ## a track at full volume, under the game's sounds (FR-2)
const SILENT_DB := -60.0
const FADE := 1.5           ## s to fade a track in, and to fade it out (FR-3)

var track := ""             ## res:// path of the track playing or fading in; "" = silence
var player: AudioStreamPlayer
var _tween: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS   # a paused game (a dialog, a shop) keeps its music (FR-5)
	if AudioServer.get_bus_index(BUS) < 0:
		AudioServer.bus_count += 1   # never add_bus(): a web build plays nothing through a bus made with it (FR-7)
		AudioServer.set_bus_name(AudioServer.bus_count - 1, BUS)
		AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	player = AudioStreamPlayer.new()
	player.bus = BUS
	player.volume_db = SILENT_DB
	add_child(player)


## Play the track at `path` (looped), fading out what plays now and fading it in; "" is stop(). Asking for the
## track already playing does nothing, so a level may ask every frame (FR-3).
func play(path: String) -> void:
	if path == "":
		stop()
		return
	if path == track:
		return
	track = path
	var stream := looped(load(path) as AudioStream)
	_new_tween()
	if player.playing:
		_tween.tween_property(player, "volume_db", SILENT_DB, FADE)
	_tween.tween_callback(func() -> void:
		player.stream = stream
		player.volume_db = SILENT_DB
		player.play())
	_tween.tween_property(player, "volume_db", VOLUME_DB, FADE)


## Fade the music out (FR-3).
func stop() -> void:
	if track == "":
		return
	track = ""
	_new_tween()
	_tween.tween_property(player, "volume_db", SILENT_DB, FADE)
	_tween.tween_callback(player.stop)


## Silence now, no fade: between tests, and on a save being loaded.
func reset() -> void:
	if _tween:
		_tween.kill()
	track = ""
	if player:
		player.stop()
		player.volume_db = SILENT_DB


func _new_tween() -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween()


## The stream set to loop, whatever its format (FR-1).
static func looped(s: AudioStream) -> AudioStream:
	if s is AudioStreamMP3:
		(s as AudioStreamMP3).loop = true
	elif s is AudioStreamOggVorbis:
		(s as AudioStreamOggVorbis).loop = true
	elif s is AudioStreamWAV:
		var w := s as AudioStreamWAV
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = int(w.get_length() * w.mix_rate)
	return s


## The track of the first music zone (`{"track": path, "rect": [c0, r0, c1, r1]}`, corners inclusive) that holds
## `cell`, or "" when none does (FR-4).
static func zone_track(zones: Array, cell: Vector2i) -> String:
	for z: Dictionary in zones:
		var r: Array = z["rect"]
		if cell.x >= int(r[0]) and cell.x <= int(r[2]) and cell.y >= int(r[1]) and cell.y <= int(r[3]):
			return String(z["track"])
	return ""
