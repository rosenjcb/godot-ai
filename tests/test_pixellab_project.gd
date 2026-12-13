extends TestCase
## Spec: docs/pixellab-project.spec.md
## Every PixelLab asset the game uses belongs to the game: art/pixellab_project.json names the game's PixelLab
## folder and tag, and every manifest entry carries "project": "<tag>". Checked from the files with
## PixellabProject (art/pixellab_project.gd), the twin of tools/py/_project.py.

const GOOD := {"name": "Kpop Dog Walkers", "folder_id": "41dcd56d-a9dc-4f96-9854-7da9eae8df46", "tag": "kpop-dog-walkers"}


## [TC-PP1I] Given identities good and bad, when they are checked, then only a name, a project uuid and a slug tag pass
func test_identity_rules() -> void:
	eq(PixellabProject.identity_problems(GOOD).size(), 0, "a good identity")
	check(not PixellabProject.identity_problems({"name": "", "folder_id": GOOD.folder_id, "tag": "x"}).is_empty(), "empty name")
	check(not PixellabProject.identity_problems({"name": "X", "folder_id": "not-a-uuid", "tag": "x"}).is_empty(), "bad folder_id")
	check(not PixellabProject.identity_problems({"name": "X", "folder_id": GOOD.folder_id, "tag": "Kpop Dog"}).is_empty(), "tag not a slug")
	check(not PixellabProject.identity_problems({"name": "X", "folder_id": GOOD.folder_id, "tag": "in-game"}).is_empty(), "status tag")
	check(not PixellabProject.identity_problems([]).is_empty(), "not an object")


## [TC-PP2E] Given manifest entries, when their project is checked, then only this game's tag passes
func test_entry_rules() -> void:
	eq(PixellabProject.entry_problem({"id": "a", "project": "kpop-dog-walkers"}, "kpop-dog-walkers"), "")
	check(PixellabProject.entry_problem({"id": "a"}, "kpop-dog-walkers") != "", "no project")
	check(PixellabProject.entry_problem({"id": "a", "project": "taglit"}, "kpop-dog-walkers") != "", "another game's tag")


## [TC-PP3M] Given this project, when it has an identity, then it is valid and every manifest entry carries its tag
func test_manifests_belong_to_the_game() -> void:
	var ident = PixellabProject.identity()
	if ident == null:
		# the template, or a game not backfilled yet (./tools/check_pixellab_project says what to do)
		print("    no art/pixellab_project.json: skipped (%d manifest entries)" % PixellabProject.entries().size())
		return
	var problems := PixellabProject.identity_problems(ident)
	check(problems.is_empty(), "art/pixellab_project.json: %s" % ", ".join(problems))
	if not problems.is_empty():
		return
	for le in PixellabProject.entries():
		var p := PixellabProject.entry_problem(le[1], ident.tag)
		check(p == "", "%s: %s (./tools/check_pixellab_project)" % [le[0], p])
