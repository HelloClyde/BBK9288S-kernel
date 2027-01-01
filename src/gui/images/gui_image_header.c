/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_core_resources.h"
#include "resource_manager_abi.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
void native_gui_ClientToScreen(unsigned,volatile int *,volatile int *);
void native_gui_SaveScreenBox(int,int,int,int,unsigned);
void native_gui_PutSavedBoxOnScreen(int,int,int,int,void *);
#include "native_gui_encoded_image.h"

FN(native_gui_GetImageHeaderInfo)
int native_gui_GetImageHeaderInfo(BMP_HEADER *out,unsigned short id)
{
    if (!out) return -2;
    struct u_FAT_FILE *file=native_fs_fopen((const char *)GUI_HDC_FONT(file),(const char *)GUI_HDC_FONT(mode));
    if (!file) return -1;
    unsigned offset=(unsigned)id*4u;
    native_fs_fseek(file,(long)offset,0);
    native_fs_fread(&offset,4,1,file);
    native_fs_fseek(file,(long)offset,0);
    BMP_HEADER header;
    int error;
    if (!native_fs_fread(&header,sizeof(header),1,file)) error=-1;
    else if (header.bitcount!=2) error=-3;
    else if (header.compress) error=-4;
    else {
        /* The original success edge returns without closing the file. */
        native_runtime_memcpy((unsigned)out,(unsigned)&header,sizeof(header));
        return 0;
    }
    native_fs_fclose(file);
    return error;
}

FN(native_gui_ReverseRect)
void native_gui_ReverseRect(int window,unsigned x,unsigned y,unsigned width,unsigned height)
{
    volatile int left=(int)x,top=(int)y;
    unsigned count=width*height*2u;
    unsigned char *data=(unsigned char *)native_runtime_malloc(count);
    if (!data) return;
    native_gui_ClientToScreen((unsigned)window,&left,&top);
    native_gui_SaveScreenBox(left,top,(int)width,(int)height,(unsigned)data);
    for (unsigned i=0;i<count;i++) data[i]=(unsigned char)~data[i];
    native_gui_PutSavedBoxOnScreen(left,top,(int)width,(int)height,data);
    native_runtime_free((unsigned)data);
}

