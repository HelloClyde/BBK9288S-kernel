/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_H
#define NATIVE_MP3_H
#include "resource_manager_abi.h"
#include "native_gui_power_media.h"
#include "native_audio_stream.h"
#include "settings_slider_abi.h"
#include "settings_config_abi.h"
#include "native_gui_rectangles.h"
#include "native_gui_font_lifecycle.h"
#include "runtime_format_abi.h"

typedef native_gui_power_media_node_addr mp3_node;
typedef volatile native_gui_power_media_context_prefix *mp3_context;
typedef struct mp3_controls {
    unsigned popover,list,window,seek_hwnd,volume_hwnd;
    SettingsSlider *volume,*seek;
} mp3_controls;
typedef volatile mp3_controls *mp3_controls_ref;
typedef struct {
    char list_path[1024],path[1024];
    unsigned char source,pad;
    unsigned short index;
    unsigned char mode,eq,volume,tail[11];
} mp3_config;
typedef struct {int x,y;} mp3_point;
#include "native_mp3_ram.h"
#include "native_mp3_boot.h"
#include "native_mp3_rom.h"
_Static_assert(sizeof(mp3_controls)==28 && offsetof(mp3_controls,volume)==20,"player controls");
_Static_assert(sizeof(mp3_config)==0x812 && offsetof(mp3_config,mode)==0x804,"player settings");
_Static_assert(offsetof(SettingsSlider,Destroy)==0x6c && offsetof(SettingsSlider,SetRange)==0x94 &&
               offsetof(SettingsSlider,SetPos)==0xac && offsetof(SettingsSlider,Enable)==0xdc &&
               offsetof(SettingsSlider,Disable)==0xe0,"typed player slider dispatch");
_Static_assert(offsetof(native_gui_power_media_context_prefix,reserved42c)==0x42c,"player runtime times");
#define MP3_UI (*(mp3_controls_ref volatile *)BBK_MP3_UI_BASE)
#define MP3_MEDIA (*(mp3_context volatile *)BBK_MP3_MEDIA_BASE)
#define MP3_CFG (*(mp3_config *volatile *)BBK_MP3_RUNTIME_CONFIG_ADDR)
#define MP3_LAYOUT RM_W(BBK_MP3_SKIN_LAYOUT_ADDR)
#define MP3_OPTION(off) RM_W(MP3_LAYOUT+(off))
#define MP3_FONT (*(TextLogFont *volatile *)BBK_MP3_FONT_BASE)
#define MP3_SECONDARY RM_W(BBK_MP3_SECONDARY_BASE)
#define MP3_DRAG RM_B(BBK_MP3_DRAG_BASE)
#define MP3_KEYDOWN RM_W(BBK_MP3_SELECTION_KEY_DOWN_ADDR)
#define MP3_PRESSED RM_W(BBK_MP3_PRESSED_BASE)
#define MP3_DOWN ((volatile mp3_point *)BBK_MP3_DOWN_BASE)
#define MP3_PREVIOUS RM_W(BBK_MP3_SELECTION_PREVIOUS_ADDR)
#define MP3_SELECTED RM_W(BBK_MP3_SELECTION_SELECTED_ADDR)
#define MP3_TAPPED RM_W(BBK_MP3_SELECTION_TAPPED_ADDR)
#define MP3_PATH ((const char *)MP3_PANEL(settings_path))
#define MP3_EQ(c) ((c)->reserved42c[0])
#define MP3_VOL(c) ((c)->reserved42c[1])
#define MP3_DURATION(c) ((c)->reserved42c[2])
#define MP3_TIME(c) ((c)->reserved42c[3])
#define MP3_FMT(addr) ((const char *)(unsigned)(addr))

#include "native_gui_message_calls.h"
int native_gui_DrawSkinImage(int,int,int,int,int,unsigned short);
mp3_context native_mp3_MediaContext(void);
mp3_controls_ref native_mp3_Controls(void);
void native_mp3_ResetWindow(void);
int native_mp3_ReadSettings(const char *,mp3_config *);
int native_mp3_WriteSettings(const char *,mp3_config *);
int native_mp3_SavePlaylist(mp3_node,mp3_node,mp3_config *);
int native_mp3_LoadPlaylist(unsigned,mp3_config *);
mp3_node native_mp3_FreeList(mp3_node);
mp3_node native_mp3_NodeAt(mp3_node,unsigned);
int native_mp3_PositionOf(mp3_node,mp3_node);
int native_mp3_CountNodes(mp3_node);
int native_mp3_PaintButton(int,const volatile mp3_point *,unsigned char);
int native_mp3_ExecuteButton(int,const volatile mp3_point *,const volatile mp3_point *);
int native_mp3_Stop(int);
void native_mp3_Command(int,int,unsigned,unsigned);
int native_mp3_PaintStatus(int,int,int,unsigned char);
void native_mp3_Key(int,unsigned,unsigned);
int native_mp3_WindowProc(int,int,unsigned,unsigned);
#endif
