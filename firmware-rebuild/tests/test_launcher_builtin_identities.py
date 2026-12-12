"""Exact AppEntry13/15 fields and copied bytes, with no firmware execution."""
from pathlib import Path
import struct,sys,tempfile,types,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_c_recovery import config
from launcher_home_oracle_common import TypedBuiltinAppIdentities

class Remote:
    def __init__(self,records):self.records={a:bytearray(b)for a,b in records.items()};self.writes=[]
    def read(self,at,size):
        base=next(a for a,b in self.records.items()if a<=at and at+size<=a+len(b))
        return bytes(self.records[base][at-base:at-base+size])
    def write(self,at,data):
        base=next(a for a,b in self.records.items()if a<=at and at+len(data)<=a+len(b))
        self.records[base][at-base:at-base+len(data)]=data;self.writes.append((at,bytes(data)))

class BuiltinIdentityTests(unittest.TestCase):
    def fixture(self,include_time=False):
        data=config.SOURCE.read_bytes()[64:]
        addresses=(0x21e8758,0x21e8a08,0x21e8b60)if include_time else(0x21e8758,0x21e8a08)
        original={a:data[a-0x2000000:a-0x2000000+344]for a in addresses}
        mappings=[{'native_settings_RunMain':0x205fae6,'native_resource_manager':0x206e018},
            {'native_settings_RunMain':0x23b0000,'native_resource_manager':0x23b0100},
            {'native_settings_RunMain':0x23d0000,'native_resource_manager':0x23d0100}]
        if include_time:
            for row,value in zip(mappings,(0x206b0fa,0x23b0200,0x23d0200)):row['native_time_settings']=value
        pairs=[(0x21e8758,'native_settings_RunMain'),(0x21e8a08,'native_resource_manager')]
        if include_time:pairs.append((0x21e8b60,'native_time_settings'))
        guests=[]
        for i in range(3):
            records=dict(original)
            if i==1:
                for address,name in pairs:
                    block=bytearray(records[address]);struct.pack_into('<I',block,4,mappings[i][name]);records[address]=block
            guests.append(types.SimpleNamespace(remote=Remote(records)))
        return guests,mappings,original
    def test_two_exact_copies_normalize_only_their_proved_entry_fields(self):
        guests,mapping,original=self.fixture()
        with tempfile.TemporaryDirectory()as folder:
            identity=TypedBuiltinAppIdentities(guests,mapping,Path(folder));identity.prepare()
            arena=0x22a4300;copied=bytearray(2*344);mask=(1<<13)|(1<<15)
            for j,address in enumerate((0x21e8758,0x21e8a08)):copied[j*344:(j+1)*344]=guests[1].remote.read(address,344)
            guests[1].remote.records[0x22a4368]=bytearray(copied)
            raw=[bytes(0x68)+bytes(copied)]
            canonical=identity.canonicalize_filter_copy(guests[1].remote,1,'native_launcher_filter_builtin',{'access_mask':mask},raw,arena,'unit-only')
            self.assertEqual(canonical[0][0x68:],original[0x21e8758]+original[0x21e8a08])
            self.assertEqual(guests[1].remote.writes,[])
            identity.close()
            for address,record in original.items():self.assertEqual(guests[2].remote.read(address,344),record)
    def test_Time16_uses_only_its_primary_PFUN_field(self):
        guests,mapping,original=self.fixture(include_time=True)
        with tempfile.TemporaryDirectory()as folder:
            identity=TypedBuiltinAppIdentities(guests,mapping,Path(folder));identity.prepare()
            self.assertEqual([i.INDEX for i in identity.identities],[13,15,16])
            copied=b''.join(guests[1].remote.read(at,344)for at in original)
            guests[1].remote.records[0x22a4368]=bytearray(copied)
            mask=sum(1<<n for n in (13,15,16))
            result=identity.canonicalize_filter_copy(guests[1].remote,1,'native_launcher_filter_builtin',{'access_mask':mask},[bytes(0x68)+copied],0x22a4300,'unit-only-Time16')
            self.assertEqual(result[0][0x68:],b''.join(original.values()))
            self.assertEqual(guests[1].remote.writes,[])
            identity.close()
            for at,old in original.items():self.assertEqual(guests[2].remote.read(at,344),old)

    def test_other_record_bytes_cannot_be_masked(self):
        guests,mapping,original=self.fixture()
        with tempfile.TemporaryDirectory()as folder:
            identity=TypedBuiltinAppIdentities(guests,mapping,Path(folder));identity.prepare()
            block=bytearray(guests[1].remote.read(0x21e8a08,344));block[20]^=1
            guests[1].remote.records[0x22a4368]=block
            with self.assertRaisesRegex(AssertionError,'complete actual'):
                identity.canonicalize_filter_copy(guests[1].remote,1,'native_launcher_filter_builtin',{'access_mask':1<<15},[bytes(0x68)+bytes(block)],0x22a4300,'unit-only')
            identity.close()

if __name__=='__main__':unittest.main()
