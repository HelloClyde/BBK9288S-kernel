/* SPDX-License-Identifier: Apache-2.0 - actual properties text and size policy. */
#include "native_resource_window_rom.h"
#include "native_screen_layout.h"
#include "resource_manager_abi.h"
#include "resource_state.h"
#include "native_runtime_soft.h"
static void format_bytes(unsigned output,unsigned size,unsigned byte_format)
{
    if(size<=1023){RM_FORMAT(output,byte_format,size);return;}
    unsigned f;
    if((int)size>=0)f=native_soft_int_to_float((int)size);
    else{
        f=native_soft_int_to_float((int)((size>>1)|(size&1u)));
        f=native_soft_float_add(f,f);
    }
    f=native_soft_float_mul(f,size>0xfffffu?0x35800000:0x3a800000);
    union {unsigned long long bits;double value;} number;
    number.bits=native_soft_float_to_double(f);
    RM_FORMAT(output,size>0xfffffu?BBK_FILES_TEXT(megabytes):BBK_FILES_TEXT(kilobytes),number.value);
}
static void append(unsigned destination,unsigned text)
{native_runtime_strcat(destination,text);}
static void label_bytes(unsigned summary,unsigned label,unsigned size,unsigned bytes_format,unsigned text,unsigned amount)
{
    format_bytes(amount,size,bytes_format);RM_FORMAT(text,BBK_FILES_TEXT(concat),label,amount);
    append(summary,text);
}
RM_FN(native_resource_PropertiesWindowProc)
int native_resource_PropertiesWindowProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:{
        unsigned width=RM_W(BBK_SCREEN_WIDTH_ADDR)-1u,height=RM_W(BBK_SCREEN_HEIGHT_ADDR)-41u;
        unsigned edit=native_gui_CreateWindowEx(BBK_FILES_TEXT(multiline),BBK_FILES_TEXT(empty),
            BBK_WS_CHILD | BBK_WS_VISIBLE | BBK_WS_THINFRAME | BBK_WS_VSCROLL |
            BBK_STY_EDIT_AUTOWRAP | BBK_STY_EDIT_READONLY,0,RM_ID_PROPERTIES,0,0,(int)width,(int)height,window,0);
        RM_RAM.PropertiesEdit=edit;if(edit==0xffffffffu)return edit;
        char selected[RM_PATH_BYTES],path[RM_PATH_BYTES],text[RM_PATH_BYTES],other[RM_PATH_BYTES],amount[40];char newline[3]={13,10,0};
        native_runtime_strcpy((unsigned)selected,RM_ADDR(native_resource_SelectedName));
        unsigned summary=native_runtime_malloc(1350);
        if(!summary){
            RM_MESSAGE_BOX(window,BBK_FILES_TEXT(no_memory),BBK_FILES_TEXT(notice),0x100000);
            native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);break;
        }
        RM_B(summary)=0;unsigned name=(unsigned)selected;
        unsigned directory=selected[0]=='[' && selected[native_runtime_strlen(name)-1u]==']';
        if(directory){
            unsigned closing=native_runtime_strrchr(name,']');RM_B(closing)=0;++name;
            native_runtime_strcpy(summary,BBK_FILES_TEXT(name));append(summary,name);append(summary,(unsigned)newline);
            append(summary,BBK_FILES_TEXT(folder_type));append(summary,(unsigned)newline);
            unsigned length=native_runtime_strlen(RM_ADDR(native_resource_CurrentPath));length+=native_runtime_strlen(name);
            if(length <= RM_JOIN_LIMIT){
                path[0]=0;append((unsigned)path,RM_ADDR(native_resource_CurrentPath));append((unsigned)path,name);append((unsigned)path,BBK_FILES_TEXT(separator));
                native_resource_CountEntries((unsigned)path);
            }
            RM_FORMAT((unsigned)text,BBK_FILES_TEXT(quantity),BBK_FILES_TEXT(includes),RM_RAM.EntryCount.directories,BBK_FILES_TEXT(folders));
            RM_FORMAT((unsigned)other,BBK_FILES_TEXT(quantity),BBK_FILES_TEXT(conjunction),RM_RAM.EntryCount.files,BBK_FILES_TEXT(files));
            append(summary,(unsigned)text);append(summary,(unsigned)newline);append(summary,(unsigned)other);append(summary,(unsigned)newline);
            append(summary,BBK_FILES_TEXT(path));append(summary,RM_ADDR(native_resource_CurrentPath));append(summary,(unsigned)newline);
        }else{
            native_runtime_strcpy(summary,BBK_FILES_TEXT(name));append(summary,name);append(summary,(unsigned)newline);
            append(summary,BBK_FILES_TEXT(file_type));append(summary,(unsigned)newline);append(summary,BBK_FILES_TEXT(path));
            append(summary,RM_ADDR(native_resource_CurrentPath));append(summary,(unsigned)newline);
            unsigned length=native_runtime_strlen(RM_ADDR(native_resource_CurrentPath));length+=native_runtime_strlen(name);unsigned size=0;
            if(length <= RM_JOIN_LIMIT){
                path[0]=0;append((unsigned)path,RM_ADDR(native_resource_CurrentPath));append((unsigned)path,name);
                struct _stat stat;stat.st_mode=0;stat.st_size=0;
                if(native_fs_stat(path,&stat)==-1){
                    struct ffblk entry;entry.ff_fsize=0;
                    native_fs_findfirst(path,RM_FIND_PROPERTIES,&entry);
                    struct u_FAT_FILE *file=native_fs_fopen(path,(const char*)BBK_FILES_TEXT(read));
                    if(file)native_fs_fclose(file);
                    size=(unsigned)entry.ff_fsize;
                    /* The native fallback does not close this iterator.
                     * Retain that resource lifetime, without reading an
                     * unwritten size when its allocation/I/O failed. */
                }else size=(unsigned)stat.st_size;
            }
            label_bytes(summary,BBK_FILES_TEXT(file_size),size,BBK_FILES_TEXT(bytes),(unsigned)text,(unsigned)amount);
            append(summary,(unsigned)newline);
        }
        struct diskfree_t free={0,0,0,0};native_fs_get_free(0,&free);
        unsigned total=free.total_clusters*free.sectors_per_cluster*free.bytes_per_sector;
        unsigned available=free.avail_clusters*free.sectors_per_cluster*free.bytes_per_sector;
        unsigned used=total-available;
        label_bytes(summary,BBK_FILES_TEXT(capacity),total,BBK_FILES_TEXT(decimal_bytes),(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        label_bytes(summary,BBK_FILES_TEXT(used),used,BBK_FILES_TEXT(decimal_bytes),(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        label_bytes(summary,BBK_FILES_TEXT(available),available,BBK_FILES_TEXT(decimal_bytes),(unsigned)text,(unsigned)amount);append(summary,(unsigned)newline);
        if(!RM_RAM.VolumeCount.directories&&!RM_RAM.VolumeCount.files){
            native_resource_SetStandbyEnabled(0);
            native_resource_ScanDirectoryCounts(window,BBK_FILES_TEXT(root_lower),(unsigned*)&RM_RAM.VolumeCount.directories,(unsigned*)&RM_RAM.VolumeCount.files);
            native_resource_SetStandbyEnabled(1);
        }
        RM_FORMAT((unsigned)text,BBK_FILES_TEXT(total),BBK_FILES_TEXT(total_folders),RM_RAM.VolumeCount.directories);
        append(summary,(unsigned)text);append(summary,(unsigned)newline);
        RM_FORMAT((unsigned)text,BBK_FILES_TEXT(total),BBK_FILES_TEXT(total_files),RM_RAM.VolumeCount.files);append(summary,(unsigned)text);
        native_gui_SendMessage(RM_RAM.PropertiesEdit,BBK_MSG_SETTEXT,1,summary);native_runtime_free(summary);
        native_gui_SetFocus(RM_RAM.PropertiesEdit);break;
    }
    case BBK_MSG_KEYDOWN:if(wp==BBK_SCANCODE_ESCAPE||wp==BBK_SCANCODE_ENTER)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);break;
    case BBK_MSG_HELP:RM_HELP(window,BBK_TIME_AND_HELP(properties_help));break;
    case BBK_MSG_CLOSE:
        native_gui_DestroyControl(RM_RAM.PropertiesEdit);native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
