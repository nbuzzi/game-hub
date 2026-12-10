extends Control

# Carpeta que contiene este proyecto (cuando se corre desde el editor).
var PC := ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir()
const STATE := "user://estado.json"
const LANGS := ["ES", "EN", "PT"]

# Textos en español, inglés y portugués (en ese orden).
const TEXT := {
	"subtitle": ["Tus clásicos, en alta definición", "Your classics, in high definition", "Seus clássicos, em alta definição"],
	"play": ["▶  JUGAR HD", "▶  PLAY HD", "▶  JOGAR HD"],
	"character": ["Jugás como:", "Play as:", "Jogar como:"],
	"venom_power": ["Venom tiene telaraña orgánica: no se le acaba nunca.", "Venom has organic webbing: it never runs out.", "Venom tem teia orgânica: ela nunca acaba."],
	"play_port": ["▶  Versión port", "▶  Native port", "▶  Versão port"],
	"cheats": ["Trucos", "Cheats", "Trapaças"],
	"port_cheats": ["Trucos del port", "Port cheats", "Trapaças do port"],
	"textures": ["Texturas HD", "HD textures", "Texturas HD"],
	"search": ["Buscar (en inglés: health, ammo, unlock...)", "Search (health, ammo, unlock...)", "Buscar (em inglês: health, ammo, unlock...)"],
	"show_all": ["Ver todos", "Show all", "Ver todas"],
	"clear": ["Desmarcar todo", "Clear all", "Desmarcar tudo"],
	"count": ["%d activados  ·  %d disponibles", "%d enabled  ·  %d available", "%d ativadas  ·  %d disponíveis"],
	"port_note": ["Solo para la versión port de Crash Team Racing.", "Only for the native port of Crash Team Racing.", "Somente para a versão port de Crash Team Racing."],
	"tex_count": ["Texturas en HD de este juego: %d", "HD textures for this game: %d", "Texturas em HD deste jogo: %d"],
	"auto": ["Convertir automáticamente mientras juego", "Convert automatically while I play", "Converter automaticamente enquanto jogo"],
	"convert": ["Convertir ahora", "Convert now", "Converter agora"],
	"help": [
		"El emulador guarda cada textura nueva que aparece y tu placa de video la rehace en HD.\nDentro del juego, F9 carga las que se convirtieron recién.",
		"The emulator saves every new texture it shows and your graphics card rebuilds it in HD.\nIn game, press F9 to load the freshly converted ones.",
		"O emulador salva cada textura nova que aparece e sua placa de vídeo a refaz em HD.\nDentro do jogo, F9 carrega as recém-convertidas."],
	"no_disc": ["No encuentro el disco en %s", "Disc not found in %s", "Não encontrei o disco em %s"],
	"no_save": ["No pude guardar los trucos.", "Could not save the cheats.", "Não consegui salvar as trapaças."],
	"opening": ["Abriendo %s...", "Starting %s...", "Abrindo %s..."],
	"no_open": ["No pude abrir el juego.", "Could not start the game.", "Não consegui abrir o jogo."],
	"converting": ["Convirtiendo texturas nuevas...", "Converting new textures...", "Convertendo texturas novas..."],
	"busy": ["Ya se está convirtiendo.", "Already converting.", "Já está convertendo."],
}

var local := OS.get_environment("LOCALAPPDATA").replace("\\", "/")
var duck := local + "/Microsoft/WinGet/Packages/Stenzek.DuckStation_Microsoft.Winget.Source_8wekyb3d8bbwe/duckstation-qt-x64-ReleaseLTCG.exe"
var data := local + "/DuckStation"
var converter := PC + "/mejorar-texturas.ps1"
# Copia del disco de Spider-Man con Venom como personaje (la crea mods/venom_mod.py).
var venom_folder := "D:/PS1-mods/Venom"
const SPIDERMAN := "SLUS-00875"
const CHARACTERS := ["Spider-Man", "Venom"]
# Poder propio de Venom: el simbionte fabrica su telaraña.
const VENOM_CHEAT := "Infinite Webbing"

var games := [
	{
		"name": "Resident Evil 3: Nemesis", "serial": "SLUS-00923", "folder": "D:/Games/PS1/RE3",
		"port": "", "color": Color("d8392f"),
		"top": {
			"Infinite Health": ["Vida infinita", "Infinite health", "Vida infinita"],
			"Infinite Item Usage (All Slots)": ["Munición y objetos infinitos", "Infinite ammo and items", "Munição e itens infinitos"],
			"Have 10 Slots": ["10 espacios de inventario", "10 inventory slots", "10 espaços de inventário"],
			"Have All Maps": ["Todos los mapas", "All maps", "Todos os mapas"],
			"Save Anywhere Press L1+Triangle": ["Guardar en cualquier lado (L1 + Triángulo)", "Save anywhere (L1 + Triangle)", "Salvar em qualquer lugar (L1 + Triângulo)"],
			"Access Item Box Anytime Press L1+Square": ["Abrir el baúl en cualquier lado (L1 + Cuadrado)", "Item box anywhere (L1 + Square)", "Baú em qualquer lugar (L1 + Quadrado)"],
			"Rapid Fire Press R1+R2+X": ["Disparo rápido (R1 + R2 + X)", "Rapid fire (R1 + R2 + X)", "Tiro rápido (R1 + R2 + X)"],
			"Almost All Doors Open": ["Casi todas las puertas abiertas", "Almost all doors open", "Quase todas as portas abertas"],
			"Walk Thru Walls": ["Atravesar paredes", "Walk through walls", "Atravessar paredes"],
			"Remove Cutscene Black Bars": ["Sacar las barras negras en las escenas", "No black bars in cutscenes", "Sem barras pretas nas cenas"],
			"More Blood": ["Más sangre", "More blood", "Mais sangue"],
		},
	},
	{
		"name": "Crash Team Racing", "serial": "SCUS-94426", "folder": "D:/Games/PS1/CTR",
		"port": PC + "/CTR-HighOctane/Crash Team Racing - High Octane.exe", "color": Color("f08a12"),
		"top": {
			"Unlock Everything (Characters And Tracks)": ["Desbloquear personajes y pistas", "Unlock characters and tracks", "Desbloquear personagens e pistas"],
			"Have All Awards": ["Todos los premios", "All awards", "Todos os prêmios"],
			"Freezes Clock In All Timed Races/Prevents Bosses From Using Power-Ups": ["Reloj congelado y jefes sin poderes", "Frozen clock, bosses without power-ups", "Relógio congelado e chefes sem poderes"],
			"P1\\Aku-Aku-/Uka-Uka-masks last forever": ["La máscara no se termina", "Mask lasts forever", "A máscara não acaba"],
			"P1\\Max apples": ["Frutas Wumpa al máximo", "Max Wumpa fruit", "Frutas Wumpa no máximo"],
		},
	},
	{
		"name": "Spider-Man", "serial": "SLUS-00875", "folder": "D:/Games/PS1/Spider-Man",
		"port": PC + "/SpiderMan-PC/Spider-Man/SpiderMan.exe", "color": Color("2f6fe0"),
		"top": {
			"Infinite Health": ["Vida infinita", "Infinite health", "Vida infinita"],
			"Infinite Webbing": ["Telaraña infinita", "Infinite webbing", "Teia infinita"],
			"Invincibility Cheat Enabled": ["Invencible", "Invincible", "Invencível"],
			"Enable Everything": ["Desbloquear todo", "Unlock everything", "Desbloquear tudo"],
			"Enable All Costumes": ["Todos los trajes", "All costumes", "Todos os trajes"],
			"Enable Level Select": ["Elegir cualquier nivel", "Level select", "Escolher qualquer fase"],
			"Moon jump + hover \"Hold X on the way down to slowly hover downwards\"": ["Salto lunar (mantené X al caer)", "Moon jump (hold X while falling)", "Pulo lunar (segure X ao cair)"],
			"Walk through walls \"Press L3 to toggle on/off\"": ["Atravesar paredes (L3)", "Walk through walls (L3)", "Atravessar paredes (L3)"],
			"Punches and kicks hit anywhere \"Press R3 + D-pad up to toggle on/off\"": ["Golpes a distancia (R3 + arriba)", "Ranged hits (R3 + up)", "Golpes à distância (R3 + cima)"],
			"Shadow Spider Man": ["Spider-Man sombra", "Shadow Spider-Man", "Spider-Man sombra"],
		},
	},
]

# Trucos propios del port de CTR (se guardan en su config.ini).
var port_cheats := {
	"cheat_wumpa": ["Frutas Wumpa", "Wumpa fruit", "Frutas Wumpa"],
	"cheat_mask": ["Máscara", "Mask", "Máscara"],
	"cheat_turbo": ["Turbo", "Turbo", "Turbo"],
	"cheat_bombs": ["Bombas", "Bombs", "Bombas"],
	"cheat_invisible": ["Invisibilidad", "Invisibility", "Invisibilidade"],
	"cheat_engine": ["Súper motor", "Super engine", "Super motor"],
	"cheat_icy": ["Pistas con hielo", "Icy tracks", "Pistas com gelo"],
	"cheat_turbopad": ["Turbo pads", "Turbo pads", "Turbo pads"],
	"cheat_turbocount": ["Contador de turbo", "Turbo counter", "Contador de turbo"],
}

var state := {"cheats": {}, "port": {}, "auto": true, "lang": 0, "character": 0}
var current := 0
var game_pid := -1
var converter_pid := -1
var cheat_names: Array[String] = []
var art := {}

var ui: Control
var backdrop: TextureRect
var hero: TextureRect
var title: Label
var cheat_list: GridContainer
var search: LineEdit
var show_all: CheckButton
var active_label: Label
var play_button: Button
var port_button: Button
var character_box: HBoxContainer
var character_buttons: Array[Button] = []
var tex_label: Label
var status: Label
var tabs: TabContainer
var cards: Array[Button] = []


func _ready() -> void:
	_use_portable_folder()
	_load_state()
	for g in games:
		# Las imagenes son opcionales: la version publicada no las trae.
		if not FileAccess.file_exists("res://art/%s.png" % g.serial):
			continue
		var img := Image.new()
		if img.load_png_from_buffer(FileAccess.get_file_as_bytes("res://art/%s.png" % g.serial)) == OK:
			img.generate_mipmaps()
			art[g.serial] = ImageTexture.create_from_image(img)
	_build_ui()
	var timer := Timer.new()
	timer.wait_time = 30.0
	timer.autostart = true
	timer.timeout.connect(_on_timer)
	add_child(timer)
	_handle_args()


# Si la app está dentro del paquete portable, usa el emulador y los juegos que tiene al lado.
func _use_portable_folder() -> void:
	var root := OS.get_executable_path().get_base_dir()
	if not FileAccess.file_exists(root + "/emulator/portable.txt"):
		return
	data = root + "/emulator"
	duck = data + "/duckstation-qt-x64-ReleaseLTCG.exe"
	converter = root + "/tools/mejorar-texturas.ps1"
	venom_folder = root + "/mods/Venom"
	for g in games:
		g.folder = root + "/games/" + g.folder.get_file()
		g.port = ""


func t(key: String) -> String:
	return TEXT[key][int(state.lang)]


func _box(color: Color, radius := 10, border := Color.TRANSPARENT, width := 0, pad := 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(radius)
	s.border_color = border
	s.set_border_width_all(width)
	s.set_content_margin_all(pad)
	return s


func _style_button(b: Button, color: Color) -> void:
	b.add_theme_stylebox_override("normal", _box(color))
	b.add_theme_stylebox_override("hover", _box(color.lightened(0.15)))
	b.add_theme_stylebox_override("pressed", _box(color.darkened(0.2)))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())


func _picture(parent: Control) -> TextureRect:
	var p := TextureRect.new()
	p.set_anchors_preset(Control.PRESET_FULL_RECT)
	p.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	p.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	p.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	return p


# Degradado oscuro para que el texto se lea encima de las imágenes.
func _shade(parent: Control, from: Color, to: Color, vertical := true) -> void:
	var grad := Gradient.new()
	grad.set_color(0, from)
	grad.set_color(1, to)
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill_from = Vector2.ZERO
	tex.fill_to = Vector2(0, 1) if vertical else Vector2(1, 0)
	var p := _picture(parent)
	p.stretch_mode = TextureRect.STRETCH_SCALE
	p.texture = tex


func _label(text: String, size_px: int, color := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size_px)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", 6 if size_px >= 22 else 0)
	return l


func _build_ui() -> void:
	if ui:
		remove_child(ui)
		ui.queue_free()
	cards.clear()
	var th := Theme.new()
	th.default_font_size = 17
	th.set_stylebox("panel", "TabContainer", _box(Color(0.06, 0.07, 0.1, 0.88), 10))
	th.set_stylebox("tab_selected", "TabContainer", _box(Color(0.06, 0.07, 0.1, 0.88), 8, Color.TRANSPARENT, 0, 10))
	th.set_stylebox("tab_unselected", "TabContainer", _box(Color(0, 0, 0, 0.45), 8, Color.TRANSPARENT, 0, 10))
	th.set_stylebox("tab_hovered", "TabContainer", _box(Color(0.15, 0.16, 0.22, 0.8), 8, Color.TRANSPARENT, 0, 10))
	th.set_stylebox("tab_focus", "TabContainer", StyleBoxEmpty.new())
	th.set_stylebox("normal", "LineEdit", _box(Color(1, 1, 1, 0.08), 8, Color.TRANSPARENT, 0, 8))
	theme = th

	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(ui)
	var base := ColorRect.new()
	base.color = Color("0b0c12")
	base.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.add_child(base)
	backdrop = _picture(ui)
	backdrop.modulate = Color(1, 1, 1, 0.28)
	_shade(ui, Color(0.04, 0.04, 0.07, 0.2), Color(0.04, 0.04, 0.07, 0.95))

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 22)
	ui.add_child(margin)
	var page := VBoxContainer.new()
	page.add_theme_constant_override("separation", 16)
	margin.add_child(page)

	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 8)
	page.add_child(header)
	var brand := VBoxContainer.new()
	brand.add_theme_constant_override("separation", -4)
	brand.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(brand)
	brand.add_child(_label("PS1  REMASTERED", 34))
	brand.add_child(_label(t("subtitle"), 16, Color("aab0c4")))
	for i in LANGS.size():
		var b := Button.new()
		b.text = LANGS[i]
		b.custom_minimum_size = Vector2(56, 38)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_style_button(b, Color("e9ecf5") if i == int(state.lang) else Color(1, 1, 1, 0.1))
		if i == int(state.lang):
			for c in ["font_color", "font_hover_color", "font_pressed_color"]:
				b.add_theme_color_override(c, Color("0b0c12"))
		b.pressed.connect(_set_language.bind(i))
		header.add_child(b)

	var row := HBoxContainer.new()
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 18)
	page.add_child(row)

	var side_box := VBoxContainer.new()
	side_box.custom_minimum_size.x = 290
	side_box.add_theme_constant_override("separation", 12)
	row.add_child(side_box)
	for i in games.size():
		var card := Button.new()
		card.size_flags_vertical = Control.SIZE_EXPAND_FILL
		card.clip_contents = true
		card.pressed.connect(_select.bind(i))
		side_box.add_child(card)
		var pic := _picture(card)
		pic.texture = art.get(games[i].serial)
		_shade(card, Color(0, 0, 0, 0), Color(0, 0, 0, 0.9))
		var name_label := _label(games[i].name, 18)
		name_label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
		name_label.offset_top = -34
		name_label.offset_left = 12
		name_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(name_label)
		var frame := Panel.new()
		frame.name = "Frame"
		frame.set_anchors_preset(Control.PRESET_FULL_RECT)
		frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
		card.add_child(frame)
		cards.append(card)

	var main := VBoxContainer.new()
	main.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	main.add_theme_constant_override("separation", 10)
	row.add_child(main)

	var banner := Control.new()
	banner.custom_minimum_size.y = 240
	banner.clip_contents = true
	main.add_child(banner)
	hero = _picture(banner)
	_shade(banner, Color(0, 0, 0, 0), Color(0, 0, 0, 0.85))
	var banner_box := VBoxContainer.new()
	banner_box.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	banner_box.offset_left = 18
	banner_box.offset_right = -18
	banner_box.offset_top = -118
	banner_box.offset_bottom = -14
	banner_box.add_theme_constant_override("separation", 8)
	banner.add_child(banner_box)
	title = _label("", 36)
	banner_box.add_child(title)
	var play_row := HBoxContainer.new()
	play_row.add_theme_constant_override("separation", 12)
	banner_box.add_child(play_row)
	play_button = Button.new()
	play_button.text = t("play")
	play_button.custom_minimum_size = Vector2(240, 50)
	play_button.add_theme_font_size_override("font_size", 22)
	play_button.pressed.connect(_play_emulator)
	play_row.add_child(play_button)
	port_button = Button.new()
	port_button.text = t("play_port")
	port_button.custom_minimum_size = Vector2(220, 50)
	_style_button(port_button, Color(1, 1, 1, 0.16))
	port_button.pressed.connect(_play_port)
	play_row.add_child(port_button)
	character_box = HBoxContainer.new()
	character_box.add_theme_constant_override("separation", 8)
	play_row.add_child(character_box)
	character_box.add_child(_label(t("character"), 17))
	character_buttons.clear()
	for i in CHARACTERS.size():
		var b := Button.new()
		b.text = CHARACTERS[i]
		b.custom_minimum_size = Vector2(124, 50)
		b.pressed.connect(_set_character.bind(i))
		if i == 1:
			b.tooltip_text = t("venom_power")
		character_box.add_child(b)
		character_buttons.append(b)

	tabs = TabContainer.new()
	tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	main.add_child(tabs)

	var cheats_tab := VBoxContainer.new()
	cheats_tab.add_theme_constant_override("separation", 8)
	tabs.add_child(cheats_tab)
	var tools := HBoxContainer.new()
	tools.add_theme_constant_override("separation", 12)
	cheats_tab.add_child(tools)
	search = LineEdit.new()
	search.placeholder_text = t("search")
	search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	search.text_changed.connect(func(_v): _fill_cheats())
	tools.add_child(search)
	show_all = CheckButton.new()
	show_all.text = t("show_all")
	show_all.toggled.connect(func(_v): _fill_cheats())
	tools.add_child(show_all)
	var clear := Button.new()
	clear.text = t("clear")
	_style_button(clear, Color(1, 1, 1, 0.1))
	clear.pressed.connect(_clear_cheats)
	tools.add_child(clear)
	active_label = _label("", 15, Color("aab0c4"))
	cheats_tab.add_child(active_label)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	cheats_tab.add_child(scroll)
	cheat_list = GridContainer.new()
	cheat_list.columns = 2
	cheat_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cheat_list.add_theme_constant_override("h_separation", 24)
	scroll.add_child(cheat_list)

	var port_tab := GridContainer.new()
	port_tab.columns = 2
	port_tab.add_theme_constant_override("h_separation", 40)
	tabs.add_child(port_tab)
	for key in port_cheats:
		var c := CheckButton.new()
		c.text = port_cheats[key][int(state.lang)]
		c.button_pressed = state.port.get(key, false)
		c.toggled.connect(func(v):
			state.port[key] = v
			_save_state())
		port_tab.add_child(c)
	var note := _label(t("port_note"), 15, Color("aab0c4"))
	port_tab.add_child(note)

	var tex_tab := VBoxContainer.new()
	tex_tab.add_theme_constant_override("separation", 12)
	tabs.add_child(tex_tab)
	tex_label = _label("", 22)
	tex_tab.add_child(tex_label)
	var auto := CheckButton.new()
	auto.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	auto.text = t("auto")
	auto.button_pressed = state.auto
	auto.toggled.connect(func(v):
		state.auto = v
		_save_state())
	tex_tab.add_child(auto)
	var convert := Button.new()
	convert.text = t("convert")
	convert.custom_minimum_size = Vector2(240, 46)
	convert.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_style_button(convert, Color(1, 1, 1, 0.16))
	convert.pressed.connect(_convert.bind(true))
	tex_tab.add_child(convert)
	tex_tab.add_child(_label(t("help"), 15, Color("aab0c4")))

	tabs.set_tab_title(0, t("cheats"))
	tabs.set_tab_title(1, t("port_cheats"))
	tabs.set_tab_title(2, t("textures"))

	status = _label("", 16, Color("9fe08c"))
	main.add_child(status)
	_select(current)


func _set_language(i: int) -> void:
	state.lang = i
	_save_state()
	_build_ui()


func _select(i: int) -> void:
	current = i
	var g: Dictionary = games[i]
	title.text = g.name
	hero.texture = art.get(g.serial)
	backdrop.texture = art.get(g.serial)
	_style_button(play_button, g.color)
	for n in cards.size():
		var on := n == i
		cards[n].get_node("Frame").add_theme_stylebox_override("panel",
			_box(Color.TRANSPARENT, 4, games[n].color if on else Color(1, 1, 1, 0.15), 4 if on else 1))
		cards[n].modulate = Color.WHITE if on else Color(0.65, 0.65, 0.7)
	port_button.visible = g.port != ""
	_update_character()
	var is_ctr: bool = g.serial == "SCUS-94426"
	tabs.set_tab_hidden(1, not is_ctr)
	if tabs.current_tab == 1 and not is_ctr:
		tabs.current_tab = 0
	cheat_names = _read_cheat_names(g.serial)
	search.text = ""
	show_all.set_pressed_no_signal(false)
	status.text = ""
	_fill_cheats()
	_update_textures()


# El selector solo aparece en Spider-Man, y solo si existe el disco con Venom.
func _update_character() -> void:
	var is_spiderman: bool = games[current].serial == SPIDERMAN
	character_box.visible = is_spiderman and _find_cue(venom_folder) != ""
	for i in character_buttons.size():
		var on := i == int(state.character)
		_style_button(character_buttons[i], Color("e9ecf5") if on else Color(1, 1, 1, 0.16))
		for c in ["font_color", "font_hover_color", "font_pressed_color"]:
			character_buttons[i].add_theme_color_override(c, Color("0b0c12") if on else Color.WHITE)
	# El port nativo no tiene a Venom.
	if is_spiderman and character_box.visible and int(state.character) == 1:
		port_button.visible = false
	elif is_spiderman:
		port_button.visible = games[current].port != ""


func _set_character(i: int) -> void:
	state.character = i
	_save_state()
	_update_character()
	status.text = t("venom_power") if i == 1 else ""


func _playing_venom() -> bool:
	return int(state.character) == 1 and _find_cue(venom_folder) != ""


func _read_cheat_names(serial: String) -> Array[String]:
	var names: Array[String] = []
	var content := ""
	# Primero los que trae la app; si no, los que el usuario haya puesto en el emulador.
	for path in ["res://cheats/%s.cht" % serial, "%s/cheats/%s.cht" % [data, serial]]:
		if content == "" and FileAccess.file_exists(path):
			content = FileAccess.get_file_as_string(path)
	for line in content.split("\n"):
		var l := line.strip_edges()
		if l.begins_with("[") and l.ends_with("]"):
			names.append(l.substr(1, l.length() - 2))
	return names


func _enabled() -> Array:
	var serial: String = games[current].serial
	if not state.cheats.has(serial):
		state.cheats[serial] = []
	return state.cheats[serial]


func _cheat_label(cheat: String) -> String:
	var top: Dictionary = games[current].top
	return top[cheat][int(state.lang)] if top.has(cheat) else cheat


func _fill_cheats() -> void:
	for child in cheat_list.get_children():
		cheat_list.remove_child(child)
		child.queue_free()
	var query := search.text.to_lower()
	var shown: Array = []
	if query == "" and not show_all.button_pressed:
		for n in games[current].top:
			if n in cheat_names:
				shown.append(n)
		for n in _enabled():
			if not n in shown:
				shown.append(n)
	else:
		for n in cheat_names:
			if query == "" or n.to_lower().contains(query) or _cheat_label(n).to_lower().contains(query):
				shown.append(n)
	for n in shown:
		var c := CheckButton.new()
		c.text = _cheat_label(n)
		c.tooltip_text = n
		c.clip_text = true
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.button_pressed = n in _enabled()
		c.toggled.connect(_toggle_cheat.bind(n))
		cheat_list.add_child(c)
	_update_active()


func _toggle_cheat(on: bool, cheat: String) -> void:
	var list := _enabled()
	if on and not cheat in list:
		list.append(cheat)
	elif not on:
		list.erase(cheat)
	_save_state()
	_update_active()


func _update_active() -> void:
	active_label.text = t("count") % [_enabled().size(), cheat_names.size()]


func _clear_cheats() -> void:
	_enabled().clear()
	_save_state()
	_fill_cheats()


# Reescribe solo la sección [Cheats] del archivo de ajustes del juego.
func _write_emulator_cheats(serial: String) -> bool:
	var path := "%s/gamesettings/%s.ini" % [data, serial]
	var kept: PackedStringArray = []
	var skipping := false
	for line in FileAccess.get_file_as_string(path).replace("\r", "").split("\n"):
		if line.strip_edges().begins_with("["):
			skipping = line.strip_edges() == "[Cheats]"
		if not skipping:
			kept.append(line)
	var out := "\n".join(kept).strip_edges()
	var list: Array = state.cheats.get(serial, []).duplicate()
	if serial == SPIDERMAN and _playing_venom() and not VENOM_CHEAT in list:
		list.append(VENOM_CHEAT)
	out += "\n\n[Cheats]\nEnableCheats = %s\n" % ("true" if list.size() > 0 else "false")
	for n in list:
		out += "Enable = %s\n" % n
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(out)
	return true


func _write_port_cheats() -> void:
	var path := PC + "/CTR-HighOctane/config.ini"
	var lines := FileAccess.get_file_as_string(path).replace("\r", "").split("\n")
	for i in lines.size():
		var key := lines[i].get_slice("=", 0)
		if port_cheats.has(key):
			lines[i] = "%s=%d" % [key, 1 if state.port.get(key, false) else 0]
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_string("\n".join(lines))


func _find_cue(folder: String) -> String:
	var dir := DirAccess.open(folder)
	if dir:
		for file in dir.get_files():
			if file.get_extension().to_lower() == "cue":
				return folder + "/" + file
	return ""


func _play_emulator() -> void:
	var g: Dictionary = games[current]
	var cue := _find_cue(g.folder)
	if g.serial == SPIDERMAN and _playing_venom():
		cue = _find_cue(venom_folder)
	if cue == "":
		status.text = t("no_disc") % g.folder
		return
	if not _write_emulator_cheats(g.serial):
		status.text = t("no_save")
		return
	game_pid = OS.create_process(duck, ["-fullscreen", "--", cue])
	status.text = t("opening") % g.name if game_pid > 0 else t("no_open")


func _play_port() -> void:
	var g: Dictionary = games[current]
	if g.serial == "SCUS-94426":
		_write_port_cheats()
	var exe: String = g.port.replace("/", "\\")
	var folder: String = g.port.get_base_dir().replace("/", "\\")
	var pid := OS.create_process("cmd.exe", ["/c", "start", "", "/D", folder, exe])
	status.text = t("opening") % g.name if pid > 0 else t("no_open")


func _count(path: String) -> int:
	var dir := DirAccess.open(path)
	return dir.get_files().size() if dir else 0


func _update_textures() -> void:
	var serial: String = games[current].serial
	tex_label.text = t("tex_count") % _count("%s/textures/%s/replacements" % [data, serial])


func _convert(manual: bool) -> void:
	if converter_pid > 0 and OS.is_process_running(converter_pid):
		if manual:
			status.text = t("busy")
		return
	converter_pid = OS.create_process("powershell.exe", ["-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-File", converter, "-Raiz", data + "/textures"])
	if manual:
		status.text = t("converting")


func _on_timer() -> void:
	if state.auto and game_pid > 0 and OS.is_process_running(game_pid):
		_convert(false)
	_update_textures()


func _load_state() -> void:
	if FileAccess.file_exists(STATE):
		var parsed = JSON.parse_string(FileAccess.get_file_as_string(STATE))
		if parsed is Dictionary:
			state.merge(parsed, true)


func _save_state() -> void:
	var f := FileAccess.open(STATE, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(state, "\t"))


# Para pruebas: -- --idioma=N --juego=N --pestana=N --personaje=N --captura=ruta.png --jugar
func _handle_args() -> void:
	var shot := ""
	for a in OS.get_cmdline_user_args():
		var value := a.substr(a.find("=") + 1)
		if a.begins_with("--idioma="):
			_set_language(int(value))
		elif a.begins_with("--juego="):
			_select(int(value))
		elif a.begins_with("--personaje="):
			_set_character(int(value))
		elif a.begins_with("--pestana="):
			tabs.current_tab = int(value)
		elif a.begins_with("--captura="):
			shot = value
		elif a == "--jugar":
			_play_emulator()
	if shot != "":
		await get_tree().create_timer(1.5).timeout
		get_viewport().get_texture().get_image().save_png(shot)
		get_tree().quit()
