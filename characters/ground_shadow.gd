@tool
class_name GroundShadow
extends Node2D
## A soft dark oval on the floor under a character or loose prop. In a 3/4 view the floor is seen
## from above, so without it a sprite looks pasted onto the map instead of standing on it.
## Put it as the FIRST child (drawn under the sprite), at the node origin (the feet).
## See docs/perspective.spec.md.

@export var radius := Vector2(30, 10):
	set(v):
		radius = v
		queue_redraw()
@export var color := Color(0, 0, 0, 0.28):
	set(v):
		color = v
		queue_redraw()


func _draw() -> void:
	# Stepped rows instead of a smooth polygon, so the edge looks like pixel art.
	var rows := int(ceil(radius.y))
	for i in range(-rows, rows):
		var y := i + 0.5
		var t := 1.0 - (y * y) / (radius.y * radius.y)
		if t <= 0.0:
			continue
		var half := roundf(radius.x * sqrt(t))
		draw_rect(Rect2(-half, i, half * 2.0, 1.0), color)
