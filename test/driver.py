"""Test only: an extra extension that run.sh installs beside the real ones. It
runs the script named in AER_TEST inside Files, with the engine's names (and
app, HOOKS) already defined."""
import os
import sys
import traceback

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402,F401


def run():
    path = os.environ["AER_TEST"]
    engine = sys.modules.get("nautilus_aer_engine")
    env = dict(vars(engine)) if engine else {}
    env.update(app=Gio.Application.get_default(), __file__=path, __name__="aer_test")
    try:
        with open(path, encoding="utf-8") as f:
            exec(compile(f.read(), path, "exec"), env)
    except Exception:
        traceback.print_exc()
        print("RESULT FAIL script error", flush=True)
        env["app"].quit()
    return False


GLib.timeout_add(1500, run)
