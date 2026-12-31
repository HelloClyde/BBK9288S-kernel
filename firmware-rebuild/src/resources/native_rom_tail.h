/* SPDX-License-Identifier: Apache-2.0
 * Read-only 9288S data between the final return delay slot and rodata.
 * Inputs live in the pinned local KNL. This header contains no resources.
 * Do not treat the retired dispatch words as registered callbacks.
 */
#ifndef NATIVE_ROM_TAIL_H
#define NATIVE_ROM_TAIL_H
#include "time_settings_rtc_types.h"
#include <stddef.h>

struct RomClockDisplay {
    unsigned short prefix;
    unsigned short month_lengths[2][13];
    time_settings_rtc_time reset_time;
    time_settings_rtc_date reset_date;
    unsigned short date_pad;
    unsigned char rtc_signature[4];
    unsigned char mono_masks[8];
    unsigned char expand_nibble[16];
    char decimal_format[4];
    unsigned char clear_pixel[4];
};
struct RomTouchPoint { unsigned short x,y; };
struct RomInputResources {
    char event_error[16];
    unsigned char keys[59],gap_914b[57];
    unsigned char modified[59],pad_91bf;
    unsigned char extended[41],pad_91e9[3];
    unsigned char extended_modified[41];
    /* 0x2099215..0x209925c remains opaque. Its tail is nonzero. */
    unsigned char unclassified[71];
    unsigned char marker[25][7],marker_pad;
    struct RomTouchPoint points[3];
    unsigned char tap_prompt[8],cross_prompt[16];
    char button_class[8];
};
struct RomImageHeader {
    unsigned short word0,word2;
    unsigned char byte4,bits_per_pixel;
    unsigned short word6,width,height;
    unsigned data_bytes;
};
struct RomEditResources {
    char combo_class[12],combo_error[36],child_edit[8],initial_text[4];
    char child_listbox[8],edit_class[8],single_line_class[8];
    char allocation_error[24],caret_error[28];
    struct RomImageHeader small_header;
    unsigned char small_icons[32][4];
    struct RomImageHeader large_header;
    unsigned char large_icons[64][8];
    char listbox_class[8];
};
struct RomMultiEditNames {
    char short_class[8],long_class[8];
    unsigned char single_byte_probe[4],double_byte_probe[4];
};
struct RomProgressNames {
    char progress_class[16],create_error[40],static_class[8];
};
struct RomTreeNames { char toolbar_class[8],treeview_class[12]; };
struct RomRGB { unsigned char red,green,blue; };
struct RomBitmapMessages {
    struct RomRGB palette[16];
    char format[4],invalid_destination[24];
    char expand_mono[36],expand_16[36],expand_256[36];
    char compile_rgb[36],replace_color[40],draw_dotted[36];
};
struct RomDrawingResources {
    struct RomBitmapMessages public_draw,internal_draw;
    /* Samples 49..90 continue at the existing .native_rodata_head. */
    double sine_0_through_48[49];
};
struct OldColorBranches { unsigned map_color[32]; };
struct OldButtonBranches {
    unsigned frame[12],check[8],pressed[12],focus[12];
};
struct OldListBranches { unsigned listbox[11]; };
struct OldPixelBranches { unsigned unmap_pixel[32],box_size[32]; };
#define ROM_AT(type,member,offset) \
    _Static_assert(offsetof(struct type,member)==(offset),#type "." #member)
#define ROM_DATA(type,name,size) \
    _Static_assert(sizeof(struct type)==(size),#type " extent"); \
    extern const struct type name
ROM_DATA(RomClockDisplay,native_rom_clock_display,106);
ROM_AT(RomClockDisplay,month_lengths,2);
ROM_AT(RomClockDisplay,reset_time,54);
ROM_AT(RomClockDisplay,reset_date,62);
ROM_AT(RomClockDisplay,rtc_signature,70);
ROM_AT(RomClockDisplay,mono_masks,74);
ROM_AT(RomClockDisplay,expand_nibble,82);
ROM_AT(RomClockDisplay,decimal_format,98);
ROM_AT(RomClockDisplay,clear_pixel,102);
ROM_DATA(RomInputResources,native_rom_input_resources,568);
ROM_AT(RomInputResources,keys,16);
ROM_AT(RomInputResources,modified,132);
ROM_AT(RomInputResources,extended,192);
ROM_AT(RomInputResources,extended_modified,236);
ROM_AT(RomInputResources,marker,348);
ROM_AT(RomInputResources,points,524);
ROM_AT(RomInputResources,tap_prompt,536);
ROM_AT(RomInputResources,cross_prompt,544);
ROM_AT(RomInputResources,button_class,560);
ROM_DATA(RomEditResources,native_rom_edit_resources,816);
ROM_AT(RomImageHeader,width,8);
ROM_AT(RomImageHeader,height,10);
ROM_AT(RomImageHeader,data_bytes,12);
ROM_AT(RomEditResources,small_header,136);
ROM_AT(RomEditResources,large_header,280);
ROM_AT(RomEditResources,listbox_class,808);
ROM_DATA(RomMultiEditNames,native_rom_multiedit_names,24);
ROM_AT(RomMultiEditNames,single_byte_probe,16);
ROM_DATA(RomProgressNames,native_rom_progress_names,64);
ROM_AT(RomProgressNames,static_class,56);
ROM_DATA(RomTreeNames,native_rom_tree_names,20);
ROM_DATA(RomDrawingResources,native_rom_drawing_resources,984);
ROM_AT(RomDrawingResources,internal_draw,296);
ROM_AT(RomDrawingResources,sine_0_through_48,592);
ROM_AT(RomBitmapMessages,format,48);
ROM_AT(RomBitmapMessages,draw_dotted,260);
ROM_DATA(OldColorBranches,native_old_map_color,128);
ROM_DATA(OldButtonBranches,native_old_button_draw,176);
ROM_DATA(OldListBranches,native_old_listbox,44);
ROM_DATA(OldPixelBranches,native_old_pixel_paths,256);
#undef ROM_DATA
#undef ROM_AT
#endif
