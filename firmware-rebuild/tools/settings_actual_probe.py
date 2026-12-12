"""Compile a real SDK Settings consumer with the pinned production compiler."""
from pathlib import Path
import inspect
from menu_popup_probe import probe as menu_probe,CODE,STATE

def probe(out,n):
    # Reuse the exact proven SDK prefix/link/relocation policy, supplying an
    # independent source and entry point. No product implementation is changed.
    source=inspect.getsource(menu_probe)
    source=source.replace("menu_popup_application.c","settings_actual_application.c")
    source=source.replace("ENTRY(menu_test_setup)","ENTRY(settings_test_setup)")
    source=source.replace("(?:gui|runtime)","(?:gui|runtime|settings)")
    namespace=dict(menu_probe.__globals__)
    exec(compile(source,str(Path(__file__)), 'exec'),namespace)
    return namespace['probe'](out,n)
