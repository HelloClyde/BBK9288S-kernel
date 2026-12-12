"""Per-instance, failure-only RSP pause and read-only CPU/state receipt.

Normal command/recv_exact implementations, bytes, buffers and timeouts remain
unchanged. A passive socket proxy retains bytes consumed by a partial command.
"""
from pathlib import Path
import inspect,json

STATE_REGIONS=((0x2319d00,0x1000),(0x2308800,0x500),(0x2260000,0x9000),
               (0x229339c,0x4c),(0x40000,0x300))

def python_context():
    result=[];frame=inspect.currentframe().f_back
    try:
        for _ in range(40):
            if frame is None:break
            if frame.f_code.co_name in ('sequence','case','call','invoke','run_actual','raw_modal','raw_constructor','raw_gui'):
                values={}
                for key in ('i','index','kind','label','reply','change','address','name','n','args','heap_bytes','style'):
                    value=frame.f_locals.get(key)
                    if isinstance(value,(bool,int,str)) or value is None:values[key]=value
                    elif isinstance(value,(list,tuple))and len(value)<=16 and all(isinstance(x,int)for x in value):values[key]=list(value)
                result.append({'function':frame.f_code.co_name,'file':frame.f_code.co_filename,
                               'line':frame.f_lineno,'locals':values})
            frame=frame.f_back
    finally:del frame
    return result

def state_snapshot(guest,out,label,regions=STATE_REGIONS):
    """Call only while the caller knows its guest is stopped, between groups."""
    r=guest.remote;registers=r.regs();assert len(registers)==21
    result={'label':label,'registers':registers,'regions':[
        {'address':hex(a),'size':n,'bytes':r.read(a,n).hex()}for a,n in regions],
        'PC_register_frame_or_interrupt_writes':False}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/(label+'-state.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result

class _SocketTrace:
    def __init__(self,socket):self.socket=socket;self.events=None
    def __getattr__(self,name):return getattr(self.socket,name)
    def recv(self,size,*args):
        try:data=self.socket.recv(size,*args)
        except BaseException as error:
            if self.events is not None:self.events.append({'direction':'recv-error','error':repr(error)})
            raise
        if self.events is not None:self.events.append({'direction':'recv','bytes':data.hex()})
        return data
    def sendall(self,data,*args):
        if self.events is not None:self.events.append({'direction':'send','bytes':bytes(data).hex()})
        return self.socket.sendall(data,*args)

def _incomplete_packet(data):
    """A conservative framing check; no incomplete old packet may become CPU proof."""
    at=0
    while at<len(data):
        if data[at]in (43,45):at+=1;continue
        if data[at]!=36:return True
        end=data.find(b'#',at+1)
        if end<0 or end+3>len(data):return True
        try:expected=int(data[end+1:end+3],16)
        except ValueError:return True
        if expected!=sum(data[at+1:end])&255:return True
        at=end+3
    return False

class Observer:
    def __init__(self,guest,out,label,context=None,implementation=None):
        self.remote=guest.remote;self.original_command=self.remote.command
        self.instance_command=self.remote.__dict__.get('command',None)
        self.had_instance_command='command'in self.remote.__dict__
        self.original_socket=self.remote.sock;self.trace=_SocketTrace(self.original_socket)
        self.out=Path(out);self.label=label;self.context=context;self.seen=False
        self.implementation=implementation
        self.standard_receiver=(getattr(self.remote.recv_exact,'__func__',None) is
                                getattr(getattr(self.remote,'_chunked_recv_exact',None),'__func__',object()))
        self.remote.sock=self.trace;self.remote.command=self.command
    def close(self):
        self.remote.sock=self.original_socket
        if self.had_instance_command:self.remote.command=self.instance_command
        else:self.remote.__dict__.pop('command',None)
    def _capture(self,error,before,events):
        r=self.remote;raw=bytearray()
        consumed=bytes.fromhex(before.get('_recv_pending',''))+b''.join(
            bytes.fromhex(e['bytes'])for e in events if e['direction']=='recv')
        partial=_incomplete_packet(consumed)
        report={'command':'c','original_timeout':repr(error),'CPU_captured':False,
            'observation':'after standard RSP Ctrl-C; no state at the timeout deadline is reconstructed',
            'implementation':self.implementation if self.implementation is not None else 'unspecified; caller did not supply role',
            'implementation_roles':{'0':'factory','1':'linked-C','2':'moved-C'},
            'python_call_context':python_context(),'standard_pending_receiver':self.standard_receiver,
            'original_command_pending_buffers':before,'pending_buffers_at_timeout':_buffers(r),
            'original_command_socket_events':list(events),'original_packet_incomplete_or_invalid':partial,
            'PC_register_frame_or_interrupt_writes':False}
        if self.context:
            try:report['caller_context']=self.context()
            except BaseException as context_error:report['caller_context_error']=repr(context_error)
        try:
            # This is the same standard Ctrl-C/ACK/checksum stop sequence used
            # by the accepted CPU3 pause proof, without another continuation.
            r.sock.sendall(b'\x03')
            while True:
                byte=r.recv_exact(1);raw.extend(byte)
                if byte==b'$':break
            payload=bytearray()
            while True:
                byte=r.recv_exact(1);raw.extend(byte)
                if byte==b'#':break
                payload.extend(byte);assert len(payload)<4096,'diagnostic packet too long'
            checksum=r.recv_exact(2);raw.extend(checksum)
            assert int(checksum,16)==sum(payload)&255,'diagnostic checksum'
            r.sock.sendall(b'+');response=payload.decode();report['interrupt_stop']=response
            if not self.standard_receiver:raise ValueError('custom receiver buffering is opaque; CPU synchronization is not proven')
            if partial:raise ValueError('old c packet was partial/invalid; CPU synchronization is not proven')
            assert response.startswith(('T02','S02')),('ambiguous old c/interrupt ordering',response)
            # The pinned QEMU preserves SIGINT in the asynchronous stop, then
            # reports its generic stopped-state SIGTRAP for the separate '?'.
            # Only this exact, observed query reply is accepted. It can never
            # substitute for the first Ctrl-C T02/S02 ordering proof above.
            stop=self.original_command('?')
            report['stop_query_reply']=stop
            assert stop.startswith(('T02','S02')) or stop=='T05core:01;',stop
            registers=r.regs();assert len(registers)==21
            pc,sp=registers[16],registers[18]
            report.update(CPU_captured=True,stop=stop,registers=registers,PC=hex(pc),SP=hex(sp),PSR=hex(registers[17]))
            if 0x2000020<=pc<0x27fff80:
                report['PC_window']={'base':hex(pc-32),'raw_instructions':r.read(pc-32,128).hex()}
            if 0x2000000<=sp<0x27fff80:report['stack128']=r.read(sp,128).hex()
            report['regions']=[{'address':hex(a),'size':n,'bytes':r.read(a,n).hex()}
                for a,n in STATE_REGIONS]
        except BaseException as diagnostic_error:
            report['diagnostic_error']=repr(diagnostic_error)
            if not report['CPU_captured']:report['scope']='RSP synchronization not proven; no CPU state claimed'
        finally:
            report['raw_protocol_after_timeout']=raw.hex()
            report['diagnostic_socket_events']=list(self.trace.events or ())
            report['state_dump_complete']=report['CPU_captured']and 'diagnostic_error'not in report
            if not report['state_dump_complete']:
                # No further protocol command is safe after uncertain framing.
                # The owner still terminates its guest in its normal finally.
                try:self.original_socket.close();report['connection_closed_after_unsynchronized_failure']=True
                except BaseException as close_error:report['connection_close_error']=repr(close_error)
            self.out.mkdir(parents=True,exist_ok=True)
            (self.out/(self.label+'-timeout-state.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    def command(self,text):
        if text!='c' or self.seen:return self.original_command(text)
        before=_buffers(self.remote);events=[];self.trace.events=events
        try:return self.original_command(text)
        except TimeoutError as error:
            self.seen=True
            # Retain original bytes before diagnostic traffic is added.
            original_events=list(events);self.trace.events=[]
            self._capture(error,before,original_events)
            raise
        finally:self.trace.events=None

def _buffers(remote):
    return {name:bytes(value).hex()for name,value in remote.__dict__.items()
            if isinstance(value,(bytes,bytearray))and any(s in name.lower()for s in ('pending','recv','buffer'))}

def install(guest,out,label,context=None,implementation=None):
    """Return a handle; call handle.close() before caller-owned guest.close()."""
    return Observer(guest,out,label,context,implementation)
