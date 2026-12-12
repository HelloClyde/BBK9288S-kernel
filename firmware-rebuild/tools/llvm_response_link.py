"""LLVM response-file invocation for a growing whole-system C object list."""
from pathlib import Path
import subprocess

def response_argument(value):
    value=str(value)
    if any(c in value for c in ('\0','\n','\r')):
        raise ValueError('invalid control character in linker argument')
    # LLVM accepts forward slashes on Windows. They also avoid differing
    # backslash escape rules in GNU versus Windows response tokenizers.
    return '"'+value.replace('\\','/').replace('"','\\"')+'"'

def run_linker(executable,arguments,response_file):
    response_file=Path(response_file)
    response_file.parent.mkdir(parents=True,exist_ok=True)
    response_file.write_text('\n'.join(response_argument(x)for x in arguments)+'\n',encoding='utf8',newline='\n')
    subprocess.run([str(executable),'@'+str(response_file)],check=True)
