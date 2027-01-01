/* SPDX-License-Identifier: Apache-2.0
 * The original startup copy places this block between the text window
 * state and dictionary cache 6. The menu sets remove_chosen and returns
 * the byte. Initialization of the list does not reset that byte. */
#ifndef NATIVE_DOWNLOAD_DISPLAY_H
#define NATIVE_DOWNLOAD_DISPLAY_H
struct NativeDownloadDisplay {
    unsigned char count,remove_chosen,reserved2[2];
    unsigned char number_text[32],size_text[32];
};
#define BBK_EDT_DISPLAY(field) (0x2387eb0u+__builtin_offsetof(struct NativeDownloadDisplay,field))
_Static_assert(sizeof(struct NativeDownloadDisplay)==68 &&
               BBK_EDT_DISPLAY(count)==0x2387eb0u && BBK_EDT_DISPLAY(remove_chosen)==0x2387eb1u &&
               BBK_EDT_DISPLAY(number_text)==0x2387eb4u && BBK_EDT_DISPLAY(size_text)==0x2387ed4u,
               "download list count, popup flag and text buffers");
extern volatile struct NativeDownloadDisplay native_download_display;
#endif
