/* SPDX-License-Identifier: Apache-2.0 - original list order and path policy. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "resource_state.h"
static unsigned at_root(unsigned path)
{return !native_runtime_strcmp(path,BBK_FILES_TEXT(root_upper))||!native_runtime_strcmp(path,BBK_FILES_TEXT(root_lower));}
static void add_item(unsigned position,unsigned text)
{native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_ADDSTRING,position,text);}
static void reset_countdowns(void)
{native_resource_ResetAutoPowerCountdown();native_resource_ResetBacklightCountdown();}

RM_FN(native_resource_CountEntries)
void native_resource_CountEntries(unsigned path)
{
    struct ffblk entry;char pattern[RM_PATH_BYTES];
    RM_RAM.EntryCount.directories=0;RM_RAM.EntryCount.files=0;
    RM_FORMAT((unsigned)pattern,BBK_FILES_TEXT(pattern),path);
    for(unsigned pass=0;pass<2;++pass){
        /* Only the handle is initialized. FindClose reads it even when
         * FindFirst's normalized-path allocation fails before writing it. */
        entry.ff_reserved=0;
        int status=native_fs_findfirst(pattern,pass ? RM_FIND_FILES : RM_FIND_DIRECTORIES,&entry);
        while(!status){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length <= RM_JOIN_LIMIT)++*(pass?&RM_RAM.EntryCount.files:&RM_RAM.EntryCount.directories);
            status=native_fs_findnext(&entry);
        }
        native_fs_findclose(&entry);
    }
}

RM_FN(native_resource_PopulateList)
void native_resource_PopulateList(unsigned path)
{
    struct ffblk entry;char pattern[RM_PATH_BYTES],name[RM_PATH_BYTES],display[RM_PATH_BYTES];unsigned position=0;
    RM_FORMAT((unsigned)pattern,BBK_FILES_TEXT(pattern),path);
    if(!at_root(path))add_item(position++,BBK_FILES_TEXT(parent));
    entry.ff_reserved=0;int status=native_fs_findfirst(pattern,RM_FIND_DIRECTORIES,&entry);
    while(!status){
        unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
        length+=native_runtime_strlen(path);
        if(length <= RM_JOIN_LIMIT){
            name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
            RM_FORMAT((unsigned)display,BBK_FILES_TEXT(folder_item),(unsigned)name);
            add_item(position++,(unsigned)display);
        }
        reset_countdowns();status=native_fs_findnext(&entry);
    }
    reset_countdowns();native_fs_findclose(&entry);
    entry.ff_reserved=0;status=native_fs_findfirst(pattern,RM_FIND_FILES,&entry);unsigned first=1;
    while(!status){
        /* The first entry is intentionally not subjected to the later
         * exact hidden/system attribute exclusions. */
        if(first||(entry.ff_attrib!=2 && entry.ff_attrib!=4)){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length <= RM_JOIN_LIMIT){
                name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
                RM_FORMAT((unsigned)display,BBK_FILES_TEXT(file_item),(unsigned)name);
                add_item(position++,(unsigned)display);
            }
        }
        first=0;reset_countdowns();status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
}

RM_FN(native_resource_PopulateAndSelect)
unsigned native_resource_PopulateAndSelect(unsigned path,unsigned selected_name)
{
    struct ffblk entry;char pattern[RM_PATH_BYTES],name[RM_PATH_BYTES],display[RM_PATH_BYTES];unsigned position=0,serial=0,selected=0;name[0]=0;
    /* Native's selected slot is never initialized when no matching file is
     * found. The final safe C returns deterministic zero in that case;
     * those observations are kept separate from factory return equivalence. */
    RM_FORMAT((unsigned)pattern,BBK_FILES_TEXT(pattern),path);
    if(!at_root(path)){add_item(position++,BBK_FILES_TEXT(parent));serial=1;}
    entry.ff_reserved=0;int status=native_fs_findfirst(pattern,RM_FIND_DIRECTORIES,&entry);
    while(!status){
        unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
        length+=native_runtime_strlen(path);
        if(length <= RM_JOIN_LIMIT){
            name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
            RM_FORMAT((unsigned)display,BBK_FILES_TEXT(folder_item),(unsigned)name);
            add_item(position++,(unsigned)display);++serial;
        }
        status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);
    entry.ff_reserved=0;status=native_fs_findfirst(pattern,RM_FIND_FILES,&entry);unsigned first=1;
    while(!status){
        unsigned eligible=1;
        if(!first && (entry.ff_attrib==2||entry.ff_attrib==4))eligible=0;
        if(eligible){
            unsigned length=native_runtime_strlen((unsigned)entry.ff_name);
            length+=native_runtime_strlen(path);
            if(length <= RM_JOIN_LIMIT){
                unsigned compare_name;
                if(!first && entry.ff_attrib==16){
                    RM_FORMAT((unsigned)display,BBK_FILES_TEXT(folder_item),(unsigned)entry.ff_name);
                    compare_name=(unsigned)name;
                }else{
                    name[0]=0;native_runtime_strcat((unsigned)name,(unsigned)entry.ff_name);
                    RM_FORMAT((unsigned)display,BBK_FILES_TEXT(file_item),(unsigned)name);
                    compare_name=(unsigned)name;
                }
                if(!native_runtime_strcmp(compare_name,selected_name))selected=serial;
                add_item(position++,(unsigned)display);++serial;
            }
        }
        first=0;status=native_fs_findnext(&entry);
    }
    native_fs_findclose(&entry);return selected;
}

RM_FN(native_resource_DestinationExists)
unsigned native_resource_DestinationExists(unsigned path,unsigned name)
{
    unsigned length=native_runtime_strlen(path);length+=native_runtime_strlen(name);
    if(length > RM_JOIN_LIMIT)return 1;
    char full[RM_PATH_BYTES];struct ffblk entry;
    RM_FORMAT((unsigned)full,BBK_FILES_TEXT(concat),path,name);
    struct u_FAT_FILE *file=native_fs_fopen(full,(const char*)BBK_FILES_TEXT(read_binary));
    if(file){native_fs_fclose(file);return 1;}
    entry.ff_reserved=0;int status=native_fs_findfirst(full,RM_FIND_FILES,&entry);
    native_fs_findclose(&entry);return !status;
}

RM_FN(native_resource_Navigate)
void native_resource_Navigate(unsigned window,unsigned name)
{
    if(!name)return;
    unsigned length;
    if(RM_B(name)=='[' && RM_B(name+native_runtime_strlen(name)-1u)==']'){
        unsigned depth=RM_RAM.Depth;
        if((int)depth < RM_HISTORY_SLOTS){
            unsigned selected=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
            depth=RM_RAM.Depth;RM_W(RM_ADDR(RM_RAM.SelectionHistory)+depth*sizeof(RM_RAM.SelectionHistory[0]))=selected;
        }
        RM_RAM.Depth=depth+1u;
        length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(name);
        if(length > RM_NAVIGATION_LIMIT){RM_MESSAGE_BOX(window,BBK_FILES_TEXT(out_of_range),BBK_FILES_TEXT(notice),0x100000);return;}
        native_runtime_strcat(RM_ADDR(RM_RAM.CurrentPath),name+1u);
        length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));RM_B(RM_ADDR(RM_RAM.CurrentPath)+length-1u)=0;
        native_runtime_strcat(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(separator));
        native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);
        native_gui_SendMessage(RM_RAM.PathEdit,BBK_MSG_SETTEXT,1,RM_ADDR(RM_RAM.CurrentPath));
        native_gui_SetFocus(RM_RAM.ListHandle);
        RM_RAM.AtRoot=at_root(RM_ADDR(RM_RAM.CurrentPath));native_resource_PopulateList(RM_ADDR(RM_RAM.CurrentPath));
        native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,0,0);return;
    }
    if(native_runtime_strcmp(name,BBK_FILES_TEXT(parent)))return;
    length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));
    /* Factory ROM holds CurrentPath minus two, not a path pointer. */
    unsigned cursor=length+RM_W(BBK_FILES_TEXT(parent_path_bias));
    if(cursor && RM_B(cursor)){
        while(cursor && RM_B(cursor) && RM_B(cursor)!='\\')--cursor;
        if(cursor && RM_B(cursor))RM_B(cursor+1u)=0;
    }
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);
    native_gui_SendMessage(RM_RAM.PathEdit,BBK_MSG_SETTEXT,1,RM_ADDR(RM_RAM.CurrentPath));
    native_gui_SetFocus(RM_RAM.ListHandle);
    RM_RAM.AtRoot=at_root(RM_ADDR(RM_RAM.CurrentPath));native_resource_PopulateList(RM_ADDR(RM_RAM.CurrentPath));
    unsigned depth=RM_RAM.Depth;
    if((int)depth > RM_HISTORY_SLOTS)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,0,0);
    else if((int)depth>0)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,RM_W(RM_ADDR(RM_RAM.SelectionHistory)+(depth-1u)*sizeof(RM_RAM.SelectionHistory[0])),0);
    else return;
    RM_RAM.Depth=RM_RAM.Depth-1u;
}
