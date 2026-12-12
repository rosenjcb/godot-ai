extends Node
## The game's own part of TestCase. tests/test_case.gd (the template's, installed, never edited in a game)
## extends this file, so what you add here is available in every test: cleanup for the game's global
## state, and helpers. Template content: committed in the game and yours to edit.


## Called after each test, after TestCase's own cleanup (spawned nodes freed, inputs released, the tree
## unpaused, every autoload's reset() called, "free_after_test" nodes freed). Free the game's UI screens,
## reload data a test may have edited, rebuild worlds.
func game_after_each() -> void:
	pass
