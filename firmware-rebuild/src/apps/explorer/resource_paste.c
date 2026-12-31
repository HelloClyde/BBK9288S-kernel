/* SPDX-License-Identifier: Apache-2.0 - original paste/replace/copy-name policy. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "resource_state.h"
static void paste_warning(unsigned window,unsigned text)
{RM_MESSAGE_BOX(window,text,BBK_FILES_TEXT(notice),0x100000);}
RM_FN(native_resource_PasteSelection)
void native_resource_PasteSelection(unsigned window)
{
    if(!native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardPath))||!native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardName))){
        paste_warning(window,BBK_FILES_TEXT(source_missing));return;
    }
    if(!native_resource_DestinationExists(RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.ClipboardName))){
        paste_warning(window,BBK_FILES_TEXT(source_missing));return;
    }
    if(!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_lower),8)||!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_upper),8)){
        paste_warning(window,BBK_FILES_TEXT(paste_protected));return;
    }
    char source[RM_PATH_BYTES],destination[RM_PATH_BYTES],new_name[RM_PATH_BYTES],candidate[RM_PATH_BYTES];unsigned result=0;
    if(native_runtime_strcmp(RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.CurrentPath)) && native_resource_DestinationExists(RM_ADDR(RM_RAM.CurrentPath),RM_ADDR(RM_RAM.ClipboardName))==1){
        result=1;
        if(RM_MESSAGE_BOX(window,BBK_FILES_TEXT(overwrite),BBK_FILES_TEXT(notice),0x102)!=6)return;
        unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardName));
        if(length > RM_JOIN_LIMIT){paste_warning(window,BBK_FILES_TEXT(replace_error));return;}
        destination[0]=0;native_runtime_strcat((unsigned)destination,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)destination,RM_ADDR(RM_RAM.ClipboardName));
        result=(unsigned)native_fs_remove(destination);
        if(result==0xffffffffu){paste_warning(window,BBK_FILES_TEXT(replace_error));return;}
    }
    unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardName));
    if(length > RM_JOIN_LIMIT){paste_warning(window,BBK_FILES_TEXT(paste_error));return;}
    native_runtime_strcpy((unsigned)source,RM_ADDR(RM_RAM.ClipboardPath));native_runtime_strcat((unsigned)source,RM_ADDR(RM_RAM.ClipboardName));
    /* The native routine ignores both status values and then reads these
     * private outputs. Initialize only fields subsequently read in C so a
     * legitimate allocation/media failure has deterministic safe policy. */
    struct _stat info;info.st_mode=0;info.st_size=0;
    native_fs_stat(source,&info);
    struct diskfree_t free;free.avail_clusters=0;free.sectors_per_cluster=0;free.bytes_per_sector=0;
    native_fs_get_free(0,&free);
    unsigned available=free.avail_clusters*free.sectors_per_cluster*free.bytes_per_sector;
    if(info.st_size>=available){paste_warning(window,BBK_FILES_TEXT(paste_no_memory));return;}
    length=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardName));
    if(length > RM_JOIN_LIMIT){paste_warning(window,BBK_FILES_TEXT(bad_source));return;}
    length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.ClipboardName));
    if(length > RM_JOIN_LIMIT){paste_warning(window,BBK_FILES_TEXT(destination_too_long));return;}
    if(!native_runtime_strcmp(RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.CurrentPath))){
        native_runtime_strcpy((unsigned)new_name,BBK_FILES_TEXT(copy_prefix));native_runtime_strcat((unsigned)new_name,RM_ADDR(RM_RAM.ClipboardName));
        native_runtime_strcpy((unsigned)candidate,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)candidate,(unsigned)new_name);
        struct u_FAT_FILE *file=native_fs_fopen(candidate,(const char*)BBK_FILES_TEXT(read));
        if(file){
            native_fs_fclose(file);int serial=2;
            for(;;){
                RM_FORMAT((unsigned)new_name,BBK_FILES_TEXT(copy_number),BBK_FILES_TEXT(copy_open),serial,BBK_FILES_TEXT(copy_close),RM_ADDR(RM_RAM.ClipboardName));
                native_runtime_strcpy((unsigned)candidate,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)candidate,(unsigned)new_name);
                file=native_fs_fopen(candidate,(const char*)BBK_FILES_TEXT(read));
                if(!file)break;
                native_fs_fclose(file);if(++serial>19)break;
            }
            if(serial==20){paste_warning(window,BBK_FILES_TEXT(too_many_copies));goto refresh;}
        }
        result=native_resource_CopyFile(window,RM_ADDR(RM_RAM.CurrentPath),(unsigned)new_name,RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.ClipboardName));
    }else{
        native_runtime_strcpy((unsigned)new_name,RM_ADDR(RM_RAM.ClipboardName));
        result=native_resource_CopyFile(window,RM_ADDR(RM_RAM.CurrentPath),(unsigned)new_name,RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.ClipboardName));
    }
refresh:
    if(!result)paste_warning(window,BBK_FILES_TEXT(incomplete));
    native_gui_SendMessage(native_resource_ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);
    unsigned selected=native_resource_PopulateAndSelect(RM_ADDR(RM_RAM.CurrentPath),(unsigned)new_name);
    native_gui_SendMessage(native_resource_ListHandle,BBK_MSG_LB_SETCURSEL,selected,0);
}
