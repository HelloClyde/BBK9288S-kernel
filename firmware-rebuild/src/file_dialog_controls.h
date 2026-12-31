/* SPDX-License-Identifier: Apache-2.0
 * Private contracts shared by the stock file picker and its name dialog. */
#ifndef BBK_FILE_DIALOG_CONTROLS_H
#define BBK_FILE_DIALOG_CONTROLS_H
#include "native_file_panel_rom.h"
#include "native_gui_listbox_options.h"
#include "native_edit_control_protocol.h"

/* These IDs occupy the low word of COMMAND. In particular the name field
 * has the same numeric value as a CLOSE message, in a different argument. */
enum FileDialogControlId {
    FD_ID_DIRECTORY=0x64, FD_ID_FILENAME=0x65, FD_ID_NAME_EDIT=0x66,
    FD_ID_FILES=0x67, FD_ID_EXTENSIONS=0x6b
};
enum FileDialogMessage {
    FD_MSG_ENABLE_MULTIPLE=BBK_MSG_USER+41,
    FD_MSG_DISABLE_MULTIPLE=BBK_MSG_USER+42
};
enum { FD_ALLOW_MULTISELECT=2 };
#ifdef T_OFN_ALLOWMULTISELECT
_Static_assert(FD_ALLOW_MULTISELECT==T_OFN_ALLOWMULTISELECT,"SDK multi-select flag");
#endif

/* The stock toggle and multiple-selection cancel button exclude the
 * rightmost column on press and hover. Release includes it. All bottom
 * edges are inclusive. At x=50 the press paints OK but release checks
 * the toggle first. Read the volatile bounds in factory order. */
enum FileDialogRightEdge { FD_RIGHT_EXCLUDED=0, FD_RIGHT_INCLUDED=1 };
/* Keep the address as a 32-bit selector while choosing between the RAM
 * parent tab and read-only ROM buttons. Dereference it only as a Box. */
typedef unsigned FileButtonAddress;
#define FD_BOX_AT(address) ((const volatile struct Box *)(address))
#define FD_BUTTON(n) FD_BOX_AT(BBK_FD_BOUNDS(n))
static inline int file_dialog_hit(const volatile struct Box *box,int x,int y,
                                  enum FileDialogRightEdge edge)
{
    if(x<box->left)return 0;
    int right=box->right;
    if(edge==FD_RIGHT_INCLUDED ? x>right : x>=right)return 0;
    if(y<box->top)return 0;
    return y<=box->bottom;
}
#endif
