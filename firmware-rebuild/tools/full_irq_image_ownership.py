"""Three actual full kernel images; no module/ROM/vector writes after load."""
from pathlib import Path
import hashlib,json
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
def sha(b):return hashlib.sha256(b).hexdigest()
class FullIRQImages:
    def __init__(self,guests,images,modules,tables,spec,qemu):
        assert len(guests)==len(images)==len(modules)==len(tables)==3
        self.guests=tuple(guests);self.images=tuple(Path(p)for p in images);self.modules=modules;self.tables=tables;self.rows=[];self.qemu=Path(qemu);self.spec=spec
        assert modules[0]is None and int(modules[1]['address'],0)==0x2396000 and int(modules[2]['address'],0)==0x2397000
        assert modules[1]['profile_sha256']==modules[2]['profile_sha256']
        pids=set();peers=set()
        for i,(g,image,module,n)in enumerate(zip(guests,self.images,modules,tables)):
            proc=g.process;assert proc.poll()is None and proc.pid not in pids;pids.add(proc.pid)
            args=proc.args;assert Path(args[0]).resolve()==self.qemu.resolve()and args.count('-kernel')==1 and Path(args[args.index('-kernel')+1]).resolve()==image.resolve()
            assert args.count('-M')==1 and args[args.index('-M')+1]=='bbk9288s'
            peer=g.remote.sock.getpeername();assert peer not in peers and peer[0]=='127.0.0.1';peers.add(peer)
            assert args[args.index('-gdb')+1]=='tcp:'+str(peer[0])+':'+str(peer[1])
            raw=image.read_bytes();body=raw[64:];assert g.remote.read(0x2000000,len(body))==body
            expected=original_provider_symbols(spec)if i==0 else selected_C_provider_symbols(spec,{**module['symbols'],**module.get('CPU_labels',{}),**module.get('C_support',{})})
            assert expand_provider_aliases(spec,expected)==n
            if not i:assert sha(raw)==spec['source_sha256']
            else:
                meta=json.loads(image.with_suffix('.json').read_text());assert meta['output_sha256']==sha(raw)
                base=int(module['address'],0);assert 0x2395978<base<base+module['bytes']<0x2400000
                assert sha(body[base-0x2000000:base-0x2000000+module['bytes']])==module['sha256']
            self.rows.append({'role':i,'PID':proc.pid,'RSP_peer':list(peer),'kernel':str(image),'kernel_sha256':sha(raw),'QEMU_sha256':sha(self.qemu.read_bytes()),'module_address':module['address']if module else None,'module_sha256':module['sha256']if module else None,'complete_initial_loaded_image_equal':True,'ROM_vector_or_module_written_by_owner':False})
    def verify_code_and_vector(self):
        rows=[]
        original_size=self.images[0].stat().st_size-64
        for i,(g,image,module)in enumerate(zip(self.guests,self.images,self.modules)):
            assert g.process.poll()is None
            body=image.read_bytes()[64:];assert g.remote.read(0x2000000,original_size)==body[:original_size]
            if module:
                base=int(module['address'],0);assert sha(g.remote.read(base,module['bytes']))==module['sha256']
            actual=int.from_bytes(g.remote.read(0x2000118,4),'little');assert actual==self.tables[i]['native_input_irq70']
            rows.append({**self.rows[i],'actual_vector70_target':hex(actual),'immutable_original_ROM_extent_unchanged':True,'module_unchanged':True})
        return{'result':'PASS_THREE_FULL_IMAGE_LIVE_OWNERSHIP','rows':rows,'initially_loaded_full_candidates_not_test_rewritten_vectors':True,'actual_module_positions_differ':True,'physical_stack_or_whole_system_acceptance':False}
