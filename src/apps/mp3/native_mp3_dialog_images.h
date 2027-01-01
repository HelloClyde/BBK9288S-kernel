/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_DIALOG_IMAGES_H
#define NATIVE_MP3_DIALOG_IMAGES_H

/* Each pressed-state resource immediately follows the released image. */
enum mp3_dialog_image {
    MP3_LIST_VIEW_FIRST = 26,
    MP3_DIALOG_CANCEL = 28,
    MP3_DIALOG_ACCEPT = 30,
    MP3_LIST_VIEW_SECOND = 32
};

int native_gui_DrawSkinImage_body(int dc,int x,int y,unsigned incoming_image,
                                  unsigned incoming_size,unsigned short id);

/* Both initial button draws use R0 = 0 in SetupProc (02072e8a) and
 * EditProc (0207397e and 020739b6). An unselected source must not
 * be reinterpreted as a pointer into a DC or dialog globals.
 * The ROM path takes both dimensions from the encoded header in
 * PutImageArea, and downloaded images already supply their own size.
 * Touch feedback and old applications still use the public PutImage ABI. */
static __attribute__((always_inline)) inline void mp3_paint_dialog_image(int dc,int x,int y,enum mp3_dialog_image id)
{
    native_gui_DrawSkinImage_body(dc,x,y,0u,0u,(unsigned short)id);
}
#endif
