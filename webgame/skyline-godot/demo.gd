extends Node2D

@onready var camera: Camera2D = $Camera2D

var playing := false

func _process(delta: float) -> void:
	var direction := Input.get_axis("ui_left", "ui_right")
	if not is_zero_approx(direction):
		camera.position.x += direction * 650.0 * delta
	elif playing:
		camera.position.x += 240.0 * delta

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			playing = not playing
		elif event.keycode == KEY_HOME:
			playing = false
			camera.position.x = 0.0
