"""Shared engine of Nautilus Pillars (column view) and Nautilus Split (split
view) for GNOME Files.

Files loads this through nautilus-python, from the same folder as the two
small extension files. On its own it does nothing: nautilus_pillars.py and
nautilus_split.py each call enable() with the feature they add. Python loads
one copy of this module per Files process, so with both installed they share
one set of window hooks.

Files has no API for adding views, so this works from inside the process:
every pane and every column is a real NautilusWindowSlot placed next to the
tab's own slot, and whichever one has focus is made the window's active slot
so the toolbar, path bar, sidebar and menus act on it.

Everything is guarded: if the widget tree does not look as expected (for
example after a major Files release), Files is left untouched.
"""

import json
import os
import shutil
import sys
import traceback

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Pango  # noqa: E402

Nautilus = None
for _version in ("4.1", "4.0"):  # 4.0 is Files 43 to 48
    try:
        gi.require_version("Nautilus", _version)
        from gi.repository import Nautilus  # noqa: E402
        break
    except Exception:
        continue

DEBUG = bool(os.environ.get("AER_EXTENSIONS_DEBUG"))
VIEW_LIST = 1
VIEW_GRID = 2
COLUMN_WIDTH = 240
COLUMN_MIN_WIDTH = 120
PREVIEW_WIDTH = 300
STATE_PATH = os.path.join(GLib.get_user_config_dir(), "aer-extensions", "state.json")
ICON_DIR = os.path.join(GLib.get_user_cache_dir(), "aer-extensions", "icons")

# nautilus-panes was the single extension that did both jobs before Pillars
# and Split. The two cannot share a Files process.
OLD_MODULE = "nautilus_panes"
OLD_STATE_PATH = os.path.join(GLib.get_user_config_dir(), "nautilus-panes", "state.json")

PILLARS = "pillars"
SPLIT = "split"
FEATURES = set()  # what the installed extension files switched on

ICONS = {
    "aer-pillars-symbolic": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
        '<path fill="#222" d="M3 1a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 '
        "2-2V3a2 2 0 0 0-2-2zm0 2h2v10H3zm4 0h2v10H7zm4 0h2v10h-2z\"/></svg>"
    ),
    "aer-split-symbolic": (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
        '<path fill="#222" d="M3 1a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 '
        '2-2V3a2 2 0 0 0-2-2zm0 2h4v10H3zm6 0h4v10H9z"/></svg>'
    ),
}

CSS = """
.np-handle > separator { min-width: 1px; }
.np-preview { padding: 18px; }
.np-preview .np-name { font-weight: bold; font-size: 1.15em; }
.np-preview .np-heading { font-weight: bold; margin-top: 14px; margin-bottom: 4px; }
.np-columns statuspage.compact .icon { -gtk-icon-size: 32px; }
.np-columns statuspage.compact .title { font-size: 1em; font-weight: normal; }
.np-columns .floating-bar { opacity: 0; }
.np-pane-header { padding: 5px 12px; border-bottom: 2px solid transparent; }
.np-pane-active > .np-pane-header {
  background-color: alpha(@accent_bg_color, 0.16);
  border-bottom-color: @accent_bg_color;
  font-weight: bold;
}
.np-pane-inactive > .np-pane-header {
  background-color: alpha(currentColor, 0.05);
  color: alpha(currentColor, 0.55);
}
.np-pane-inactive > scrolledwindow { opacity: 0.55; }
"""


def warn(*args):
    print("aer-extensions:", *args, file=sys.stderr, flush=True)


def log(*args):
    if DEBUG:
        warn(*args)


def guard(func):
    """Never let an exception escape into Files."""

    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception:
            warn("error in %s\n%s" % (func.__name__, traceback.format_exc()))
            return None

    wrapper.__name__ = func.__name__
    return wrapper


def type_name(obj):
    try:
        return type(obj).__gtype__.name
    except Exception:
        return ""


def walk(widget):
    child = widget.get_first_child()
    while child is not None:
        yield child
        yield from walk(child)
        child = child.get_next_sibling()


def find(widget, predicate):
    for w in walk(widget):
        if predicate(w):
            return w
    return None


def find_named(widget, name):
    return find(widget, lambda w: type_name(w) == name)


def uri_equal(a, b):
    if a is None or b is None:
        return a is b
    return Gio.File.new_for_uri(a).equal(Gio.File.new_for_uri(b))


# --------------------------------------------------------------------------
# Saved state: whether new tabs start in column view.


class State:
    def __init__(self):
        self.columns = False

    def load(self):
        try:
            if not os.path.exists(STATE_PATH) and os.path.exists(OLD_STATE_PATH):
                os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
                shutil.copyfile(OLD_STATE_PATH, STATE_PATH)
        except OSError:
            pass
        try:
            with open(STATE_PATH) as f:
                self.columns = bool(json.load(f).get("columns", False))
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
            with open(STATE_PATH, "w") as f:
                json.dump({"columns": self.columns}, f)
        except Exception:
            pass


STATE = State()


# --------------------------------------------------------------------------
# Slot helpers. A slot is driven only through its public surface: GObject
# properties and the "slot" action group it installs on itself.


def slot_location_uri(slot):
    loc = slot.get_property("location")
    return loc.get_uri() if loc is not None else None


def pretty_location(uri):
    if not uri:
        return ""
    gfile = Gio.File.new_for_uri(uri)
    path = gfile.get_path()
    if path is None or not uri.startswith("file:"):
        scheme = uri.split(":", 1)[0]
        return {"trash": "Trash", "recent": "Recent", "starred": "Starred",
                "network": "Network"}.get(scheme, gfile.get_parse_name())
    home = GLib.get_home_dir()
    if path == home:
        return "Home"
    if path.startswith(home + "/"):
        path = "Home" + path[len(home):]
    parts = [p for p in path.split("/") if p] or ["/"]
    return "  \u203a  ".join(parts)


def slot_open(slot, uri):
    slot.activate_action("slot.open-location", GLib.Variant("s", uri))


def slot_set_view(slot, view_id):
    slot.activate_action("slot.files-view-mode", GLib.Variant("u", view_id))


def new_slot():
    return GObject.new(GObject.type_from_name("NautilusWindowSlot"))


def file_of(item):
    """NautilusFile for a view model item (which may be a tree row)."""
    if isinstance(item, Gtk.TreeListRow):
        item = item.get_item()
    if item is None:
        return None
    return item.get_property("file")


def file_uri(f):
    return Nautilus.FileInfo.get_uri(f)


def file_is_dir(f):
    return Nautilus.FileInfo.is_directory(f)


# --------------------------------------------------------------------------
# One column of a pane: a slot (or, for the first column, the pane slot's own
# content) showing one folder as a bare name list.


class Column:
    def __init__(self, pane, slot, widget, primary):
        self.pane = pane
        self.slot = slot
        self.widget = widget  # what sits in the strip
        self.primary = primary
        self.expected = None  # uri this column was asked to show
        self.view = None  # Gtk.ColumnView currently hooked
        self.model = None
        self.model_handler = 0
        self.column_handlers = []
        self.saved_columns = None
        self.width = COLUMN_WIDTH
        self.handle = None
        self.pending = 0

        focus = Gtk.EventControllerFocus()
        focus.connect("enter", guard(lambda *_: self.pane.tab.activate(self.slot)))
        widget.add_controller(focus)

        legacy = Gtk.EventControllerLegacy()
        legacy.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        legacy.connect("event", self.on_event)
        widget.add_controller(legacy)
        self.last_press = (0, 0.0, 0.0)

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.on_key)
        widget.add_controller(keys)

        slot.connect("notify::location", guard(self.on_location))
        slot.connect("notify::loading", guard(lambda *_: self.schedule_hook()))
        slot.connect("notify::icon-name", guard(lambda *_: self.schedule_hook()))
        slot.connect("notify::search-visible", guard(lambda *_: self.pane.on_search(self)))

    # -- hooking the list widget ------------------------------------------

    def index(self):
        return self.pane.columns.index(self)

    def schedule_hook(self):
        if not self.pending:
            self.pending = GLib.idle_add(self.run_hook)

    @guard
    def run_hook(self):
        self.pending = 0
        self.hook()
        return False

    def find_view(self):
        return find(self.widget, lambda w: isinstance(w, Gtk.ColumnView))

    def hook(self):
        view = self.find_view()
        if view is not self.view:
            self.unhook()
            self.view = view
        if view is None:
            self.pane.on_view_missing(self)
            return
        model = view.get_model()
        if model is not self.model:
            if self.model is not None and self.model_handler:
                self.model.disconnect(self.model_handler)
            self.model = model
            self.model_handler = 0
            if model is not None:
                self.model_handler = model.connect(
                    "selection-changed", guard(lambda *_: self.pane.on_selection(self)))
            self.apply_look()
            # Files may already have selected something before we got here.
            self.pane.on_selection(self)
            return
        self.apply_look()

    def unhook(self):
        if self.model is not None and self.model_handler:
            self.model.disconnect(self.model_handler)
        self.model = None
        self.model_handler = 0
        for col, handler in self.column_handlers:
            col.disconnect(handler)
        self.column_handlers = []
        self.saved_columns = None
        self.view = None

    def apply_look(self):
        """Bare name list while in column view; Files' own look otherwise."""
        view = self.view
        if view is None:
            return
        header = view.get_first_child()
        columns = view.get_columns()
        for w in walk(self.widget):
            if isinstance(w, Adw.StatusPage):
                if self.pane.column_mode:
                    w.add_css_class("compact")
                else:
                    w.remove_css_class("compact")
        if self.pane.column_mode:
            if header is not None:
                header.set_visible(False)
            if self.saved_columns is None:
                self.saved_columns = []
                for i in range(columns.get_n_items()):
                    col = columns.get_item(i)
                    self.saved_columns.append((col, col.get_visible()))
                    if i > 0:
                        handler = col.connect("notify::visible", guard(self.on_column_visible))
                        self.column_handlers.append((col, handler))
            for i in range(1, columns.get_n_items()):
                columns.get_item(i).set_visible(False)
        else:
            for col, handler in self.column_handlers:
                col.disconnect(handler)
            self.column_handlers = []
            if self.saved_columns is not None:
                for col, visible in self.saved_columns:
                    col.set_visible(visible)
                self.saved_columns = None
                if header is not None:
                    header.set_visible(True)

    def on_column_visible(self, col, _pspec):
        if self.pane.column_mode and col.get_visible():
            col.set_visible(False)

    # -- selection ---------------------------------------------------------

    def selection(self):
        """(count, file) where file is set only for a single selection."""
        if self.model is None:
            return 0, None
        bits = self.model.get_selection()
        count = bits.get_size()
        if count != 1:
            return count, None
        return 1, file_of(self.model.get_item(bits.get_nth(0)))

    def selected_dir_uri(self):
        count, f = self.selection()
        if f is not None and file_is_dir(f):
            return file_uri(f)
        return None

    def focus(self, select_first=False):
        view = self.view or self.find_view()
        if view is None:
            self.widget.grab_focus()
            return
        view.grab_focus()
        model = view.get_model()
        if model is None or model.get_n_items() == 0:
            return
        bits = model.get_selection()
        if bits.get_size() > 0:
            view.scroll_to(bits.get_nth(0), None, Gtk.ListScrollFlags.FOCUS, None)
        elif select_first:
            view.scroll_to(0, None,
                           Gtk.ListScrollFlags.FOCUS | Gtk.ListScrollFlags.SELECT, None)

    # -- events ------------------------------------------------------------

    def on_location(self, *_):
        self.schedule_hook()
        self.pane.on_column_location(self)
        hook = self.pane.tab.window_hook
        if hook is not None:
            hook.sync_buttons()

    def editing(self):
        root = self.widget.get_root()
        focus = root.get_focus() if root is not None else None
        return isinstance(focus, (Gtk.Text, Gtk.Editable))

    def on_event(self, controller, _event):
        try:
            event = controller.get_current_event()
            if event is None:
                return False
            return self.handle_event(event)
        except Exception:
            log(traceback.format_exc())
            return False

    def handle_event(self, event):
        if event.get_event_type() != Gdk.EventType.BUTTON_PRESS:
            return False
        self.pane.tab.activate(self.slot)
        if event.get_button() != Gdk.BUTTON_PRIMARY:
            return False
        state = event.get_modifier_state()
        if state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK):
            self.last_press = (0, 0.0, 0.0)
            return False
        settings = self.widget.get_settings()
        now = event.get_time()
        ok, x, y = event.get_position()
        then, px, py = self.last_press
        dist = settings.get_property("gtk-double-click-distance")
        double = (then and now - then <= settings.get_property("gtk-double-click-time")
                  and abs(x - px) <= dist and abs(y - py) <= dist)
        self.last_press = (0, 0.0, 0.0) if double else (now, x, y)
        if not double or not self.pane.column_mode or self.editing():
            return False
        # Double-click on a folder: it is already open in the next column,
        # so step into that column instead of replacing this one.
        if self.selected_dir_uri() is None:
            return False
        return self.pane.step_into(self)

    def on_key(self, _controller, keyval, _keycode, state):
        try:
            return self.handle_key(keyval, state)
        except Exception:
            log(traceback.format_exc())
            return False

    def handle_key(self, keyval, state):
        if not self.pane.column_mode or self.editing():
            return False
        mods = state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
                        | Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SUPER_MASK)
        if mods:
            return False
        rtl = self.widget.get_direction() == Gtk.TextDirection.RTL
        forward = Gdk.KEY_Left if rtl else Gdk.KEY_Right
        back = Gdk.KEY_Right if rtl else Gdk.KEY_Left
        if keyval in (forward, Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if self.selected_dir_uri() is None:
                return keyval == forward
            return self.pane.step_into(self) or keyval == forward
        if keyval == back:
            self.pane.step_back(self)
            return True
        return False


# --------------------------------------------------------------------------
# A pane: one slot whose interior is wrapped in a horizontal strip so that
# more columns can sit beside it.


class Pane:
    def __init__(self, tab, slot, attach=True):
        self.tab = tab
        self.slot = slot
        self.column_mode = False
        self.restore_view = None

        content = slot.get_child()
        self.strip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.scroller = Gtk.ScrolledWindow()
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        self.scroller.set_child(self.strip)
        self.scroller.set_hexpand(True)
        self.scroller.set_vexpand(True)

        slot.set_child(None)
        self.root_clamp = self.wrap(content)
        self.root_clamp.set_hexpand(True)
        self.strip.append(self.root_clamp)

        # Location header, shown only while the tab is split, so each pane
        # names its folder and the pane in use stands out.
        self.header = Gtk.Label(xalign=0)
        self.header.set_ellipsize(Pango.EllipsizeMode.START)
        self.header.add_css_class("np-pane-header")
        self.header.set_visible(False)
        click = Gtk.GestureClick()
        click.connect("released", guard(lambda *_: self.use()))
        self.header.add_controller(click)
        self.outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.outer.append(self.header)
        self.outer.append(self.scroller)
        self.last_slot = slot  # slot of this pane that was last in use
        if attach:
            slot.set_child(self.outer)

        self.columns = [Column(self, slot, self.root_clamp, True)]
        self.visible = 1  # columns in use
        self.preview = Preview()
        self.preview.set_visible(False)
        self.strip.append(self.preview)
        slot._np_pane = self

    def widget(self):
        return self.outer

    def use(self):
        """Make this pane the one in use."""
        column = self.current_column()
        self.tab.activate(column.slot)
        column.focus()

    def current_column(self):
        for column in self.columns[:self.visible]:
            if column.slot is self.last_slot:
                return column
        return self.columns[self.visible - 1]

    def refresh_header(self, split, active):
        """Show which folder this pane is on and whether it is the one in use."""
        self.header.set_visible(split)
        for name, on in (("np-pane-active", split and active),
                         ("np-pane-inactive", split and not active)):
            if on:
                self.outer.add_css_class(name)
            else:
                self.outer.remove_css_class(name)
        if split:
            self.header.set_label(pretty_location(slot_location_uri(self.current_column().slot)))

    @staticmethod
    def wrap(child):
        """Holder that can pin its child to an exact width."""
        clamp = Adw.Clamp()
        clamp.set_maximum_size(GLib.MAXINT32)
        clamp.set_tightening_threshold(GLib.MAXINT32)
        clamp.set_child(child)
        return clamp

    @staticmethod
    def set_width(clamp, width):
        if width is None:
            clamp.set_maximum_size(GLib.MAXINT32)
            clamp.set_tightening_threshold(GLib.MAXINT32)
            clamp.set_size_request(-1, -1)
            clamp.set_hexpand(True)
        else:
            clamp.set_hexpand(False)
            clamp.set_maximum_size(width)
            clamp.set_tightening_threshold(width)
            clamp.set_size_request(width, -1)

    def root_column(self):
        return self.columns[0]

    # -- column view on/off -------------------------------------------------

    def set_column_mode(self, on, restore=True):
        if on == self.column_mode:
            return
        root = self.root_column()
        if on:
            self.column_mode = True
            self.restore_view = VIEW_LIST if root.find_view() is not None else VIEW_GRID
            self.scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
            self.scroller.add_css_class("np-columns")
            self.set_width(root.widget, root.width)
            self.ensure_handle(root)
            root.handle.set_visible(True)
            if root.find_view() is None:
                slot_set_view(self.slot, VIEW_LIST)
            root.schedule_hook()
            self.on_selection(root)
        else:
            self.column_mode = False
            self.truncate(0)
            self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
            self.scroller.remove_css_class("np-columns")
            self.set_width(root.widget, None)
            if root.handle is not None:
                root.handle.set_visible(False)
            root.apply_look()
            if restore and self.restore_view == VIEW_GRID:
                slot_set_view(self.slot, VIEW_GRID)

    def on_view_missing(self, column):
        """A column is not showing a list (grid view, or still loading)."""
        if not self.column_mode:
            return
        if column.slot.get_property("loading"):
            return
        if column.slot.get_property("location") is None:
            return
        if find(column.widget, lambda w: isinstance(w, Gtk.GridView)) is None:
            return
        if column.primary:
            # The user switched this pane to grid view: leave column view.
            self.tab.window_hook.set_columns(self, False, restore=False)
        else:
            slot_set_view(column.slot, VIEW_LIST)

    # -- the strip ----------------------------------------------------------

    def ensure_handle(self, column):
        if column.handle is not None:
            return
        handle = Gtk.Box()
        handle.add_css_class("np-handle")
        line = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        line.set_margin_start(3)
        line.set_margin_end(3)
        handle.append(line)
        handle.set_hexpand(False)
        handle.set_cursor(Gdk.Cursor.new_from_name("col-resize", None))
        drag = Gtk.GestureDrag()
        start = {}

        def begin(_g, _x, _y):
            start["w"] = column.width

        def update(_g, dx, _dy):
            if column.widget.get_direction() == Gtk.TextDirection.RTL:
                dx = -dx
            column.width = max(COLUMN_MIN_WIDTH, int(start.get("w", column.width) + dx))
            self.set_width(column.widget, column.width)

        drag.connect("drag-begin", guard(begin))
        drag.connect("drag-update", guard(update))
        handle.add_controller(drag)
        self.strip.insert_child_after(handle, column.widget)
        column.handle = handle

    def add_column(self):
        slot = new_slot()
        holder = self.wrap(slot)
        self.set_width(holder, COLUMN_WIDTH)
        column = Column(self, slot, holder, False)
        slot._np_column = column
        last = self.columns[-1]
        self.strip.insert_child_after(holder, last.handle)
        self.columns.append(column)
        self.ensure_handle(column)
        return column

    def truncate(self, keep_index):
        """Hide every column after keep_index, and the preview."""
        active_lost = False
        window = self.tab.window()
        active = window.get_property("active-slot") if window is not None else None
        for column in self.columns[keep_index + 1:]:
            if column.widget.get_visible():
                column.widget.set_visible(False)
                column.handle.set_visible(False)
            if column.slot is active:
                active_lost = True
        self.visible = min(self.visible, keep_index + 1)
        self.preview.set_visible(False)
        if active_lost:
            self.columns[keep_index].focus()
            self.tab.activate(self.columns[keep_index].slot)

    def show_child(self, column, uri):
        """Show folder `uri` in the column after `column`."""
        i = column.index()
        if i + 1 < len(self.columns):
            nxt = self.columns[i + 1]
        else:
            nxt = self.add_column()
        if (nxt.widget.get_visible() and i + 2 <= self.visible
                and uri_equal(nxt.expected, uri)):
            return  # already showing it
        self.truncate(i + 1)
        self.preview.set_visible(False)
        nxt.widget.set_visible(True)
        nxt.handle.set_visible(True)
        self.visible = i + 2
        if not uri_equal(nxt.expected, uri) or not uri_equal(slot_location_uri(nxt.slot), uri):
            nxt.expected = uri
            slot_open(nxt.slot, uri)
        nxt.schedule_hook()
        self.scroll_to_end()

    def scroll_to_end(self):
        def go():
            adj = self.scroller.get_hadjustment()
            rtl = self.scroller.get_direction() == Gtk.TextDirection.RTL
            adj.set_value(adj.get_lower() if rtl else adj.get_upper() - adj.get_page_size())
            return False

        # After the new column has been measured and allocated.
        GLib.timeout_add(30, guard(go))

    # -- reactions ----------------------------------------------------------

    def on_selection(self, column):
        log("selection", column.index() if column in self.columns else None,
            self.column_mode, self.visible, column.selection())
        if not self.column_mode or not column.widget.get_visible():
            return
        if column not in self.columns or column.index() >= self.visible:
            return
        if column.slot.get_property("search-visible"):
            return
        count, f = column.selection()
        if f is not None and file_is_dir(f):
            self.show_child(column, file_uri(f))
        else:
            self.truncate(column.index())
            if f is not None:
                self.preview.show_file(file_uri(f))
                self.preview.set_visible(True)
                self.scroll_to_end()

    def on_search(self, column):
        """A searching column gets the room its results need."""
        if not self.column_mode:
            return
        searching = column.slot.get_property("search-visible")
        self.set_width(column.widget, None if searching else column.width)
        if searching:
            self.truncate(column.index())

    def on_column_location(self, column):
        uri = slot_location_uri(column.slot)
        if uri is None or uri.startswith("x-nautilus-search:"):
            return
        if column.primary:
            # The pane went somewhere else: start over from the new folder.
            if not uri_equal(uri, column.expected):
                column.expected = uri
                self.truncate(0)
            return
        if not self.column_mode or not column.widget.get_visible():
            return
        if uri_equal(uri, column.expected):
            return
        # A later column navigated by itself (path bar, sidebar, search
        # result, typed location): make that folder the pane's new root.
        column.expected = uri
        self.reroot(uri)

    def reroot(self, uri):
        self.truncate(0)
        root = self.root_column()
        slot_open(self.slot, uri)
        self.tab.activate(self.slot)
        root.focus()

    def step_into(self, column):
        i = column.index()
        if i + 1 >= self.visible:
            uri = column.selected_dir_uri()
            if uri is None:
                return False
            self.show_child(column, uri)
        self.columns[i + 1].focus(select_first=True)
        return True

    def step_back(self, column):
        i = column.index()
        if i > 0:
            self.columns[i - 1].focus()


# --------------------------------------------------------------------------
# Preview column shown beside a selected file, laid out like Finder's: the
# picture, the name, "kind · size", then an Information list. A row shows
# only when the file has that data. Photo, media and PDF details are read
# by a helper process (this file run with --details), so a slow or broken
# file never holds up or crashes Files. Threads are no use here: Files'
# main loop never hands Python's lock to them.

INFO_WIDTH = 320
_LIBS = {}


def load_lib(name, versions):
    """Import an optional typelib once; None if it is missing."""
    if name not in _LIBS:
        _LIBS[name] = None
        for version in versions:
            try:
                gi.require_version(name, version)
                _LIBS[name] = getattr(__import__("gi.repository", fromlist=[name]), name)
                break
            except (ValueError, ImportError):
                continue
    return _LIBS[name]


def format_date(dt):
    return dt.to_local().format("%b %-d, %Y at %-I:%M %p")


def format_duration(ns):
    total = int(round(ns / 1e9))
    hours, rest = divmod(total, 3600)
    minutes, seconds = divmod(rest, 60)
    if hours:
        return "%d:%02d:%02d" % (hours, minutes, seconds)
    return "%d:%02d" % (minutes, seconds)


def format_number(value):
    return ("%.3f" % value).rstrip("0").rstrip(".")


def format_bitrate(bits_per_second):
    if bits_per_second >= 10_000_000:
        return "%s Mbps" % format_number(round(bits_per_second / 1e6, 1))
    return "%d kbps" % round(bits_per_second / 1000)


def detail_kind(ctype):
    if ctype.startswith("image/"):
        return "image"
    if ctype.startswith(("video/", "audio/")):
        return "media"
    if ctype == "application/pdf":
        return "pdf"
    return None


def exif_number(getter):
    try:
        return getter()
    except GLib.Error:  # GExiv2 0.16 raises when the tag is missing
        return 0


def image_rows(path, uri, size):
    rows = []
    GdkPixbuf = _LIBS.get("GdkPixbuf")
    width = height = 0
    if GdkPixbuf is not None:
        fmt, width, height = GdkPixbuf.Pixbuf.get_file_info(path)
        if fmt is None:
            width = height = 0
    GExiv2 = _LIBS.get("GExiv2")
    meta = None
    if GExiv2 is not None:
        try:
            meta = GExiv2.Metadata.new()
            meta.open_path(path)
        except GLib.Error:
            meta = None

    def tag(key):
        try:
            if meta.has_tag(key):
                return (meta.get_tag_interpreted_string(key) or "").strip()
        except GLib.Error:
            pass
        return ""

    if meta is not None:
        if width <= 0:
            width, height = meta.get_pixel_width(), meta.get_pixel_height()
        orientation = tag("Exif.Image.Orientation").lower()
        if "90" in orientation or "270" in orientation:
            width, height = height, width
    if width > 0:
        rows.append(("Dimensions", "%d × %d" % (width, height)))
    if meta is None:
        return rows
    make, model = tag("Exif.Image.Make"), tag("Exif.Image.Model")
    if make:
        rows.append(("Device make", make))
    if model:
        rows.append(("Device model", model))
    lens = tag("Exif.Photo.LensModel")
    if lens:
        rows.append(("Lens", lens))
    focal = exif_number(meta.get_focal_length)
    if focal and focal > 0:
        rows.append(("Focal length", "%s mm" % format_number(focal)))
    fnumber = exif_number(meta.get_fnumber)
    if fnumber and fnumber > 0:
        rows.append(("F number", "f/%s" % format_number(fnumber)))
    exposure = tag("Exif.Photo.ExposureTime")
    if exposure:
        rows.append(("Exposure time", exposure))
    iso = exif_number(meta.get_iso_speed)
    if iso and iso > 0:
        rows.append(("ISO speed", str(iso)))
    taken = tag("Exif.Photo.DateTimeOriginal")
    try:
        day, clock = taken.split(" ")
        y, mo, d = (int(x) for x in day.split(":"))
        h, mi, s = (int(x) for x in clock.split(":"))
        dt = GLib.DateTime.new_local(y, mo, d, h, mi, s)
        if dt is not None:
            rows.append(("Date taken", dt.format("%b %-d, %Y at %-I:%M %p")))
    except ValueError:
        pass
    return rows


def media_rows(info, size):
    """Rows from a GstPbutils.DiscovererInfo (partial if a decoder is missing)."""
    Gst, GstPbutils = _LIBS["Gst"], _LIBS["GstPbutils"]
    videos = [v for v in info.get_video_streams() if not v.is_image()]
    audios = info.get_audio_streams()
    streams = [info.get_stream_info()] + list(info.get_stream_list())
    rows = []

    def tag(name):
        for stream in streams:
            tags = stream.get_tags() if stream is not None else None
            if tags is not None:
                ok, value = tags.get_string(name)
                if ok and value and value.strip():
                    return value.strip()
        return ""

    if not videos:
        for label, name in (("Title", Gst.TAG_TITLE), ("Artist", Gst.TAG_ARTIST),
                            ("Album", Gst.TAG_ALBUM)):
            value = tag(name)
            if value:
                rows.append((label, value))
    if videos:
        v = videos[0]
        if v.get_width() > 0:
            rows.append(("Dimensions", "%d × %d" % (v.get_width(), v.get_height())))
    duration = info.get_duration()
    if duration and duration > 0:
        rows.append(("Duration", format_duration(duration)))
    codecs = []
    for stream in videos[:1] + audios[:1]:
        caps = stream.get_caps()
        if caps is not None:
            name = GstPbutils.pb_utils_get_codec_description(caps) or ""
            name = name.split(" (")[0].strip()
            if name and name not in codecs:
                codecs.append(name)
    if codecs:
        rows.append(("Codecs", ", ".join(codecs)))
    if videos:
        num, den = videos[0].get_framerate_num(), videos[0].get_framerate_denom()
        if num > 0 and den > 0:
            rows.append(("Frame rate", "%s fps" % format_number(round(num / den, 2))))
    if audios:
        a = audios[0]
        channels = a.get_channels()
        if channels > 0:
            rows.append(("Channels", {1: "Mono", 2: "Stereo"}.get(channels, "%d" % channels)))
        rate = a.get_sample_rate()
        if rate > 0:
            rows.append(("Sample rate", "%s kHz" % format_number(rate / 1000)))
    if duration and duration > 0 and size * 8 / (duration / 1e9) >= 1000:
        rows.append(("Bit rate", format_bitrate(size * 8 / (duration / 1e9))))
    return rows


def pdf_rows(path, uri, size):
    Poppler = _LIBS.get("Poppler")
    if Poppler is None:
        return []
    try:
        doc = Poppler.Document.new_from_file(uri, None)
    except GLib.Error as err:
        if err.matches(Poppler.error_quark(), Poppler.Error.ENCRYPTED):
            return [("Security", "Password protected")]
        return []
    rows = [("Pages", str(doc.get_n_pages()))]
    for label, value in (("Title", doc.get_title()), ("Author", doc.get_author()),
                         ("Created with", doc.get_creator() or doc.get_producer())):
        if value and value.strip():
            rows.append((label, value.strip()))
    return rows


def discover_rows(path, uri, size):
    """Audio and video details. The async discoverer still reports the
    streams it found when a decoder is missing; the sync one does not."""
    Gst, GstPbutils = _LIBS.get("Gst"), _LIBS.get("GstPbutils")
    if Gst is None or GstPbutils is None:
        return []
    Gst.init(None)
    loop = GLib.MainLoop()
    rows = []

    def discovered(d, info, error):
        if info is not None and info.get_result() in (
                GstPbutils.DiscovererResult.OK,
                GstPbutils.DiscovererResult.MISSING_PLUGINS):
            rows.extend(media_rows(info, size))

    discoverer = GstPbutils.Discoverer.new(5 * Gst.SECOND)
    discoverer.connect("discovered", discovered)
    discoverer.connect("finished", lambda d: loop.quit())
    discoverer.start()
    discoverer.discover_uri_async(uri)
    loop.run()
    discoverer.stop()
    return rows


DETAILS = {
    "image": (image_rows, (("GdkPixbuf", ("2.0",)), ("GExiv2", ("0.16", "0.10")))),
    "media": (discover_rows, (("Gst", ("1.0",)), ("GstPbutils", ("1.0",)))),
    "pdf": (pdf_rows, (("Poppler", ("0.18",)),)),
}
DETAILS_TIMEOUT_MS = 10000


def details_main(argv):
    """Helper process: print the detail rows for one file as JSON."""
    kind, path, uri, size = argv
    reader, libs = DETAILS[kind]
    for name, versions in libs:
        load_lib(name, versions)
    print(json.dumps(reader(path, uri, int(size))), flush=True)


class Preview(Gtk.ScrolledWindow):
    def __init__(self):
        super().__init__()
        self.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        # At least PREVIEW_WIDTH, and it takes whatever room the columns
        # leave so the file info sits centered in that space.
        self.set_size_request(PREVIEW_WIDTH, -1)
        self.set_hexpand(True)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.add_css_class("np-preview")
        clamp = Adw.Clamp(maximum_size=INFO_WIDTH, tightening_threshold=INFO_WIDTH)
        clamp.set_valign(Gtk.Align.CENTER)
        clamp.set_child(box)
        self.set_child(clamp)

        self.picture = Gtk.Picture()
        self.picture.set_content_fit(Gtk.ContentFit.SCALE_DOWN)
        self.picture.set_size_request(-1, 200)
        self.picture.set_can_shrink(True)
        self.image = Gtk.Image()
        self.image.set_pixel_size(128)
        for w in (self.picture, self.image):
            w.set_margin_bottom(12)
        self.name = Gtk.Label(wrap=True, xalign=0)
        self.name.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.name.add_css_class("np-name")
        self.kind = Gtk.Label(wrap=True, xalign=0)
        self.kind.add_css_class("dim-label")
        self.heading = Gtk.Label(label="Information", xalign=0)
        self.heading.add_css_class("np-heading")
        self.grid = Gtk.Grid(column_spacing=16, row_spacing=5)
        for w in (self.picture, self.image, self.name, self.kind, self.heading, self.grid):
            box.append(w)

        self.cancel = None
        self.uri = None
        self.serial = 0
        self.pending = 0
        self.rows = []

    def show_file(self, uri):
        if uri == self.uri and self.get_visible():
            return
        self.uri = uri
        self.serial += 1
        if self.cancel is not None:
            self.cancel.cancel()
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending = 0
        self.cancel = Gio.Cancellable()
        gfile = Gio.File.new_for_uri(uri)
        attrs = ("standard::display-name,standard::content-type,standard::size,"
                 "standard::icon,standard::is-symlink,standard::symlink-target,"
                 "time::modified,time::created,thumbnail::path")
        gfile.query_info_async(attrs, Gio.FileQueryInfoFlags.NONE, GLib.PRIORITY_DEFAULT,
                               self.cancel, self.on_info, uri)

    @guard
    def on_info(self, gfile, result, uri):
        try:
            info = gfile.query_info_finish(result)
        except GLib.Error:
            return
        if uri != self.uri:
            return
        ctype = info.get_content_type() or ""
        size = info.get_size()
        self.name.set_text(info.get_display_name() or "")
        kind = Gio.content_type_get_description(ctype) if ctype else ""
        self.kind.set_text(" · ".join(x for x in (kind, GLib.format_size(size)) if x))

        rows = []
        created = info.get_creation_date_time()
        if created is not None:
            rows.append(("Created", format_date(created)))
        modified = info.get_modification_date_time()
        if modified is not None:
            rows.append(("Modified", format_date(modified)))
        try:
            visited = Gtk.RecentManager.get_default().lookup_item(uri).get_visited()
            if visited is not None and visited.to_unix() > 0:
                rows.append(("Last opened", format_date(visited)))
        except GLib.Error:
            pass
        if info.get_is_symlink() and info.get_symlink_target():
            rows.append(("Links to", info.get_symlink_target()))
        self.set_rows(rows)

        thumb = info.get_attribute_byte_string("thumbnail::path")
        shown = False
        if thumb:
            self.picture.set_filename(thumb)
            shown = True
        elif ctype.startswith("image/") and size < 16 * 1024 * 1024:
            self.picture.set_file(gfile)
            shown = True
        self.picture.set_visible(shown)
        self.image.set_visible(not shown)
        if not shown:
            icon = info.get_icon()
            if icon is not None:
                self.image.set_from_gicon(icon)
            else:
                self.image.set_from_icon_name("text-x-generic")

        # Details from inside the file, for local files only; wait a moment
        # so arrowing through a folder does not read every file on the way.
        kind = detail_kind(ctype)
        path = gfile.get_path()
        if kind is not None and path and uri.startswith("file://"):
            serial = self.serial
            self.pending = GLib.timeout_add(
                150, guard(lambda: self.read_details(serial, kind, path, uri, size)))

    def read_details(self, serial, kind, path, uri, size):
        self.pending = 0
        if serial != self.serial:
            return False
        proc = Gio.Subprocess.new(
            ["python3", "-I", os.path.abspath(__file__), "--details", kind, path, uri, str(size)],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        cancel = self.cancel
        timer = GLib.timeout_add(DETAILS_TIMEOUT_MS, lambda: proc.force_exit() and False)
        stop = cancel.connect(lambda *_: proc.force_exit())

        @guard
        def done(p, result):
            GLib.source_remove(timer)
            cancel.disconnect(stop)
            try:
                ok, out, _err = p.communicate_utf8_finish(result)
            except GLib.Error:
                return
            if p.get_if_exited() and p.get_exit_status() == 0 and out:
                self.add_rows(serial, [tuple(row) for row in json.loads(out)])
            else:
                log("details helper failed for", uri)

        proc.communicate_utf8_async(None, None, done)
        return False

    def add_rows(self, serial, extra):
        if serial == self.serial and extra:
            self.set_rows(self.rows + extra)
        return False

    def set_rows(self, rows):
        self.rows = rows
        child = self.grid.get_first_child()
        while child is not None:
            self.grid.remove(child)
            child = self.grid.get_first_child()
        for i, (label, value) in enumerate(rows):
            key = Gtk.Label(label=label, xalign=0, yalign=0)
            key.add_css_class("dim-label")
            val = Gtk.Label(label=value, xalign=1, wrap=True, hexpand=True)
            val.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            val.set_justify(Gtk.Justification.RIGHT)
            self.grid.attach(key, 0, i, 1, 1)
            self.grid.attach(val, 1, i, 1, 1)
        self.heading.set_visible(bool(rows))
        self.grid.set_visible(bool(rows))


# --------------------------------------------------------------------------
# A tab: the tab's own slot (left pane) and, when split, a second slot.


class Tab:
    def __init__(self, window_hook, slot):
        self.window_hook = window_hook
        self.slot = slot
        self.left = Pane(self, slot, attach=False)
        self.right = None
        self.right_slot = None
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.paned.set_wide_handle(True)
        self.paned.set_shrink_start_child(False)
        self.paned.set_shrink_end_child(False)
        self.paned.set_start_child(self.left.widget())
        slot.set_child(self.paned)
        slot._np_tab = self
        if PILLARS in FEATURES and STATE.columns:
            self.left.set_column_mode(True)

    def window(self):
        root = self.slot.get_root()
        return root if root is not None and type_name(root) == "NautilusWindow" else None

    def panes(self):
        return [p for p in (self.left, self.right) if p is not None]

    def activate(self, slot):
        """Make `slot` the window's active slot (toolbar, sidebar, menus)."""
        window = self.window()
        if window is None:
            return
        if window.get_property("active-slot") is not slot:
            window.set_property("active-slot", slot)

    def pane_of(self, slot):
        pane = getattr(slot, "_np_pane", None)
        if pane is not None:
            return pane
        column = getattr(slot, "_np_column", None)
        return column.pane if column is not None else None

    def is_split(self):
        return self.right is not None

    def set_split(self, on):
        if on == self.is_split():
            return
        window = self.window()
        active = window.get_property("active-slot") if window is not None else None
        active_pane = self.pane_of(active) if active is not None else None
        if on:
            uri = slot_location_uri((active_pane or self.left).slot) or slot_location_uri(self.slot)
            slot = new_slot()
            self.right_slot = slot
            self.paned.set_end_child(slot)
            self.right = Pane(self, slot)
            width = self.paned.get_width()
            if width > 0:
                self.paned.set_position(width // 2)
            if uri:
                slot_open(slot, uri)
            if PILLARS in FEATURES and STATE.columns:
                self.right.set_column_mode(True)
            self.activate(slot)
            GLib.idle_add(guard(lambda: self.right is not None
                                and self.right.root_column().focus() and False))
        else:
            # Closing the split keeps whichever pane was in use.
            if active_pane is self.left:
                pass
            elif self.right is not None:
                keep = slot_location_uri(self.right.slot)
                if keep and not uri_equal(keep, slot_location_uri(self.slot)):
                    self.left.truncate(0)
                    slot_open(self.slot, keep)
            self.activate(self.slot)
            self.paned.set_end_child(None)
            self.right = None
            self.right_slot = None
            self.left.root_column().focus()


# --------------------------------------------------------------------------
# Per-window hook: toolbar buttons, shortcuts, and tab tracking.


class WindowHook:
    def __init__(self, window):
        self.window = window
        self.tab_view = find(window, lambda w: isinstance(w, Adw.TabView))
        if self.tab_view is None:
            raise RuntimeError("no tab view")
        self.updating = False
        self.columns_button = None
        self.split_button = None
        self.add_buttons()

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.on_key)
        window.add_controller(keys)

        self.tab_view.connect("page-attached", guard(lambda _v, page, _pos: self.adopt(page)))
        for i in range(self.tab_view.get_n_pages()):
            self.adopt(self.tab_view.get_nth_page(i))
        window.connect("notify::active-slot", guard(lambda *_: self.sync_buttons()))
        self.sync_buttons()

    @guard
    def adopt(self, page):
        slot = page.get_child()
        if type_name(slot) != "NautilusWindowSlot":
            return
        tab = getattr(slot, "_np_tab", None)
        if tab is None:
            if not isinstance(slot.get_child(), Gtk.Stack):
                log("unexpected slot content; leaving tab alone")
                return
            tab = Tab(self, slot)
        tab.window_hook = self

    def add_buttons(self):
        toolbar = find_named(self.window, "NautilusToolbar")
        header = find(toolbar, lambda w: isinstance(w, Adw.HeaderBar)) if toolbar else None
        if header is None:
            log("no header bar; shortcuts only")
            return
        if SPLIT in FEATURES:
            self.split_button = self.add_button(
                header, "aer-split-symbolic", "Split View (F3)", self.on_split_toggled)
        if PILLARS in FEATURES:
            self.columns_button = self.add_button(
                header, "aer-pillars-symbolic", "Column View (Ctrl+3)", self.on_columns_toggled)

    @staticmethod
    def add_button(header, icon, tooltip, toggled):
        button = Gtk.ToggleButton(icon_name=icon)
        button.set_tooltip_text(tooltip)
        button.set_focus_on_click(False)
        button.connect("toggled", guard(toggled))
        header.pack_end(button)
        return button

    # -- current tab / pane -------------------------------------------------

    def current_tab(self):
        page = self.tab_view.get_selected_page()
        if page is None:
            return None
        return getattr(page.get_child(), "_np_tab", None)

    def current_pane(self):
        tab = self.current_tab()
        if tab is None:
            return None
        active = self.window.get_property("active-slot")
        pane = tab.pane_of(active) if active is not None else None
        if pane is None or pane not in tab.panes():
            pane = tab.left
        return pane

    def sync_buttons(self):
        tab = self.current_tab()
        pane = self.current_pane()
        self.updating = True
        try:
            if self.columns_button is not None:
                self.columns_button.set_active(bool(pane and pane.column_mode))
            if self.split_button is not None:
                self.split_button.set_active(bool(tab and tab.is_split()))
        finally:
            self.updating = False
        if tab is not None:
            active = self.window.get_property("active-slot")
            if pane is not None and active is not None and tab.pane_of(active) is pane:
                pane.last_slot = active
            for p in tab.panes():
                p.refresh_header(tab.is_split(), p is pane)

    # -- actions ------------------------------------------------------------

    def set_columns(self, pane, on, restore=True):
        if pane is None:
            return
        pane.set_column_mode(on, restore=restore)
        STATE.columns = on
        STATE.save()
        self.sync_buttons()

    def toggle_split(self):
        tab = self.current_tab()
        if tab is not None:
            tab.set_split(not tab.is_split())
            self.sync_buttons()

    def on_columns_toggled(self, button):
        if not self.updating:
            self.set_columns(self.current_pane(), button.get_active())

    def on_split_toggled(self, button):
        if not self.updating:
            tab = self.current_tab()
            if tab is not None:
                tab.set_split(button.get_active())
                self.sync_buttons()

    def on_key(self, _controller, keyval, _keycode, state):
        try:
            return self.handle_key(keyval, state)
        except Exception:
            log(traceback.format_exc())
            return False

    def handle_key(self, keyval, state):
        mods = state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK
                        | Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SUPER_MASK)
        ctrl = mods == Gdk.ModifierType.CONTROL_MASK
        if SPLIT in FEATURES and keyval == Gdk.KEY_F3 and not mods:
            self.toggle_split()
            return True
        pane = self.current_pane()
        if pane is None:
            return False
        if PILLARS in FEATURES and ctrl and keyval == Gdk.KEY_3:
            self.set_columns(pane, not pane.column_mode)
            return True
        if ctrl and keyval in (Gdk.KEY_1, Gdk.KEY_2) and pane.column_mode:
            self.set_columns(pane, False, restore=False)
            slot_set_view(pane.slot, VIEW_LIST if keyval == Gdk.KEY_1 else VIEW_GRID)
            pane.root_column().focus()
            return True
        if ctrl and keyval == Gdk.KEY_w:
            # Closing a tab works on the tab's own slot.
            tab = self.current_tab()
            if tab is not None and self.window.get_property("active-slot") is not tab.slot:
                tab.activate(tab.slot)
        return False


# --------------------------------------------------------------------------
# Start-up.


def install_resources():
    display = Gdk.Display.get_default()
    if display is None:
        return
    base = os.path.join(ICON_DIR, "hicolor", "scalable", "actions")
    os.makedirs(base, exist_ok=True)
    for name, svg in ICONS.items():
        path = os.path.join(base, name + ".svg")
        try:
            with open(path) as f:
                same = f.read() == svg
        except OSError:
            same = False
        if not same:
            with open(path, "w") as f:
                f.write(svg)
    Gtk.IconTheme.get_for_display(display).add_search_path(ICON_DIR)
    provider = Gtk.CssProvider()
    provider.load_from_string(CSS)
    Gtk.StyleContext.add_provider_for_display(
        display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


HOOKS = {}


@guard
def hook_window(window):
    if type_name(window) != "NautilusWindow" or window in HOOKS:
        return
    HOOKS[window] = WindowHook(window)
    window.connect("destroy", lambda w: HOOKS.pop(w, None))
    log("hooked window")


@guard
def start():
    app = Gio.Application.get_default()
    if app is None or not isinstance(app, Gtk.Application):
        return False
    if GObject.type_from_name("NautilusWindowSlot") == GObject.TYPE_INVALID:
        log("not inside Files; inactive")
        return False
    if OLD_MODULE in sys.modules:
        warn("the older nautilus-panes extension is also installed, so Nautilus Pillars and "
             "Nautilus Split are staying off. Remove %s and restart Files."
             % (getattr(sys.modules[OLD_MODULE], "__file__", None) or OLD_MODULE + ".py"))
        return False
    if Nautilus is None:
        warn("the Nautilus introspection data was not found; staying off")
        return False
    STATE.load()
    install_resources()
    app.connect("window-added", lambda _app, window: GLib.idle_add(hook_window, window))
    for window in app.get_windows():
        hook_window(window)
    return False


def enable(feature):
    """Called by each extension file as Files loads it. Files loads them all
    before its main loop runs, so by the time start() runs FEATURES is
    complete, whichever file came first."""
    if not FEATURES:
        GLib.idle_add(start)
    FEATURES.add(feature)


if __name__ == "__main__" and sys.argv[1:2] == ["--details"]:
    details_main(sys.argv[2:])
