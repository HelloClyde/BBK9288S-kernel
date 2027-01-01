"""Place compiled C entries in fully superseded contiguous code ranges.

Keep the original MenuAction and ChooseTrack jump-table destinations and
their native bodies intact until every table owner has been accounted for.
"""
import hashlib,re

# start, exclusive end, original entry count, surviving inbound edges, digest, C sections
REGIONS=(
    (0x207061e,0x207223a,16,31,'c221563c9bc461e44f2ed68fe3862d7099bca9efdf8ac3919d4691e6cbd02d45',
     ('CreateMenuList', 'MenuProc', 'SelectMenu', 'MediaContext', 'Controls', 'CheckSpace', 'EnsureDirectory', 'ResetWindow', 'LoadPlaylist', 'ReloadPlaylist', 'ReadPlaylist', 'ReadSettings', 'WriteSettings', 'SavePlaylist', 'PathStatus', 'ReadLine', 'ValidatePath', 'BaseName', 'CompareBytes', 'FreeList', 'Append', 'NodeAt', 'RemoveAt', 'FindIndex', 'PositionOf', 'FindNode', 'CountNodes', 'CopyPath', 'OpenSetup', 'OpenEdit', 'Stop', 'Pause', 'Lowercase', 'ChooseTrack', 'RandomIndex', 'ProbeFile', 'CopyDisplayText', 'OpenOverlay', 'Key')),
    (0x2072ce6,0x2074976,9,11,'f05e8a9f10395b5462435caed517071a74e430c271e2e9ca598f91bd3e82af8d',
     ('WindowProc','ExecuteButton','SetupProc')),
    (0x2074c34,0x2076ae6,11,10,'ca176d4c9e01774e7402d8bcb5ed9d8fba6e295124587217642dbe3d9541c717',
     ('PaintButton','MenuAction','EditProc','Command','StartFile','PaintStatus','OverlayProc')))

PLAYER_REGIONS=len(REGIONS)
REGIONS+=(
    (0x207aed0,0x207cfc6,21,9,'ba8536929712e1247294bb4160167a78d3d229da2fd66387c162241c7dda1f1a',
     ('native_fs_write_lfn_entries', 'native_fs_delete_lfn_entries', 'native_fs_name_needs_lfn', 'native_fs_split_short_name', 'native_fs_read_directory_sector', 'native_fs_cluster_to_sector', 'native_fs_decode_directory_entry', 'native_fs_create_root_short', 'native_fs_create_root_lfn', 'native_fs_create_subdir_short', 'native_fs_create_subdir_lfn', 'native_fs_write_directory_sector', 'native_fs_find_free_file_slot', 'native_fs_pack_short_entry_name', 'native_fs_decode_file_entry', 'native_fs_initialize_cluster', 'native_fs_encode_directory_entry', 'native_fs_can_pack_short_name', 'native_fs_write_file_piece', 'native_fs_flush_cache_core', 'native_fs_reset_directory_cache')),
    (0x207defe,0x207ffca,20,8,'de4cb739a8703348e1eadbf42520399fd27a469cda605fb0aac9603dd838588b',
     ('native_fs_allocate_cluster_cache', 'native_fs_reset_cluster_cache', 'native_fs_allocate_FAT_cache', 'native_fs_reload_FAT_cache', 'native_fs_read_directory_cluster', 'native_fs_write_directory_cluster', 'native_fs_allocate_cluster', 'native_fs_release_cluster_chain', 'native_fs_mark_directory_entry_deleted', 'native_fs_next_cluster', 'native_fs_prune_empty_directory_cluster', 'native_fs_set_next_cluster', 'native_fs_flush_clusters', 'native_fs_flush_FAT', 'native_fs_findfirst_checked', 'native_fs_findfirst_core', 'native_fs_findnext_checked', 'native_fs_findnext_core', 'native_fs_findclose_core', 'native_fs_name_match')),
)

REGIONS+=(
    (34040550, 34044604, 12, 6, '24fd9e711c1571cb15c1bcb88e106fc2cbf7b7fa39950305d8b0d64aa73974dd', ('native_pen_ApplyExceptionRows', 'native_pen_ConfigureOverlay', 'native_pen_SelectScript', 'native_pen_LearnCandidate', 'native_pen_AccumulateSort', 'native_pen_EvaluateCandidates', 'native_pen_Recognize', 'native_pen_ParseModel', 'native_pen_ReleaseContext', 'native_pen_ContextSetWord1648', 'native_pen_SetModelQuality')),
    (34123472, 34127872, 15, 31, 'e1a1b03ede85d39e77b30cbd289925859ec46b58fb7c1f09c0c6d0451e5e2295', ('native_gui_gc_ClipLine', 'native_gui_gc_FloorRatio', 'native_gui_gc_CeilRatio', 'native_gui_gc_ClipSegment', 'native_gui_text_RasterMask', 'native_gui_text_ShiftMask', 'native_gui_text_PutMask', 'native_gui_text_DrawPackedGlyph', 'native_gui_text_DrawPackedString', 'native_pen_NormalizeStrokeFeatures')),
    (34131614, 34135440, 17, 10, '0e1d1b9206d0619d287d6b6b8314879a35d159ffa530f107849151cc7034346b', ('native_pen_ExtractDirectionFeatures', 'native_pen_ProjectVector', 'native_pen_AngleFromRatio', 'native_pen_CaptureAndRecognize', 'native_pen_LoadFile', 'native_pen_DrawPoint', 'native_pen_DrawLine', 'native_pen_FindCaptureRegion')),
)
# Preserve the existing player and FS indices in reports.
ORDER=(0,1,2,5,3,4,6,7)
EARLY=(14,15,16,8,9,10,11,12,13)
REGIONS+=(
    (33929624, 33934160, 6, 7, 'b32b3d17829b61700ebd387528f2ac9f5951848f505af945baa54c5f68994c1b', ('native_audio_SpeechReceiveDTX', 'native_audio_SpeechMedian', 'native_audio_SpeechNoiseBits', 'native_audio_SpeechNoiseCode', 'native_audio_SpeechBackground', 'native_audio_SpeechHistory', 'native_audio_SpeechEnergy40', 'native_audio_SpeechMatchGain', 'native_gui_gc_RasterEllipse', 'native_gui_gc_DrawEllipse', 'native_gui_gc_RasterEllipseArc', 'native_gui_gc_DrawEllipseArc', 'native_gui_gc_RasterFilledEllipseArc', 'native_gui_gc_FillEllipseArc', 'native_gui_text_PreloadGlyphs')),
    (33934208, 33937904, 6, 3, '752fd5b7906e8226e995c562e5f57bd6271c44bd83808da87625845b9c8268a2', ('native_gui_internal_CopyExposed', 'native_gui_internal_ExpandMonoBitmap', 'native_gui_internal_Expand16CBitmap', 'native_gui_internal_Expand256CBitmap', 'native_gui_internal_CompileRGBBitmap', 'native_gui_internal_ReplaceBitmapColor', 'native_gui_internal_DrawHVDotLine', 'native_gui_internal_Expand4CBitmap', 'native_gui_internal_ShowScrollBar', 'native_gui_packed2_ReadField', 'native_gui_packed2_PutStream', 'native_gui_packed2_GetStream')),
    (33938332, 33939772, 4, 1, 'ee2ad5547fd36c5ac4d1138625e9cca25eb73037328c959bddad2b207645d411', ('native_input_CaptureRawTouch', 'native_settings_CalibrationProc', 'native_settings_BuildCalibration', 'native_settings_RunCalibration')),
    (33942576, 33943974, 8, 2, 'de0eb2c8a4eca90386c688ed8866709a8834d51daa2fa6a1b670ea00212f40db', ('native_lcd_EarlyDelay', 'native_lcd_EnableController', 'native_lcd_DisableController', 'native_lcd_ClearBothPages', 'native_lcd_StartController', 'native_lcd_ConfigureController', 'native_lcd_ControllerDelay', 'native_lcd_WriteStartupByte', 'native_console_Read', 'native_console_ConfigureUART', 'native_console_PutChar', 'native_input_EnableKeyWake', 'native_timer_Start40178', 'native_timer_Stop40178', 'native_timer_Setup40178', 'native_input_SelectTouchPins', 'native_input_TouchSettle', 'native_power_AdcDelay')),
    (33959494, 33961756, 11, 19, '6c75841c460f25174e53da42c115b1e9fafe986637c427899cf15de7b1853328', ('native_input_DrawDiagnosticText', 'native_input_FormatHex', 'native_input_DrawHex', 'native_input_DrawDecimal', 'native_lcd_WriteConfig', 'native_input_CopyGlyph16', 'native_input_DrawSizedGlyph', 'native_diagnostic_WindowProc', 'native_diagnostic_Build', 'native_diagnostic_BuildFull', 'native_diagnostic_RunFull', 'native_diagnostic_RotateProc', 'native_diagnostic_BuildRotate', 'native_diagnostic_RunRotate', 'native_diagnostic_HeapProc', 'native_diagnostic_BuildHeap')),
    (33976076, 33978390, 11, 13, '981938324387f14c96deb237d0e48cefb949ba0ae26bfccc2a39330ca187b2d9', ('native_diagnostic_SplitItems', 'native_diagnostic_CreateList', 'native_diagnostic_PopulateList', 'native_diagnostic_AddLabels', 'native_system_CreateDirectoryPath', 'native_gui_gc_ClipBox', 'native_gui_gc_ClipHLine', 'native_gui_gc_ClipVLine')),
)
REGIONS+=((33647062, 33649442, 11, 10, '355241779bcb8e5829655e1eba5c287b7920e80ec723303a761a93b2be0c3483', ('native_audio_SpeechSynthesizeDTX',)), (33698884, 33700770, 2, 1, '7ca8b1520db8c45d76e27ca0ef828e2589bbf6bf2b749bec84d46432b4b69cc3', ('native_dictionary_PaintDictView',)), (33792068, 33793186, 1, 1, 'e9c0f83a50a3723ffbcee43a5ae3670ee25d6bb7bfe797d4c6617c40b733d918', ('native_dictionary_CollectWildcardRows',)))
SUBSYSTEM_RANGES=((103, 105), (126, 127), (202, 203))+((308, 309), (310, 311), (312, 313), (320, 321), (336, 340), (349, 354))
ORIGIN=REGIONS[EARLY[0]][0]

STORAGE_AUX=('native_fs_ScanWideLowBytes', 'native_fs_Nand0CountZeroBits', 'native_fs_Nand1CountZeroBits', 'native_fs_DecodeClockSeconds', 'native_fs_ClearSpareByte2', 'native_usb_ReadVolumeSeen')
DICTIONARY=('native_dictionary_DecodeSymbol', 'native_dictionary_ReadSetting', 'native_dictionary_HasPronunciation', 'native_dictionary_SearchSource', 'native_dictionary_ReadSourceHeading', 'native_dictionary_ReadSourceDetail', 'native_dictionary_ActiveSubsource', 'native_dictionary_SourceLanguage', 'native_dictionary_SwapSourceHalves', 'native_dictionary_FillRowMarker', 'native_dictionary_CreateSongFont', 'native_dictionary_MeasureBytes')

import fs_core_map as fs_core
import fs_core_check
FS_CORE=len(REGIONS)
assert FS_CORE==17 and ORDER==(0,1,2,5,3,4,6,7)
REGIONS+=((fs_core.START,fs_core.STOP,len(fs_core.ENTRIES),len(fs_core.INCOMING),fs_core.ORIGINAL,fs_core.PROVIDERS),)
ORDER=ORDER[:5]+(FS_CORE,)+ORDER[5:]

import storage_map,storage_check
STORAGE=tuple(range(len(REGIONS),len(REGIONS)+len(storage_map.REGIONS)))
assert ORDER[-3:]==(4,6,7)
REGIONS+=storage_map.REGIONS
import fs_physical_placement as physical
PHYSICAL=len(REGIONS)
assert PHYSICAL==22
REGIONS+=((physical.START,physical.STOP,7,4,physical.BODY,tuple(n for a,z,n,k in physical.PROVIDERS)),)
import fs_family0_placement as family0
FAMILY0=len(REGIONS)
assert FAMILY0==23
REGIONS+=((family0.START,family0.STOP,13,10,family0.BODY,tuple(n for a,z,n,k in family0.PROVIDERS[1:])),)
import usb_request_placement as requests
USB_REQUESTS=len(REGIONS)
assert USB_REQUESTS==24
REGIONS+=((requests.START,requests.STOP,54,19,requests.BODY,tuple(n for a,z,n,k in requests.PROVIDERS)),)
ORDER=ORDER[:-2]+(PHYSICAL,FAMILY0)+STORAGE+(USB_REQUESTS,)+ORDER[-2:]
assert all(REGIONS[a][1]<=REGIONS[b][0]for a,b in zip(ORDER,ORDER[1:]))

def filename(i):
    if i==USB_REQUESTS:return 'C-usb-requests.bin'
    if i==FAMILY0:return 'C-fs-family0.bin'
    if i==PHYSICAL:return 'C-fs-physical.bin'
    if i in STORAGE:return f'C-storage-{i}.bin'
    if i==FS_CORE:return 'C-fs-cache.bin'
    if i in EARLY:return f'C-early-{i}.bin'
    if i>=5:return ('C-pen.bin','C-registers.bin','C-stream.bin')[i-5]
    return f'C-player-{i}.bin' if i<PLAYER_REGIONS else f'C-fs-{i-PLAYER_REGIONS}.bin'

MATH={3: ('native_runtime_Pow', 'native_runtime_PowIntegerPart', 'native_runtime_PowMantissa'), 4: ('native_runtime_Sqrt', 'native_runtime_Exp', 'native_runtime_Floor', 'native_runtime_Frexp', 'native_runtime_Ldexp', 'native_runtime_Log')}

MATH[4]+=('native_audio_SpeechResetEnergy', 'native_audio_SpeechResetDTX', 'native_audio_SpeechResetState')
GRAPHICS=('native_gui_SetTextCharacterExtra', 'native_gui_bitmap_OutputAligned', 'native_gui_text_GlyphScratch', 'native_gui_text_FillPixels', 'native_gui_text_ExpandMask', 'native_gui_text_FastGlyph', 'native_gui_bitmap_OrPixel', 'native_gui_SetWindowElementRGB', 'native_gui_SetWindowElementPixel', 'native_gui_GetDlgItemClassName', 'native_gui_desk_InvalidateVisible', 'native_gui_desk_EnableTimers', 'native_gui_desk_DisableTimers', 'native_gui_internal_LastSibling', 'native_gui_internal_FindPaintTree', 'native_gui_internal_ReadClock', 'native_gui_PutClientImage', 'native_pen_ClearWord5fb4', 'native_pen_RecognizeLimited')

# Additional complete C providers fit in the previously checked intervals.
# Both layouts still have their own start offsets and per-range ASSERT.
EXTRA_PROVIDERS=('native_gui_internal_PollMessage', 'native_gui_menu_MouseDown', 'native_gui_multiedit_SetColumnsFromX', 'native_gui_menu_PaintSelected', 'native_gui_multiedit_SetText', 'native_input_ComputeCalibration', 'native_uart_demo_WindowProc', 'native_gui_menu_PaintItem', 'native_gui_menu_BarRect', 'native_uart_demo_Send', 'native_input_DrawTouchMarker', 'native_gui_messagebox_Translate', 'native_gui_menu_ClearHilite', 'native_gui_menu_PaintPopup', 'native_gui_multiedit_MeasureLine', 'native_uart_demo_Build', 'native_uart_demo_Sent')
def names(index):
    if index in (PHYSICAL,FAMILY0,USB_REQUESTS) or index in STORAGE:return list(REGIONS[index][-1])
    if index==FS_CORE:return list(fs_core.PROVIDERS)
    return original_names(index)+[EXTRA_PROVIDERS[index]]

def original_names(index):
    if index==7:return list(REGIONS[index][-1])+['native_audio_SpeechDecodeCore']
    if index>=5:return list(REGIONS[index][-1])+(list(DICTIONARY)if index==9 else list(STORAGE_AUX)if index==8 else [])
    if index>=PLAYER_REGIONS:return list(REGIONS[index][-1]+MATH[index])
    return ['native_mp3_'+n for n in REGIONS[index][-1]]+(list(GRAPHICS)if index==0 else [])

def owner(address):
    return next((i for i,(a,z,*_)in enumerate(REGIONS) if a<=address<z),None)

def rule(index,address):
    a,z=REGIONS[index][:2]
    assert address in (0x2396000,0x2397000)
    start=((a+3)&~3)+(16 if address==0x2396000 else 80)
    # 4,564 bytes of C in a 4,626-byte interval. Keep the two bases
    # distinct, preserve alignment and leave 44 / 12 zero bytes at the end.
    # A further four-byte displacement prevents EraseBlock from
    # retaining its factory address 0x208217a in the first layout.
    # Avoid all 54 original entry points, including in the secondary layout.
    if index==USB_REQUESTS:start=0x2085c74 if address==0x2396000 else 0x2085cb4
    if index==FAMILY0:start=0x20820b8 if address==0x2396000 else 0x20820f8
    if index==PHYSICAL:start=0x2080ba0 if address==0x2396000 else 0x2080bc0
    lines=[f' . = {start:#x};']
    for n in names(index):
        lines.append(f' .c_{n} : {{ *(.c_{n}) }}')
        lines.append(f' ASSERT(SIZEOF(.c_{n}) > 0, "missing {n}")')
    lines.extend([f' ASSERT(. <= {z:#x}, "media region {index} overflow")',f' . = {z:#x};'])
    return '\n'.join(lines)+'\n'

def split_native(text):
    assert text.count('.section .recovered_0387,"ax",@progbits')==1
    for i,(a,z,*_) in enumerate(REGIONS):
        if i>=PLAYER_REGIONS:break
        def at(pc):
            result,=re.finditer(r'^ [^\n]+ ; '+format(pc,'08x')+r' ',text,re.M)
            return result.start()
        left,right=at(a),at(z)
        assert left<right and '.section ' not in text[left:right]
        assert text[:left].splitlines()[-1].strip().startswith('ret ;')
        assert text[:right].splitlines()[-1].strip().startswith('ret ;')
        text=text[:left]+f'.section .recovered_player_tail_{i},"ax",@progbits\n'+text[right:]
    return text

def insert(layout,address):
    anchor=' .recovered_0387 : { *(.recovered_0387) }'
    assert layout.count(anchor)==1
    lines=[anchor]
    for i,(a,z,*_)in enumerate(REGIONS):
        if i>=PLAYER_REGIONS:break
        lines.append(f' ASSERT(. == {a:#x}, "player section would cut native input")')
        lines.append(rule(i,address))
        lines.append(f' .recovered_player_tail_{i} : {{ *(.recovered_player_tail_{i}) }}')
    layout=layout.replace(anchor,'\n'.join(lines))
    anchor=' .recovered_0403 : { *(.recovered_0403) }'
    assert layout.count(anchor)==1
    replacement=rule(PLAYER_REGIONS,address)+rule(FS_CORE,address)
    replacement+='\n ASSERT(. == 0x207defe, "FS table code overrun")\n'
    replacement+=rule(PLAYER_REGIONS+1,address)+' .fs_tail : { *(.fs_tail) }'
    layout=layout.replace(anchor,replacement)
    for i,start,stop in [(5,388,393),(6,495,504),(7,510,514),(PHYSICAL,406,409),(FAMILY0,412,414)]+[(i,*bounds)for i,bounds in zip(EARLY+STORAGE,SUBSYSTEM_RANGES+storage_map.SEGMENTS)]+[(USB_REQUESTS,446,466)]:
        a,z=REGIONS[i][:2]
        names=['.recovered_%04d'%k for k in range(start,stop)]
        if i==5:
            names.insert(0,'.recovered_player_tail_2')
            first=' .recovered_player_tail_2 : { *(.recovered_player_tail_2) }'
        else:first=f' ASSERT(. == {a:#x}, "module address mismatch")'
        last=f' ASSERT(. == {z:#x}, "module address mismatch")'
        assert layout.count(first)==layout.count(last)==1
        l,r=layout.index(first),layout.index(last)
        assert l<r and all(layout[l:r].count(name)==2 for name in names)
        assert layout[l:r].count('.recovered_')==2*len(names)
        layout=layout[:l]+f' ASSERT(. == {a:#x}, "replacement start")\n'+rule(i,address)+layout[r:]
        mark=' /DISCARD/ : {'
        assert layout.count(mark)==1
        layout=layout.replace(mark,mark+' *('+' '.join(names)+')')
    return layout

def split_fs(text):
    anchor='.section .recovered_0403,"ax",@progbits\n'
    assert text.count(anchor)==1
    i=text.index(anchor)+len(anchor)
    j=text.index('.globl native_fs_flush_cache\n',i)
    assert ' ; 0207aed0 ' in text[i:].splitlines()[0] and ' ; 0207cfc4 ' in text[i:j].splitlines()[-1]
    assert text[i:j].splitlines()[-1].strip().startswith('ret ;')
    k,=re.finditer(r'^ [^\n]+ ; 0207defe ',text,re.M)
    l,=re.finditer(r'^ [^\n]+ ; 0207ffca ',text,re.M)
    x,y=k.start(),l.start()
    assert i<j<x<y and text[:x].splitlines()[-1].strip().startswith('ret ;')
    assert text[:y].splitlines()[-1].strip().startswith('ret ;')
    for chunk in (text[i:j],text[x:y]):
        assert '.section'not in chunk and '.globl'not in chunk and ':'not in chunk
    return fs_core_check.cut(text,i,j,x,y)

def seal(flat,base,records):
    blobs=[]
    for i,(a,z,*_)in enumerate(REGIONS):
        chunk=flat[a-base:z-base]
        assert len(chunk)==z-a and any(chunk)
        blobs.append(dict(start=hex(a),end_exclusive=hex(z),sha256=hashlib.sha256(chunk).hexdigest(),providers=names(i)))
    for name,at in records.items():
        i=owner(int(at,16))
        if i is not None:assert name in names(i)
    for i in range(len(REGIONS)):
        for name in names(i):assert owner(int(records[name],16))==i
    return blobs

def record(site,target,destinations,incoming):
    if owner(site)==FS_CORE and target is not None and owner(target)==PHYSICAL:
        assert (site,target)in physical.CACHE
        return
    if owner(site)==FS_CORE and target is not None and owner(target) in STORAGE:
        # These locations already hold compiled cache functions. Verify each
        # old instruction and the actual C call in storage_check instead.
        assert (site,target) in {(pc,dst)for pc,dst,_,_ in storage_map.CACHE_CALLS}
        return
    if owner(site) is not None:
        # Include retired outgoing sites only in the original-section audit.
        if owner(site)!=FS_CORE or target is None or owner(target)==FS_CORE:return
    slot=owner(target) if target is not None else None
    if slot is not None:
        if target not in destinations:raise ValueError(f'private player transfer {site:#x} -> {target:#x}')
        incoming[slot].append(dict(site=hex(site),old=hex(target),new=hex(destinations[target])))

def verify(spec,body,base,legacy,edges,patches,regions):
    targets={p['address']:p['new_target']for p in patches}
    for i,(a,z,count,n,digest,_) in enumerate(REGIONS):
        assert hashlib.sha256(body[a-base:z-base]).hexdigest()==digest
        cursor=a;covered=[]
        for r in spec['functions']:
            first,end=int(r['start'],16),int(r['end'],16)
            if end<=a or first>=z:continue
            assert first==cursor and first<end and not r.get('cpu_boundary')
            covered.append(r['name']);cursor=end
        assert len(covered)==count and cursor==z
        if i in (3,4):assert covered==list(REGIONS[i][-1]) and not set(covered).intersection(MATH[i])
        for key in ('bindings','imports'):
            assert not any(a<=int(v,16)<z for v in spec[key].values()if v.startswith('0x'))
        assert not any(a<=int(r['address'],16)<z for r in legacy)
        assert len({r['site']for r in edges[i]})==len(edges[i])==n
        for edge in edges[i]:assert targets[edge['site']]==edge['new']
        regions[i].update(superseded=covered,incoming=edges[i],original_sha256=digest)
    pairs=[];physical_words=[];family0_words=[];request_words=[]
    # Even byte-unaligned constants in data outside the code window are checked.
    for match in re.finditer(rb'(?=([\x00-\xff]{2}[\x01-\x08]\x02))',body):
        word=int.from_bytes(match[1],'little')
        if owner(word)==USB_REQUESTS:
            request_words.append((base+match.start(),word))
            continue
        if owner(word)==FAMILY0:
            family0_words.append((base+match.start(),word))
            continue
        if owner(word)==PHYSICAL:
            physical_words.append((base+match.start(),word))
            continue
        if 0xe54<=match.start()<0x99016:
            word=int.from_bytes(match[1],'little')
            assert owner(word) not in (5,6,7)+EARLY
            if owner(word) in STORAGE:pairs.append((base+match.start(),word))
            continue
        word=int.from_bytes(match[1],'little')
        if owner(word)==FS_CORE:
            assert (base+match.start(),word)in fs_core.API
        else:assert owner(word) is None
    requests.check_words(body,base,request_words)
    family0.check_words(body,base,family0_words)
    physical.check_words(body,base,physical_words)
    assert tuple(pairs)==storage_map.OPCODE_PAIRS

def compare(out,regions,base,rebuilt,expected):
    for i,(a,z,*_)in enumerate(REGIONS):
        data=(out/'C'/filename(i)).read_bytes()
        assert len(data)==z-a and hashlib.sha256(data).hexdigest()==regions[i]['sha256']
        assert rebuilt[a-base:z-base]==data
        expected[a-base:z-base]=data
