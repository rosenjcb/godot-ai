class_name AnimDir
## Shared helpers for 8-direction "<action>_<direction>" animations built by tools/build_spriteframes.ps1.

const DIRS := ["east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east"]


## Snap a vector to one of the 8 direction names (Godot +Y is down, so angle 0 = east, PI/2 = south).
static func from_vector(v: Vector2) -> String:
	return DIRS[wrapi(roundi(v.angle() / (PI / 4.0)), 0, 8)]


## Unit vector of a direction name (the inverse of from_vector). Unknown names give Vector2.ZERO.
static func to_vector(dir: String) -> Vector2:
	var i := DIRS.find(dir)
	return Vector2.ZERO if i < 0 else Vector2.RIGHT.rotated(i * PI / 4.0)


## "east"/"west" component of a direction, or "" for pure north/south.
static func horizontal(dir: String) -> String:
	if dir.ends_with("east"):
		return "east"
	if dir.ends_with("west"):
		return "west"
	return ""


## Best available animation for (action, facing):
## exact -> horizontal part (north-east -> east) -> fallback_h -> "" (caller decides).
static func resolve(frames: SpriteFrames, action: String, facing: String, fallback_h := "east") -> String:
	var candidates := ["%s_%s" % [action, facing]]
	var h := horizontal(facing)
	if h != "":
		candidates.append("%s_%s" % [action, h])
	candidates.append("%s_%s" % [action, fallback_h])
	for c in candidates:
		if frames.has_animation(c):
			return c
	return ""
