/* SPDX-License-Identifier: Apache-2.0
 * Ordinary C for the complete private caller 02068582..02068634.
 * Model/font file suppliers and modal consumers require real runtime inputs.
 */
#include "native_launcher_font_reload.h"
#include "resource_manager_abi.h"
#include "fs_mutation_abi.h"
/* Existing IME56 provider, 02069114..0206914e, src/pen_model.c.
 * It is not reimplemented or assigned a numeric C import here. */
void native_pen_UnloadFile(void);
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
__attribute__((used,noinline,section(".c_native_launcher_ReloadFontAndPen")))
void native_launcher_ReloadFontAndPen(unsigned window)
{
    char font_path[24],pen_path[20];
    native_runtime_memcpy((unsigned)font_path,0x222f954u,23);
    native_runtime_memcpy((unsigned)pen_path,0x222f96cu,19);
    if(WORD(0x2380488u))native_fs_fclose((struct u_FAT_FILE*)WORD(0x2380488u));
    WORD(0x2380488u)=(unsigned)native_fs_fopen(font_path,(const char*)0x222f980u);
    if(!WORD(0x2380488u))
        (void)native_gui_MessageBox((int)window,(const signed char*)0x222f984u,(const signed char*)0x222f9a8u,0x100000u);
    if(native_fs_access(pen_path,0)==-1){
        if(!WORD(0x2380730u)){
            native_pen_UnloadFile();WORD(0x2380730u)=~0u;
        }
        (void)native_gui_MessageBox((int)window,(const signed char*)0x222f9b4u,(const signed char*)0x222f9a8u,0x100000u);
    }
}
