class_name Occlusion
extends Node2D
## Buildings that get out of the player's way (levels/occlusion.spec.md). A generated level (tools/py/level_kit.py:
## add_occluder, add_interior, add_occlusion) holds one occluder per building: a node in group "occluder", sorted
## with the characters at its footprint's south edge, holding the building's outside (front and roof, or one
## sprite), with its cells in metadata:
##   zone       Rect2i: every cell its outside covers (the footprint and the ground its roof hides behind it)
##   inside     Array of Rect2i: the cells that count as in it (a hall's inside and doors, a gate's passes)
##   opens      true for a hall: standing in it lifts the outside off and shows the inside
##   interior   NodePath to the hall's inside (hidden until the player is in it)
##   hole       Rect2 (px): what stays lit around an open hall while the rest of the level dims
##   min_alpha  how far it fades when the player is behind it (a landmark fades less)
## Cells are `tile` px squares from the parent's origin. Each frame this node looks at the cell the player's feet
## are in (the first node in group `player_group`): a hall the player is in OPENS (outside gone, inside shown, the
## rest of the level dimmed); anything else whose zone holds the player (behind it, or under a gate) FADES; the rest
## stays SHOWN. Changes ease over FADE_TIME.

enum State { SHOWN, FADED, OPEN }

const FADE := 0.28        ## alpha of a building the player is behind
const FADE_TIME := 0.18   ## s a fade takes
const DIM := Color(0.06, 0.04, 0.09, 0.5)

@export var map_rect := Rect2()        ## px: the whole level (what the dim covers)
@export var tile := 32                 ## px per cell
@export var player_group := "player"   ## the group whose first node is the player

var _items: Array[Dictionary] = []
var _cell := Vector2i(-99999, -99999)
var _holes: Array[Rect2] = []


func _ready() -> void:
	for n in get_parent().find_children("*", "Node2D", true, false):
		if n.is_in_group("occluder"):
			var it := {
				"node": n,
				"zone": n.get_meta("zone", Rect2i()),
				"inside": n.get_meta("inside", []),
				"opens": n.get_meta("opens", false),
				"min_alpha": float(n.get_meta("min_alpha", FADE)),
				"hole": n.get_meta("hole", Rect2()),
				"interior": n.get_node_or_null(n.get_meta("interior", NodePath(""))),
				"state": State.SHOWN,
				"tween": null,
			}
			_items.append(it)


## The state a building takes for the player's feet in `cell`.
static func state_for(cell: Vector2i, zone: Rect2i, inside: Array, opens: bool) -> State:
	for r in inside:
		if (r as Rect2i).has_point(cell):
			return State.OPEN if opens else State.FADED
	return State.FADED if zone.has_point(cell) else State.SHOWN


## Occluders whose state is `s` now.
func with_state(s: State) -> Array[Node]:
	var out: Array[Node] = []
	for it in _items:
		if it["state"] == s:
			out.append(it["node"])
	return out


## The state of the occluder named `name`, or -1.
func state_of(name: String) -> int:
	for it in _items:
		if String((it["node"] as Node).name) == name:
			return it["state"]
	return -1


## The boxes (px) kept lit round the open halls; empty when none is open.
func holes() -> Array[Rect2]:
	return _holes.duplicate()


func _process(_delta: float) -> void:
	var p := get_tree().get_first_node_in_group(player_group) as Node2D
	if p == null:
		return
	var c := Vector2i((get_parent().to_local(p.global_position) / float(tile)).floor())
	if c != _cell:
		update(c)


## Put every building in the state the player's feet in `cell` call for. `instant` skips the easing (tests, arrival).
func update(cell: Vector2i, instant := false) -> void:
	_cell = cell
	_holes.clear()
	for it in _items:
		var s := state_for(cell, it["zone"], it["inside"], it["opens"])
		if s == State.OPEN and (it["hole"] as Rect2).has_area():
			_holes.append(it["hole"])
		if s == it["state"] and not instant:
			continue
		it["state"] = s
		var a := 1.0
		if s == State.FADED:
			a = it["min_alpha"]
		elif s == State.OPEN:
			a = 0.0
		var node := it["node"] as Node2D
		if it["tween"] != null and (it["tween"] as Tween).is_valid():
			(it["tween"] as Tween).kill()
		if instant or not is_inside_tree():
			node.modulate.a = a
		else:
			var tw := create_tween()
			tw.tween_property(node, "modulate:a", a, FADE_TIME)
			it["tween"] = tw
		var inner := it["interior"] as Node2D
		if inner:
			inner.visible = s == State.OPEN
	queue_redraw()


## The dim around an open hall: the whole level, but for the box round every open hall.
func _draw() -> void:
	if _holes.is_empty() or not map_rect.has_area():
		return
	var h := _holes[0]
	for r in _holes:
		h = h.merge(r)
	var m := map_rect
	draw_rect(Rect2(m.position, Vector2(m.size.x, h.position.y - m.position.y)), DIM)
	draw_rect(Rect2(Vector2(m.position.x, h.end.y), Vector2(m.size.x, m.end.y - h.end.y)), DIM)
	draw_rect(Rect2(Vector2(m.position.x, h.position.y), Vector2(h.position.x - m.position.x, h.size.y)), DIM)
	draw_rect(Rect2(Vector2(h.end.x, h.position.y), Vector2(m.end.x - h.end.x, h.size.y)), DIM)
