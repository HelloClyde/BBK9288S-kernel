# SPDX-License-Identifier: Apache-2.0
"""Minimal fixed-QEMU RAM-only launcher and owned output directory checks.

No filesystem exercise, NAND image input, ROM/register replacement or business
handler is provided. Source configuration is supplied by the caller's D module.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess,tempfile,time,uuid
A=Path(__file__).resolve().parent
SHA=lambda data:hashlib.sha256(data).hexdigest()
ORIGINAL='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
QEMU='b6fba0350f667b15147bdd2f7a5c7f17c3b22213abc15f45658d3744c6a8071c'
CLANG='14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e'
OUTPUT_PREFIX='BBK9288S-PhysicalMMIO-'
DLL_PINS={'status': 'FIXED_B6F_ADJACENT_RUNTIME_DLL_IDENTITIES', 'DLLs': [{'name': 'libglib-2.0-0.dll', 'sha256': '642d4da7a378374a84b1edc30100b9e9c7b798e53347853aadd1c86691a81468', 'bytes': 1568604}, {'name': 'libiconv-2.dll', 'sha256': '94ec68fb8d342b6c91b6b48a8d95092819cdcd006a7166e0b68062f946afd08a', 'bytes': 1141951}, {'name': 'libintl-8.dll', 'sha256': '0e5a178731e6be6d115442a6ade3df7f03265cd1fc4338f8b6f86a8001cbf582', 'bytes': 298164}, {'name': 'libpcre2-8-0.dll', 'sha256': '1f609cde2ce432efb7d2b0c7b84a14a6dbfc9622d1ac1a3cbadf51c5b0b4dada', 'bytes': 706022}, {'name': 'libpixman-1-0.dll', 'sha256': '12e693d94829f013e0bd7c042b30998b20e91ece7b6f4d5f075ddbb58b373c92', 'bytes': 737775}, {'name': 'libwinpthread-1.dll', 'sha256': '76cc52adfcdb8c800813b2ae8da42a908934eb1ee54ce8e9744fc8d703c76ee1', 'bytes': 64574}, {'name': 'zlib1.dll', 'sha256': '11cd91171765cd65f1c3362e3df67e5f5a618a6b88c8cdec899b802eaf1c7b0d', 'bytes': 127291}]}

def save(out,name,value):
    path=out/name;path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')

def reject_reparse_chain(path):
    """Reject symlinks and Windows junction/reparse ancestors without writes."""
    for component in reversed((path,*path.parents)):
        try:state=component.lstat()
        except FileNotFoundError:continue
        if component.is_symlink() or getattr(state,'st_file_attributes',0)&0x400:
            raise ValueError('output path contains a symlink/reparse point: '+str(component))

def check_output_path(path):
    raw=Path(path)
    if not raw.is_absolute() or '..'in raw.parts:
        raise ValueError('output must be an explicit absolute path without parent traversal')
    reject_reparse_chain(raw)
    target=raw.resolve(strict=False);base=A.resolve();temp=Path(tempfile.gettempdir()).resolve()
    if target==Path(target.anchor) or target in(base,temp):
        raise ValueError('output root/base itself is not an owned new run directory')
    if target.exists():
        raise ValueError('output already exists; each run requires a fresh owned directory')
    if target.parent==base:
        scope='fresh-direct-child-of-harness-A'
    elif target.parent==temp and temp.drive.upper()=='C:' and temp!=Path(temp.anchor):
        suffix=target.name[len(OUTPUT_PREFIX):]if target.name.startswith(OUTPUT_PREFIX)else''
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',suffix):
            raise ValueError('C temporary output must use the explicit owned-run prefix')
        scope='fresh-C-temp-owned-prefix'
    else:raise ValueError('output must be a new direct child of A or owned C temporary run')
    return dict(path=str(target),scope=scope,existing=False,symlinks_or_reparse=False)

def claim_output_path(path,plan):
    current=check_output_path(path)
    if current!=plan:raise ValueError('output path changed after preflight')
    out=Path(current['path']);out.mkdir(exist_ok=False);reject_reparse_chain(out)
    if out.resolve()!=Path(plan['path']):raise ValueError('output path changed during creation')
    save(out,'run-owner.json',dict(**current,PID=os.getpid(),nonce=uuid.uuid4().hex,
                                  harness_sha256=SHA(Path(__file__).read_bytes())))
    return out

def allowed_argv(argv,qemu,kernel,port,log):
    expected=[str(qemu),'-M','bbk9288s','-kernel',str(kernel.resolve()),'-S','-display','none','-monitor','none','-serial','none','-no-user-config','-nodefaults','-rtc','base=2024-02-29T05:34:12,clock=vm','-icount','shift=0,align=off,sleep=off','-d','int','-D',str(log.resolve()),'-gdb',f'tcp:127.0.0.1:{port}']
    if argv!=expected:raise ValueError('NAND RAM-only launch permits only exact explicitly generated argv')
    lowered=' '.join(argv).lower()
    if any(word in lowered for word in('nand-image','nand-user.raw','nand-ram-snapshot','-drive','-blockdev','-readconfig','-global','-snapshot','.ps1','.bat','cmd.exe','powershell.exe')):raise ValueError('persistent media/config/wrapper argument prohibited')
    assert Path(argv[0]).resolve()==qemu.resolve()and SHA(qemu.read_bytes())==QEMU
    return dict(argv=argv,NAND_path_argument=False,wrapper=False,explicit_kernel=str(kernel.resolve()),only_default_RAM_NAND=True)

def checked_DLLs(qemu):
    """Same seven adjacent DLL identities as the validated fixed-B6F launcher."""
    for row in DLL_PINS['DLLs']:
        path=qemu.parent/row['name']
        assert path.is_file() and path.stat().st_size==row['bytes'] and SHA(path.read_bytes())==row['sha256'],('fixed QEMU DLL changed or absent',row['name'])
    return DLL_PINS


def make_guest_class(D):
    from test_c_recovery import STOP
    from rsp_transport import TestRemote
    class RAMGuest(D.OracleGuest):
        """Explicit direct launcher with empty cwd; ordinary OracleGuest ABI."""
        def _connect(self,kernel,port,env,qemu_args):
            assert not qemu_args,'all launch options are closed by this family'
            self.cwd=self.log_path.parent/(self.role_name+'-empty-cwd');self.cwd.mkdir();assert not list(self.cwd.iterdir())
            log=self.log_path.parent/(self.role_name+'-IRQ.log')
            argv=[str(D.config.QEMU),'-M','bbk9288s','-kernel',str(kernel.resolve()),'-S','-display','none','-monitor','none','-serial','none','-no-user-config','-nodefaults','-rtc','base=2024-02-29T05:34:12,clock=vm','-icount','shift=0,align=off,sleep=off','-d','int','-D',str(log.resolve()),'-gdb',f'tcp:127.0.0.1:{port}']
            self.launch_contract=allowed_argv(argv,D.config.QEMU,kernel,port,log)
            self.launch_contract['fixed_adjacent_DLLs']=checked_DLLs(D.config.QEMU)
            system_root=Path(os.environ.get('SystemRoot',r'C:\Windows'))
            env['PATH']=os.pathsep.join(map(str,(D.config.QEMU.parent,system_root/'System32',system_root)))
            self.launch_contract['DLL_search_PATH']=env['PATH']
            self.process=subprocess.Popen(argv,cwd=self.cwd,stdout=subprocess.DEVNULL,stderr=self.log,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline=time.monotonic()+10
            while True:
                try:self.remote=TestRemote(port);break
                except ConnectionRefusedError:
                    if self.process.poll()is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            assert self.remote.command(f'Z0,{STOP:x},2')=='OK'
        def __init__(self,kernel,out,name):
            self.role_name=name;self.log_path=out/(name+'.log')
            super().__init__(kernel,out,name)
    return RAMGuest
