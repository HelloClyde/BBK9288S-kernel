"""First immutable GUI bank, emitted by Clang from only the pinned local KNL.
Every data block is a typed C object. Only the 20 old dispatch tables may be
dropped in an independent reduced guest, never the named live resources.
"""
from pathlib import Path
import hashlib,struct,subprocess
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BASE=0x2000000
FIRST=0x209a000
LIMIT=0x21e4150
TABLES=(
    (0x209a3ac,0x209a3c8,'native_gui_GetGDCapability',0x202507a,0x20250fc,0x2025098),
    (0x209a3cc,0x209a44c,'native_gui_bitmap_OrPixel',0x20267aa,0x20268c2,0x20267c0),
    (0x209a44c,0x209a4ac,'native_gui_ExpandMyBitmap',0x020268c2,0x02026a80,0x2026962),
    (0x209a4ac,0x209a52c,'native_gui_SaveBmpMemoryFromMyBitmap',0x20284c2,0x2028eaa,0x202852c),
    (0x209a534,0x209a6b0,'native_gui_messagebox_Proc',0x202a1d0,0x202a536,0x202a3f4),
    (0x209a6d0,0x209a6e8,'native_gui_MessageBox',0x202a60a,0x202ac2c,0x202a6a8),
    (0x209b06c,0x209b088,'native_gui_input_transition',0x202d5c8,0x202d8de,0x202d68e),
    (0x209b088,0x209b0a4,'native_gui_default_08_0f',0x202e5dc,0x202e80e,0x202e658),
    (0x209b0a4,0x209b0b8,'native_gui_default_08_0f',0x202e5dc,0x202e80e,0x202e776),
    (0x209b0b8,0x209b144,'native_gui_default_20_5f',0x202f0de,0x202f1e8,0x202f0fc),
    (0x209b144,0x209b19c,'native_gui_default_120_13f',0x202fa02,0x202fb7c,0x202fa22),
    (0x20cd1b8,0x20cd1e8,'native_gui_SetSysFont',0x2032ff0,0x20330b6,0x203301e),
    (0x20cd1e8,0x20cd204,'native_gui_GetSysTabbedTextExtent',0x20330e0,0x203319e,0x203310a),
    (0x20cf02c,0x20cf048,'native_gui_desk_Mouse',0x2035c0a,0x203600e,0x2035d0a),
    (0x20cf048,0x20cf0b8,'native_gui_desk_Manager',0x203600e,0x20362ba,0x203602e),
    (0x20cf0b8,0x20cf3b4,'native_gui_desktop_proc',0x2036518,0x2036904,0x2036632),
    (0x20d3fe0,0x20d3ffc,'native_gui_GetHdcTabbedFontTextExtent',0x20399e6,0x2039ae8,0x2039a5e),
    (0x20d4048,0x20d4078,'native_gui_SetHdcFont',0x2039ed6,0x203a008,0x2039f1a),
    (0x21cd724,0x21cd7a8,'native_gui_ime_RedrawPanel',0x203defe,0x203e14e,0x203df28),
    (0x21cd7ac,0x21cd830,'native_gui_ime_FindCurrent',0x203edf0,0x203ee76,0x203ee24),
)
GAPS={f'.old_gui_{a:x}':(a,b)for a,b,*_ in TABLES}
RESOURCES=(
    (0x209a000,0x209a3ac,'drawing'),
    (0x209a3c8,0x209a3cc,'all_fonts'),
    (0x209a52c,0x209a534,'numeric_formats'),
    (0x209a6b0,0x209a6d0,'message_text'),
    (0x209a6e8,0x209b06c,'control_images'),
    (0x209b19c,0x209b234,'system_names'),
    (0x209b234,0x20ccf7c,'raw_fonts'),
    (0x20ccf7c,0x20cd1b8,'font_names'),
    (0x20cd204,0x20cd390,'dialog_labels'),
    (0x20cd390,0x20ce22c,'variable_font'),
    (0x20ce22c,0x20cf02c,'small_icons'),
    (0x20cf3b4,0x20cf670,'startup_text'),
    (0x20cf670,0x20d3fe0,'skin_images'),
    (0x20d3ffc,0x20d4048,'hdc_fonts'),
    (0x20d4078,0x20d40d0,'gif_control'),
    (0x20d40d0,0x218f150,'gbk_font'),
    (0x218f150,0x2196e74,'ime_images'),
    (0x2196e74,0x21cd574,'ime_characters'),
    (0x21cd574,0x21cd724,'ime_keys'),
    (0x21cd7a8,0x21cd7ac,'ime_title'),
    (0x21cd830,0x21cf790,'application_icons'),
    (0x21cf790,0x21e2b4c,'shell_images'),
    (0x21e2b4c,0x21e4150,'help_text'),
)
REGIONS=sorted([(a,b,'.gui_rom_'+name)for a,b,name in RESOURCES]+[(a,b,n)for n,(a,b)in GAPS.items()])
def require(test,why):
    if not test:raise ValueError('GUI ROM: '+why)
def sha(data):return hashlib.sha256(data).hexdigest()
def check_source(body):
    require(sha(body)=='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0','factory body')
    pos=FIRST
    for a,b,n in REGIONS:
        require(a==pos and a<b and a%4==0,n)
        pos=b
    require(pos==LIMIT and sum(b-a for a,b in GAPS.values())==2408,'extent')
    for a,b,name,lo,hi,jp in TABLES:
        word=struct.unpack_from('<H',body,jp-BASE)[0]
        require(word&0xfff0==0x680 and lo<=jp<hi,'original indirect JP '+name)
        require(all(lo<=pc<hi and pc%2==0 for pc, in struct.iter_unpack('<I',body[a-BASE:b-BASE])),'old branch targets '+name)
def owners(spec):
    funcs={f['name']:(int(f['start'],16),int(f['end'],16)) for f in spec['functions']}
    require(all(funcs.get(n)==(lo,hi) for a,b,n,lo,hi,jp in TABLES),'old branch owner not in C')
def cut(text):
    # Operate only after the separate course registry split.
    marker='.section .native_rodata_head,"a",@progbits\n.incbin "original-body.bin", 630784, 1352016\n'
    require(text.count(marker)==1,'missing exact post-course bank')
    return text.replace(marker,'')
def layout(script):
    marker=' .native_rodata_head : { *(.native_rodata_head) }'
    require(script.count(marker)==1,'linker marker')
    lines=[]
    for a,b,n in REGIONS:
        require(n+' :'not in script,'duplicate '+n)
        lines.extend([f' ASSERT(. == {a:#x}, "{n} start")',f' {n} : {{ *({n}) }}',f' ASSERT(. == {b:#x}, "{n} end")'])
    return script.replace(marker,'\n'.join(lines))

ESC=tuple('\\%03o'%i for i in range(256))
def group(parts):return '{'+','.join(parts)+'}'
def encoded(b):return '"'+''.join(ESC[i]for i in b)+'"'
class Reader:
    def __init__(self,source):
        self.pos=0
        self.source=source
    def take(self,count):
        start=self.pos
        self.pos+=count
        require(count>0 and self.pos<=len(self.source),'field overrun')
        return self.source[start:self.pos]
    def text(self,count):return encoded(self.take(count))
    def values(self,fmt):
        fmt='<'+fmt
        return struct.unpack(fmt,self.take(struct.calcsize(fmt)))
    def numbers(self,fmt):
        return group(v.hex()if isinstance(v,float)else str(v)for v in self.values(fmt))
    def rows(self,count,stride):return group(self.text(stride)for _ in range(count))
    def read(self,fmt):
        if isinstance(fmt,int):return self.text(fmt)
        if isinstance(fmt,tuple):return group(self.read(i)for i in fmt)
        if len(fmt)==1:return str(self.values(fmt)[0])
        return self.numbers(fmt)

class Record:
    """Declare named fields with an explicit check on every source offset."""
    def __init__(self,name,r):
        self.name='GuiBank_'+name
        self.reader=r
        self.members=[]
        self.checks=[]
        self.items=[]
    def field(self,name,decl,value):
        self.members.append(decl+';')
        self.items.append('.'+name+'='+value)
        self.checks.append(f'_Static_assert(offsetof(struct {self.name},{name})=={self.end},"{name} offset");')
        self.end=self.reader.pos
    end=0
    def bytes(self,name,count):
        self.field(name,f'unsigned char {name}[{count}]',self.reader.text(count))
    def strings(self,names,lengths):
        require(len(names)==len(lengths),'name list')
        for n,l in zip(names,lengths):self.bytes(n,l)
    def words(self,name,count):
        self.field(name,f'unsigned {name}[{count}]',self.reader.numbers('I'*count))
    def body(self):
        pre='struct '+self.name+' {\n'+'\n'.join(self.members)+'\n};\n'+'\n'.join(self.checks)+'\n'
        return pre,self.name,group(self.items)

SHELL_FIELDS={
    0x21cf790:'strip_00',
    0x21cf9a0:'strip_01',
    0x21cfbb0:'strip_02',
    0x21cfdc0:'strip_03',
    0x21cffd0:'strip_04',
    0x21d01e0:'strip_05',
    0x21d03f0:'strip_06',
    0x21d0600:'strip_07',
    0x21d0810:'strip_08',
    0x21d0a20:'strip_09',
    0x21d0c30:'strip_10',
    0x21d0e40:'strip_11',
    0x21d1050:'strip_12',
    0x21d1260:'strip_13',
    0x21d1470:'strip_14',
    0x21d1680:'strip_15',
    0x21d1890:'strip_16',
    0x21d1aa0:'strip_17',
    0x21d1cb0:'strip_18',
    0x21d1ec0:'strip_19',
    0x21d20d0:'banner_102x16',
    0x21d2280:'volume_background',
    0x21d24b8:'start_normal',
    0x21d3574:'start_selected',
    0x21d4630:'tabs_normal',
    0x21d4d70:'tabs_selected',
    0x21d54b0:'battery_0',
    0x21d54f4:'battery_1',
    0x21d5538:'battery_3',
    0x21d557c:'battery_4',
    0x21d55c0:'status_normal',
    0x21d58f0:'status_active',
    0x21d5c20:'symbol_5c20',
    0x21d5c88:'symbol_5c88',
    0x21d5cf0:'mode_1',
    0x21d5d5c:'mode_2',
    0x21d5dc8:'mode_3',
    0x21d5e34:'mode_4',
    0x21d5ea0:'mode_5',
    0x21d5f0c:'mode_6',
    0x21d5f78:'mode_7',
    0x21d5fe4:'mode_8',
    0x21d6050:'mode_default',
    0x21d60bc:'status_clock_bar',
    0x21d63ec:'clock_popup',
    0x21d6d5c:'slider_first',
    0x21d6dd0:'slider_second',
    0x21d6e44:'start_pressed',
    0x21d6ef4:'usb_panel',
    0x21d9484:'category_4',
    0x21dafc4:'tip_pressed',
    0x21dbeac:'tip_background',
    0x21dcd94:'tip_disabled',
    0x21dce64:'tip_01',
    0x21dd360:'tip_02',
    0x21dd85c:'tip_03',
    0x21ddd58:'tip_04',
    0x21de254:'tip_05',
    0x21de750:'tip_06',
    0x21dec4c:'tip_07',
    0x21df148:'tip_08',
    0x21df644:'tip_09',
    0x21dfb40:'tip_10',
    0x21e003c:'tip_11',
    0x21e0538:'tip_12',
    0x21e0a34:'tip_13',
    0x21e0f30:'tip_14',
    0x21e142c:'tip_15',
    0x21e1928:'tip_16',
    0x21e1e24:'tip_17',
    0x21e2320:'panel_2320',
    0x21e281c:'bar_281c',
}

def images(name,a,r,count):
    obj=Record(name,r)
    if name=='skin_images':
        pos=struct.unpack_from('<34I',r.source)
        obj.words('offsets',count)
    for i in range(count):
        offset=r.pos
        if name=='skin_images':require(offset==pos[i],'skin directory')
        h=r.values('HHBBBBHHI')
        w,height,size=h[-3:]
        pitch=(w*2+7)//8
        actual=pitch*height
        aligned=(size+3)&~3
        require(h[:6]==(16,16,0,2,0,0) and size in (actual,(actual+3)&~3),'2bpp header')
        field=SHELL_FIELDS[a+offset] if name=='shell_images' else 'image_'+format(a+offset,'x')
        fields=[group(map(str,h)),r.rows(height,pitch)]
        pad=aligned-actual
        if pad:fields.append(r.text(pad))
        tail=f'unsigned char trailing[{pad}];'if pad else ''
        obj.field(field,'struct { struct GuiResourceImage header; unsigned char rows['+str(height)+']['+str(pitch)+']; '+tail+' } '+field,group(fields))
    return obj.body()

def ime_index(r,count,width):
    rows=[]
    previous=0
    for i in range(count):
        key=r.text(width)
        value=r.values('H')[0]
        require(value>=previous,'unsorted IME start index')
        previous=value
        rows.append(group([key,str(value)]))
    return group(rows),previous

def ime(r):
    page=r.rows(60,2)
    related,n=ime_index(r,2966,2)
    require(n==27653 and r.pos==11984,'related directory')
    text=r.rows(n,2)
    pinyin,n=ime_index(r,441,6)
    require(n==11506 and r.pos==70818,'pinyin directory')
    candidates=r.rows(n,2)
    starts=r.numbers('26H')
    second=group(r.numbers('26H')for _ in range(25))
    suffix=r.numbers('13612H')
    blocks=r.values('851H');counts=r.take(13612)
    total=0
    for i,b in enumerate(blocks):
        require(b==total,'Wubi block offset')
        total+=sum(counts[16*i:16*(i+1)])
    require(total==29019 and r.pos==137720,'Wubi pool')
    pool=r.rows(total,2)
    stroke,n=ime_index(r,1328,5)
    require(n==8911 and r.pos==205054,'stroke directory')
    return group([page,related,text,pinyin,candidates,starts,second,suffix,group(map(str,blocks)),
                  encoded(counts),pool,stroke,r.rows(n,2),r.text(32),r.rows(34,2)])

def ico(r,large):
    """One two-frame ICO including bit masks and explicit alignment tail."""
    offset=r.pos
    magic=r.values('HHH')
    require(magic==(0,1,2),'ICO directory')
    entries=[r.values('BBBBHHII')for _ in range(2)]
    result=[group([*map(str,magic),group(group(map(str,x))for x in entries)])]
    for row,side in zip(entries,(32 if large else 16,16)):
        require(row[:2]==(side,side)and row[-1]==r.pos-offset,'ICO size or offset')
        before=r.pos
        dib=r.values('IiiHHIIiiII')
        require(dib[:6]==(40,side,2*side,1,4,0),'ICO DIB')
        result.append(group([group(map(str,dib)),r.text(64),r.text(side*side//2),r.text(side*4)]))
        require(r.pos-before==row[-2],'ICO image size')
    result.append(str(r.values('H')[0]))
    return group(result)
def components(name,r,a):
    obj=Record(name,r)
    if name=='drawing':
        obj.field('sine_49_to_90','double sine_49_to_90[42]',r.numbers('42d'))
        lookup=lambda bg,fg:bytes(sum((fg if i&(1<<k)else bg)<<(2*k)for k in range(4)) for i in range(16))
        full=[[lookup(bg,fg)for fg in range(4)]for bg in range(4)]
        require(r.take(256)==b''.join(b''.join(row)for row in full),'pixel expansion')
        obj.field('expand','unsigned char expand[4][4][16]',group(group(encoded(d)for d in row)for row in full))
        obj.strings(['start_mask','end_mask','reverse_nibble','keep_first','keep_last'],[4,4,16,4,4])
        for key,rows in (('background',[lookup(i,0)for i in range(4)]),('foreground',[lookup(0,i)for i in range(4)])):
            require(r.take(64)==b''.join(rows),'glyph '+key)
            obj.field(key,'unsigned char '+key+'[4][16]',group(map(encoded,rows)))
        obj.field('rgb','unsigned char rgb[16][3]',r.rows(16,3))
        obj.strings(['reserved','format','bitmap_error','font_error','incore_error'],[4,4,48,40,44])
    elif name=='all_fonts':obj.bytes('all',4)
    elif name=='numeric_formats':obj.strings(['signed_format','unsigned_format'],[4,4])
    elif name=='message_text':obj.strings(['button','caption','static_class','default_text'],[8]*4)
    elif name=='system_names':
        obj.field('colors','unsigned char colors[6][12]',r.rows(6,12))
        obj.strings(['main_class','empty','iso','part','digit','iso8859','gb','number','gb2312','gbk','rbf','vbf','all'],
                    [12,4,4,8,4,12,4,8,8,4,4,4,4])
    elif name=='font_names':
        obj.strings(['gbk12','gbk24','gbk16','ib6','ib12','ib8','i6','i12','i8','b6','b12','b8','regular6','regular12','regular8'],
                    [28,28,28,36,36,36,32,36,32,32,36,32,32,32,32])
        obj.strings(['rbf','system','charset','library','init_text','vbf_name','rbf_name'],[4,8,4,28,32,4,4])
    elif name=='dialog_labels':
        captions='about ignore retry abort no yes previous cancel next ok close restore maximize minimize operations end_session close_all refresh start windows'.split()
        obj.strings(['en_'+s for s in captions],[16,8,8,8,4,4,12,8,8,4,8,8,12,12,16,12,20,20,12,12])
        obj.strings(['gb_'+s for s in captions],[12,8,8,8,4,4,8,8,8,8,8,8,8,8,12,12,16,12,8,8])
        obj.bytes('bitmap_name',8)
    elif name=='small_icons':
        obj.field('icons','struct { unsigned char mask[256],pixels[256]; } icons[7]',group(group([r.text(256),r.text(256)])for _ in range(7)))
    elif name=='startup_text':
        obj.field('keys','unsigned char keys[3][8]',r.rows(3,8))
        obj.bytes('empty',4)
        obj.strings('graphics string_heap menu control desktop free_queue message_queue engine screen_dc colors resources timer event'.split(),
                    [44,48,28,32,24,28,24,36,32,48,32,28,36])
        obj.strings('fs_init fs_failure format_start model format_done fs_corrupt poweroff spaces gui_init login notice percent help_class blank help_caption'.split(),
                    [20,16,20,12,20,20,20,20,24,24,12,4,8,4,8])
    elif name=='hdc_fonts':
        obj.strings('file mode charset regular ibold bold italic rbf read'.split(),[28,4,4,8,8,8,8,4,4])
    elif name=='gif_control':
        obj.strings('tail left right lead class_name malloc_error signature version_87 version_89'.split(),[12,12,8,8,8,28,4,4,4])
    elif name=='ime_title':obj.bytes('title',4)
    elif name=='help_text':obj.bytes('help_gbk',5636)
    elif name=='application_icons':
        obj.field('application','struct GuiIconPair application[11]',group(ico(r,False)for _ in range(11)))
        obj.field('fallback','struct GuiDefaultIconPair fallback',ico(r,True))
    elif name=='raw_fonts':
        value=group(r.rows(count,size)for count,size in [(127,48),(127,48),(127,16),(256,16),(127,12),(127,12),(9*94,24),(72*94,24)])
        return '','GuiRawFonts',value
    elif name=='gbk_font':return '','GuiGbkFont',group([r.rows(126*190,32)])
    elif name=='variable_font':
        bitmap=r.text(2992)
        offsets=r.values('224H');widths=r.take(224)
        require(all(u+(w+7)//8*13<=2992 for u,w in zip(offsets,widths)),'VBF width')
        desc=r.numbers('IBBHII4BIIII')
        return '','GuiVariableFont',group([bitmap,group(map(str,offsets)),encoded(widths),desc,r.text(40)])
    elif name=='ime_characters':return '','GuiImeCharacterTables',ime(r)
    elif name=='ime_keys':
        fields=[group(r.numbers('4i')for _ in range(7)),r.text(4),r.text(4),r.text(8),r.numbers('6H')]
        fields.extend([r.text(44),r.text(44),r.text(16),r.text(8),r.rows(9,10),r.text(2),
                       r.numbers('9H'),str(r.values('H')[0]),r.numbers('9I'),r.text(20),r.text(8),r.text(4)])
        return '','GuiImeKeys',group(fields)
    elif name.endswith('_images'):
        return images(name,a,r,{'control_images':30,'skin_images':34,'ime_images':32,'shell_images':72}[name])
    else:raise ValueError('unknown GUI ROM object '+name)
    return obj.body()
def translation(body,*,omit_jump_tables=False):
    lines=['#include "native_gui_rom_data.h"','#include "native_ime_resources.h"','#include "native_gui_core_resources.h"','#include <native_shell_resources.h>',
           '#include <native_gui_font_rom.h>']
    for a,b,n in REGIONS:
        sym='native_'+n[1:]
        if n in GAPS:
            if omit_jump_tables:continue
            count=(b-a)//4
            raw=struct.unpack_from('<'+str(count)+'I',body,a-BASE)
            declaration='unsigned '+sym+f'[{count}]'
            value=group(map(hex,raw))
        else:
            r=Reader(body[a-BASE:b-BASE])
            extra,kind,value=components(n.removeprefix('.gui_rom_'),r,a)
            require(r.pos==b-a,f'object extent {n} at {r.pos}, expected {b-a}')
            if kind in ('GuiBank_ime_images','GuiBank_ime_title',
                        'GuiBank_drawing','GuiBank_all_fonts','GuiBank_numeric_formats','GuiBank_message_text',
                        'GuiBank_control_images','GuiBank_startup_text','GuiBank_hdc_fonts','GuiBank_gif_control',
                        'GuiBank_system_names','GuiBank_font_names','GuiBank_dialog_labels','GuiBank_small_icons',
                        'GuiBank_skin_images','GuiBank_shell_images','GuiBank_application_icons','GuiBank_help_text'):
                extra=extra[extra.index('_Static_assert('):]
            lines.append(extra)
            declaration='struct '+kind+' '+sym
        lines.append(f'__attribute__((used,aligned(4),section("{n}"))) const {declaration}={value};')
        lines.append(f'_Static_assert(sizeof({sym})=={b-a},"{n} extent");')
    return '\n'.join(lines)+'\n'
def declaration_source(source,src,*,omit_jump_tables=False):
    raw=Path(source).read_bytes()
    require(sha(raw)==SOURCE,'source digest')
    check_source(raw[64:])
    return translation(raw[64:],omit_jump_tables=omit_jump_tables).encode('ascii')

def compile_data(source,src,out,clang,*,omit_jump_tables=False):
    declaration=declaration_source(source,src,omit_jump_tables=omit_jump_tables)
    obj=Path(out)/'native_gui_rom_data.o'
    process=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-Wall','-Wextra','-Werror',
        # Packed binary row literals occupy the whole array, never append a NUL.
        '-Wno-unterminated-string-initialization','-I',str(src),'-x','c','-','-c','-o',str(obj)],
        input=declaration,stderr=subprocess.PIPE)
    if process.returncode:
        lines=[x[:180]for x in process.stderr.decode('utf8','replace').splitlines()if 'error:' in x]
        raise ValueError('GUI ROM compiler rejected a field '+str(lines[:8]))
    return obj

def verify(elf,source,rebuilt,reduced=False):
    """Confirm fixed read-only data and symbols, including all load spans."""
    check_source(source)
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\1\1','expected ELF32 little endian')
    ph,sh=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    require(ps==32 and ss==40 and st<sn,'ELF table sizes')
    sections=[struct.unpack_from('<10I',data,sh+i*ss)for i in range(sn)]
    loads=[struct.unpack_from('<8I',data,ph+i*ps)for i in range(pn)]
    def name(i,x):
        start=sections[i][4]+x
        return data[start:data.index(0,start,sections[i][4]+sections[i][5])].decode()
    names=[name(st,h[0])for h in sections]
    require('.native_rodata_head'not in names,'former monolithic .incbin section remains')
    wanted={};indices=set();facts=[];retired=[]
    for a,b,n in REGIONS:
        factory=source[a-BASE:b-BASE]
        installed=rebuilt[a-BASE:b-BASE]
        if n in GAPS and n not in names:
            require(reduced and installed==bytes(b-a),'absent or nonzero old table '+n)
            retired.append(n)
            continue
        require(names.count(n)==1,'missing or duplicate '+n)
        idx=names.index(n)
        h=sections[idx];pos=h[4]
        require(h[1:4]==(1,2,a) and h[5]==b-a and h[8]>=4,'non-constant or shifted '+n)
        require(installed==factory==data[pos:pos+b-a],'record bytes differ '+n)
        mappings=[seg for seg in loads if seg[0]==1 and seg[1]<=pos and pos+b-a<=seg[1]+seg[4]]
        require(len(mappings)==1 and mappings[0][6]==4,'section not uniquely read-only '+n)
        seg=mappings[0]
        require(seg[2]+pos-seg[1]==seg[3]+pos-seg[1]==a,'load mismatch '+n)
        wanted['native_'+n[1:]]=(a,b-a,0x11,idx)
        indices.add(idx)
        facts.append(dict(section=n,address=hex(a),size=b-a,sha256=sha(installed),obsolete=n in GAPS))
    actual={}
    for row in sections:
        require(row[1] not in (4,9) or row[7]not in indices,'unexpected resource relocation')
        if row[1]!=2:continue
        require(row[9]==16,'ELF symbol record')
        for pos in range(row[4],row[4]+row[5],16):
            key,address,length,kind,other,idx=struct.unpack_from('<IIIBBH',data,pos)
            symbol=name(row[6],key)
            if symbol in wanted:
                require(symbol not in actual,'duplicate GUI ROM object')
                actual[symbol]=(address,length,kind,idx)
            elif idx in indices:
                require(kind&15 not in (1,2),'unexpected GUI bank object/function '+symbol)
    require(actual==wanted,'wrong GUI const object sizes or symbol locations')
    imm=sum(row['size']for row in facts if not row['obsolete'])
    require(imm==1349608,'active extent differs')
    return dict(result='PASS',sections=facts,functions_added=0,immutable_bytes=imm,
                retired_branch_bytes=2408,retired_branch_words=602,retired_branch_tables=len(TABLES),
                omitted_sections=retired,excluded_branch_bytes=sum(GAPS[k][1]-GAPS[k][0]for k in retired),
                resource_input_sha256=SOURCE,bank_sha256=sha(rebuilt[FIRST-BASE:LIMIT-BASE]))

