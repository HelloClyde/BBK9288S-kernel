"""Rebuild the app ROM data and separate obsolete switch labels from live data.
Original image and text assets are read only from the pinned user-supplied KNL.
The filesystem arrays sharing the final section are emitted by rom_media.
"""
from pathlib import Path
import re,struct,subprocess
import rom_media
from gui_rom_data import SOURCE,BASE,Record,Reader,group,images,sha,require
FIRST=0x21e5828
LIMIT=0x2234544
RANGES=((FIRST,0x21e75e0),(0x21e8f68,0x2206688),(0x2206728,0x220ff7c),(0x220ffec,LIMIT))
TABLES=(
    (0x21e583c,0x21e5864,'native_launcher_populate_builtin',0x203f9b0,0x203fa98,0x203f9d0),
    (0x21e5998,0x21e59c0,'native_status_proc',0x2040aaa,0x2041b90,0x2041902),
    (0x21e5a0c,0x21e5a2c,'native_start_proc',0x2041c14,0x20424c6,0x2042240),
    (0x21e5afc,0x21e5b10,'native_gui_power_SelectStatusGraphic',0x20434fc,0x204357e,0x204350e),
    (0x220535c,0x2205394,'native_dictionary_LoadConfiguration',0x204566a,0x20462b0,0x20457b6),
    (0x2206348,0x220635c,'native_dictionary_DispatchViewer',0x2048a92,0x2048d08,0x2048c04),
    (0x22068e0,0x220690c,'native_dictionary_DictViewProc',0x20528d6,0x2054910,0x2052998),
    (0x220690c,0x2206938,'native_dictionary_TextViewProc',0x2054910,0x20571a2,0x2054aea),
    (0x2217ae0,0x2217b0c,'native_settings_OptionsProc',0x206000c,0x2061b02,0x20602a2),
    (0x2217b0c,0x2217b38,'native_settings_OptionsProc',0x206000c,0x2061b02,0x2060992),
    (0x2217b38,0x2217b64,'native_settings_OptionsProc',0x206000c,0x2061b02,0x2060e14),
    (0x2217b64,0x2217b88,'native_settings_OptionsProc',0x206000c,0x2061b02,0x20610ec),
    (0x2217b88,0x2217bb0,'native_settings_OptionsProc',0x206000c,0x2061b02,0x20619be),
    (0x221d2b8,0x221d2cc,'native_user_manager',0x2063f92,0x2064230,0x20640e6),
    (0x222f934,0x222f954,'native_gui_event_backend_680B8',0x20680b8,0x2068582,0x20682a6),
    (0x2232228,0x223223c,'native_resource_window_proc',0x206da0c,0x206df7a,0x206dcc2),
    (0x2233f54,0x2233fd8,'native_mp3_MenuAction',0x207223a,0x2072ce6,0x207225c),
    (0x223405c,0x2234070,'native_mp3_ChooseTrack',0x2074976,0x2074c34,0x2074ada),
)
GAPS={f'.old_app_{a:x}':(a,b)for a,b,*_ in TABLES}
# Each image group has a known exact number of consecutive typed images.
RESOURCES=(
    (0x21e5828,0x21e583c,'launcher_controls',0),
    (0x21e5864,0x21e5998,'launcher_files',0),
    (0x21e59c0,0x21e5a0c,'status_labels',0),
    (0x21e5a2c,0x21e5afc,'start_labels',0),
    (0x21e5b10,0x21e75e0,'power_images',13),
    (0x21e8f68,0x21e8fc4,'dictionary_files',0),
    (0x21e8fc4,0x2205284,'dictionary_images',12),
    (0x2205284,0x220535c,'dictionary_search',0),
    (0x2205394,0x2206348,'dictionary_configuration',0),
    (0x220635c,0x2206688,'dictionary_errors',0),
    (0x2206728,0x2206824,'dictionary_download',0),
    (0x2206824,0x2206858,'dictionary_marker',1),
    (0x2206858,0x22068e0,'dictionary_speech',0),
    (0x2206938,0x2206d08,'dictionary_text',0),
    (0x2206d08,0x2206f18,'dictionary_icon',1),
    (0x2206f18,0x2207088,'dictionary_samples',0),
    (0x2207088,0x2209ae8,'dictionary_panels',3),
    (0x2209ae8,0x2209c64,'diagnostic_labels',0),
    (0x2209c64,0x220f0ec,'dialog_images',14),
    (0x220f0ec,0x220ff7c,'file_dialog',0),
    (0x220ffec,0x2210018,'dictionary_tail',0),
    (0x2210018,0x221099c,'settings_images',30),
    (0x221099c,0x22109d4,'settings_defaults',0),
    (0x22109d4,0x2210a24,'slider_images',2),
    (0x2210a24,0x2210a30,'slider_name',0),
    (0x2210a30,0x2215f80,'preferences_images',13),
    (0x2215f80,0x2217ae0,'preferences_labels',0),
    (0x2217bb0,0x2217c30,'account_window',0),
    (0x2217c30,0x221c4e4,'account_images',12),
    (0x221c4e4,0x221d2b8,'account_help',0),
    (0x221d2cc,0x221e7c8,'user_fault_alarm',0),
    (0x221e7c8,0x222f778,'alarm_format_images',24),
    (0x222f778,0x222f934,'format_labels',0),
    (0x222f954,0x22300d4,'event_and_serial',0),
    (0x22300d4,0x2230e74,'system_images',4),
    (0x2230e74,0x2231520,'system_prompts',0),
    (0x2231520,0x2231f10,'resource_images',11),
    (0x2231f10,0x2232228,'resource_labels',0),
    (0x223223c,0x2233c18,'resource_and_playlist',0),
    (0x2233c18,0x2233e28,'playlist_image',1),
    (0x2233e28,0x2233f54,'playlist_errors',0),
    (0x2233fd8,0x223405c,'playlist_commands',0),
    (0x2234070,0x2234544,'player_and_media',0),
)
REGIONS=sorted([(a,b,'.app_rom_'+name)for a,b,name,count in RESOURCES]+[(a,b,n)for n,(a,b)in GAPS.items()])
IMAGE_COUNTS={n:c for a,b,n,c in RESOURCES if c}
def check_source(body):
    rom_media.check(body)
    require(sha(body)=='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0','factory body')
    require(sum(b-a for a,b in GAPS.values())==728,'old table extent')
    require(sum(b-a for a,b,n in REGIONS)==316036,'active and retired extent')
    for start,limit in RANGES:
        pos=start
        for a,b,n in REGIONS:
            if start<=a<limit:
                require(a==pos and a<b and a%4==0,n)
                pos=b
        require(pos==limit,'application ROM range')
    for a,b,name,lo,hi,jp in TABLES:
        word=struct.unpack_from('<H',body,jp-BASE)[0]
        require(word&0xfff0==0x680 and lo<=jp<hi,'original indirect JP '+name)
        require(all(lo<=pc<hi and pc%2==0 for pc, in struct.iter_unpack('<I',body[a-BASE:b-BASE])),'old branch targets '+name)
def owners(spec):
    funcs={f['name']:(int(f['start'],16),int(f['end'],16)) for f in spec['functions']}
    require(all(funcs.get(n)==(lo,hi) for a,b,n,lo,hi,jp in TABLES),'old branch owner not in C')

DATA=('native_after_course_apps','native_rodata_tail_before_configure','native_rodata_tail_before_fs_geometry')
def cut(text):
    for i,(a,b)in enumerate(RANGES):
        start=f'.section .{DATA[min(i,2)]},"a",@progbits\n'
        item=f'.incbin "original-body.bin", {a-BASE}, {b-a}\n'
        marker=(start if i<2 else '')+item
        require(text.count(marker)==1,'missing exact post-FS bank '+hex(a))
        text=text.replace(marker,'')
    # Exactly 28 relocated words. Never turn these into constant old addresses.
    words=text.split(start,1)[1].split('.section',1)[0].strip().splitlines()
    require(len(words)==28 and sha('\n'.join(words).encode())=='16185da8aaab4931ba77f12825bb0920f67d5df7097877650096e53631e10dbb','dictionary callback bank')
    return text
def layout(script):
    def block(start,limit):
        lines=[]
        for a,b,n in REGIONS:
            if start<=a<limit:
                require(n+' :'not in script,'duplicate '+n)
                lines.extend([f' ASSERT(. == {a:#x}, "{n} start")',f' {n} : {{ *({n}) }}',f' ASSERT(. == {b:#x}, "{n} end")'])
        return '\n'.join(lines)
    for i,name in enumerate(DATA):
        marker=f' .{name} : {{ *(.{name}) }}'
        require(script.count(marker)==1,'linker marker '+name)
        expanded=block(*RANGES[i])
        if i==2:expanded+='\n'+marker+'\n'+block(*RANGES[3])
        script=script.replace(marker,expanded)
    return script

def labels(obj,a,end):
    """Split runs of aligned GBK captions. Leave unknown binary fields opaque."""
    r=obj.reader
    def line_size(pos):
        block=r.source[pos:end-a]
        label=block.split(b'\0')[0]
        size=(len(label)+4)&~3
        if not label or size>len(block) or any(block[len(label):size]):return 0
        if any(c<32 and c not in (9,10,13)for c in label):return 0
        try:label.decode('gbk')
        except UnicodeDecodeError:return 0
        return size
    while a+r.pos<end:
        size=line_size(r.pos)
        if size:
            obj.bytes('text_'+format(a+r.pos,'x'),size)
        else:
            size=4
            while a+r.pos+size<end and not line_size(r.pos+size):size+=4
            obj.bytes('data_'+format(a+r.pos,'x'),size)
    require(a+r.pos==end,'aligned text boundary')
def player_panel(reader):
    """Build menu addresses from the declared rows. Keep private text local."""
    def rectangles(n):return group(reader.numbers('4i')for _ in range(n))
    def menu(key,count):
        require(reader.pos+0x223223c==MENU_AT[key]+20*count,'player menu boundary')
        size,entries,x,y,args,style,flags,*extra=reader.values('iIii6I')
        require(size==count and entries==MENU_AT[key],'player menu item bank')
        return group([str(count),'MP3_PANEL('+key+')',str(x),str(y),hex(args),hex(style),hex(flags),group(map(str,extra))])
    MENU_AT={'file_items':0x223262c,'list_items':0x22326a4,'play_items':0x2232708}
    fields=[rectangles(23),reader.text(28),reader.text(24),reader.text(20),
            reader.rows(6,20),reader.rows(7,20)]
    for items,n in [('file_items',4),('list_items',3),('play_items',2)]:
        require(reader.pos+0x223223c==MENU_AT[items],'player item boundary')
        fields.extend((reader.rows(n,20),menu(items,n)))
    fields.extend((reader.rows(6,20),reader.rows(5,20),rectangles(2),
                   reader.rows(6,12),reader.text(8),reader.text(12),reader.rows(6,8)))
    for count in (2276,752,528,328,300,356,380):
        part=reader.source[reader.pos:reader.pos+count]
        require(0<count-len(part.rstrip(b'\0'))<=4 and not b'\0'in part.rstrip(b'\0'),'player help page')
        fields.append(reader.text(count))
    return group(fields)

def player_strings(obj,kind,widths):
    obj.field('player','struct '+kind+' player',group(obj.reader.text(n)for n in widths))


def components(name,r,a):
    if name in IMAGE_COUNTS:
        fields,kind,values=images(name,a,r,IMAGE_COUNTS[name])
        if name=='alarm_format_images':
            require(IMAGE_COUNTS[name]==24 and r.pos==0x10fb0,'option and power images')
            resources=(
                (0x221e7c8,'settings_icon',32,64),
                (0x221e9d8,'shutdown',160,120),
                (0x221fca8,'standby',160,120),
                (0x2220f78,'backlight',160,120),
                (0x2222248,'browse',160,120),
                (0x2223518,'key_tone',160,200),
                (0x2225468,'key_tone_layer',160,200),
                (0x22273b8,'volume_focus',40,16),
                (0x2227468,'panel_140',130,140),
                (0x2228684,'panel_138',130,138),
                (0x2229860,'thumb',20,24),
                (0x22298e8,'thumb_pressed',20,24),
                (0x2229970,'strip_136',136,40),
                (0x2229ed0,'tile_2229ed0',16,8),
                (0x2229f00,'tile_2229f00',16,8),
                (0x2229f30,'calibration_current',25,25),
                (0x2229ff0,'calibration_last',15,15),
                (0x222a03c,'brightness',160,120),
                (0x222b30c,'handwriting',160,120),
                (0x222c5dc,'power_mode4',130,68),
                (0x222ceb0,'power_mode2',130,90),
                (0x222da5c,'power_mode1',130,70),
                (0x222e374,'power_mode3',130,63),
                (0x222eba4,'power_mode7',140,86),
            )
            for addr,member,width,height in resources:
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'option graphic address')
                shape=struct.unpack_from('<HH',r.source,addr-a+8)
                require(shape==(width,height),'option graphic dimensions')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name=='preferences_images':
            require(IMAGE_COUNTS[name]==13 and r.pos==0x5550,'settings image extent')
            resources=(
                (0x2210a30,'reminder'),
                (0x2210c40,'version'),
                (0x2210e50,'handwriting'),
                (0x2211060,'backlight'),
                (0x2211270,'brightness'),
                (0x2211480,'calibrate'),
                (0x2211690,'browse'),
                (0x22118a0,'volume'),
                (0x2211ab0,'standby'),
                (0x2211cc0,'shutdown'),
                (0x2211ed0,'reminder_layer'),
                (0x2213e20,'reminder_panel'),
                (0x2215d70,'key_tone'),
            )
            for addr,member in resources:
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'settings image address')
                shape=(160,200,8000) if member in ('reminder_layer','reminder_panel') else (32,64,512)
                require(struct.unpack_from('<HHI',r.source,addr-a+8)==shape,'settings image dimensions')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name=='slider_images':
            require(IMAGE_COUNTS[name]==2 and r.pos==80,'slider image pair')
            for addr,member in ((0x22109d4,'normal'),(0x22109fc,'pressed')):
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'slider image address')
                require(struct.unpack_from('<HHI',r.source,addr-a+8)==(7,12,24),'slider dimensions')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name=='dictionary_images':
            members=('longman_contemporary search modern_chinese new_words english_chinese '
                     'idiom phrase chinese_english longman_100k longman_bilingual classic external').split()
            require(IMAGE_COUNTS[name]==len(members) and r.pos==9616*len(members),'dictionary bitmap bank')
            for index,member in enumerate(members):
                offset=index*9616
                require(struct.unpack_from('<HH',r.source,offset+8)==(160,240),'dictionary screen dimensions')
                key='image_'+format(a+offset,'x')
                require(values.count('.'+key+'=')==1,'dictionary image placement')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name in ('power_images','playlist_image'):
            icon_names=('contemporary bilingual vocabulary new_words modern_chinese english_chinese '
                    'idioms chinese_english phrases classical search downloads format').split()
            members=icon_names if name=='power_images' else ['player']
            require(len(members)==IMAGE_COUNTS[name] and r.pos==528*len(members),'app icon strips')
            for i,member in enumerate(members):
                key='image_'+format(a+i*528,'x')
                require(values.count('.'+key+'=')==1,'app icon address')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name in ('system_images','resource_images'):
            # Use the common 2bpp header, row count and alignment checks.
            if name=='system_images':
                by_address=(0x22300d4,0x22302e4,0x2230894,0x2230e1c)
                members='icon keypad keypad_pressed choices'.split()
            else:
                by_address=(0x2231520,0x2231730,0x2231a60,0x2231b10,0x2231bc0,0x2231c70,0x2231d20,
                            0x2231dd0,0x2231e20,0x2231e70,0x2231ec0)
                members='icon toolbar key0 key1 key2 key3 key4 busy0 busy1 busy2 busy3'.split()
            require(len(members)==len(by_address)==IMAGE_COUNTS[name],'time or file manager image count')
            for addr,member in zip(by_address,members):
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'time or file manager image address')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name in ('dictionary_icon','dictionary_panels'):
            members=[(0x2206d08,'list_icon')] if name=='dictionary_icon' else [
                (0x2207088,'list_background'),(0x2208bc8,'strip0'),(0x2209358,'strip1')]
            require(len(members)==IMAGE_COUNTS[name],'diagnostic image count')
            for addr,member in members:
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'diagnostic image layout')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        if name=='dialog_images':
            # Keep the common header, stride and extent checks for every sheet.
            by_address=(0x2209c64,0x220bb8c,0x220ddfc,0x220de64,0x220decc,0x220e19c,0x220e46c,
                        0x220e73c,0x220ea0c,0x220ecdc,0x220efac,0x220effc,0x220f04c,0x220f09c)
            members=('background background_full upper upper_pressed multi multi_pressed open open_pressed '
                     'save save_pressed icon0 icon1 icon2 icon3').split()
            require(len(members)==len(by_address)==IMAGE_COUNTS[name],'dialog image count')
            for addr,member in zip(by_address,members):
                key='image_'+format(addr,'x')
                require(values.count('.'+key+'=')==1,'dialog image address')
                fields=fields.replace(key,member)
                values=values.replace(key,member)
        return fields,kind,values
    obj=Record(name,r)
    def until(stop):labels(obj,a,stop)
    def rows(key,count,stride):
        obj.field(key,f'unsigned char {key}[{count}][{stride}]',r.rows(count,stride))
    def rects(key,count):
        obj.field(key,f'int {key}[{count}][4]',group(r.numbers('4i')for _ in range(count)))
    if name=='launcher_controls':obj.strings(['listbox','listbox3'],[8,12])
    elif name=='launcher_files':
        obj.strings(('search listen memorize read write composition writer translate dictionary course huanggang '
                     'course_file grammar leisure game tools module limit program_dir time_reset warning decimal '
                     'before after root desktop clock colon blank pm am').split(),
                    [20,8,8,8,8,8,16,8,8,8,8,16,8,8,8,8,8,28,16,16,12,4,12,12,4,8,4,4,8,8,8])
    elif name=='status_labels':
        obj.strings('statusbar music_volume word_volume percent denied shutdown'.split(),[12,16,16,4,16,12])
    elif name=='start_labels':
        obj.strings('empty font read exe usb_open date pm am time model daily_tip waiting exit_hint connected input_disabled'.split(),
                    [4,4,4,4,12,16,20,20,16,16,12,16,24,16,24])
    elif name=='dictionary_files':
        obj.strings('idiom_file binary_mode class_name no_english longman_file'.split(),
                    [28, 4, 12, 20, 28])
        require(r.pos==92,'dictionary_files end')
    elif name=='dictionary_search':
        obj.strings('empty caption edit_class prompt hint_input hint_english'.split(),
                    [4, 12, 8, 8, 28, 28])
        obj.strings('hint_chinese results list_class no_match position read_mode'.split(),
                    [24, 12, 8, 24, 20, 4])
        obj.strings('no_memory create_database'.split(),
                    [16, 20])
        require(r.pos==216,'dictionary_search end')
    elif name=='dictionary_configuration':
        obj.bytes('code_bits',4)
        obj.field('code_base','unsigned short code_base[4]',r.numbers('4H'))
        obj.strings('word_boundaries word_fill binary_mode bad_word_position space_error hint_title'.split(),
                    [8, 16, 4, 20, 20, 12])
        obj.strings('file_missing memory_error too_small'.split(),
                    [32, 16, 16])
        symbols=[]
        for i in range(3):
            values=r.values('5I')
            require(values[:2]==(i+1,0x220547c-8*i),'dictionary symbol label address')
            label=f'BBK_DICT_CONFIG_ROM(tag_names[{2-i}])'
            symbols.append(group([str(values[0]),label,str(values[2]),group(map(str,values[3:]))]))
        obj.field('symbols','struct NativeDictionaryInlineTag symbols[3]',group(symbols))
        rows('tag_names',3,8)
        menu=[]
        for i in range(7):
            require(r.values('I')[0]==0x22054ec-8*i,'dictionary menu address')
            menu.append(group([f'BBK_DICT_CONFIG_ROM(menu_names[{6-i}])',r.text(4)]))
        obj.field('menu','struct NativeDictionaryMenuRegion menu[7]',group(menu))
        rows('menu_names',7,8)
        obj.strings('key_codes saved history multiple_readings synonyms derivations'.split(),
                    [4, 8, 8, 8, 8, 8])
        obj.strings('compounds patterns usage antonyms phrases examples'.split(),
                    [8, 8, 8, 8, 8, 8])
        obj.strings('evidence explanation classic_path chinese_english_path new_words_path phrase_path'.split(),
                    [8, 8, 24, 28, 28, 28])
        obj.strings('idiom_path modern_chinese_path english_chinese_path longman_100k_path longman_bilingual_path longman_contemporary_path'.split(),
                    [28, 28, 24, 28, 28, 28])
        obj.strings('collection_flags first_message last_message help_article help_image help_search'.split(),
                    [12, 16, 16, 412, 216, 184])
        obj.strings('help_results help_picture help_saved help_history help_input help_query'.split(),
                    [208, 424, 252, 288, 256, 424])
        obj.strings('help_property_list help_properties empty missing_pattern prompt_title no_saved'.split(),
                    [208, 308, 4, 24, 12, 12])
        obj.bytes('no_history',12)
        require(r.pos==4020,'dictionary_configuration end')
    elif name=='dictionary_errors':
        obj.strings('buffer_error no_match no_english meaning temp_error settings_path'.split(),
                    [20, 16, 20, 8, 16, 28])
        obj.strings('read_mode data_error list_error voice_index_path index_missing names_error'.split(),
                    [4, 24, 24, 32, 36, 24])
        obj.strings('directory wildcard bank_path bank_missing no_pronunciation key_test'.split(),
                    [24, 28, 28, 32, 16, 16])
        rows('actions',7,8)
        obj.strings('font_missing remove remove_all remove_one remove_failed list_class'.split(),
                    [36, 8, 16, 16, 12, 8])
        obj.strings('no_english_source no_chinese_source busy search_error external_caption search_caption'.split(),
                    [20, 20, 24, 32, 12, 12])
        obj.strings('classic_name chinese_english_name new_words_name phrase_name idiom_name modern_chinese_name'.split(),
                    [8, 12, 12, 12, 12, 12])
        obj.strings('english_chinese_name longman_100k_name longman_bilingual_name longman_contemporary_name binary_mode font_path'.split(),
                    [8, 12, 12, 12, 4, 28])
        require(r.pos==812,'dictionary_errors end')
    elif name=='dictionary_text':
        obj.strings('class_name font_family charset help_download list_class download_title'.split(),
                    [12, 8, 4, 360, 8, 16])
        obj.strings('decimal unit missing prompt_title properties name_title'.split(),
                    [4, 8, 20, 12, 12, 12])
        obj.strings('count_title size_title ellipsis download_action remove_action settings_action'.split(),
                    [12, 12, 4, 12, 8, 8])
        obj.strings('directory wildcard empty_list phrase_file phrase_mode chinese_english_file'.split(),
                    [24, 28, 24, 28, 4, 28])
        obj.strings('chinese_english_mode contemporary_file contemporary_mode history_file history_read history_write'.split(),
                    [4, 28, 4, 28, 4, 4])
        obj.strings('history_directory saved_file memory_error notice added saved_full'.split(),
                    [16, 28, 16, 12, 16, 12])
        obj.strings('duplicate longman_file longman_mode new_words_file new_words_mode modern_chinese_file'.split(),
                    [12, 28, 4, 28, 4, 28])
        obj.strings('modern_chinese_mode english_chinese_file english_chinese_mode'.split(),
                    [4, 24, 4])
        require(r.pos==976,'dictionary_text end')
    elif name=='dictionary_speech':
        obj.strings(('bank_path','read_mode','open_error','title','memory_error','playing'),(28,4,32,12,12,16))
        obj.bytes('font_indices',8)
        obj.bytes('font_heights',12)
        obj.bytes('font_widths',12)
    elif name=='dictionary_samples':
        obj.bytes('vowels',192)
        obj.bytes('consonants',176)
    elif name=='dictionary_download':
        rows('source_labels',12,12)
        obj.strings('read_mode open_error list_class empty position no_match notice edit_empty edit_class result_class prompt'.split(),
                    [4,16,8,4,20,16,12,4,8,8,8])
        require(r.pos==252,'dictionary source and result captions')
    elif name=='diagnostic_labels':
        obj.strings('interrupt_enable rtc_counter rtc_alarm alarm_minute alarm_hour'.split(),[16]*5)
        obj.strings('help confirm_exit notice title'.split(),[36,28,8,8])
        obj.strings('sent blank multiline outgoing edit serial_title'.split(),[8,8,8,56,8,16])
        obj.strings('listbox listbox3 number short_label long_label'.split(),[8,12,4,8,24])
        obj.strings('ok rotate_button rotate_title heap_title demo_start demo_end'.split(),[4,12,16,4,12,12])
        require(a+r.pos==0x2209c64,'serial and GUI demo captions')
    elif name=='file_dialog':
        obj.strings('multi_open_help open_help save_help edit_help menu_help'.split(),[872,620,740,560,320])
        rects('edit_bounds',1)
        obj.strings(['empty','listbox','sledit'],[4,8,8])
        rects('action_bounds',9)
        obj.strings('enter_name extension name static_class root open save_as all_files'.split(),[12,8,8,8,4,8,8,4])
        obj.strings('missing notice overwrite delete_prefix decimal delete_suffix'.split(),[12,12,24,16,4,8])
        obj.strings('path_too_long default_folder folder_full folder_limit directory_glob'.split(),[32,12,32,20,8])
        obj.strings('system_warning bad_name input_full leading_dot extension_error truncated song gbk'.split(),
                    [52,28,12,28,16,48,8,4])
        require(r.pos==0xe90,'file chooser captions and geometry')
    elif name=='dictionary_tail':
        require(not any(r.source),'dictionary trailer')
        obj.words('reserved',11)
    elif name=='settings_defaults':
        for field in ('initial','limits'):
            values=list(map(str,r.values('4B3I9B')))
            values.append(r.numbers('3B'))
            obj.field(field,'settings_record28 '+field,group(values))
        require(r.pos==56,'two settings rows')
    elif name=='slider_name':obj.bytes('slider',12)
    elif name=='preferences_labels':
        rows('title',11,10)
        obj.bytes('title_padding',2)
        obj.strings('help_standby help_shutdown help_backlight help_browse'.split(),(324, 332, 340, 380))
        obj.strings('help_handwriting help_key_tone help_brightness help_menu'.split(),(296, 304, 304, 300))
        obj.strings('help_reminder help_version help_volume product_text'.split(),(264, 284, 320, 2896))
        obj.strings('list_class empty'.split(),(8, 4))
        rows('menu',11,12)
        for index in range(11):
            at=index*10
            mt=0x1944+index*12
            require(r.source[mt:mt+12]==r.source[at:at+10]+b'\0\0','settings caption pair')
        obj.strings('caption tap crosshair calibrate_caption'.split(),(12, 8, 16, 16))
        obj.strings('version_format model version typeface'.split(),(8, 12, 8, 8))
        obj.strings('charset view_class backlight_minutes backlight_always'.split(),(4, 12, 24, 20))
        obj.strings('handwriting_second handwriting_tenths brightness_value browse_delay'.split(),(32, 32, 16, 32))
        obj.strings('browse_manual shutdown_minutes standby_minutes speech_volume'.split(),(28, 24, 24, 16))
        obj.strings('music_volume save_question save_caption'.split(),(16, 28, 12))
        require(a+r.pos==0x2217ae0,'preferences labels end')
    elif name=='account_window':
        obj.strings('item_class record_path directory write_mode read_mode'.split(),(8,24,8,4,4))
        obj.strings('save_error range_error print_format sample_file blm'.split(),(20,20,4,32,4))
        require(a+r.pos==0x2217c30,'settings paths and sample file')
    elif name=='account_help':
        until(0x221d108)
        rects('choice_bounds',2)
    elif name=='user_fault_alarm':
        until(0x221d4f4)
        require(a+r.pos==0x221d4f4,'fault font start')
        obj.field('fault','struct BbkFaultScreen fault',group([
            r.rows(256,8),r.text(16),r.numbers('4I'),r.rows(5,16),
            *(r.text(n)for n in (16,16,8,8,8))]))
        require(a+r.pos==0x221dd9c,'fault diagnostics end')
        fields=[r.text(n)for n in (4,12,8,16,24,4,4,36,4,16,16,16,12,8,12,12)]
        require(a+r.pos==0x221de68,'alarm bitmap start')
        obj.field('alarm','struct BbkAlarmScreen alarm',group([*fields,r.rows(80,30)]))
        require(a+r.pos==0x221e7c8,'alarm bitmap end')
    elif name=='format_labels':
        obj.strings('help warning_top warning_bottom press_ok restart_note progress_class'.split(),
                    [216,20,20,24,24,12])
        obj.strings('first_confirm caption repeat_confirm in_progress volume_label complete title'.split(),
                    [16,8,24,16,12,12,8])
        obj.strings(['wake_top','wake_bottom'],[16,16])
        require(a+r.pos==0x222f934,'format text and standby messages')
    elif name=='event_and_serial':
        obj.field('font_reload','struct BbkFontReloadText font_reload',
                  group(r.text(length)for length in (24,20,4,36,12,44,8,12,12)))
        require(a+r.pos==0x222fa00,'font reload prefix')
        require(r.values('5I')==(9600,19200,38400,57600,115200),'serial rate directory')
        obj.field('baud_rates','unsigned baud_rates[5]',group(['9600','19200','38400','57600','115200']))
        obj.strings('heap_title heap_columns heap_line heap_full'.split(),[28,28,20,28])
        require(a+r.pos==0x222fa7c,'heap diagnostics and city table')
        cities=[]
        for minutes in (480,180,60,60,60,60,210,540,60,120,0,60,60,420,180,-300,540,600,-600,330,120):
            caption=r.text(32)
            require(r.values('i')==(minutes,),'signed city offset')
            cities.append(group([caption,str(minutes)]))
        obj.field('cities','struct BbkTimeCity cities[21]',group(cities))
        require(a+r.pos==0x222fd70,'city directory and help boundary')
        obj.strings(['settings_help','city_help'],[564,304])
        require(a+r.pos==0x22300d4,'time settings image boundary')
    elif name=='system_prompts':
        obj.strings(['save','notice'],[12,12])
        obj.field('column_x','int column_x[6]',r.numbers('6i'))
        obj.strings('date time clock year1 year2 year3 month1 day1 date_padded hour1 minute1'.split(),
                    [8,8,12,16,16,16,16,16,16,8,8])
        obj.strings('out_of_range conversion_notice listbox hours time24 time12 city local_city world_city am_pm title'.split(),
                    [32,12,8,8,4,4,12,12,12,8,12])
        require(a+r.pos==0x2230fac,'time settings and file manager help boundary')
        obj.strings('file_help properties_help rename_help'.split(),[852,220,324])
        require(a+r.pos==0x2231520,'file manager help extent')
    elif name=='resource_labels':
        obj.strings('pattern multiline empty no_memory notice name folder_type separator quantity includes'.split(),
                    [8,8,4,16,12,8,12,4,8,8])
        obj.strings('folders conjunction files path file_type read megabytes kilobytes bytes concat'.split(),
                    [12,8,8,8,12,4,8,8,8,8])
        obj.strings('file_size decimal_bytes capacity used available root_lower total total_folders total_files'.split(),
                    [12,8,12,12,12,4,8,12,12])
        obj.strings('properties read_binary write_binary source_missing system_lower system_upper paste_protected'.split(),
                    [8,4,4,16,12,12,40])
        obj.strings('overwrite replace_error paste_error paste_no_memory bad_source destination_too_long'.split(),
                    [20,16,12,16,28,28])
        obj.strings('copy_prefix copy_number copy_open copy_close too_many_copies incomplete parent no_copy_folder'.split(),
                    [8,12,8,4,16,16,4,20])
        obj.strings('copy_error pick_target directory_glob delete_error directory_busy all_files root_upper'.split(),
                    [12,20,8,12,24,4,4])
        obj.strings('system delete_protected file_busy confirm_delete folder_item file_item out_of_range'.split(),
                    [8,40,24,16,8,4,12])
        require(a+r.pos==0x223220c and r.values('I')==(0x23072dc-2,),'parent path arithmetic')
        obj.field('parent_path_bias','unsigned parent_path_bias','0x23072dcu-2u')
        obj.strings('listbox listbox_capital edit'.split(),[8,8,8])
        require(a+r.pos==0x2232228,'file manager labels and retired dispatch table boundary')
    elif name=='resource_and_playlist':
        obj.field('commands','struct BbkResourceCommands commands',
                  group(r.text(size)for size in (12,16,32,12,32,12,16,20,40,36,16,44,20)))
        require(a+r.pos==0x2232370,'file manager commands and player boundary')
        obj.field('player','struct PlayerPanel player',player_panel(r))
    elif name=='playlist_errors':
        player_strings(obj,'PlayerStrings',(16,12,8,8,4,8,12,16,16,4,4,4,8,4,4,4,12,4,16,12,16,24,12,32,16,8,16))
    elif name=='playlist_commands':
        player_strings(obj,'PlayerListCaptions',(12,12,16,4,24,4))
        obj.strings('extension unsupported missing too_short'.split(),[4,16,12,28])
        require(r.pos==132,'player captions')
    elif name=='player_and_media':
        player_strings(obj,'PlayerStatusText',(24,4,12,8))
        obj.strings('bilingual_file bilingual_mode classic_file classic_mode fs_version'.split(),[28,4,24,4,40])
        require(a+r.pos==rom_media.FIRST,'player and dictionary paths')
    if r.pos<len(r.source):until(a+len(r.source))
    return obj.body()
def translation(body,*,omit_jump_tables=False):
    lines=['#include "native_gui_rom_data.h"','#include "native_launcher_resources.h"']
    lines.append('#include "native_mp3_rom.h"')
    lines.append('#include "native_dictionary_resource_rom.h"')
    lines.append('#include "native_dictionary_backdrops.h"')
    lines.append('#include "native_dictionary_labels_rom.h"')
    lines.append('#include "native_diagnostic_rom.h"')
    lines.append('#include "native_file_panel_rom.h"')
    lines.append('#include "native_player_captions_rom.h"')
    lines.append('#include "native_resource_window_rom.h"')
    lines.append('#include "native_builtin_images.h"')
    lines.append('#include <native_launcher_font_files.h>')
    lines.append('#include <native_format_screen_rom.h>')
    lines.append('#include <native_time_city_rom.h>')
    lines.append('#include <native_fault_alarm_rom.h>')
    lines.append('#include <native_settings_resources.h>')
    lines.append('#include <native_settings_text.h>')
    lines.append('#include <native_preferences_rom.h>')
    lines.append('#include <native_option_images.h>')
    for a,b,n in REGIONS:
        sym='native_'+n[1:]
        if n in GAPS:
            if omit_jump_tables:continue
            count=(b-a)//4
            raw=struct.unpack_from('<'+str(count)+'I',body,a-BASE)
            declaration='unsigned '+sym+f'[{count}]'
            value=group(map(hex,raw))
        else:
            if n==rom_media.APP:b=rom_media.FIRST
            r=Reader(body[a-BASE:b-BASE])
            extra,kind,value=components(n.removeprefix('.app_rom_'),r,a)
            require(r.pos==b-a,f'object extent {n} at {r.pos}, expected {b-a}')
            if kind in ('GuiBank_launcher_controls','GuiBank_launcher_files',
                        'GuiBank_status_labels','GuiBank_start_labels',
                        'GuiBank_settings_defaults','GuiBank_slider_images','GuiBank_slider_name',
                        'GuiBank_preferences_images','GuiBank_preferences_labels','GuiBank_account_window',
                        'GuiBank_alarm_format_images',
                        'GuiBank_dictionary_marker','GuiBank_dictionary_speech',
                        'GuiBank_dictionary_images','GuiBank_dictionary_files','GuiBank_dictionary_search',
                        'GuiBank_dictionary_configuration','GuiBank_dictionary_errors',
                        'GuiBank_dictionary_text','GuiBank_dictionary_download',
                        'GuiBank_dictionary_icon','GuiBank_dictionary_samples',
                        'GuiBank_dictionary_panels','GuiBank_diagnostic_labels',
                        'GuiBank_file_dialog','GuiBank_dialog_images','GuiBank_playlist_commands',
                        'GuiBank_player_and_media','GuiBank_system_images','GuiBank_system_prompts',
                        'GuiBank_format_labels',
                        'GuiBank_event_and_serial',
                        'GuiBank_resource_images','GuiBank_resource_labels',
                        'GuiBank_power_images','GuiBank_playlist_image'):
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
    obj=Path(out)/'native_app_rom_data.o'
    process=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-Wall','-Wextra','-Werror',
        # Packed binary row literals occupy the whole array, never append a NUL.
        '-Wno-unterminated-string-initialization','-I',str(src),'-x','c','-','-c','-o',str(obj)],
        input=declaration,stderr=subprocess.PIPE)
    if process.returncode:
        lines=[x[:180]for x in process.stderr.decode('utf8','replace').splitlines()if 'error:' in x]
        raise ValueError('App ROM compiler rejected a field '+str(lines[:8]))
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
    require(all('.'+n not in names for n in DATA[:2]),'former .incbin section remains')
    require(names.count('.'+DATA[2])==1,'dictionary API linkage')
    h=sections[names.index('.'+DATA[2])]
    require(h[1:4]==(1,2,0x220ff7c)and h[5]==112,'dictionary callback bank shifted')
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
        if n==rom_media.APP:wanted.update(rom_media.app_symbols(idx))
        else:wanted['native_'+n[1:]]=(a,b-a,0x11,idx)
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
    require(imm==315308,'active extent differs')
    return dict(result='PASS',sections=facts,functions_added=0,immutable_bytes=imm,
                retired_branch_bytes=728,retired_branch_words=182,retired_branch_tables=len(TABLES),
                omitted_sections=retired,excluded_branch_bytes=sum(GAPS[k][1]-GAPS[k][0]for k in retired),
                resource_input_sha256=SOURCE,images_2bpp=sum(IMAGE_COUNTS.values()),
                bank_sha256=sha(b''.join(rebuilt[a-BASE:b-BASE]for a,b in RANGES)))

