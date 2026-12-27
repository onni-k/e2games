# SPDX-License-Identifier: GPL-3.0-or-later
# A very small stand-in for Enigma2, to run and look at the game screens on a
# computer: just the classes the games use, a clock that only moves when it is
# told to, and a painter for the skin (needs Pillow).  See tools/preview.py.
import glob
import os
import re
import sys
import time
import types
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

import svgsheet

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, "..", "src", "E2games")
SIZES = {"hd": (1280, 720), "fhd": (1920, 1080), "wqhd": (2560, 1440)}
FONTS = ("/usr/share/fonts/truetype/open-sans/OpenSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
	"C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf")

state = {"size": SIZES["hd"], "now": 1000.0, "timers": [], "problems": []}
_fonts = {}


def problem(text):
	if text not in state["problems"]:
		state["problems"].append(text)


def font(size):
	if size not in _fonts:
		path = [p for p in FONTS if os.path.exists(p)][0]
		_fonts[size] = ImageFont.truetype(path, size)
	return _fonts[size]


def colour(text):
	h = text.lstrip("#")
	h = h.rjust(8, "0")
	return tuple(int(h[i:i + 2], 16) for i in (2, 4, 6)) + (255 - int(h[0:2], 16),)


# ---- module "enigma" --------------------------------------------------------
class ePoint:
	def __init__(self, x, y):
		if not isinstance(x, int) or not isinstance(y, int):
			raise TypeError("ePoint needs whole numbers, got %r, %r" % (x, y))
		self.a, self.b = x, y

	def x(self):
		return self.a

	def y(self):
		return self.b


class eSize(ePoint):
	width, height = ePoint.x, ePoint.y


class eTimer:
	def __init__(self):
		self.callback = []
		self.due = None
		self.step = None

	def start(self, ms, single=False):
		if not isinstance(ms, int):
			raise TypeError("eTimer.start needs a whole number, got %r" % (ms,))
		self.due = state["now"] + ms / 1000.0
		self.step = None if single else max(ms, 1) / 1000.0
		if self not in state["timers"]:
			state["timers"].append(self)

	def startLongTimer(self, seconds):
		self.start(int(seconds * 1000), True)

	def stop(self):
		self.due = None
		if self in state["timers"]:
			state["timers"].remove(self)

	def isActive(self):
		return self.due is not None


class gRGB:
	def __init__(self, r, g=None, b=None, a=0):
		if g is None:
			r, g, b, a = (r >> 16) & 255, (r >> 8) & 255, r & 255, (r >> 24) & 255
		self.rgba = (r, g, b, 255 - a)


class gFont:
	def __init__(self, name, size):
		self.name, self.size = name, int(size)


class gPixmap:
	"""A picture in memory."""

	def __init__(self, image):
		self.image = image

	def size(self):
		return eSize(*self.image.size)


def fitted(ox, oy, width, height, aspectX, aspectY):
	"""The size Enigma2's picture loader makes of an ox x oy picture that is
	asked for as width x height (lib/gdi/picload.cpp)."""
	ratio = float(aspectX) / aspectY if aspectY else 0.0
	if not ratio:
		return width, height
	if ratio * oy * width / ox <= height:
		return width, int(ratio * oy * width / ox)
	return int((1.0 / ratio) * ox * height / oy), height


class ePicLoad:
	def __init__(self):
		self.PictureData = types.SimpleNamespace(get=list)

	def setPara(self, para):
		self.para = para

	def startDecode(self, path, *args):
		width, height, aspectX, aspectY = [int(v) for v in self.para[:4]]
		source = Image.open(path).convert("RGBA")
		w, h = fitted(source.width, source.height, width, height, aspectX, aspectY)
		if (w, h) != (width, height):
			# a receiver fills the rest with a colour, or leaves it as it is
			problem("picture %s is %dx%d in a place of %dx%d" % (os.path.basename(path), w, h, width, height))
		self.data = Image.new("RGBA", (width, height), (0, 0, 0, 255))
		self.data.paste(source.resize((max(1, w), max(1, h)), Image.LANCZOS), ((width - w) // 2, (height - h) // 2))
		return 0

	def getData(self):
		return gPixmap(self.data)


class _ActionMap:
	one = None

	@classmethod
	def getInstance(cls):
		cls.one = cls.one or cls()
		return cls.one

	def __init__(self):
		self.bound = []

	def bindAction(self, context, prio, func):
		self.bound.append(func)

	def unbindAction(self, context, func):
		if func in self.bound:
			self.bound.remove(func)


class _Desktop:
	def size(self):
		return eSize(*state["size"])


# ---- widgets ------------------------------------------------------------------
class Instance:
	def __init__(self, widget, attrs, order):
		self.widget = widget
		self.x, self.y = attrs["position"]
		self.w, self.h = attrs["size"]
		self.z = int(attrs.get("zPosition", 0))
		self.order = order
		self.fontSize = int(attrs.get("font", "Regular;20").split(";")[1])
		self.fg = colour(attrs.get("foregroundColor", "#ffffff"))
		self.bg = colour(attrs.get("backgroundColor", "#000000"))
		self.transparent = attrs.get("transparent") == "1"
		self.halign = attrs.get("halign", "left")
		self.valign = attrs.get("valign", "top")
		self.border = int(attrs.get("borderWidth", 0))
		self.pixmap = None
		self.name = attrs.get("name", "")
		if attrs.get("pixmap"):
			self.pixmap = LoadPixmap(attrs["pixmap"])

	def move(self, p):
		self.x, self.y = p.x(), p.y()

	def resize(self, s):
		self.w, self.h = s.width(), s.height()

	def setPixmap(self, pixmap):
		self.pixmap = pixmap
		if pixmap is None:
			problem("no picture for widget %s" % self.name)

	def setFont(self, f):
		self.fontSize = f.size

	def setBackgroundColor(self, c):
		self.bg = c.rgba

	def setForegroundColor(self, c):
		self.fg = c.rgba

	def show(self):
		self.widget.visible = True

	def hide(self):
		self.widget.visible = False

	def invalidate(self):
		pass


class Widget:
	def __init__(self, text=""):
		self.instance = None
		self.visible = True
		self.text = text

	def show(self):
		self.visible = True

	def hide(self):
		self.visible = False

	def setText(self, text):
		if not isinstance(text, str):
			raise TypeError("setText needs a string, got %r" % (text,))
		self.text = text

	def getText(self):
		return self.text


class Label(Widget):
	pass


class Pixmap(Widget):
	pass


class ScrollLabel(Widget):
	"""A text that scrolls (Components.ScrollLabel): longer than its place is fine."""
	scrolls = True
	pages = 0

	def pageUp(self):
		self.pages = max(0, self.pages - 1)

	def pageDown(self):
		self.pages += 1


class HelpableActionMap:
	def __init__(self, parent, context, actions=None, prio=0, description=None):
		self.context = context
		self.actions = {k: v[0] if isinstance(v, tuple) else v for k, v in (actions or {}).items()}
		self.enabled = True

	def setEnabled(self, on):
		self.enabled = on


class Screen(dict):
	def __init__(self, session, parent=None):
		self.session = session
		self.onLayoutFinish, self.onClose, self.onShow, self.onHide = [], [], [], []
		self.onExecBegin, self.onExecEnd, self.onShown, self.onFirstExecBegin = [], [], [], []
		self.execing = True
		self.shown = True
		self.instance = None
		self.title = ""

	def setTitle(self, title):
		self.title = title

	def show(self):
		self.shown = True

	def hide(self):
		self.shown = False

	def close(self, *result):
		self.session.closed(self, result)

	# not in Enigma2: build the widgets of the skin
	def layout(self):
		root = ET.fromstring(self.skin)
		self.box = numbers(root.get("position"), root.get("size"))
		self.bg = colour(root.get("backgroundColor", "#000000"))
		self.fixed = []
		used = set()
		for order, node in enumerate(root):
			attrs = dict(node.attrib)
			attrs["position"], attrs["size"] = pair(attrs["position"]), pair(attrs["size"])
			x, y = attrs["position"]
			w, h = attrs["size"]
			if w <= 0 or h <= 0:
				problem("%s: widget %s has size %d,%d" % (type(self).__name__, attrs.get("name"), w, h))
			if node.tag == "ePixmap":
				widget = Pixmap()
				widget.instance = Instance(widget, attrs, order)
				self.fixed.append(widget)
				continue
			name = attrs["name"]
			if name not in self:
				raise KeyError("%s: skin widget %s has no component" % (type(self).__name__, name))
			used.add(name)
			self[name].instance = Instance(self[name], attrs, order)
		for name, widget in self.items():
			if isinstance(widget, Widget) and name not in used:
				problem("%s: component %s is not in the skin" % (type(self).__name__, name))
		self.instance = self
		for func in list(self.onLayoutFinish) + list(self.onExecBegin) + list(self.onShown) + list(self.onShow):
			func()


def pair(text):
	parts = text.split(",")
	return tuple(int(p) for p in parts)


def numbers(pos, size):
	w, h = pair(size)
	x, y = pos.split(",")
	dw, dh = state["size"]
	x = (dw - w) // 2 if x == "center" else int(x)
	y = (dh - h) // 2 if y == "center" else int(y)
	return x, y, w, h


class HelpableScreen:
	def __init__(self):
		pass


class Session:
	def __init__(self):
		self.stack = []

	def open(self, cls, *args, **kwargs):
		return self.openWithCallback(None, cls, *args, **kwargs)

	def openWithCallback(self, callback, cls, *args, **kwargs):
		screen = cls(self, *args, **kwargs)
		screen.simCallback = callback
		if self.stack:
			self.top.execing = False
		self.stack.append(screen)
		screen.layout()
		return screen

	def closed(self, screen, result):
		for func in list(screen.onHide) + list(screen.onExecEnd) + list(screen.onClose):
			func()
		screen.execing = False
		if screen in self.stack:
			self.stack.remove(screen)
		if self.stack and not self.top.execing:
			self.top.execing = True
			for func in list(self.top.onShown):
				func()
		if screen.simCallback:
			screen.simCallback(*result)

	@property
	def top(self):
		return self.stack[-1] if self.stack else None


class MessageBox(Screen):
	TYPE_YESNO, TYPE_INFO, TYPE_WARNING, TYPE_ERROR, TYPE_MESSAGE = range(5)

	def __init__(self, session, text, type=0, timeout=-1, **kwargs):
		self.skin = '<screen position="center,center" size="800,300"><widget name="text" position="20,20" size="760,260" font="Regular;28" /></screen>'
		Screen.__init__(self, session)
		self["text"] = Label(text)
		self["a"] = HelpableActionMap(self, "OkCancelActions", {"ok": lambda: self.close(True), "cancel": lambda: self.close(False)})


def LoadPixmap(path=None, desktop=None, cached=None, width=0, height=0, **kwargs):
	if not path or not os.path.exists(path):
		return None
	if cached is not False:
		# openATV holds the last 256 pictures loaded like this, up to hundreds of MB
		problem("Enigma2 keeps the picture %s" % os.path.basename(path))
	if path.endswith(".svg"):
		return gPixmap(svgsheet.paint(path, width, height))
	return gPixmap(Image.open(path).convert("RGBA"))


# ---- keys and clock --------------------------------------------------------------
KEYS = {"ok": ("OkCancelActions", "ok"), "exit": ("OkCancelActions", "cancel"), "left": ("DirectionActions", "left"),
	"right": ("DirectionActions", "right"), "up": ("DirectionActions", "up"), "down": ("DirectionActions", "down"),
	"red": ("ColorActions", "red"), "green": ("ColorActions", "green"), "yellow": ("ColorActions", "yellow"),
	"blue": ("ColorActions", "blue"), "chup": ("ChannelSelectBaseActions", "nextBouquet"),
	"chdown": ("ChannelSelectBaseActions", "prevBouquet"), "menu": ("MenuActions", "menu"),
	"info": ("InfoActions", "info")}
for _n in range(10):
	KEYS[str(_n)] = ("NumberActions", str(_n))
CODES = {"up": 103, "down": 108, "left": 105, "right": 106, "ok": 352, "red": 398, "green": 399, "yellow": 400, "blue": 401}


def press(session, key):
	"""One press of a key; False when the screen does not use it."""
	if key in CODES:
		for flag in (0, 1):
			for func in list(_ActionMap.getInstance().bound):
				func(CODES[key], flag)
	screen = session.top
	context, action = KEYS[key]
	for item in list(screen.values()):
		if isinstance(item, HelpableActionMap) and item.enabled:
			contexts = [item.context] if isinstance(item.context, str) else item.context
			if context in contexts and action in item.actions:
				item.actions[action]()
				return True
	return False


def advance(seconds):
	"""Move the clock on and run the timers that are due."""
	end = state["now"] + seconds
	for guard in range(200000):
		due = [t for t in state["timers"] if t.due is not None and t.due <= end]
		if not due:
			break
		t = min(due, key=lambda t: t.due)
		state["now"] = max(state["now"], t.due)
		if t.step is None:
			t.stop()
		else:
			t.due += t.step
		for func in list(t.callback):
			func()
	state["now"] = end


# ---- painting ----------------------------------------------------------------------
def wrap(text, f, width):
	lines = []
	for part in text.split("\n"):
		words = part.split(" ")
		line = words[0]
		for word in words[1:]:
			if f.getlength(line + " " + word) <= width:
				line += " " + word
			else:
				lines.append(line)
				line = word
		lines.append(line)
	return lines


def paint(screen):
	img = Image.new("RGBA", state["size"], (40, 60, 80, 255))
	x0, y0, w, h = screen.box
	img.paste(screen.bg[:3] + (255,), (x0, y0, x0 + w, y0 + h))
	things = [v.instance for v in list(screen.values()) + screen.fixed if isinstance(v, Widget) and v.visible and v.instance]
	for i in sorted(things, key=lambda i: (i.z, i.order)):
		x, y = x0 + i.x, y0 + i.y
		if isinstance(i.widget, Pixmap):
			if i.pixmap is not None:
				pic = i.pixmap.image
				if abs(pic.size[0] - i.w) > 3 or abs(pic.size[1] - i.h) > 3:
					problem("%s: picture %s is %dx%d, its widget %dx%d" % ((type(screen).__name__, i.name) + pic.size + (i.w, i.h)))
				pic = pic.crop((0, 0, min(i.w, pic.size[0]), min(i.h, pic.size[1])))
				cx, cy = max(0, -x), max(0, -y)
				if cx < pic.size[0] and cy < pic.size[1] and x < img.size[0] and y < img.size[1]:
					img.alpha_composite(pic.crop((cx, cy) + pic.size), (x + cx, y + cy))
			continue
		d = ImageDraw.Draw(img, "RGBA")
		if not i.transparent:
			d.rectangle((x, y, x + i.w - 1, y + i.h - 1), fill=i.bg)
		if not i.widget.text:
			continue
		f = font(i.fontSize)
		lines = wrap(i.widget.text, f, i.w)
		step = int(round(i.fontSize * 1.3))
		total = step * len(lines)
		if not getattr(i.widget, "scrolls", False) and (total > i.h + step * 0.4 or max(f.getlength(t) for t in lines) > i.w + 2):
			problem("%s: text does not fit in %s (%dx%d, needs %dx%d): %r" % (type(screen).__name__, i.name, i.w, i.h,
				max(f.getlength(t) for t in lines), total, i.widget.text[:50]))
		ty = y if i.valign == "top" else y + i.h - total if i.valign == "bottom" else y + (i.h - total) // 2
		for t in lines:
			tw = f.getlength(t)
			tx = x if i.halign == "left" else x + i.w - tw if i.halign == "right" else x + (i.w - tw) / 2
			d.text((tx, ty + step / 2.0), t, font=f, fill=i.fg, anchor="lm", stroke_width=i.border, stroke_fill=(0, 0, 0, 255))
			ty += step
	return img.convert("RGB")


# ---- install ------------------------------------------------------------------------
def install(size="hd", savedir=None, lang=None):
	"""Put the stand-ins in sys.modules and return the plugin package's name."""
	state["size"] = SIZES[size]

	def module(name, **names):
		m = types.ModuleType(name)
		m.__dict__.update(names)
		sys.modules[name] = m
		return m
	module("enigma", ePoint=ePoint, eSize=eSize, eTimer=eTimer, gRGB=gRGB, gFont=gFont, ePicLoad=ePicLoad,
		eActionMap=_ActionMap, getDesktop=lambda n: _Desktop())
	for name in ("Components", "Screens", "Tools", "Plugins"):
		module(name).__path__ = []
	module("Components.Label", Label=Label)
	module("Components.Pixmap", Pixmap=Pixmap)
	module("Components.ScrollLabel", ScrollLabel=ScrollLabel)
	module("Components.ActionMap", HelpableActionMap=HelpableActionMap, ActionMap=lambda c, a, p=0: HelpableActionMap(None, c, a, p))
	module("Components.Language", language=types.SimpleNamespace(addCallback=lambda f: None, getLanguage=lambda: lang or "en"))
	module("Components.PluginComponent", plugins=types.SimpleNamespace(getPlugins=lambda where: []))
	module("Screens.Screen", Screen=Screen)
	module("Screens.HelpMenu", HelpableScreen=HelpableScreen)
	module("Screens.MessageBox", MessageBox=MessageBox)
	module("Tools.LoadPixmap", LoadPixmap=LoadPixmap)
	module("Tools.Directories", resolveFilename=lambda scope, path="": os.path.join(PLUGIN, "locale"), SCOPE_PLUGINS=0)

	class PluginDescriptor:
		WHERE_PLUGINMENU, WHERE_EXTENSIONSMENU, WHERE_MENU = range(3)

		def __init__(self, **kwargs):
			self.__dict__.update(kwargs)

		def __eq__(self, other):
			return self.fnc == other.fnc         # as Enigma2 does

		def updateIcon(self, path):
			self.path = path
	module("Plugins.Plugin", PluginDescriptor=PluginDescriptor)
	plain_time, plain_monotonic = time.time, time.monotonic
	thinking = {}

	def monotonic():
		"""Stands still, but goes on in a long calculation: computer players watch it."""
		if thinking.get("now") != state["now"]:
			thinking.update(now=state["now"], since=plain_monotonic())
		return state["now"] + max(0.0, plain_monotonic() - thinking["since"] - 0.2)
	time.monotonic = monotonic
	time.time = lambda: plain_time() + state["now"]             # goes on by itself too: computer players watch it
	plain_abspath = os.path.abspath
	os.path.abspath = lambda path: plain_abspath(path).replace("\\", "/")       # also on Windows
	plain_join = os.path.join
	os.path.join = lambda *parts: plain_join(*parts).replace("\\", "/")
	package = module("E2games")
	package.__path__ = [os.path.abspath(PLUGIN).replace("\\", "/")]
	package.__file__ = os.path.join(PLUGIN, "__init__.py")
	texts = {}
	if lang and lang != "en":
		sys.path.insert(0, HERE)
		import msgfmt
		texts = msgfmt.parse(os.path.join(PLUGIN, "locale", lang + ".po"))
	package.__version__ = "0.0.0"
	package._ = lambda text: texts.get(text) or text
	if savedir:
		redirect(savedir)
	return package


def redirect(folder):
	"""Keep the games' files in `folder` instead of /etc/enigma2."""
	import builtins
	plain_open, plain_exists, plain_remove, plain_replace = builtins.open, os.path.exists, os.remove, os.replace

	def there(path):
		return os.path.join(folder, os.path.basename(path)) if isinstance(path, str) and re.match(r"^/etc/enigma2[/\\]", path) else path
	plain_list = os.listdir
	os.listdir = lambda path=".": plain_list(folder if path == "/etc/enigma2" else path)
	builtins.open = lambda path, *a, **k: plain_open(there(path), *a, **k)
	os.path.exists = lambda path: plain_exists(there(path))
	os.rename = os.replace = lambda a, b: plain_replace(there(a), there(b))
	os.remove = lambda path: plain_remove(there(path))


def modules():
	return sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(PLUGIN, "*.py")))
