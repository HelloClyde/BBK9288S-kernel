/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_IME_MODES_H
#define NATIVE_IME_MODES_H
#include "native_ime_resources.h"

/* Dime.h, handwriting-enabled SDK. Filter and current mode contain bit
 * values. The ROM layout and labels are indexed by row, not by bit value. */
enum NativeImeMode {
    BIM_IME_ENGLISH=1, BIM_IME_PINYIN=2, BIM_IME_WUBI=4, BIM_IME_BIHUA=8,
    BIM_IME_SHUZI=16, BIM_IME_FUHAO=32, BIM_IME_SHOUXIE=64,
    BIM_IME_QPSHOUXIE=128, BIM_IME_GUAN=256
};
enum {
    IME_CHINESE_CODES=BIM_IME_PINYIN|BIM_IME_WUBI|BIM_IME_BIHUA,
    IME_PEN_MODES=BIM_IME_SHOUXIE|BIM_IME_QPSHOUXIE,
    IME_MODE_COUNT=sizeof(((struct GuiImeKeys*)0)->mode_masks)/sizeof(unsigned),
    IME_LABEL_BYTES=sizeof(((struct GuiImeKeys*)0)->labels[0]),
    IME_LIST_ID=200
};
_Static_assert(IME_MODE_COUNT==9 && IME_LABEL_BYTES==10,"nine ROM modes and fixed labels");
enum NativeImeMessages {
    BIM_MSG_LBUTTONDOWN=1, BIM_MSG_KEYDOWN=0x10,
    BIM_MSG_SETFOCUS=0x30, BIM_MSG_KILLFOCUS=0x31,
    BIM_MSG_CREATE=0x60, BIM_MSG_CLOSE=0x66, BIM_MSG_PAINT=0xb1,
    BIM_MSG_COMMAND=0x120, BIM_MSG_IMECHANGE=0x7f7,
    BIM_MSG_LB_ADDSTRING=0xf180, BIM_MSG_LB_SETCURSEL=0xf186, BIM_MSG_LB_GETCURSEL=0xf188
};
enum NativeImeSelector {
    BIM_SCANCODE_ESCAPE=1, BIM_SIG_LB_CLICKED=7,
    BIM_WS_VISIBLE=0x08000000, BIM_WS_CHILD=0x40000000, BIM_WS_THINFRAME=0x00100000,
    BIM_WS_EX_TOPMOST=8, BIM_STY_LB_NOTIFY=1, BIM_SW_HIDE=0, BIM_SW_SHOWNORMAL=0x100
};
static inline __attribute__((always_inline)) unsigned native_ime_mode_index(unsigned mode)
{
    for(unsigned i=0;i<IME_MODE_COUNT;++i)
        if(*(volatile unsigned*)(IME_KEY(mode_masks)+i*sizeof(unsigned))==mode)return i;
    /* Unsupported inputs had an undefined saved index in the factory. */
    return 0;
}
static inline int native_ime_is_pen_mode(unsigned mode)
{
    /* Exact values only. A filter containing either bit is not a mode. */
    return mode==BIM_IME_SHOUXIE||mode==BIM_IME_QPSHOUXIE;
}
#endif
