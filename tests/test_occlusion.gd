extends TestCase
## Spec: levels/occlusion.spec.md

const S := Occlusion.State


## A level with a hall at zone (2, 2, 6, 5) (inside (3, 4, 3, 1), an interior) and a gate at zone (10, 2, 3, 4), and
## its Occlusion over them.
func _level() -> Occlusion:
	var root := add(Node2D.new()) as Node2D
	var hall := Node2D.new()
	hall.name = "Hall"
	hall.add_to_group("occluder")
	hall.set_meta("zone", Rect2i(2, 2, 5, 4))
	hall.set_meta("inside", [Rect2i(3, 4, 3, 1)])
	hall.set_meta("opens", true)
	hall.set_meta("interior", NodePath("../HallInside"))
	hall.set_meta("hole", Rect2(64, 64, 160, 128))
	root.add_child(hall)
	var inner := Node2D.new()
	inner.name = "HallInside"
	inner.visible = false
	root.add_child(inner)
	var gate := Node2D.new()
	gate.name = "Gate"
	gate.add_to_group("occluder")
	gate.set_meta("zone", Rect2i(10, 2, 3, 4))
	gate.set_meta("inside", [Rect2i(11, 2, 1, 4)])
	root.add_child(gate)
	var o := Occlusion.new()
	o.map_rect = Rect2(0, 0, 640, 640)
	root.add_child(o)
	return o


func _alpha(o: Occlusion, name: String) -> float:
	return (o.get_parent().get_node(name) as Node2D).modulate.a


func _inside_shown(o: Occlusion) -> bool:
	return (o.get_parent().get_node("HallInside") as Node2D).visible


## [TC-OC1S] Given a zone and an inside, when the state is asked for cells, then a hall opens, a gate fades, behind fades and elsewhere shows
func test_state_for() -> void:
	var zone := Rect2i(10, 7, 15, 8)
	var inside := [Rect2i(11, 11, 13, 3), Rect2i(17, 14, 1, 1)]
	for c in [Vector2i(17, 12), Vector2i(17, 14)]:
		eq(Occlusion.state_for(c, zone, inside, true), S.OPEN, "hall at %s" % c)
		eq(Occlusion.state_for(c, zone, inside, false), S.FADED, "gate at %s" % c)
	eq(Occlusion.state_for(Vector2i(12, 8), zone, inside, true), S.FADED, "behind")
	eq(Occlusion.state_for(Vector2i(17, 20), zone, inside, true), S.SHOWN, "elsewhere")


## [TC-OC2O] Given a hall and a gate, when the player is in the hall, then it opens and shows its inside and the gate stays shown
func test_open_hall() -> void:
	var o := _level()
	o.update(Vector2i(4, 4), true)
	eq(o.state_of("Hall"), S.OPEN, "open")
	eq(_alpha(o, "Hall"), 0.0, "outside gone")
	check(_inside_shown(o), "inside shown")
	eq(o.state_of("Gate"), S.SHOWN, "gate shown")
	eq(_alpha(o, "Gate"), 1.0, "gate solid")


## [TC-OC2F] Given a hall and a gate, when the player is behind the hall, under the gate and in the open, then each fades or shows
func test_fade() -> void:
	var o := _level()
	o.update(Vector2i(4, 2), true)
	eq(o.state_of("Hall"), S.FADED, "behind: faded")
	near(_alpha(o, "Hall"), Occlusion.FADE, 0.001, "faded alpha")
	check(not _inside_shown(o), "inside hidden while behind")
	o.update(Vector2i(11, 3), true)
	eq(o.state_of("Gate"), S.FADED, "under the gate")
	eq(o.state_of("Hall"), S.SHOWN, "hall back")
	o.update(Vector2i(20, 20), true)
	eq(o.with_state(S.FADED).size() + o.with_state(S.OPEN).size(), 0, "everything shown")


## [TC-OC3D] Given the hall open, when the player leaves it, then the dim's hole goes with it
func test_dim() -> void:
	var o := _level()
	o.update(Vector2i(4, 4), true)
	eq(o.holes().size(), 1, "one hole")
	eq(o.holes()[0], Rect2(64, 64, 160, 128), "the hall's hole")
	o.update(Vector2i(20, 20), true)
	eq(o.holes().size(), 0, "no dim outside")


## [TC-OC4P] Given a player node in the hall, when a frame passes, then the hall opens
func test_player_cell() -> void:
	var o := _level()
	var p := Node2D.new()
	p.add_to_group("player")
	p.position = Vector2(4.5, 4.5) * 32.0
	o.get_parent().add_child(p)
	await physics_frames(2)
	eq(o.state_of("Hall"), S.OPEN, "open")
