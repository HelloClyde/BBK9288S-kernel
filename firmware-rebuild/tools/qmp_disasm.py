"""Read-only C33 decoder oracle. The CPU never executes during this session."""
from pathlib import Path
import json,os,re,socket,struct,subprocess,time

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]

class Decoder:
    def __init__(self,qemu,kernel,out):
        self.q=None;self.sock=None;self.remote=None;self.stream=None
        self.log=(out/'decoder-qemu.log').open('w',encoding='utf-8')
        gp,qp=free_port(),free_port()
        env=os.environ.copy();env['PATH']=str(qemu.parent)+os.pathsep+env.get('PATH','')
        try:
            self.q=subprocess.Popen([str(qemu),'-M','bbk9288s','-kernel',str(kernel),'-S',
                '-display','none','-serial','none','-monitor','none','-no-shutdown',
                '-gdb',f'tcp:127.0.0.1:{gp}','-qmp',f'tcp:127.0.0.1:{qp},server=on,wait=off'],
                env=env,stdout=subprocess.DEVNULL,stderr=self.log,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            from rsp_transport import TestRemote
            deadline=time.monotonic()+10
            while True:
                try:
                    self.remote=TestRemote(gp);break
                except ConnectionRefusedError:
                    if self.q.poll() is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            self.sock=socket.create_connection(('127.0.0.1',qp),timeout=30)
            self.stream=self.sock.makefile('rwb',buffering=0)
            json.loads(self.stream.readline());self.command('qmp_capabilities')
            assert self.command('query-status')['running'] is False
        except BaseException:
            self.close();raise

    def command(self,name,args=None):
        message={'execute':name}
        if args:message['arguments']=args
        self.stream.write(json.dumps(message).encode()+b'\n')
        while True:
            value=json.loads(self.stream.readline())
            if 'return' in value:return value['return']
            if 'error' in value:raise RuntimeError(value['error'])

    def opcode_table(self):
        address=0x02700000
        raw=struct.pack('<65536H',*range(65536));self.remote.write(address,raw)
        result={}
        pattern=re.compile(r'^0x([0-9a-fA-F]+):\s+([0-9a-fA-F]{4})\s+(.+?)\s*$',re.M)
        for first in range(0,65536,4096):
            output=self.command('human-monitor-command',{'command-line':f'xp /4096i {address+first*2:#x}'})
            rows=pattern.findall(output)
            if len(rows)!=4096:raise ValueError(f'disassembler returned {len(rows)} rows, expected 4096')
            for i,(pc,word,text) in enumerate(rows):
                value=first+i
                if int(pc,16)!=address+2*value or int(word,16)!=value:
                    raise ValueError('decoder skipped/combined a halfword')
                result[value]=' '.join(text.split())
        assert self.command('query-status')['running'] is False
        return result

    def close(self):
        if self.remote:self.remote.sock.close()
        if self.stream:self.stream.close()
        if self.sock:self.sock.close()
        if self.q:
            if self.q.poll() is None:self.q.terminate()
            self.q.wait(timeout=10)
        self.log.close()

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
