"""Windows GUI entry point with a bounded, device-free frozen smoke test."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def smoke_test(report: Path) -> None:
    import tkinter as tk
    from host import gui

    def forbid_transport(*_args, **_kwargs):
        raise AssertionError("The GUI smoke test must not open a device")

    gui.Client = forbid_transport
    root = tk.Tk()
    root.withdraw()
    window = gui.DebugWindow(root)
    root.update()
    if window.connected or window.busy:
        raise AssertionError("Frozen GUI did not open in the disconnected state")
    from tkinter import ttk
    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)
    notebook = next(w for w in descendants(root) if isinstance(w, ttk.Notebook))
    tabs = [notebook.tab(tab, "text") for tab in notebook.tabs()]
    assert tabs == ["画面与按键", "文件传输"], tabs
    assert len(window.file_widgets) == 2 and not window.auto_refresh.get()
    for connected, files in ((False, False), (True, False), (True, True)):
        window.connected, window.file_supported = connected, files
        window._set_controls()
        assert all(w.instate(["!disabled"] if connected and files else ["disabled"])
                   for w in window.file_widgets)
    window.connected = window.file_supported = False
    assert len(window.refresh_widgets) == 2
    for connected, supported in ((False, False), (False, True), (True, False), (True, True)):
        window.connected, window.refresh_supported = connected, supported
        window._set_controls()
        assert all(w.instate(["!disabled"] if connected and supported else ["disabled"])
                   for w in window.refresh_widgets)
    window.connected = window.refresh_supported = False
    # Exercise real Tk bindings and the bounded gesture queue without serial.
    from types import SimpleNamespace
    assert all(window.canvas.bind(event) for event in
               ('<ButtonPress-1>', '<B1-Motion>', '<ButtonRelease-1>', '<FocusOut>'))
    submit = window._submit
    sent = []
    def collect(operation, *args):
        sent.append((operation, args))
        window.busy = True
        window.busy_operation = operation
    window._submit = collect
    window.connected = True
    window.screen_rect = (13, 19, 160, 240, 2)
    window.touch_supported = False
    window._touch_down(SimpleNamespace(x=53, y=79))
    assert not sent and not window.touch_queue.held
    window.touch_supported = True
    window._touch_down(SimpleNamespace(x=12, y=79))
    assert not sent  # Letterbox margin.
    window._touch_down(SimpleNamespace(x=53, y=79))
    assert sent == [('touch', ('down', 20, 30))]
    for x in range(1000):
        window._touch_move(SimpleNamespace(x=x, y=10000))
    window._touch_up(SimpleNamespace(num=1, x=10000, y=10000))
    assert len(window.touch_queue.items) == 2
    while window.touch_queue.items:
        window.busy = False
        window._pump_touch()
    assert sent[-2:] == [('touch', ('move', 159, 239)), ('touch', ('up', 159, 239))]
    window.busy = False
    window._touch_down(SimpleNamespace(x=53, y=79))
    window._touch_up()  # Focus loss: preserve last delivered coordinates.
    window.busy = False
    window._pump_touch()
    assert sent[-1] == ('touch', ('up', 20, 30))
    window._submit = submit
    window.touch_queue.clear()
    window.connected = window.touch_supported = window.busy = False
    window.screen_rect = None
    window._set_controls()
    versions = {"tcl": str(root.tk.call("info", "patchlevel")),
                "tk": str(root.tk.call("package", "require", "Tk"))}
    root.after(200, window._quit)
    root.after(5000, root.destroy)
    root.mainloop()
    window.worker.join(2)
    if window.worker.is_alive():
        raise AssertionError("GUI worker did not shut down")
    report.write_text(json.dumps({"result": "PASS", "gui_constructed": True,
                                 "serial_opened": False, "worker_stopped": True,
                                 "tabs": tabs, "file_capability_gates": "PASS",
                                 "app_refresh_capability_gates": "PASS",
                                 "touch_bindings_queue_mapping_focus_release": "PASS",
                                 "versions": versions}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test-report":
        report = Path(sys.argv[2]).resolve()
        report.parent.mkdir(parents=True, exist_ok=True)
        try:
            smoke_test(report)
        except BaseException:
            import traceback
            data=json.loads(report.read_text(encoding='utf-8'))if report.is_file()else{}
            data.update({'result':'FAIL','error':traceback.format_exc()})
            report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
            raise SystemExit(1)
    elif len(sys.argv) != 1:
        raise SystemExit("Unsupported client arguments")
    else:
        from host.gui import main as gui_main
        gui_main()


if __name__ == "__main__":
    main()
