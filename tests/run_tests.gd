extends SceneTree
## Headless test runner.
##   godot --headless --path . --script res://tests/run_tests.gd [-- <name filter>]
## Runs every res://tests/test_*.gd (a TestCase), each `func test_*` in source order.
## Prints the spec test id tag from the `## [TC-...]` line above each test. Exit code 1 on any failure.
## A test fails when it reports a failure, when a script error happens while it runs (a broken script
## would otherwise just end the test early and pass), or when it runs longer than TEST_TIMEOUT_S (a
## script error inside an awaited call never returns, which used to hang the whole run).

const TEST_DIR := "res://tests"
const TEST_TIMEOUT_S := 30.0
const SLOW_TEST_S := 0.5


## Collects script errors (runtime errors and parse errors), not deliberate push_error() calls.
class ScriptErrors extends Logger:
	var mutex := Mutex.new()
	var errors: Array[String] = []

	func _log_error(_function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		var text := rationale if rationale != "" else code
		if error_type != ERROR_TYPE_SCRIPT and not ("Parse Error" in text or "Failed to load script" in text):
			return
		mutex.lock()
		errors.append("script error: %s (%s:%d)" % [text, file, line])
		mutex.unlock()

	func take() -> Array[String]:
		mutex.lock()
		var out := errors.duplicate()
		errors.clear()
		mutex.unlock()
		return out


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var filter := ""
	var user_args := OS.get_cmdline_user_args()
	if user_args.size() > 0:
		filter = user_args[0]

	var tag_re := RegEx.create_from_string("##\\s*(\\[TC-[A-Z0-9]{4}\\][^\\n]*)\\n\\s*func\\s+(test_\\w+)")
	var func_re := RegEx.create_from_string("(?m)^func\\s+(test_\\w+)")
	var passed := 0
	var failed: Array[String] = []
	var started := Time.get_ticks_msec()
	var script_errors := ScriptErrors.new()
	OS.add_logger(script_errors)

	var files := Array(DirAccess.get_files_at(TEST_DIR)).filter(
		func(f: String) -> bool: return f.begins_with("test_") and f.ends_with(".gd") and f != "test_case.gd")
	files.sort()
	for file in files:
		var path: String = TEST_DIR + "/" + file
		script_errors.take()
		var script: GDScript = load(path)
		var load_errors := script_errors.take()
		if script == null or not script.can_instantiate() or not load_errors.is_empty():
			print("
== %s
  FAIL  the test file doesn't compile" % file)
			for e in load_errors:
				print("        - %s" % e)
			failed.append("%s :: (doesn't compile)" % file)
			continue
		var src := script.source_code
		var tags := {}
		for m in tag_re.search_all(src):
			tags[m.get_string(2)] = m.get_string(1)
		var names: Array[String] = []
		for m in func_re.search_all(src):
			names.append(m.get_string(1))

		print("\n== %s" % file)
		var file_started := Time.get_ticks_msec()
		var suite: TestCase = script.new()
		suite.name = file.get_basename()
		root.add_child(suite)
		for test_name in names:
			var label: String = tags.get(test_name, test_name)
			if filter != "" and not (filter in file or filter in label or filter in test_name):
				continue
			suite.failures.clear()
			script_errors.take()
			var test_started := Time.get_ticks_msec()
			await suite.before_each()
			if not await _run_with_timeout(suite, test_name):
				suite.failures.append("timed out after %d s (often a script error inside an awaited call)" % TEST_TIMEOUT_S)
			await suite.after_each()
			suite.failures.append_array(script_errors.take())
			if suite.failures.is_empty():
				passed += 1
				print("  PASS  %s%s" % [label, _ms(test_started)])
			else:
				failed.append("%s :: %s" % [file, label])
				print("  FAIL  %s%s" % [label, _ms(test_started)])
				for f in suite.failures:
					print("        - %s" % f)
		suite.queue_free()
		await process_frame
		print("  -- %s: %.1f s" % [file, (Time.get_ticks_msec() - file_started) / 1000.0])

	print("\n%d passed, %d failed  (%.1f s)" % [passed, failed.size(), (Time.get_ticks_msec() - started) / 1000.0])
	for f in failed:
		print("  FAILED: %s" % f)
	OS.remove_logger(script_errors)
	quit(1 if failed.size() > 0 else 0)


## " (1.2 s)" after a test that took SLOW_TEST_S or longer, so slow tests stand out
## (every test's time when the TEST_TIMES environment variable is set).
func _ms(started: int) -> String:
	var s := (Time.get_ticks_msec() - started) / 1000.0
	if OS.get_environment("TEST_TIMES") != "":
		return "  (%.3f s)" % s
	return "  (%.1f s)" % s if s >= SLOW_TEST_S else ""


## Run one test; false if it hasn't finished after TEST_TIMEOUT_S (it is abandoned, the run goes on).
func _run_with_timeout(suite: TestCase, test_name: String) -> bool:
	var done := [false]
	var run := func() -> void:
		await suite.call(test_name)
		done[0] = true
	run.call()
	var deadline := Time.get_ticks_msec() + int(TEST_TIMEOUT_S * 1000.0)
	while not done[0] and Time.get_ticks_msec() < deadline:
		await process_frame
	return done[0]
