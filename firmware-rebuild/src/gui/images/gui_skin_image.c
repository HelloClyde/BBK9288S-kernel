/* SPDX-License-Identifier: Apache-2.0
 * Public PutImage slot, 02039d62. Width and height from the SDK are
 * ignored. On all paths except the downloaded resource path, the stock
 * code supplies two halfwords from the unwritten local header. Preserve
 * those machine inputs without reading an uninitialized C variable.
 */
#include "native_program_memory.h"
#include "native_launcher_file_header.h"
#include "native_launcher_state.h"
#include "native_gui_core_resources.h"
#include "native_gui_image_area.h"
#include "native_runtime_bytes.h"

#include "native_gui_encoded_image.h"

int native_gui_DrawSkinImage_body(int,int,int,unsigned,unsigned,unsigned short);

/* S is the incoming SP. The compiler reserves two outgoing words, so
 * the temporary four-word adjustment below reaches S-24. In that view
 * halfword 16 is the caller's sixth argument at S+8. Match the original
 * zero-extending halfword read even for old callers that leave the top
 * half of its stack slot untouched. The linker audit checks the complete
 * entry and each displacement, including the two outgoing arguments. */
__attribute__((used,noinline,section(".c_native_gui_DrawSkinImage")))
int native_gui_DrawSkinImage(int dc,int x,int y,int width,int height,unsigned short id)
{
    (void)width;(void)height;(void)id;
    register unsigned prior_word __asm__("r4");
    register unsigned prior_id __asm__("r5");
    register unsigned prior_image __asm__("r9");
    __asm__ volatile("sub %%sp, 4\n"
                     "ld.w %0, [%%sp+0]\n"
                     "ld.uh %2, [%%sp+16]\n"
                     "add %%sp, 4\n"
                     "ld.w %1, %%r0"
                     : "=r"(prior_word), "=r"(prior_image), "=r"(prior_id) :: "memory");
    /* LD.UH always clears the upper half of R5. */
    __builtin_assume(prior_id<=0xffffu);
    return native_gui_DrawSkinImage_body(dc,x,y,prior_image,prior_word,(unsigned short)prior_id);
}

__attribute__((used,noinline,section(".c_body_native_gui_DrawSkinImage")))
int native_gui_DrawSkinImage_body(int dc,int x,int y,unsigned incoming_image,
                                  unsigned incoming_size,unsigned short id)
{
    unsigned mode=native_launcher_image_source;
    unsigned image=incoming_image;
    unsigned short width=(unsigned short)incoming_size;
    unsigned short height=(unsigned short)(incoming_size>>16);

    if(mode==1){
        const unsigned rom=GUI_SKIN_FIELD(offsets);
        image=rom+*(const volatile unsigned *)(rom+4u*id);
        if(*(const volatile unsigned char *)(image+GUI_BMP_OFFSET(bitcount))!=2)return -3;
        if(*(const volatile unsigned char *)(image+GUI_BMP_OFFSET(compress)))return -4;
    }else if(mode==2){
        /* The in-memory resource index contains offsets into the program
         * file. Translate the table itself into the loaded memory range. */
        native_launcher_skin_descriptor=(unsigned)&native_launcher_file_header.resource;
        unsigned offset=native_launcher_file_header.resource.image_table_offset;
        unsigned start=native_launcher_file_header.resource.payload_offset;
        unsigned table=offset-(start-BBK_APP_BASE);
        image=table+*(const volatile unsigned *)(table+4u*id);
        BMP_HEADER header;
        native_runtime_memcpy((unsigned)&header,image,sizeof(header));
        if(header.bitcount!=2)return -3;
        if(header.compress)return -4;
        width=header.width;
        height=header.height;
    }
    native_gui_PutImageArea(dc,x,y,width,height,(unsigned char *)image);
    return 0;
}
