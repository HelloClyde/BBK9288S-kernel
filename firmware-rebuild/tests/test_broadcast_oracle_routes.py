"""Actual original/linked/moved BroadcastMessage receiver ABI after migration."""
from pathlib import Path
import json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_c_recovery import config
from test_system_c import OracleGuest
from link_c_module import build as link_C

class BroadcastOracleRoutes(unittest.TestCase):
    def test_actual_desktop_receivers_preserve_broadcast_payload(self):
        built=ROOT/'firmware-rebuild/build/system-linked'
        metadata=json.loads((built/'kernel-system-C.json').read_text())
        spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
        entries=[{f['name']:int(f['start'],16)for f in spec['functions']},
            {n:int(v,16)for n,v in metadata['symbols'].items()}]
        with tempfile.TemporaryDirectory(prefix='broadcast-oracle-')as folder:
            moved=Path(folder)/'moved'
            found=link_C(moved,profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json')
            entries.append({n:int(v,16)for n,v in found['symbols'].items()})
            guests=[]
            try:
                for i,kernel in enumerate([config.SOURCE,built/'kernel-system-C.bin',config.SOURCE]):
                    guests.append(OracleGuest(kernel,Path(folder),'receiver-'+str(i)))
                guests[2].remote.write(int(found['address'],16),(moved/'C-probe.bin').read_bytes())
                targets=[]
                for i,g in enumerate(guests):
                    g.desktop_entry=entries[i]['native_gui_desktop_proc'];targets.append(g.desktop_entry)
                self.assertEqual(len(set(targets)),3)
                for reply in [0,1,2,0x7fffffff,0x80000000,0xffffffff]:
                    for i,g in enumerate(guests):
                        value,calls=g.run(entries[i]['native_gui_BroadcastMessage'],[0x133,0xabcdef01,0x12345678],
                            wrapper='BroadcastMessage',reply=reply,trap_at=entries[i]['native_gui_SendMessage'])
                        self.assertEqual(value,reply)
                        self.assertEqual(calls,[[0,0x166,0,[0x133,0xabcdef01,0x12345678]]])
            finally:
                for guest in guests:guest.close()

if __name__=='__main__':unittest.main()
