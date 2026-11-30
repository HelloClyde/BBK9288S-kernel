"""Cold-boot the candidate without an SD card, using an isolated NAND copy.

This checks startup/A-volume regression only. QEMU has no TSW600 SD model.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import time

import config

from verify_backlight_qemu import Remote
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME

ROOT=Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qemu',type=Path,default=config.QEMU)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    p.add_argument('--nand',type=Path,default=config.NAND)
    p.add_argument('--output-dir',type=Path)
    a=p.parse_args();out=a.output_dir or a.kernel.parent;out.mkdir(parents=True,exist_ok=True)
    copy=out/'independent-test-nand.raw'
    if copy.resolve()==a.nand.resolve():raise ValueError('NAND input must not be the test copy')
    before=hashlib.sha256(a.nand.read_bytes()).hexdigest()
    shutil.copyfile(a.nand,copy)
    gp,qp=free_port(),free_port();r=None;qs=None
    env=dict(os.environ);env['PATH']=str(a.qemu.parent)+os.pathsep+env.get('PATH','')
    with (out/'boot-qemu.log').open('w') as log:
        q=subprocess.Popen([str(a.qemu),'-M',f'bbk9288s,nand-image={copy.as_posix()}',
                            '-kernel',str(a.kernel),'-cpu','c33l05,exit-on-halt=off',
                            '-S','-no-shutdown','-display','none','-serial','none','-monitor','none',
                            '-gdb',f'tcp:127.0.0.1:{gp}','-qmp',f'tcp:127.0.0.1:{qp},server=on,wait=off'],
                           stdout=subprocess.DEVNULL,stderr=log,env=env,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+10
            while True:
                try:r=Remote(gp);qs=socket.create_connection(('127.0.0.1',qp),timeout=5);break
                except ConnectionRefusedError:
                    if q.poll() is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            stream=qs.makefile('rwb',buffering=0);json.loads(stream.readline())
            def qmp(name,args=None):
                message={'execute':name}
                if args:message['arguments']=args
                stream.write(json.dumps(message).encode()+b'\n')
                while True:
                    response=json.loads(stream.readline())
                    if 'return'in response:return response['return']
                    if 'error'in response:raise RuntimeError(response)
            qmp('qmp_capabilities')
            r.write(0x300f46,b'\x04') # Force absent card; no SD model in QEMU.
            qmp('cont');time.sleep(2)
            # Complete native first-boot three-point calibration via the
            # normal QEMU absolute-pointer input (no guest RAM injection).
            for x,y in ((16,24),(144,216),(80,120)):
                events=[{'type':'abs','data':{'axis':'x','value':x*32767//159}},
                        {'type':'abs','data':{'axis':'y','value':y*32767//239}},
                        {'type':'btn','data':{'button':'left','down':True}}]
                qmp('input-send-event',{'events':events});time.sleep(.4)
                qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
                time.sleep(.6)
            time.sleep(2)
            # Open Dictionary from the native launcher to exercise lazy
            # A-volume initialization/application loading after calibration.
            qmp('input-send-event',{'events':[
                {'type':'abs','data':{'axis':'x','value':16*32767//159}},
                {'type':'abs','data':{'axis':'y','value':36*32767//239}},
                {'type':'btn','data':{'button':'left','down':True}}]})
            time.sleep(.4)
            qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
            time.sleep(3)
            if q.poll() is not None:raise RuntimeError(f'QEMU exited {q.returncode}; see {out}/boot-qemu.log')
            status=qmp('query-status');qmp('stop')
            ppm=out/'boot-no-card.ppm';qmp('screendump',{'filename':str(ppm.resolve())})
            regs=struct.unpack('<21I',bytes.fromhex(r.command('g')))
            state=r.read(0x2415000,32).hex()
            ready=struct.unpack('<I',r.read(0x2391888,4))[0]
            vector=struct.unpack('<I',r.read(0x2000000,4))[0]
            report={'scope':'cold boot + calibration, native NAND/RTOS, forced no SD; screenshot needs visual review',
                    'kernel_sha256':hashlib.sha256(a.kernel.read_bytes()).hexdigest(),
                    'qemu_sha256':hashlib.sha256(a.qemu.read_bytes()).hexdigest(),
                    'nand_input_sha256':before,'A_ready':ready,'pc':hex(regs[16]),'state':state,'status':status,
                    'screenshot':ppm.name}
            assert hashlib.sha256(a.nand.read_bytes()).hexdigest()==before,'original NAND changed'
            (out/'boot-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n')
            # A init is lazy and depends on launcher/application interaction.
            # Preserve its observed value; do not call a screenshot an A I/O test.
            assert vector==0x200468a,report
            assert r.read(0x2415000,4)==bytes(4),'B mounted despite absent card'
            print(f'Captured cold boot A_ready={ready}; visually inspect {ppm}; no A-file I/O acceptance')
        finally:
            if r:r.sock.close()
            if qs:qs.close()
            if q.poll() is None:q.terminate()
            q.wait(timeout=10)


if __name__=='__main__':main()
