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
/* The first twenty bytes of each TextCharsetOps are data. The following
 * seven callback slots come from the separately relocated boot tables. */
struct Charset {
    int nr_chars, bytes_per_char, bytes_maxlen_char;
    const signed char *name;
    signed char def_char[4];
};
FIELD(Charset,name,12);
FIELD(Charset,def_char,16);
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
    .iso={256,1,1,(const signed char *)BBK_SYSTEM_NAME(iso8859),{32}}
};
RECORD(gb2312,Charset,20)={8836,2,2,(const signed char *)BBK_SYSTEM_NAME(gb2312),{(signed char)0xa1,(signed char)0xa1}};
RECORD(gbk,Charset,20)={21008,2,2,(const signed char *)BBK_SYSTEM_NAME(gbk),{(signed char)0xb0,(signed char)0xa1}};

/* GB2312 is present in RAM, but FindCharset only sees ISO and GBK.
 * The next four words are the font lists and their counts. */
struct CharsetList {
    struct T_GUI_CharsetOps *active[2];
    struct T_GUI_DevFont *sbc_head,*mbc_head;
    int sbc_count,mbc_count;
};
FIELD(CharsetList,sbc_head,8);
FIELD(CharsetList,mbc_head,12);
FIELD(CharsetList,sbc_count,16);
FIELD(CharsetList,mbc_count,20);
enum { CHARSET_ISO = 0x208 + __builtin_offsetof(struct GraphicsDefaults,iso),
       CHARSET_BYTES = sizeof(struct Charset) + 7 * sizeof(void (*)(void)),
       CHARSET_GBK = CHARSET_ISO + 2 * CHARSET_BYTES };
_Static_assert(CHARSET_ISO==0x394 && CHARSET_GBK==0x3f4,"charset RAM offsets");
RECORD(charsets,CharsetList,24)={.active={
    (struct T_GUI_CharsetOps *)(BBK_INITIAL_RAM + CHARSET_ISO),
    (struct T_GUI_CharsetOps *)(BBK_INITIAL_RAM + CHARSET_GBK)}};

#include "native_gui_locale.h"
#include "native_font_file_slot.h"
/* The raw font table starts in the preceding callback fragment. Six
 * optional methods are null. Three file-backed bitmaps start unloaded.
 * The active locale points at one of the two 21-entry label tables. */
struct Fonts {
    void (*raw_optional[6])(void);
    addr32 raw_records;
    struct T_GUI_DevFont *dev_records;
    struct u_FAT_FILE *font_file;
    const unsigned char *bitmap[15];
    const signed char *font_names[15];
    NativeGuiLabel english[NATIVE_GUI_LABEL_SLOTS];
    NativeGuiLabel gb[NATIVE_GUI_LABEL_SLOTS];
};
FIELD(Fonts,raw_records,24);
FIELD(Fonts,dev_records,28);
FIELD(Fonts,font_file,32);
FIELD(Fonts,bitmap,36);
FIELD(Fonts,font_names,96);
FIELD(Fonts,english,156);
FIELD(Fonts,gb,240);
#define START_LABEL(key) ((NativeGuiLabel)BBK_DIALOG_TEXT(key))
#define START_FONT(key) ((const signed char *)BBK_FONT_NAME(key))
#define START_BITMAP(key) ((const unsigned char *)BBK_RAW_FONT(key))
RECORD(fonts,Fonts,324)={
    .bitmap={
        START_BITMAP(narrow_8x16), START_BITMAP(narrow_12x24), START_BITMAP(narrow_6x12),
        START_BITMAP(alternate_8x16), START_BITMAP(alternate_12x24), START_BITMAP(alternate_6x12),
        START_BITMAP(alternate_8x16), START_BITMAP(alternate_12x24), START_BITMAP(alternate_6x12),
        START_BITMAP(alternate_8x16), START_BITMAP(alternate_12x24), START_BITMAP(alternate_6x12)},
    .font_names={
        START_FONT(regular8), START_FONT(regular12), START_FONT(regular6),
        START_FONT(b8), START_FONT(b12), START_FONT(b6),
        START_FONT(i8), START_FONT(i12), START_FONT(i6),
        START_FONT(ib8), START_FONT(ib12), START_FONT(ib6),
        START_FONT(gbk16), START_FONT(gbk24), START_FONT(gbk12)},
    .english={
        START_LABEL(en_windows), START_LABEL(en_start), START_LABEL(en_refresh),
        START_LABEL(en_close_all), START_LABEL(en_end_session), START_LABEL(en_operations),
        START_LABEL(en_minimize), START_LABEL(en_maximize), START_LABEL(en_restore),
        START_LABEL(en_close), START_LABEL(en_ok), START_LABEL(en_next),
        START_LABEL(en_cancel), START_LABEL(en_previous), START_LABEL(en_yes),
        START_LABEL(en_no), START_LABEL(en_abort), START_LABEL(en_retry),
        START_LABEL(en_ignore), START_LABEL(en_about)},
    .gb={
        START_LABEL(gb_windows), START_LABEL(gb_start), START_LABEL(gb_refresh),
        START_LABEL(gb_close_all), START_LABEL(gb_end_session), START_LABEL(gb_operations),
        START_LABEL(gb_minimize), START_LABEL(gb_maximize), START_LABEL(gb_restore),
        START_LABEL(gb_close), START_LABEL(gb_ok), START_LABEL(gb_next),
        START_LABEL(gb_cancel), START_LABEL(gb_previous), START_LABEL(gb_yes),
        START_LABEL(gb_no), START_LABEL(gb_abort), START_LABEL(gb_retry),
        START_LABEL(gb_ignore), START_LABEL(gb_ignore), START_LABEL(gb_about)}
};
#undef START_BITMAP
#undef START_FONT
#undef START_LABEL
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
#include "native_dictionary_backdrops.h"
#include "native_dictionary_labels_rom.h"
#include "native_file_panel_rom.h"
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
FIELD(DictionaryView,source_names.source_labels,0x7e20-0x68f8);
FIELD(DictionaryView,catalog.source_paths,0x7b70-0x68f8);
FIELD(DictionaryView,dialog,0x7e50-0x68f8);
FIELD(DictionaryView,results,0x7e5c-0x68f8);
FIELD(DictionaryView,voice,0x7e70-0x68f8);
FIELD(DictionaryView,text_window,0x7e80-0x68f8);
FIELD(DictionaryView,download,0x7eb0-0x68f8);
RECORD(dictionary,DictionaryView,0x15fc)={
    /* The last two choices are search and downloads. They have labels
     * and backdrops, but do not occupy a built-in file path slot. */
    .options={.images={
        BBK_DICT_BACKDROP(longman_contemporary),BBK_DICT_BACKDROP(longman_bilingual),
        BBK_DICT_BACKDROP(longman_100k),BBK_DICT_BACKDROP(english_chinese),
        BBK_DICT_BACKDROP(modern_chinese),BBK_DICT_BACKDROP(idiom),
        BBK_DICT_BACKDROP(phrase),BBK_DICT_BACKDROP(new_words),
        BBK_DICT_BACKDROP(chinese_english),BBK_DICT_BACKDROP(classic),
        BBK_DICT_BACKDROP(search),BBK_DICT_BACKDROP(external)},
              .ime=1},.default_label=BOOT_TEXT_0,.rows={.open_result=1},
    .catalog={.captions={
        BBK_DICT_CONFIG_ROM(explanation),BBK_DICT_CONFIG_ROM(evidence),
        BBK_DICT_CONFIG_ROM(examples),BBK_DICT_CONFIG_ROM(phrases),
        BBK_DICT_CONFIG_ROM(antonyms),BBK_DICT_CONFIG_ROM(usage),
        BBK_DICT_CONFIG_ROM(patterns),BBK_DICT_CONFIG_ROM(compounds),
        BBK_DICT_CONFIG_ROM(derivations),BBK_DICT_CONFIG_ROM(synonyms),
        BBK_DICT_CONFIG_ROM(multiple_readings),BBK_DICT_CONFIG_ROM(history),
        BBK_DICT_CONFIG_ROM(saved)},
              .source_paths={
        BBK_DICT_CONFIG_ROM(longman_contemporary_path),BBK_DICT_CONFIG_ROM(longman_bilingual_path),
        BBK_DICT_CONFIG_ROM(longman_100k_path),BBK_DICT_CONFIG_ROM(english_chinese_path),
        BBK_DICT_CONFIG_ROM(modern_chinese_path),BBK_DICT_CONFIG_ROM(idiom_path),
        BBK_DICT_CONFIG_ROM(phrase_path),BBK_DICT_CONFIG_ROM(new_words_path),
        BBK_DICT_CONFIG_ROM(chinese_english_path),BBK_DICT_CONFIG_ROM(classic_path)}},
    .names={.expected={
        BBK_DICT_ERRORS_ROM(longman_contemporary_name),BBK_DICT_ERRORS_ROM(longman_bilingual_name),
        BBK_DICT_ERRORS_ROM(longman_100k_name),BBK_DICT_ERRORS_ROM(english_chinese_name),
        BBK_DICT_ERRORS_ROM(modern_chinese_name),BBK_DICT_ERRORS_ROM(idiom_name),
        BBK_DICT_ERRORS_ROM(phrase_name),BBK_DICT_ERRORS_ROM(new_words_name),
        BBK_DICT_ERRORS_ROM(chinese_english_name),BBK_DICT_ERRORS_ROM(classic_name),
        BBK_DICT_ERRORS_ROM(search_caption),BBK_DICT_ERRORS_ROM(external_caption)}},
    /* The original menu starts with the last label slot. */
    .source_names={.source_labels={
        BBK_DICT_WINDOW_ROM(source_labels[11]),BBK_DICT_WINDOW_ROM(source_labels[10]),
        BBK_DICT_WINDOW_ROM(source_labels[9]),BBK_DICT_WINDOW_ROM(source_labels[8]),
        BBK_DICT_WINDOW_ROM(source_labels[7]),BBK_DICT_WINDOW_ROM(source_labels[6]),
        BBK_DICT_WINDOW_ROM(source_labels[5]),BBK_DICT_WINDOW_ROM(source_labels[4]),
        BBK_DICT_WINDOW_ROM(source_labels[3]),BBK_DICT_WINDOW_ROM(source_labels[2]),
        BBK_DICT_WINDOW_ROM(source_labels[1]),BBK_DICT_WINDOW_ROM(source_labels[0])}},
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
    .diagnostic=80,.scan_names={BBK_FD_IMAGE(icon0),BBK_FD_IMAGE(icon1),BBK_FD_IMAGE(icon2),BBK_FD_IMAGE(icon3)},
    .path_kind=1,.parent_enabled=1,.open=DIALOG(BBK_FD_ROM(empty),3),
    .fields={
        CONTROL(BBK_FD_ROM(sledit),0x48000002,5,4,126,19,100,BBK_FD_ROM(empty)),
        CONTROL(BBK_FD_ROM(sledit),0x48000002,5,158,148,19,101,BBK_FD_ROM(empty)),
        CONTROL(BBK_FD_ROM(listbox),0x48088001,3,27,152,127,103,BBK_FD_ROM(empty))},
    .upper={136,6,154,22},
    .alternatives={
        CONTROL(BBK_FD_ROM(sledit),0x48400000,4,180,128,24,101,BBK_FD_ROM(empty)),
        CONTROL(BBK_FD_ROM(sledit),0x48400000,4,185,114,24,101,BBK_FD_ROM(empty))},
    .lower={131,78,150,121},.other=DIALOG(BBK_FD_ROM(enter_name),4),
    .other_fields={
        CONTROL(BBK_FD_ROM(sledit),0x48400000,5,20,144,22,102,BBK_FD_ROM(empty)),
        CONTROL(BBK_FD_ROM(static_class),0x48000000,5,2,120,18,104,BBK_FD_ROM(name)),
        CONTROL(BBK_FD_ROM(static_class),0x48000000,5,48,120,18,106,BBK_FD_ROM(extension)),
        CONTROL(BBK_FD_ROM(listbox),0x48488000,5,68,144,36,107,BBK_FD_ROM(empty))}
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
/* The boot copy contains fixed ROM addresses, also read directly by EP0.
 * Derive them from the same padded string records as the USB data builder.
 * The controller sends each length byte, not the entire padded field. */
#include "native_fs_usb_rom.h"
enum { BOOT_USB_STRING_ROM = 0x224d8c8u };
#define BOOT_USB_STRING(member) (BOOT_USB_STRING_ROM + __builtin_offsetof(struct NativeUsbStrings,member))
_Static_assert(BOOT_USB_STRING(manufacturer)==BOOT_USB_STRING(language)+4,"language descriptor");
_Static_assert(BOOT_USB_STRING(product)==BOOT_USB_STRING(manufacturer)+20,"manufacturer descriptor");
_Static_assert(BOOT_USB_STRING(revision)==BOOT_USB_STRING(product)+84,"product descriptor");
FIELD(StorageState,read_capacity,0x74);
FIELD(StorageState,playback_counter,0x78);
RECORD(storage,StorageState,128)={
    .end_marker={[1]=0xfff,[4]=0xffff,[6]=0xffff,[14]=0xffff},
    .bad_marker={[1]=0xff7,[4]=0xfff7,[6]=0xfff7,[14]=0xfff7},
    .descriptor={BOOT_USB_STRING(language),BOOT_USB_STRING(manufacturer),
                 BOOT_USB_STRING(product),BOOT_USB_STRING(revision)}
};
#undef BOOT_USB_STRING
