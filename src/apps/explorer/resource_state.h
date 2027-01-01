/* SPDX-License-Identifier: Apache-2.0
 * NOLOAD objects. There is no aggregate clear when the dialog opens. */
#ifndef NATIVE_RESOURCE_STATE_H
#define NATIVE_RESOURCE_STATE_H
#include <stddef.h>
#include "native_resource_limits.h"
#include "native_resource_window_rom.h"
#include "native_gui_listbox_options.h"

/* The two edit controls with ID 102 have different parent windows. */
enum ResourceControlId {
    RM_ID_RENAME = 101,
    RM_ID_PATH = 102,
    RM_ID_PROPERTIES = 102,
    RM_ID_LIST = 130
};
/* The same slot selects a hit rectangle, pressed bitmap, and action.
 * Hit testing rejects each column's last pixel and the bottom two rows. */
enum ResourceTool {
    RM_TOOL_COPY = 0,
    RM_TOOL_PASTE = 1,
    RM_TOOL_DELETE = 2,
    RM_TOOL_PROPERTIES = 3,
    RM_TOOL_RENAME = 4
};
/* Five equal-size images live in the packed 2bpp ROM. The title and
 * path edit occupy separate rows. Only 31 x 18 of each 32 x 20 tool
 * accepts a pen contact. Pressed artwork has separate clipping widths. */
enum ResourceLayout {
    RM_TOOL_COUNT = RM_TOOL_RENAME + 1,
    RM_BAR_WIDTH = sizeof(native_app_rom_resource_images.toolbar.rows[0]) * 4,
    RM_BAR_HEIGHT = sizeof(native_app_rom_resource_images.toolbar.rows) /
                    sizeof(native_app_rom_resource_images.toolbar.rows[0]),
    RM_TOOL_STEP = RM_BAR_WIDTH / RM_TOOL_COUNT,
    RM_TOOL_HIT_WIDTH = RM_TOOL_STEP - 1,
    RM_TOOL_HIT_HEIGHT = RM_BAR_HEIGHT - 2,
    RM_TOOL_SMALL_WIDTH = 14,
    RM_TOOL_NAME_WIDTH = 28,
    RM_TOOL_CLIP_HEIGHT = RM_BAR_HEIGHT - 1,
    RM_BAR_TOP = 180,
    RM_TITLE_HEIGHT = 20,
    RM_PATH_HEIGHT = 20,
    RM_LIST_TOP = RM_PATH_HEIGHT + 1,
    RM_LIST_HEIGHT = RM_BAR_TOP - RM_LIST_TOP,
    RM_LIST_LINE = 20,
    RM_RENAME_WIDTH = 159,
    RM_RENAME_HEIGHT = 116
};
#define RM_TOOL_X(item) ((unsigned)(item) * RM_TOOL_STEP)
#define RM_TOOL_PIXELS(item) (sizeof(native_app_rom_resource_images.item.rows) * 4u)
_Static_assert(RM_TOOL_STEP == 32 && RM_BAR_WIDTH == 160 && RM_BAR_HEIGHT == 20,
               "five columns in resource toolbar");
_Static_assert(RM_TOOL_PIXELS(key0) == RM_TOOL_STEP * RM_BAR_HEIGHT &&
               RM_TOOL_PIXELS(key1) == RM_TOOL_PIXELS(key0) &&
               RM_TOOL_PIXELS(key2) == RM_TOOL_PIXELS(key0) &&
               RM_TOOL_PIXELS(key3) == RM_TOOL_PIXELS(key0) &&
               RM_TOOL_PIXELS(key4) == RM_TOOL_PIXELS(key0), "tool artwork extent");
#undef RM_TOOL_PIXELS

typedef struct {
    unsigned handle, width;
    unsigned client[4];
} resource_list_setup;
typedef struct {
    unsigned short x, y;
    unsigned release_item, press_item;
} resource_toolbar_state;
typedef struct {
    unsigned current, previous;
} resource_activation_state;
typedef struct {
    unsigned directories, files;
} resource_entry_counts;
_Static_assert(offsetof(resource_list_setup,width)==4 &&
               offsetof(resource_list_setup,client)==8,"list geometry");
_Static_assert(offsetof(resource_toolbar_state,y)==2 &&
               offsetof(resource_toolbar_state,release_item)==4 &&
               offsetof(resource_toolbar_state,press_item)==8,"toolbar contact");
_Static_assert(offsetof(resource_activation_state,previous)==4 &&
               offsetof(resource_entry_counts,files)==4,"selection and count pairs");
extern volatile unsigned native_resource_DeleteSkipSelection;
extern volatile resource_list_setup native_resource_ListSetup;
extern volatile resource_toolbar_state native_resource_Toolbar;
extern volatile unsigned char native_resource_NavigationName[RM_PATH_BYTES];
extern volatile resource_activation_state native_resource_Activation;
extern volatile unsigned char native_resource_ToolbarPressed;
extern volatile unsigned native_resource_RenameEdit;
extern volatile unsigned char native_resource_CurrentPath[RM_PATH_BYTES];
extern volatile unsigned short native_resource_SelectedIndex;
extern volatile unsigned char native_resource_SelectedName[RM_PATH_BYTES];
extern volatile unsigned native_resource_ListHandle;
extern volatile unsigned char native_resource_ClipboardName[RM_PATH_BYTES];
extern volatile unsigned char native_resource_ClipboardPath[RM_PATH_BYTES];
extern volatile resource_entry_counts native_resource_EntryCount;
extern volatile unsigned native_resource_AtRoot;
extern volatile unsigned native_resource_SelectionHistory[RM_HISTORY_SLOTS];
extern volatile unsigned native_resource_Depth;
extern volatile unsigned char native_resource_RenameText[RM_PATH_BYTES];
extern volatile unsigned char native_resource_RenameAccepted;
extern volatile unsigned char native_resource_RescanOnClose;
extern volatile unsigned native_resource_PathEdit;
extern volatile unsigned native_resource_PropertiesEdit;
extern volatile resource_entry_counts native_resource_VolumeCount;

/* Type-only RAM view. Reserved gaps have no storage. An operand expressed
 * against the fixed view preserves the original C33 instruction layout. */
typedef struct {
    __typeof__(native_resource_DeleteSkipSelection) DeleteSkipSelection;
    __typeof__(native_resource_ListSetup) ListSetup;
    unsigned char hole_01c[8];
    __typeof__(native_resource_Toolbar) Toolbar;
    __typeof__(native_resource_NavigationName) NavigationName;
    __typeof__(native_resource_Activation) Activation;
    unsigned char hole_290[8];
    __typeof__(native_resource_ToolbarPressed) ToolbarPressed;
    unsigned char hole_299[3];
    __typeof__(native_resource_RenameEdit) RenameEdit;
    unsigned char hole_2a0[28];
    __typeof__(native_resource_CurrentPath) CurrentPath;
    __typeof__(native_resource_SelectedIndex) SelectedIndex;
    unsigned char hole_516[2];
    __typeof__(native_resource_SelectedName) SelectedName;
    __typeof__(native_resource_ListHandle) ListHandle;
    __typeof__(native_resource_ClipboardName) ClipboardName;
    __typeof__(native_resource_ClipboardPath) ClipboardPath;
    __typeof__(native_resource_EntryCount) EntryCount;
    unsigned char hole_c2c[4];
    __typeof__(native_resource_AtRoot) AtRoot;
    __typeof__(native_resource_SelectionHistory) SelectionHistory;
    __typeof__(native_resource_Depth) Depth;
    __typeof__(native_resource_RenameText) RenameText;
    __typeof__(native_resource_RenameAccepted) RenameAccepted;
    __typeof__(native_resource_RescanOnClose) RescanOnClose;
    unsigned char hole_f82[2];
    __typeof__(native_resource_PathEdit) PathEdit;
    __typeof__(native_resource_PropertiesEdit) PropertiesEdit;
    __typeof__(native_resource_VolumeCount) VolumeCount;
} rm_ram_view;
#define RM_RAM (*(volatile rm_ram_view *)0x02307020u)
_Static_assert(offsetof(rm_ram_view,DeleteSkipSelection)==0,"DeleteSkipSelection offset");
_Static_assert(offsetof(rm_ram_view,ListSetup)==4,"ListSetup offset");
_Static_assert(offsetof(rm_ram_view,Toolbar)==36,"Toolbar offset");
_Static_assert(offsetof(rm_ram_view,NavigationName)==48,"NavigationName offset");
_Static_assert(offsetof(rm_ram_view,Activation)==648,"Activation offset");
_Static_assert(offsetof(rm_ram_view,ToolbarPressed)==664,"ToolbarPressed offset");
_Static_assert(offsetof(rm_ram_view,RenameEdit)==668,"RenameEdit offset");
_Static_assert(offsetof(rm_ram_view,CurrentPath)==700,"CurrentPath offset");
_Static_assert(offsetof(rm_ram_view,SelectedIndex)==1300,"SelectedIndex offset");
_Static_assert(offsetof(rm_ram_view,SelectedName)==1304,"SelectedName offset");
_Static_assert(offsetof(rm_ram_view,ListHandle)==1904,"ListHandle offset");
_Static_assert(offsetof(rm_ram_view,ClipboardName)==1908,"ClipboardName offset");
_Static_assert(offsetof(rm_ram_view,ClipboardPath)==2508,"ClipboardPath offset");
_Static_assert(offsetof(rm_ram_view,EntryCount)==3108,"EntryCount offset");
_Static_assert(offsetof(rm_ram_view,AtRoot)==3120,"AtRoot offset");
_Static_assert(offsetof(rm_ram_view,SelectionHistory)==3124,"SelectionHistory offset");
_Static_assert(offsetof(rm_ram_view,Depth)==3364,"Depth offset");
_Static_assert(offsetof(rm_ram_view,RenameText)==3368,"RenameText offset");
_Static_assert(offsetof(rm_ram_view,RenameAccepted)==3968,"RenameAccepted offset");
_Static_assert(offsetof(rm_ram_view,RescanOnClose)==3969,"RescanOnClose offset");
_Static_assert(offsetof(rm_ram_view,PathEdit)==3972,"PathEdit offset");
_Static_assert(offsetof(rm_ram_view,PropertiesEdit)==3976,"PropertiesEdit offset");
_Static_assert(offsetof(rm_ram_view,VolumeCount)==3980,"VolumeCount offset");
#endif
