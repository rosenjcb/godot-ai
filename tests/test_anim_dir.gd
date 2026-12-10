extends TestCase
## Spec: characters/anim_dir.spec.md


func _frames(names: Array) -> SpriteFrames:
	var f := SpriteFrames.new()
	for n in names:
		f.add_animation(n)
	return f


## [TC-TVJO] Given vector (1, 0), when converted, then the direction is east
func test_east() -> void:
	eq(AnimDir.from_vector(Vector2(1, 0)), "east")


## [TC-S93B] Given vector (0, 1), when converted, then the direction is south
func test_south() -> void:
	eq(AnimDir.from_vector(Vector2(0, 1)), "south")


## [TC-UALV] Given vector (-1, -1), when converted, then the direction is north-west
func test_north_west() -> void:
	eq(AnimDir.from_vector(Vector2(-1, -1)), "north-west")


## [TC-B2NJ] Given vector (0.9, 0.3), when converted, then it snaps to east
func test_snap_to_east() -> void:
	eq(AnimDir.from_vector(Vector2(0.9, 0.3)), "east")


## [TC-QTKO] Given vector (-0.5, 0.9), when converted, then it snaps to south-west
func test_snap_to_south_west() -> void:
	eq(AnimDir.from_vector(Vector2(-0.5, 0.9)), "south-west")


## [TC-016O] Given north-east, when the horizontal part is read, then it is east
func test_horizontal_of_diagonal() -> void:
	eq(AnimDir.horizontal("north-east"), "east")


## [TC-160W] Given south, when the horizontal part is read, then it is empty
func test_horizontal_of_vertical() -> void:
	eq(AnimDir.horizontal("south"), "")


## [TC-6GG4] Given walk_east and walk_north, when facing north, then walk_north is chosen
func test_exact_match_wins() -> void:
	eq(AnimDir.resolve(_frames(["walk_east", "walk_north"]), "walk", "north"), "walk_north")


## [TC-PEW1] Given walk_east and walk_west, when facing north-west, then walk_west is chosen
func test_diagonal_falls_back_to_horizontal() -> void:
	eq(AnimDir.resolve(_frames(["walk_east", "walk_west"]), "walk", "north-west"), "walk_west")


## [TC-BTZC] Given walk_east and walk_west, when facing north with fallback west, then walk_west is chosen
func test_vertical_uses_fallback() -> void:
	eq(AnimDir.resolve(_frames(["walk_east", "walk_west"]), "walk", "north", "west"), "walk_west")


## [TC-QVLD] Given no run animations, when resolving run, then the result is empty
func test_missing_action_is_empty() -> void:
	eq(AnimDir.resolve(_frames(["walk_east"]), "run", "east"), "")


## [TC-V3CT] Given north-west, then up, when converted to vectors, then (-0.707, -0.707), then (0, 0)
func test_to_vector() -> void:
	vnear(AnimDir.to_vector("north-west"), Vector2(-0.7071, -0.7071), 0.001, "north-west")
	eq(AnimDir.to_vector("up"), Vector2.ZERO, "unknown")
