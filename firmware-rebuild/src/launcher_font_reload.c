/* SPDX-License-Identifier: Apache-2.0
 * Ordinary C for the complete private caller 02068582..02068634.
 * Model/font file suppliers and modal consumers require real runtime inputs.
 */
#include "native_ime_state_ram.h"
#include "native_launcher_font_reload.h"
#include "native_launcher_font_files.h"
#include "native_font_file_slot.h"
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
    native_runtime_memcpy((unsigned)font_path,BBK_FONT_TEXT(font_path),23);
    native_runtime_memcpy((unsigned)pen_path,BBK_FONT_TEXT(pen_path),19);
    if(BBK_FONT_STREAM)native_fs_fclose(BBK_FONT_STREAM);
    BBK_FONT_STREAM=native_fs_fopen(font_path,(const char*)BBK_FONT_TEXT(read_mode));
    if(!BBK_FONT_STREAM)
        (void)native_gui_MessageBox((int)window,(const signed char*)BBK_FONT_TEXT(missing_font),(const signed char*)BBK_FONT_TEXT(caption),0x100000u);
    if(native_fs_access(pen_path,0)==-1){
        if(!WORD(IME_BOOT_ADDR(pen_status))){
            native_pen_UnloadFile();WORD(IME_BOOT_ADDR(pen_status))=~0u;
        }
        (void)native_gui_MessageBox((int)window,(const signed char*)BBK_FONT_TEXT(missing_pen),(const signed char*)BBK_FONT_TEXT(caption),0x100000u);
    }
}
