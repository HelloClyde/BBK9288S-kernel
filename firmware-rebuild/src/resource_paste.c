/* SPDX-License-Identifier: Apache-2.0 - original paste/replace/copy-name policy. */
#include "resource_manager_abi.h"
static void paste_warning(unsigned window,unsigned text)
{RM_MESSAGE_BOX(window,text,0x2231f34,0x100000);}
RM_FN(native_resource_PasteSelection)
void native_resource_PasteSelection(unsigned window)
{
    if(!native_runtime_strlen(0x23079ec)||!native_runtime_strlen(0x2307794)){
        paste_warning(window,0x2232028);return;
    }
    if(!native_resource_DestinationExists(0x23079ec,0x2307794)){
        paste_warning(window,0x2232028);return;
    }
    if(!native_runtime_strncmp(0x23072dc,0x2232038,8)||!native_runtime_strncmp(0x23072dc,0x2232044,8)){
        paste_warning(window,0x2232050);return;
    }
    char source[600],destination[600],new_name[600],candidate[600];unsigned result=0;
    if(native_runtime_strcmp(0x23079ec,0x23072dc) && native_resource_DestinationExists(0x23072dc,0x2307794)==1){
        result=1;
        if(RM_MESSAGE_BOX(window,0x2232078,0x2231f34,0x102)!=6)return;
        unsigned length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307794);
        if(length>590){paste_warning(window,0x223208c);return;}
        destination[0]=0;native_runtime_strcat((unsigned)destination,0x23072dc);native_runtime_strcat((unsigned)destination,0x2307794);
        result=(unsigned)native_fs_remove(destination);
        if(result==0xffffffffu){paste_warning(window,0x223208c);return;}
    }
    unsigned length=native_runtime_strlen(0x23079ec);length+=native_runtime_strlen(0x2307794);
    if(length>590){paste_warning(window,0x223209c);return;}
    native_runtime_strcpy((unsigned)source,0x23079ec);native_runtime_strcat((unsigned)source,0x2307794);
    /* The native routine ignores both status values and then reads these
     * private outputs. Initialize only fields subsequently read in C so a
     * legitimate allocation/media failure has deterministic safe policy. */
    struct _stat info;info.st_mode=0;info.st_size=0;
    native_fs_stat(source,&info);
    struct diskfree_t free;free.avail_clusters=0;free.sectors_per_cluster=0;free.bytes_per_sector=0;
    native_fs_get_free(0,&free);
    unsigned available=free.avail_clusters*free.sectors_per_cluster*free.bytes_per_sector;
    if(info.st_size>=available){paste_warning(window,0x22320a8);return;}
    length=native_runtime_strlen(0x23079ec);length+=native_runtime_strlen(0x2307794);
    if(length>590){paste_warning(window,0x22320b8);return;}
    length=native_runtime_strlen(0x23072dc);length+=native_runtime_strlen(0x2307794);
    if(length>590){paste_warning(window,0x22320d4);return;}
    if(!native_runtime_strcmp(0x23079ec,0x23072dc)){
        native_runtime_strcpy((unsigned)new_name,0x22320f0);native_runtime_strcat((unsigned)new_name,0x2307794);
        native_runtime_strcpy((unsigned)candidate,0x23072dc);native_runtime_strcat((unsigned)candidate,(unsigned)new_name);
        struct u_FAT_FILE *file=native_fs_fopen(candidate,(const char*)0x2231f98);
        if(file){
            native_fs_fclose(file);int serial=2;
            for(;;){
                RM_FORMAT((unsigned)new_name,0x22320f8,0x2232104,serial,0x223210c,0x2307794);
                native_runtime_strcpy((unsigned)candidate,0x23072dc);native_runtime_strcat((unsigned)candidate,(unsigned)new_name);
                file=native_fs_fopen(candidate,(const char*)0x2231f98);
                if(!file)break;
                native_fs_fclose(file);if(++serial>19)break;
            }
            if(serial==20){paste_warning(window,0x2232110);goto refresh;}
        }
        result=native_resource_CopyFile(window,0x23072dc,(unsigned)new_name,0x23079ec,0x2307794);
    }else{
        native_runtime_strcpy((unsigned)new_name,0x2307794);
        result=native_resource_CopyFile(window,0x23072dc,(unsigned)new_name,0x23079ec,0x2307794);
    }
refresh:
    if(!result)paste_warning(window,0x2232120);
    native_gui_SendMessage(RM_W(0x2307790),0xf184,0,0);
    unsigned selected=native_resource_PopulateAndSelect(0x23072dc,(unsigned)new_name);
    native_gui_SendMessage(RM_W(0x2307790),0xf186,selected,0);
}
