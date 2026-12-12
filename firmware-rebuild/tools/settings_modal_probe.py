"""Pinned SDK/ABI compilation for ordinary application modal inputs."""
from pathlib import Path
import inspect
from menu_popup_probe import probe as menu_probe,CODE,STATE

def probe(out,n):
    source=inspect.getsource(menu_probe)
    old="source.write_bytes((A/'menu_popup_application.c').read_bytes())"
    new="source.write_bytes((A/'settings_modal_application.c').read_bytes().replace(b'/* PARENT_APPLICATION */',(A/'settings_actual_application.c').read_bytes()))"
    assert source.count(old)==1;source=source.replace(old,new)
    source=source.replace('ENTRY(menu_test_setup)','ENTRY(settings_test_setup)')
    source=source.replace('(?:gui|runtime)','(?:gui|runtime|settings)')
    namespace=dict(menu_probe.__globals__);exec(compile(source,str(Path(__file__)),'exec'),namespace)
    return namespace['probe'](out,n)
