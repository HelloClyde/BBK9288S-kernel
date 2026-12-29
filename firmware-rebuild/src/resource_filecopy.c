/* SPDX-License-Identifier: Apache-2.0 - factory best-effort copy ordering. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "native_resource_limits.h"
RM_FN(native_resource_CopyFile)
unsigned native_resource_CopyFile(unsigned window,unsigned destination_path,unsigned destination_name,unsigned source_path,unsigned source_name)
{
    unsigned length=native_runtime_strlen(source_path);length+=native_runtime_strlen(source_name);
    if(length > RM_JOIN_LIMIT)return 0;
    length=native_runtime_strlen(destination_path);length+=native_runtime_strlen(destination_name);
    if(length > RM_JOIN_LIMIT)return 0;
    char source[RM_PATH_BYTES],destination[RM_PATH_BYTES];source[0]=0;destination[0]=0;
    native_runtime_strcat((unsigned)source,source_path);native_runtime_strcat((unsigned)source,source_name);
    native_runtime_strcat((unsigned)destination,destination_path);native_runtime_strcat((unsigned)destination,destination_name);
    struct u_FAT_FILE *input=native_fs_fopen(source,(const char*)BBK_FILES_TEXT(read_binary));
    if(!input)return 0;
    native_fs_fseek(input,0,2);unsigned size=(unsigned)native_fs_ftell(input);native_fs_fseek(input,0,0);
    unsigned buffer=native_runtime_malloc(0x20000);
    if(!buffer){
        RM_MESSAGE_BOX(window,BBK_FILES_TEXT(no_memory),BBK_FILES_TEXT(notice),0x100000);
        native_fs_fclose(input);return 0;
    }
    struct u_FAT_FILE *output=native_fs_fopen(destination,(const char*)BBK_FILES_TEXT(write_binary));
    if(!output){native_fs_fclose(input);native_runtime_free(buffer);return 0;}
    resource_backend_PushScreen();volatile DC *dc=native_gui_BeginPaint(window);
    unsigned blocks=size>>17;
    static const unsigned frames[4]={BBK_FILES_IMAGE(busy0),BBK_FILES_IMAGE(busy1),BBK_FILES_IMAGE(busy2),BBK_FILES_IMAGE(busy3)};
    for(unsigned i=0;i<blocks;++i){
        native_gui_SetInstantPaint(1);
        RM_DRAW_BITMAP((unsigned)dc,70,80,16,16,frames[i&3]);
        native_gui_SetInstantPaint(0);
        native_resource_ResetAutoPowerCountdown();native_resource_ResetBacklightCountdown();
        native_fs_fread((void*)buffer,1,0x20000,input);
        native_fs_fwrite((const void*)buffer,1,0x20000,output);
        /* Failure breaks the block loop but not the remainder/close path.
         * Short read/write counts are intentionally not promoted to errors. */
        if(native_fs_flush_cache())break;
    }
    native_gui_EndPaint(window,dc);resource_backend_PopScreen();
    unsigned remainder=size&0x1ffffu;
    if(remainder){
        native_resource_ResetAutoPowerCountdown();native_resource_ResetBacklightCountdown();
        native_fs_fread((void*)buffer,1,remainder,input);
        native_fs_fwrite((const void*)buffer,1,remainder,output);
    }
    native_fs_fclose(output);native_fs_fclose(input);native_runtime_free(buffer);return 1;
}
