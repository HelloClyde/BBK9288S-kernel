/* SPDX-License-Identifier: Apache-2.0
 * Factory startup state copied from 0225270c to 02380000. The source template
 * stays read-only. Word addresses refer to stable ROM resources or RAM records
 * after the copy. Code pointers occupy separate, relocated input sections.
 * Only the six embedded text fields come from the pinned local image.
 */
#include "native_program_memory.h"
#include "native_gui_font_rom.h"
#include "native_dictionary_configure.h"
typedef unsigned addr32;
typedef unsigned char u8;
typedef unsigned short u16;
#define RECORD(tag,kind,bytes) \
    _Static_assert(sizeof(struct kind)==(bytes),#kind); \
    __attribute__((used,section(".boot_init." #tag),aligned(4))) \
    const struct kind native_boot_init_##tag
#define FIELD(T,m,o) _Static_assert(__builtin_offsetof(struct T,m)==(o),#m)

#include "native_boot_io.h"
RECORD(board,Board,32)={.enabled=1,.width=160,.height=240,.bits=2,.planes=1};
struct InputSlots { addr32 slots[2]; };
#include "native_key_scan_ram.h"
RECORD(input_slots,NativeInputActivity,8)={.contact=0,.key_down=0};
RECORD(pointer,PointerInput,52)={.threshold=16};
struct GraphicsSlot {addr32 reserved;};
RECORD(gal_slot,GraphicsSlot,4)={0};
struct GraphicsContext {unsigned fields[18];};
RECORD(gc,GraphicsContext,72)={0};
RECORD(gc_slots,InputSlots,8)={0};
struct Charset {unsigned count,min_bytes,max_bytes;addr32 name;unsigned fallback;};
struct GraphicsDefaults {
    unsigned gc_state[15],message_box,window_state[9],gray[4],reserved[3];
    int metrics[31];
    addr32 color_names[36];
    struct Charset iso;
};
FIELD(GraphicsDefaults,metrics,0x80);
FIELD(GraphicsDefaults,iso,0x18c);
RECORD(graphics,GraphicsDefaults,416)={
    .gray={128,128,128,128},
    .metrics={50,50,2,2,1,16,16,16,12,8,5,12,12,4,18,4,4,4,4,64,4,4,14,16,2,12,12,12,12,8,18},
    .color_names={
        BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[3]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[1]),BBK_SYSTEM_NAME(colors[0]),
        BBK_SYSTEM_NAME(colors[1]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[1]),BBK_SYSTEM_NAME(colors[3]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[1]),
        BBK_SYSTEM_NAME(colors[3]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[0]),BBK_SYSTEM_NAME(colors[1]),BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[1]),
        BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[2]),BBK_SYSTEM_NAME(colors[5]),
        BBK_SYSTEM_NAME(colors[5]),BBK_SYSTEM_NAME(colors[4]),BBK_SYSTEM_NAME(colors[1]),BBK_SYSTEM_NAME(colors[5])},
    .iso={256,1,1,BBK_SYSTEM_NAME(iso8859),32}
};
RECORD(gb2312,Charset,20)={8836,2,2,BBK_SYSTEM_NAME(gb2312),0xa1a1};
RECORD(gbk,Charset,20)={21008,2,2,BBK_SYSTEM_NAME(gbk),0xa1b0};
struct CharsetList {addr32 entries[6];};
RECORD(charsets,CharsetList,24)={{0x2380394,0x23803f4}};
struct Fonts {
    unsigned raw_state[6],text_state[3];
    addr32 bitmap[4][3],reserved[3],font_names[20],menu[5],buttons[10],unused,messages[21];
};
RECORD(fonts,Fonts,324)={
    .bitmap={{BBK_RAW_FONT(narrow_8x16),BBK_RAW_FONT(narrow_12x24),BBK_RAW_FONT(narrow_6x12)},{BBK_RAW_FONT(alternate_8x16),BBK_RAW_FONT(alternate_12x24),BBK_RAW_FONT(alternate_6x12)},
             {BBK_RAW_FONT(alternate_8x16),BBK_RAW_FONT(alternate_12x24),BBK_RAW_FONT(alternate_6x12)},{BBK_RAW_FONT(alternate_8x16),BBK_RAW_FONT(alternate_12x24),BBK_RAW_FONT(alternate_6x12)}},
    .font_names={BBK_FONT_NAME(regular8),BBK_FONT_NAME(regular12),BBK_FONT_NAME(regular6),BBK_FONT_NAME(b8),BBK_FONT_NAME(b12),BBK_FONT_NAME(b6),
        BBK_FONT_NAME(i8),BBK_FONT_NAME(i12),BBK_FONT_NAME(i6),BBK_FONT_NAME(ib8),BBK_FONT_NAME(ib12),BBK_FONT_NAME(ib6),BBK_FONT_NAME(gbk16),
        BBK_FONT_NAME(gbk24),BBK_FONT_NAME(gbk12),BBK_DIALOG_TEXT(en_windows),BBK_DIALOG_TEXT(en_start),BBK_DIALOG_TEXT(en_refresh),BBK_DIALOG_TEXT(en_close_all),BBK_DIALOG_TEXT(en_end_session)},
    .menu={BBK_DIALOG_TEXT(en_operations),BBK_DIALOG_TEXT(en_minimize),BBK_DIALOG_TEXT(en_maximize),BBK_DIALOG_TEXT(en_restore),BBK_DIALOG_TEXT(en_close)},
    .buttons={BBK_DIALOG_TEXT(en_ok),BBK_DIALOG_TEXT(en_next),BBK_DIALOG_TEXT(en_cancel),BBK_DIALOG_TEXT(en_previous),BBK_DIALOG_TEXT(en_yes),BBK_DIALOG_TEXT(en_no),
        BBK_DIALOG_TEXT(en_abort),BBK_DIALOG_TEXT(en_retry),BBK_DIALOG_TEXT(en_ignore),BBK_DIALOG_TEXT(en_about)},
    .messages={BBK_DIALOG_TEXT(gb_windows),BBK_DIALOG_TEXT(gb_start),BBK_DIALOG_TEXT(gb_refresh),BBK_DIALOG_TEXT(gb_close_all),BBK_DIALOG_TEXT(gb_end_session),
        BBK_DIALOG_TEXT(gb_operations),BBK_DIALOG_TEXT(gb_minimize),BBK_DIALOG_TEXT(gb_maximize),BBK_DIALOG_TEXT(gb_restore),BBK_DIALOG_TEXT(gb_close),BBK_DIALOG_TEXT(gb_ok),BBK_DIALOG_TEXT(gb_next),
        BBK_DIALOG_TEXT(gb_cancel),BBK_DIALOG_TEXT(gb_previous),BBK_DIALOG_TEXT(gb_yes),BBK_DIALOG_TEXT(gb_no),BBK_DIALOG_TEXT(gb_abort),BBK_DIALOG_TEXT(gb_retry),BBK_DIALOG_TEXT(gb_ignore),BBK_DIALOG_TEXT(gb_ignore),BBK_DIALOG_TEXT(gb_about)}
};
/* DrawIcon consumes the AND plane first, then the XOR plane. The
 * first 256 bytes of each 16x16 record are the mask, the second 256
 * bytes are the expanded pixels. Use the consumer's four-word type. */
#include "native_gui_stock_images.h"
struct Vbf {
    unsigned state[6];
    addr32 font;
    NativeIcon bitmaps[GUI_STOCK_ICON_COUNT];
};
#define BITMAP(i) {16,16,(void *)BBK_SMALL_ICON(i,mask),(void *)BBK_SMALL_ICON(i,pixels)}
RECORD(vbf,Vbf,140)={.font=BBK_VBF_FONT(descriptor),.bitmaps={BITMAP(0),BITMAP(1),BITMAP(2),BITMAP(3),BITMAP(4),BITMAP(5),BITMAP(6)}};
#include "native_screen_layout.h"
RECORD(desktop,BbkDesktopStartup,224)={
    .desktop={[0]=255,[5]=0x101,[10]=-1},.input={.previous_x=-1},.ime_setup={0,4,0,0},
    .ime={
        .pen_masks={0x1e7f,0x1e00,3,0x1e03,4,0x1e04,7,0x1e07,
                    120,0x1e78,123,0x1e7b,124,0x1e7c,127,0x1e7f},
        .pen_status=-1
    }
};
#include "native_shell_resources.h"
#include "native_launcher_initial.h"
#include "native_builtin_images.h"
#include "native_launcher_row_layout.h"
_Static_assert(LAUNCH_DICTIONARY_ROWS==12,"dictionary image directory");
RECORD(launcher,BbkLauncherStartup,440)={
    .shell_flag=1,.home_flag=1,.mouse_hook=-1,
    .icon770=BBK_SHELL_IMAGE(symbol_5c88),.battery_image=BBK_SHELL_IMAGE(battery_1),
    .alternate_layout=1,.hook_state=-1,.show_clock=1,.app_ready=1,
    .tip_images={BBK_SHELL_IMAGE(tip_01),BBK_SHELL_IMAGE(tip_02),BBK_SHELL_IMAGE(tip_03),BBK_SHELL_IMAGE(tip_04),BBK_SHELL_IMAGE(tip_05),BBK_SHELL_IMAGE(tip_06),
                 BBK_SHELL_IMAGE(tip_07),BBK_SHELL_IMAGE(tip_08),BBK_SHELL_IMAGE(tip_09),BBK_SHELL_IMAGE(tip_10),BBK_SHELL_IMAGE(tip_11),BBK_SHELL_IMAGE(tip_12),
                 BBK_SHELL_IMAGE(tip_13),BBK_SHELL_IMAGE(tip_14),BBK_SHELL_IMAGE(tip_15),BBK_SHELL_IMAGE(tip_16),BBK_SHELL_IMAGE(tip_17)},
    .initial_scan=1,.tab_pressed=-1,.word810=1,.blink_phase=1,
    .normal_pressed=-1,.alternate_pressed=-1,.clock_dirty=1,.word830=1,
    .music=1,.start_pressed=2,.load_base=BBK_APP_BASE,.tip_pressed=-1,
    .panel_timer_id=6,.word874=-1,.word878=-1,
    .images={
        BBK_BUILTIN_IMAGE(contemporary),BBK_BUILTIN_IMAGE(bilingual),
        BBK_BUILTIN_IMAGE(vocabulary),BBK_BUILTIN_IMAGE(english_chinese),
        BBK_BUILTIN_IMAGE(modern_chinese),BBK_BUILTIN_IMAGE(idioms),
        BBK_BUILTIN_IMAGE(phrases),BBK_BUILTIN_IMAGE(new_words),
        BBK_BUILTIN_IMAGE(chinese_english),BBK_BUILTIN_IMAGE(classical),
        BBK_BUILTIN_IMAGE(search),BBK_BUILTIN_IMAGE(downloads)
    },
    .programs={
        .addresses={
            LAUNCH_BUILTIN(0),LAUNCH_BUILTIN(0),LAUNCH_BUILTIN(0),
            LAUNCH_BUILTIN(0),LAUNCH_BUILTIN(0),LAUNCH_BUILTIN(0),
            LAUNCH_BUILTIN(LAUNCH_MEDIA_FIRST),LAUNCH_BUILTIN(LAUNCH_MEDIA_FIRST),
            LAUNCH_BUILTIN(LAUNCH_MEDIA_FIRST),LAUNCH_BUILTIN(LAUNCH_TOOLS_FIRST)
        },
        .counts={[5]=LAUNCH_DICTIONARY_ROWS,[8]=LAUNCH_MEDIA_ROWS,[9]=LAUNCH_TOOLS_ROWS}
    }
};

/* The ten cache providers are in address order, not provider number order.
 * Each record's table pointers are assigned to the halfword buffers by
 * ConfigureBuiltinN. The initial counters and first-use flags are clear. */
#include "native_dictionary_cache_ram.h"
FIELD(SourceCache,table,80);
FIELD(SourceCache,count,0xff0);
FIELD(SourceCache,initialized,0xff4);
RECORD(source5,SourceCache,4088)={0};
#include "native_dictionary_search_ram.h"
RECORD(popup,NativeDictionaryPopupRam,20484)={0};
#include "native_dictionary_view_ram.h"
#include "native_dictionary_source_ram.h"
#include "native_dictionary_navigation_ram.h"
#include "native_dictionary_catalog_ram.h"
#include "native_dictionary_panel_ram.h"
#include "native_download_display.h"
struct DictionaryView {
    struct NativeDictionarySearchOptionsRam options;
    struct NativeDictionaryConfigurationRam config;
    struct NativeDictionarySourceRam query;
    struct NativeDictionaryViewRam viewer;
    u8 default_label[12],selection[0x6c];
    struct NativeDictionaryLineRam line;
    u8 reserved_7490[4];
    struct NativeDictionaryRowsRam rows;
    struct NativeDictionaryNavigationRam menu;
    struct NativeDictionaryCatalog catalog;
    struct NativeDictionaryMenuRam menu_state;
    struct NativeDictionaryHeaderNames names;
    struct NativeDictionaryNamesRam source_names;
    struct NativeDictionaryDialogRam dialog;
    struct NativeDictionaryResultsRam results;
    struct NativeDictionaryPronunciationRam voice;
    struct NativeDictionaryTextWindowRam text_window;
    struct NativeDownloadDisplay download;
};
FIELD(DictionaryView,options,0);
FIELD(DictionaryView,config,0x6944-0x68f8);
FIELD(DictionaryView,query,0x6b58-0x68f8);
FIELD(DictionaryView,default_label,0x73a0-0x68f8);
FIELD(DictionaryView,viewer,0x6d74-0x68f8);
FIELD(DictionaryView,line,0x7418-0x68f8);
FIELD(DictionaryView,rows,0x7494-0x68f8);
FIELD(DictionaryView,menu,0x74b0-0x68f8);
FIELD(DictionaryView,catalog,0x7b3c-0x68f8);
FIELD(DictionaryView,menu_state,0x7b98-0x68f8);
FIELD(DictionaryView,names,0x7be8-0x68f8);
FIELD(DictionaryView,source_names,0x7c18-0x68f8);
FIELD(DictionaryView,dialog,0x7e50-0x68f8);
FIELD(DictionaryView,results,0x7e5c-0x68f8);
FIELD(DictionaryView,voice,0x7e70-0x68f8);
FIELD(DictionaryView,text_window,0x7e80-0x68f8);
FIELD(DictionaryView,download,0x7eb0-0x68f8);
RECORD(dictionary,DictionaryView,0x15fc)={
    .options={.images={0x21e8fc4,0x21fe1d4,0x21fbc44,0x21f2604,0x21edae4,0x21f4b94,0x21f7124,0x21f0074,
             0x21f96b4,0x2200764,0x21eb554,0x2202cf4},
              .ime=1},.default_label=BOOT_TEXT_0,.rows={.open_result=1},
    .catalog={.captions={0x2205558,0x2205550,0x2205548,0x2205540,0x2205538,0x2205530,0x2205528,
             0x2205520,0x2205518,0x2205510,0x2205508,0x2205500,0x22054f8},
              .source_paths={0x2205654,0x2205638,0x220561c,0x2205604,0x22055e8,0x22055cc,0x22055b0,0x2205594,0x2205578,0x2205560}},
    .names={.expected={0x220665c,0x2206650,0x2206644,0x220663c,0x2206630,0x2206624,0x2206618,
            0x220660c,0x2206600,0x22065f8,0x22065ec,0x22065e0}},
    .source_names={.source_labels={0x22067ac,0x22067a0,0x2206794,0x2206788,0x220677c,0x2206770,
            0x2206764,0x2206758,0x220674c,0x2206740,0x2206734,0x2206728}},
    .dialog={.rows_per_page=11},.results={.ime=256,.page_size=10},
    .voice={.status=1},.text_window={.face=1,.previous_face=1,.saved_ime=256}
};
RECORD(source6,SourceCache,4088)={0};
RECORD(source8,SourceCache,4088)={0};
RECORD(source0,SourceCache,4088)={0};
#include "native_dictionary_history_ram.h"
RECORD(history,DictHistory,8)={0};
RECORD(source2,SourceCache,4088)={0};
RECORD(source7,SourceCache,4088)={0};
RECORD(source4,SourceCache,4088)={0};
RECORD(source3,SourceCache,4088)={0};
#include "native_mp3_rom.h"
_Static_assert(sizeof(struct DialogTemplate)==48 && sizeof(struct DialogControl)==40,"dialog ABI");
#define DIALOG(title,n) {0x28000000,0,0,0,160,220,title,0,0,n,0,0}
#define CONTROL(cls,style,x,y,w,h,id,title) {cls,style,x,y,w,h,id,title,0,0}
#include "native_file_windows.h"
FIELD(FileWindows,open,0x2c);
FIELD(FileWindows,other,0x144);
RECORD(files,FileWindows,0x218)={
    .diagnostic=80,.scan_names={0x220efac,0x220effc,0x220f04c,0x220f09c},
    .path_kind=1,.parent_enabled=1,.open=DIALOG(0x220fd24,3),
    .fields={
        CONTROL(0x220fd30,0x48000002,5,4,126,19,100,0x220fd24),
        CONTROL(0x220fd30,0x48000002,5,158,148,19,101,0x220fd24),
        CONTROL(0x220fd28,0x48088001,3,27,152,127,103,0x220fd24)},
    .upper={136,6,154,22},
    .alternatives={
        CONTROL(0x220fd30,0x48400000,4,180,128,24,101,0x220fd24),
        CONTROL(0x220fd30,0x48400000,4,185,114,24,101,0x220fd24)},
    .lower={131,78,150,121},.other=DIALOG(0x220fdc8,4),
    .other_fields={
        CONTROL(0x220fd30,0x48400000,5,20,144,22,102,0x220fd24),
        CONTROL(0x220fde4,0x48000000,5,2,120,18,104,0x220fddc),
        CONTROL(0x220fde4,0x48000000,5,48,120,18,106,0x220fdd4),
        CONTROL(0x220fd28,0x48488000,5,68,144,36,107,0x220fd24)}
};
#include "native_options_ram.h"
#include <native_preferences_rom.h>
#include <native_option_images.h>
FIELD(Options,stage,0x60);
FIELD(Options,slider,0x70);
RECORD(settings,Options,0x94)={
    .bitmap={
        BBK_OPTION_GRAPHIC(backlight),BBK_OPTION_GRAPHIC(brightness),0,
        BBK_OPTION_GRAPHIC(browse),0,BBK_OPTION_GRAPHIC(shutdown),
        BBK_OPTION_GRAPHIC(standby),BBK_OPTION_GRAPHIC(key_tone),
        BBK_OPTION_GRAPHIC(handwriting),BBK_PREF_IMAGE(reminder_panel),0
    },
    .help={
        BBK_PREF_TEXT(help_backlight),BBK_PREF_TEXT(help_brightness),0,
        BBK_PREF_TEXT(help_browse),BBK_PREF_TEXT(help_volume),BBK_PREF_TEXT(help_shutdown),
        BBK_PREF_TEXT(help_standby),BBK_PREF_TEXT(help_key_tone),BBK_PREF_TEXT(help_handwriting),
        BBK_PREF_TEXT(help_reminder),BBK_PREF_TEXT(help_version)
    },
    .mode=1
};
struct AccountWindows {
    struct DialogTemplate fields_dialog;
    struct DialogControl fields[6];
    struct DialogTemplate list_dialog;
    struct DialogControl list;
    struct DialogTemplate two_dialog;
    struct DialogControl buttons[2];
    struct {u8 label[20];addr32 bitmap;} options[4];
    int option_count;
    addr32 menu;
    u8 title[20];
    struct Box bounds;
    unsigned reserved,style,extra;
    unsigned state;
    u8 automatic,suspended,flags[14];
};
FIELD(AccountWindows,options,0x1f8);
FIELD(AccountWindows,automatic,0x294);
RECORD(account,AccountWindows,0x2a4)={
    .fields_dialog=DIALOG(0x221d0b4,6),
    .fields={
        CONTROL(0x221d0e4,0x48000000,4,28,72,24,120,0x221d0d8),
        CONTROL(0x221d0e4,0x48000000,4,60,72,24,121,0x221d0cc),
        CONTROL(0x221d0e4,0x48000000,4,92,72,24,122,0x221d0c0),
        CONTROL(0x221d0b8,0x48400000,76,28,80,24,103,0x221d0b4),
        CONTROL(0x221d0b8,0x48400020,76,60,80,24,104,0x221d0b4),
        CONTROL(0x221d0b8,0x48400020,76,92,80,24,105,0x221d0b4)},
    .list_dialog=DIALOG(0x221d0ec,1),
    .list=CONTROL(0x221d0f8,0x48405001,0,0,160,173,130,0x221d0b4),
    .two_dialog=DIALOG(0x221d0b4,2),
    .buttons={
        CONTROL(0x221d100,0x48000000,27,45,108,24,100,0x221d0b4),
        CONTROL(0x221d100,0x48000020,27,115,108,24,101,0x221d0b4)},
    .options={{BOOT_TEXT_1,0x221ab04},{BOOT_TEXT_2,0x221a2c4},{BOOT_TEXT_3,0x221a8f4},{BOOT_TEXT_4,0x221a4d4}},
    .option_count=4,.menu=0x238f368,.title=BOOT_TEXT_5,.bounds={0,0,159,219},.style=0x28000000
};
/* Both copies of the popup metadata use the packed captions declared by
 * PlayerPanel. The radio rows are ordered in reverse in the ROM bank. */
#define PANEL_COUNT(m) (sizeof(((struct PlayerPanel *)0)->m) / sizeof(((struct PlayerPanel *)0)->m[0]))
#define RADIO(y,w,id,title) CONTROL(MP3_PANEL(button_class),0x48000009+(((y)==20)?0x20000:0),20,y,w,20,id,title)
_Static_assert(PANEL_COUNT(mode_items)+1==PANEL_COUNT(mode_buttons),"mode caption and choices");
_Static_assert(PANEL_COUNT(sound_items)==PANEL_COUNT(sound_buttons),"sound choices");
RECORD(player_windows,PlayerWindows,0x268)={
    .sound={PANEL_COUNT(sound_items),MP3_PANEL(sound_items),75,218,0,0x98800000,8,{0}},
    .mode={PANEL_COUNT(mode_items),MP3_PANEL(mode_items),75,218,0,0x98800000,8,{0}},
    .mode_header=DIALOG(MP3_PANEL(mode_buttons[0]),PANEL_COUNT(mode_items)),
    .modes={
        RADIO(20,80,400,MP3_PANEL(mode_buttons[5])),
        RADIO(40,80,401,MP3_PANEL(mode_buttons[4])),
        RADIO(60,80,402,MP3_PANEL(mode_buttons[3])),
        RADIO(80,80,403,MP3_PANEL(mode_buttons[2])),
        RADIO(100,80,404,MP3_PANEL(mode_buttons[1]))
    },
    .sound_header=DIALOG(MP3_PANEL(sound_title),PANEL_COUNT(sound_items)),
    .equalizers={
        RADIO(20,48,500,MP3_PANEL(sound_buttons[5])),
        RADIO(40,48,501,MP3_PANEL(sound_buttons[4])),
        RADIO(60,48,502,MP3_PANEL(sound_buttons[3])),
        RADIO(80,48,503,MP3_PANEL(sound_buttons[2])),
        RADIO(100,48,504,MP3_PANEL(sound_buttons[1])),
        RADIO(120,64,505,MP3_PANEL(sound_buttons[0]))
    }
};
#undef RADIO
#undef PANEL_COUNT
FIELD(PlayerSkin,image_ids,0x1a4);
FIELD(PlayerSkin,current,0x1e0);
FIELD(PlayerSkin,menu_file,0x1f8);
RECORD(player_skin,PlayerSkin,0x20c)={
    .options={1,1,1,1,1,1,0,0,1,1,1,1},
    .rectangles={{0,0,160,160},{143,1,157,16},{13,19,145,32},{9,36,42,32},
                 {121,36,151,50},{45,34,116,49},{7,52,152,67},{44,68,67,81},
                 {19,68,42,81},{0},{0},{69,68,92,81},{94,68,116,81},{119,68,146,81},
                 {5,99,156,218},{0,86,159,200},{7,16,153,106},{0},{117,220,151,235},
                 {0},{9,220,43,235},{45,220,79,235},{81,220,115,235}},
    .image_ids={10,25,24,18,19,20,21,11,12,15,16,13,14,0,0,0,0,22,23,17,8,9,0,0,0,1,4,5,2,3},
    .current=0x238f67c
};
RECORD(source1,SourceCache,4088)={0};
RECORD(source9,SourceCache,4088)={0};
FIELD(StorageState,logical_map,0x54);
FIELD(StorageState,descriptor,0x64);
FIELD(StorageState,read_capacity,0x74);
FIELD(StorageState,playback_counter,0x78);
RECORD(storage,StorageState,128)={
    .end_marker={[1]=0xfff,[4]=0xffff,[6]=0xffff,[14]=0xffff},
    .bad_marker={[1]=0xff7,[4]=0xfff7,[6]=0xfff7,[14]=0xfff7},
    .descriptor={0x224d8c8,0x224d8cc,0x224d8e0,0x224d934}
};
