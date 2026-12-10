extends SceneTree

# Uso: godot --headless --script empaquetar.gd -- <carpeta del proyecto> <salida.pck>
func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var src: String = args[0]
	var packer := PCKPacker.new()
	var error := packer.pck_start(args[1])
	var files := ["project.godot", "main.tscn", "main.gd"]
	for folder in ["art", "cheats"]:
		if not DirAccess.dir_exists_absolute(src + "/" + folder):
			continue
		for f in DirAccess.get_files_at(src + "/" + folder):
			if f.get_extension() in ["png", "cht"]:
				files.append(folder + "/" + f)
	for f in files:
		error = error if error != OK else packer.add_file("res://" + f, src + "/" + f)
	error = error if error != OK else packer.flush()
	print("archivos: %d, resultado: %d" % [files.size(), error])
	quit(error)
