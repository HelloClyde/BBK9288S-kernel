"""LLVM response-file invocation for a growing whole-system C object list."""
from pathlib import Path
import fnmatch
import re
import os
import subprocess

def response_argument(value):
    value=str(value)
    if any(c in value for c in ('\0','\n','\r')):
        raise ValueError('invalid control character in linker argument')
    # LLVM accepts forward slashes on Windows. They also avoid differing
    # backslash escape rules in GNU versus Windows response tokenizers.
    return '"'+value.replace('\\','/').replace('"','\\"')+'"'

# LLD applies the input-file globs to the entire path. For example *pen*.o
# also catches all files below a folder named "independent". Use relative
# object names from the response file directory. If the inputs are in a
# different tree or have a conflicting parent path, stage just those files.
SELECTOR=re.compile(r'(?m)^[ \t]*(\*[A-Za-z_0-9*]+\.o)\(\.text\)[ \t]*$')

def basename_arguments(arguments,root):
    args=list(map(str,arguments))
    if '-T' not in args:return args
    script=Path(args[args.index('-T')+1])
    globs=SELECTOR.findall(script.read_text(encoding='utf8'))
    if not globs:return args
    seen=set()
    for i,arg in enumerate(args):
        if arg.startswith('-Map='):
            args[i]='-Map='+str(Path(arg[5:]).absolute())
        elif not arg.startswith('-'):
            p=Path(arg).absolute()
            if p.suffix!='.o':
                args[i]=str(p)
                continue
            name=p.name
            if name in seen:raise ValueError('duplicate object basename '+name)
            seen.add(name)
            def wrong_parent(q):
                return any(fnmatch.fnmatchcase(q.as_posix(),g)!=fnmatch.fnmatchcase(name,g) for g in globs)
            rel=p
            if wrong_parent(p):
                try:rel=Path(os.path.relpath(p,root))
                except ValueError:pass  # Cross-volume path.
            if wrong_parent(rel):
                # An asset directory such as resources/data/ still matches
                # *resource*.o from here. Use only the basename in the copy.
                rel=Path('link-inputs')/name
                stage=root/rel
                stage.parent.mkdir(exist_ok=True)
                if stage.parent.resolve().parent!=root.resolve():
                    raise ValueError('staging directory escaped')
                data=p.read_bytes()
                if stage.exists():
                    if stage.is_symlink() or stage.read_bytes()!=data:
                        raise ValueError('link input collision '+name)
                else:
                    with stage.open('xb')as f:f.write(data)
            args[i]=str(rel)
    return args

def run_linker(executable,arguments,response_file):
    response_file=Path(response_file).absolute()
    response_file.parent.mkdir(parents=True,exist_ok=True)
    def save(path,args):
        path.write_text('\n'.join(response_argument(x)for x in args)+'\n',encoding='utf8',newline='\n')
    # Keep the original absolute object inventory for link_reduced and
    # resource_build. A local response, if needed, is replayed from its folder.
    save(response_file,arguments)
    args=basename_arguments(arguments,response_file.parent)
    actual=response_file
    if args!=list(map(str,arguments)):
        actual=response_file.with_suffix('.local.rsp')
        save(actual,args)
    subprocess.run([str(Path(executable).absolute()),'@'+str(actual)],cwd=response_file.parent,check=True)
