/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_IMAGE_STREAM_H
#define NATIVE_GUI_IMAGE_STREAM_H
#include "native_gui_rom_data.h"

/* File records may be unaligned. Only derive integer offsets from these
 * descriptions. Each actual access still copies into aligned memory.
 * NativeBmpFileHeader has a two-byte gap that does not exist on disk. */
struct NativeBmpStream {
    unsigned short signature;
    unsigned size;
    unsigned short reserved1,reserved2;
    unsigned offset;
    struct GuiDibHeader dib;
} __attribute__((packed));
_Static_assert(offsetof(struct NativeBmpStream,size)==2 &&
               offsetof(struct NativeBmpStream,reserved1)==6 &&
               offsetof(struct NativeBmpStream,reserved2)==8 &&
               offsetof(struct NativeBmpStream,offset)==10 &&
               offsetof(struct NativeBmpStream,dib)==14 &&
               sizeof(struct NativeBmpStream)==54,"BMP stream header");
_Static_assert(sizeof(struct GuiDibHeader)==40 &&
               offsetof(struct GuiDibHeader,width)==4 &&
               offsetof(struct GuiDibHeader,height)==8 &&
               offsetof(struct GuiDibHeader,planes)==12 &&
               offsetof(struct GuiDibHeader,bits)==14,"DIB parsing fields");
_Static_assert(offsetof(struct GuiIconDirectory,entries)==6 &&
               sizeof(struct GuiIconDirEntry)==16 &&
               offsetof(struct GuiIconDirEntry,length)==8 &&
               offsetof(struct GuiIconDirEntry,offset)==12,"ICO directory and entry");
#endif
