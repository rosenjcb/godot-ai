extends TestCase
## Tests for sound/music/music.spec.md

const TRACK := "res://tests/fixtures/music_loop.wav"


## [TC-MU1Z] Given a level's music zones, when a cell is looked up, then it gets the first zone holding it, or none
func test_zone_track() -> void:
	var zones := [{"track": TRACK, "rect": [0, 14, 66, 109]}, {"track": "other", "rect": [0, 0, 66, 200]}]
	eq(Music.zone_track(zones, Vector2i(0, 14)), TRACK, "a corner is inside")
	eq(Music.zone_track(zones, Vector2i(66, 109)), TRACK, "the far corner too")
	eq(Music.zone_track(zones, Vector2i(10, 13)), "other", "the next zone")
	eq(Music.zone_track([], Vector2i(10, 20)), "", "no zones, no music")


## [TC-MU2P] Given silence, when a track is played, asked for again and stopped, then it plays looped once and stops
func test_play_and_stop() -> void:
	Music.play(TRACK)
	eq(Music.track, TRACK, "playing")
	var t := Music._tween
	Music.play(TRACK)
	check(Music._tween == t, "the same track again changes nothing")
	await physics_frames(3)
	check(Music.player.playing, "the player is on")
	eq((Music.player.stream as AudioStreamWAV).loop_mode, AudioStreamWAV.LOOP_FORWARD, "looped")
	eq(Music.player.bus, Music.BUS, "on the Music bus")
	eq(Music.process_mode, Node.PROCESS_MODE_ALWAYS, "it plays on while the game is paused")
	Music.stop()
	eq(Music.track, "", "stopped")
	Music.play("")
	eq(Music.track, "", "an empty track is silence")


## [TC-MU3L] Given a track of each format, when it is made to loop, then it loops
func test_looped() -> void:
	var mp3 := Music.looped(AudioStreamMP3.new()) as AudioStreamMP3
	check(mp3.loop, "mp3")
	var ogg := Music.looped(AudioStreamOggVorbis.new()) as AudioStreamOggVorbis
	check(ogg.loop, "ogg")
	var wav := Music.looped(load(TRACK)) as AudioStreamWAV
	eq(wav.loop_mode, AudioStreamWAV.LOOP_FORWARD, "wav")
	eq(wav.loop_end, int(wav.get_length() * wav.mix_rate), "the whole wav")
