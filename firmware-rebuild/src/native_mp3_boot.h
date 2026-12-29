/* SPDX-License-Identifier: Apache-2.0
 * Shared stock startup template and player views. The ROM initializer is
 * copied to RAM before the player uses the fixed addresses below.
 * Skin offsets are relative to the selected layout, not always the default.
 */
#ifndef BBK_NATIVE_MP3_BOOT_H
#define BBK_NATIVE_MP3_BOOT_H
#include "native_dialog_records.h"
struct PlayerMenu {
    int count;
    unsigned entries;
    int x,y;
    unsigned args,style,flags,extra[3];
};
struct PlayerWindows {
    struct PlayerMenu sound,mode;
    struct DialogTemplate mode_header;
    struct DialogControl modes[5];
    struct DialogTemplate sound_header;
    struct DialogControl equalizers[6];
};
struct PlayerSkin {
    unsigned options[13];
    struct Box rectangles[23];
    unsigned short image_ids[30];
    unsigned current;
    unsigned char direction,changed,state,edit_again;
    unsigned config,edit_head;
    unsigned short marquee_offset,unused;
    unsigned reserved,menu_file,menu_sound,menu_mode;
    unsigned char marquee_ticks,marquee_done,tail[6];
};
_Static_assert(sizeof(struct PlayerMenu)==40,"player menu record");
_Static_assert(sizeof(struct PlayerWindows)==0x268,"player window templates");
_Static_assert(sizeof(struct PlayerSkin)==0x20c,"player skin and startup fields");
#define BBK_MP3_SKIN_OFF(member) ((unsigned)__builtin_offsetof(struct PlayerSkin,member))
#define BBK_MP3_WINDOWS_BASE 0x238f414u
#define BBK_MP3_PLAYER_BASE (BBK_MP3_WINDOWS_BASE+(unsigned)sizeof(struct PlayerWindows))
_Static_assert(BBK_MP3_PLAYER_BASE==0x238f67cu,"player skin offset");
_Static_assert(BBK_MP3_PLAYER_BASE+sizeof(struct PlayerSkin)==0x238f888u,"player startup end");
#define BBK_MP3_WINDOW_SOUND_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,sound))
_Static_assert(BBK_MP3_WINDOW_SOUND_ADDR==0x238f414u,"player sound");
#define BBK_MP3_WINDOW_SOUND_X_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,sound.x))
_Static_assert(BBK_MP3_WINDOW_SOUND_X_ADDR==0x238f41cu,"player sound.x");
#define BBK_MP3_WINDOW_SOUND_Y_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,sound.y))
_Static_assert(BBK_MP3_WINDOW_SOUND_Y_ADDR==0x238f420u,"player sound.y");
#define BBK_MP3_WINDOW_SOUND_SELECTED_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,sound.extra[0]))
_Static_assert(BBK_MP3_WINDOW_SOUND_SELECTED_ADDR==0x238f430u,"player sound.extra[0]");
#define BBK_MP3_WINDOW_MODE_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,mode))
_Static_assert(BBK_MP3_WINDOW_MODE_ADDR==0x238f43cu,"player mode");
#define BBK_MP3_WINDOW_MODE_X_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,mode.x))
_Static_assert(BBK_MP3_WINDOW_MODE_X_ADDR==0x238f444u,"player mode.x");
#define BBK_MP3_WINDOW_MODE_Y_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,mode.y))
_Static_assert(BBK_MP3_WINDOW_MODE_Y_ADDR==0x238f448u,"player mode.y");
#define BBK_MP3_WINDOW_MODE_SELECTED_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,mode.extra[0]))
_Static_assert(BBK_MP3_WINDOW_MODE_SELECTED_ADDR==0x238f458u,"player mode.extra[0]");
#define BBK_MP3_WINDOW_MODE_HEADER_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,mode_header))
_Static_assert(BBK_MP3_WINDOW_MODE_HEADER_ADDR==0x238f464u,"player mode_header");
#define BBK_MP3_WINDOW_MODES_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,modes))
_Static_assert(BBK_MP3_WINDOW_MODES_ADDR==0x238f494u,"player modes");
#define BBK_MP3_WINDOW_SOUND_HEADER_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,sound_header))
_Static_assert(BBK_MP3_WINDOW_SOUND_HEADER_ADDR==0x238f55cu,"player sound_header");
#define BBK_MP3_WINDOW_EQUALIZERS_ADDR (BBK_MP3_WINDOWS_BASE+(unsigned)__builtin_offsetof(struct PlayerWindows,equalizers))
_Static_assert(BBK_MP3_WINDOW_EQUALIZERS_ADDR==0x238f58cu,"player equalizers");
#define BBK_MP3_RUNTIME_CURRENT_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(current))
_Static_assert(BBK_MP3_RUNTIME_CURRENT_ADDR==0x238f85cu,"player current");
#define BBK_MP3_RUNTIME_DIRECTION_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(direction))
_Static_assert(BBK_MP3_RUNTIME_DIRECTION_ADDR==0x238f860u,"player direction");
#define BBK_MP3_RUNTIME_CHANGED_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(changed))
_Static_assert(BBK_MP3_RUNTIME_CHANGED_ADDR==0x238f861u,"player changed");
#define BBK_MP3_RUNTIME_STATE_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(state))
_Static_assert(BBK_MP3_RUNTIME_STATE_ADDR==0x238f862u,"player state");
#define BBK_MP3_RUNTIME_EDIT_AGAIN_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(edit_again))
_Static_assert(BBK_MP3_RUNTIME_EDIT_AGAIN_ADDR==0x238f863u,"player edit_again");
#define BBK_MP3_RUNTIME_CONFIG_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(config))
_Static_assert(BBK_MP3_RUNTIME_CONFIG_ADDR==0x238f864u,"player config");
#define BBK_MP3_RUNTIME_EDIT_HEAD_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(edit_head))
_Static_assert(BBK_MP3_RUNTIME_EDIT_HEAD_ADDR==0x238f868u,"player edit_head");
#define BBK_MP3_RUNTIME_MARQUEE_OFFSET_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(marquee_offset))
_Static_assert(BBK_MP3_RUNTIME_MARQUEE_OFFSET_ADDR==0x238f86cu,"player marquee_offset");
#define BBK_MP3_RUNTIME_MENU_FILE_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(menu_file))
_Static_assert(BBK_MP3_RUNTIME_MENU_FILE_ADDR==0x238f874u,"player menu_file");
#define BBK_MP3_RUNTIME_MENU_SOUND_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(menu_sound))
_Static_assert(BBK_MP3_RUNTIME_MENU_SOUND_ADDR==0x238f878u,"player menu_sound");
#define BBK_MP3_RUNTIME_MENU_MODE_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(menu_mode))
_Static_assert(BBK_MP3_RUNTIME_MENU_MODE_ADDR==0x238f87cu,"player menu_mode");
#define BBK_MP3_RUNTIME_MARQUEE_TICKS_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(marquee_ticks))
_Static_assert(BBK_MP3_RUNTIME_MARQUEE_TICKS_ADDR==0x238f880u,"player marquee_ticks");
#define BBK_MP3_RUNTIME_MARQUEE_DONE_ADDR (BBK_MP3_PLAYER_BASE+BBK_MP3_SKIN_OFF(marquee_done))
_Static_assert(BBK_MP3_RUNTIME_MARQUEE_DONE_ADDR==0x238f881u,"player marquee_done");
_Static_assert(BBK_MP3_SKIN_OFF(options[1])==0x4u,"options[1]");
_Static_assert(BBK_MP3_SKIN_OFF(options[2])==0x8u,"options[2]");
_Static_assert(BBK_MP3_SKIN_OFF(options[5])==0x14u,"options[5]");
_Static_assert(BBK_MP3_SKIN_OFF(options[6])==0x18u,"options[6]");
_Static_assert(BBK_MP3_SKIN_OFF(options[7])==0x1cu,"options[7]");
_Static_assert(BBK_MP3_SKIN_OFF(options[8])==0x20u,"options[8]");
_Static_assert(BBK_MP3_SKIN_OFF(options[9])==0x24u,"options[9]");
_Static_assert(BBK_MP3_SKIN_OFF(options[10])==0x28u,"options[10]");
_Static_assert(BBK_MP3_SKIN_OFF(options[11])==0x2cu,"options[11]");
_Static_assert(BBK_MP3_SKIN_OFF(options[12])==0x30u,"options[12]");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[1].left)==0x44u,"rectangles[1].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[2].left)==0x54u,"rectangles[2].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[2].top)==0x58u,"rectangles[2].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[2].right)==0x5cu,"rectangles[2].right");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[2].bottom)==0x60u,"rectangles[2].bottom");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[5].left)==0x84u,"rectangles[5].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[6].left)==0x94u,"rectangles[6].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[7].left)==0xa4u,"rectangles[7].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[7].top)==0xa8u,"rectangles[7].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[8].left)==0xb4u,"rectangles[8].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[9].left)==0xc4u,"rectangles[9].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[10].left)==0xd4u,"rectangles[10].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[11].left)==0xe4u,"rectangles[11].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[12].left)==0xf4u,"rectangles[12].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[13].left)==0x104u,"rectangles[13].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[14].left)==0x114u,"rectangles[14].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[14].top)==0x118u,"rectangles[14].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[14].right)==0x11cu,"rectangles[14].right");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[14].bottom)==0x120u,"rectangles[14].bottom");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[15].left)==0x124u,"rectangles[15].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[15].top)==0x128u,"rectangles[15].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[15].right)==0x12cu,"rectangles[15].right");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[15].bottom)==0x130u,"rectangles[15].bottom");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[16].left)==0x134u,"rectangles[16].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[16].top)==0x138u,"rectangles[16].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[16].bottom)==0x140u,"rectangles[16].bottom");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[17].left)==0x144u,"rectangles[17].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[17].top)==0x148u,"rectangles[17].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[17].right)==0x14cu,"rectangles[17].right");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[17].bottom)==0x150u,"rectangles[17].bottom");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[18].left)==0x154u,"rectangles[18].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[19].left)==0x164u,"rectangles[19].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[20].left)==0x174u,"rectangles[20].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[21].left)==0x184u,"rectangles[21].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[21].top)==0x188u,"rectangles[21].top");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[22].left)==0x194u,"rectangles[22].left");
_Static_assert(BBK_MP3_SKIN_OFF(rectangles[22].top)==0x198u,"rectangles[22].top");
_Static_assert(BBK_MP3_SKIN_OFF(image_ids[0])==0x1a4u,"image_ids[0]");
_Static_assert(BBK_MP3_SKIN_OFF(image_ids[19])==0x1cau,"image_ids[19]");
#endif
