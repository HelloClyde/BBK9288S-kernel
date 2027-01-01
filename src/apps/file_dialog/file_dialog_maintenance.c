/* SPDX-License-Identifier: Apache-2.0
 * Stock file-dialog path maintenance. No UI commands are newly registered.
 * This translation preserves the factory prompts and allocation paths.
 * The factory assumes chdir succeeds and uses an 8-bit selection iterator.
 * Keep this candidate isolated from real storage pending runtime review. */
#include "file_dialog_controls.h"
#include "file_dialog_state.h"
#include "resource_manager_abi.h"
#include "runtime_format_abi.h"

#define FDLG_DIRECTORIES FD_RAM.Counts.directories
#define FDLG_FILES FD_RAM.Counts.files
#define FDLG_LAST_DIRECTORY ((unsigned)&native_filedlg_LastDirectory)
#define FDLG_SUFFIX FD_RAM.FolderSuffix
#define FDLG_CAPTION BBK_FD_ROM(notice)
_Static_assert(sizeof(struct ffblk)==544 && offsetof(struct ffblk,ff_attrib)==8 &&
               offsetof(struct ffblk,ff_name)==18,"directory search record");

RM_FN(native_filedlg_ResetPathCursor)
void native_filedlg_ResetPathCursor(void)
{
    FD_RAM.Paths.cursor=0;
}

static unsigned wildcard_at(unsigned path)
{
    return native_runtime_strlen(path)-3u;
}

RM_FN(native_filedlg_RemoveTree)
int native_filedlg_RemoveTree(const char *directory)
{
    struct ffblk *records[100];
    unsigned paths[100];
    char child[1024];
    int failed=0;
    unsigned char depth=0;
    native_fs_chdir(directory);
    native_runtime_memset((unsigned)records,0,sizeof records);
    native_runtime_memset((unsigned)paths,0,sizeof paths);
    unsigned pattern;
    struct ffblk *item;
    int status;
enter:
    /* The original replaces the iterator at a reused depth without
     * freeing the previous pointer. Cleanup walks both 100-entry arrays. */
    records[depth]=(struct ffblk *)native_runtime_malloc(sizeof(struct ffblk));
    if(!records[depth])goto exhausted;
    paths[depth]=native_runtime_malloc(520);
    if(!paths[depth])goto exhausted;
    pattern=paths[depth];
    item=records[depth];
    native_fs_getcwd((char *)pattern,520);
    native_runtime_strcat(pattern,BBK_FD_ROM(directory_glob));
    status=native_fs_findfirst((const char *)pattern,15,item);
    while(!(unsigned char)status){
        if(item->ff_attrib&4u){
            unsigned prompt=native_runtime_malloc(1024);
            /* The name is written to child while the stock message uses
             * the wildcard. Keep the two destinations distinct. */
            native_runtime_strcpy(prompt,pattern);
            native_runtime_strcpy((unsigned)child+wildcard_at(pattern),(unsigned)item->ff_name);
            native_runtime_strcat(prompt,BBK_FD_ROM(system_warning));
            int choice=RM_MESSAGE_BOX(native_gui_GetActiveWindow(),prompt,FDLG_CAPTION,2);
            native_runtime_free(prompt);
            if(choice!=6)break;
        }
        native_runtime_strcpy((unsigned)child,pattern);
        native_runtime_strcpy((unsigned)child+wildcard_at(pattern),(unsigned)item->ff_name);
        native_fs_remove(child);
        status=native_fs_findnext(item);
    }
    native_fs_findclose(item);
    status=native_fs_findfirst((const char *)pattern,16,item);
    for(;;){
        if(!(unsigned char)status){
            if(depth<=98){
                native_runtime_strcpy((unsigned)child,pattern);
                native_runtime_strcpy((unsigned)child+wildcard_at(pattern),(unsigned)item->ff_name);
                if(!native_fs_chdir(child)){
                    ++depth;
                    goto enter;
                }
            }
        }else{
            native_fs_findclose(item);
            RM_B(pattern+wildcard_at(pattern))=0;
            native_fs_rmdir((const char *)pattern);
            native_runtime_free(pattern);
            paths[depth]=0;
            if(!depth)break;
            --depth;
            pattern=paths[depth];
            item=records[depth];
            native_fs_chdir((const char *)pattern);
        }
        status=native_fs_findnext(item);
    }
    goto cleanup;
exhausted:
    failed=1;
cleanup:
    for(unsigned i=0;i<100;++i)if(records[i])native_runtime_free((unsigned)records[i]);
    for(unsigned i=0;i<100;++i)if(paths[i])native_runtime_free(paths[i]);
    return failed ? -2 : 0;
}

RM_FN(native_filedlg_RemoveSelected)
int native_filedlg_RemoveSelected(unsigned list,const char *directory)
{
    if(!list)return -5;
    unsigned short count=native_gui_SendMessage(list,BBK_MSG_LB_GETSELCOUNT,0,0);
    if(!count)return 0;
    char prompt[100];
    native_runtime_memset((unsigned)prompt,0,sizeof prompt);
    native_runtime_strcpy((unsigned)prompt,BBK_FD_ROM(delete_prefix));
    native_runtime_sprintf(prompt+native_runtime_strlen(BBK_FD_ROM(delete_prefix)),(const char *)BBK_FD_ROM(decimal),count);
    native_runtime_strcat((unsigned)prompt,BBK_FD_ROM(delete_suffix));
    if(RM_MESSAGE_BOX(native_gui_GetActiveWindow(),prompt,FDLG_CAPTION,2)!=6)return -1;
    unsigned bytes=(count+1u)*sizeof(unsigned);
    volatile unsigned *indices=(volatile unsigned *)native_runtime_malloc(bytes);
    if(!indices)return -2;
    native_runtime_memset((unsigned)indices,0,bytes);
    native_gui_SendMessage(list,BBK_MSG_LB_GETSELITEMS,count,(unsigned)indices);
    unsigned short directories=RM_H(FD_ADDRESS(Counts.directories));
    int result=0;
    for(unsigned char i=0;i<count;i++){
        char path[1024];
        native_runtime_memset((unsigned)path,0,sizeof path);
        native_runtime_strcpy((unsigned)path,(unsigned)directory);
        unsigned short n=native_runtime_strlen((unsigned)path);
        native_gui_SendMessage(list,BBK_MSG_LB_GETTEXT,indices[i],(unsigned)path+n);
        if(indices[i]<directories){
            result=native_filedlg_RemoveTree(path);
            if(result==-2)break;
            --FDLG_DIRECTORIES;
        }else if(indices[i]>=directories){
            native_fs_remove(path);
            --FDLG_FILES;
        }
        native_gui_SendMessage(list,BBK_MSG_LB_DELETESTRING,indices[i],0);
    }
    native_runtime_free((unsigned)indices);
    return result;
}

static int folder_error(int window,unsigned message)
{
    RM_MESSAGE_BOX(window,message,FDLG_CAPTION,0x100000u);
    return -1;
}

RM_FN(native_filedlg_CreateFolder)
int native_filedlg_CreateFolder(int window,unsigned list,const char *directory)
{
    if(native_runtime_strlen((unsigned)directory)>300u)return folder_error(window,BBK_FD_ROM(path_too_long));
    if(native_runtime_strcmp((unsigned)directory,FDLG_LAST_DIRECTORY)){
        FDLG_SUFFIX=0;
        native_runtime_strcpy(FDLG_LAST_DIRECTORY,(unsigned)directory);
    }
    char path[1024],name[1024];
    for(;;){
        unsigned next=FDLG_SUFFIX+1u;
        FDLG_SUFFIX=next;
        if((int)next>20)return folder_error(window,BBK_FD_ROM(folder_limit));
        native_runtime_memset((unsigned)path,0,sizeof path);
        native_runtime_strcpy((unsigned)path,(unsigned)directory);
        native_runtime_strcpy((unsigned)name,BBK_FD_ROM(default_folder));
        unsigned suffix=FDLG_SUFFIX;
        if((int)suffix>1){
            name[10]='(';
            native_runtime_sprintf(name+11,(const char *)BBK_FD_ROM(decimal),suffix);
            unsigned last=native_runtime_map_divide(FDLG_SUFFIX,10) ? 13u : 12u;
            name[last]=')';
            name[last+1]=0;
        }
        native_runtime_strcat((unsigned)path,(unsigned)name);
        int state=native_fs_access(path,0);
        if(state==-2)return folder_error(window,BBK_FD_ROM(folder_full));
        if(state==-1){
            state=native_fs_mkdir(path);
            if(state==-1)return folder_error(window,BBK_FD_ROM(folder_full));
            if(!state)break;
        }
    }
    if((int)FDLG_SUFFIX>20)return folder_error(window,BBK_FD_ROM(folder_limit));
    native_gui_SendMessage(list,BBK_MSG_LB_INSERTSTRING,FDLG_DIRECTORIES,(unsigned)name);
    native_gui_SendMessage(list,BBK_MSG_LB_SETCURSEL,FDLG_DIRECTORIES,0);
    ++FDLG_DIRECTORIES;
    return 0;
}
