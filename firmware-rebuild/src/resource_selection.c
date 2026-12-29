/* SPDX-License-Identifier: Apache-2.0 - clipboard and rename transaction. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "resource_state.h"
static void selected_name(void)
{
    unsigned index=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
    RM_RAM.SelectedIndex=index;
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETTEXT,(unsigned)(short)index,RM_ADDR(RM_RAM.SelectedName));
}
static unsigned bracketed(unsigned name)
{return RM_B(name)=='[' && RM_B(name+native_runtime_strlen(name)-1u)==']';}
static void warning(unsigned window,unsigned text)
{RM_MESSAGE_BOX(window,text,BBK_FILES_TEXT(notice),0x100000);}

RM_FN(native_resource_StageClipboard)
void native_resource_StageClipboard(unsigned window)
{
    RM_RAM.ClipboardPath[0]=0;RM_RAM.ClipboardName[0]=0;selected_name();
    if(!native_runtime_strcmp(RM_ADDR(RM_RAM.SelectedName),BBK_FILES_TEXT(parent)))return;
    if(bracketed(RM_ADDR(RM_RAM.SelectedName))){warning(window,BBK_FILES_TEXT(no_copy_folder));return;}
    unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.SelectedName));
    if(length > RM_JOIN_LIMIT){warning(window,BBK_FILES_TEXT(copy_error));return;}
    RM_RAM.ClipboardPath[0]=0;RM_RAM.ClipboardName[0]=0;
    native_runtime_strcat(RM_ADDR(RM_RAM.ClipboardPath),RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat(RM_ADDR(RM_RAM.ClipboardName),RM_ADDR(RM_RAM.SelectedName));
    warning(window,BBK_FILES_TEXT(pick_target));
}

RM_FN(native_resource_RenameSelection)
void native_resource_RenameSelection(unsigned window)
{
    selected_name();
    if(!native_runtime_strcmp(RM_ADDR(RM_RAM.SelectedName),BBK_FILES_TEXT(parent)))return;
    if(bracketed(RM_ADDR(RM_RAM.SelectedName))){warning(window,BBK_FILES_ACTION(no_rename_folder));return;}
    if(!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_lower),8)||!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_upper),8)){
        warning(window,BBK_FILES_ACTION(rename_protected));return;
    }
    char old_path[RM_PATH_BYTES],new_path[RM_PATH_BYTES];old_path[0]=0;
    native_runtime_strcat((unsigned)old_path,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)old_path,RM_ADDR(RM_RAM.SelectedName));
    if(native_fs_access(old_path,2)){warning(window,BBK_FILES_ACTION(unavailable));return;}
    if(RM_MESSAGE_BOX(window,BBK_FILES_ACTION(confirm_rename),BBK_FILES_TEXT(notice),0x102)!=6)return;
    native_runtime_strcpy(RM_ADDR(RM_RAM.RenameText),RM_ADDR(RM_RAM.SelectedName));native_resource_RunRenameWindow();
    if(RM_RAM.RenameAccepted!=1 || !native_runtime_strcmp(RM_ADDR(RM_RAM.SelectedName),RM_ADDR(RM_RAM.RenameText)))return;
    unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.SelectedName));
    if(length > RM_JOIN_LIMIT){warning(window,BBK_FILES_ACTION(too_long));return;}
    length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.RenameText));
    if(length > RM_JOIN_LIMIT){warning(window,BBK_FILES_ACTION(too_long));return;}
    old_path[0]=0;native_runtime_strcat((unsigned)old_path,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)old_path,RM_ADDR(RM_RAM.SelectedName));
    new_path[0]=0;native_runtime_strcat((unsigned)new_path,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)new_path,RM_ADDR(RM_RAM.RenameText));
    if(native_fs_rename(old_path,new_path)==-1){warning(window,BBK_FILES_ACTION(rename_failed));return;}
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);native_resource_PopulateList(RM_ADDR(RM_RAM.CurrentPath));
    int count=(int)(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCOUNT,0,0);
    for(int i=0;i<count;++i){
        native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETTEXT,(unsigned)i,(unsigned)old_path);
        if(!native_runtime_strcmp((unsigned)old_path,RM_ADDR(RM_RAM.RenameText))){RM_RAM.SelectedIndex=(unsigned)i;break;}
    }
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,(unsigned)(short)RM_RAM.SelectedIndex,0);
}

RM_FN(native_resource_DeleteSelection)
void native_resource_DeleteSelection(unsigned window)
{
    RM_RAM.DeleteSkipSelection=0;selected_name();
    if(!native_runtime_strcmp(RM_ADDR(RM_RAM.SelectedName),BBK_FILES_TEXT(parent)))return;
    char full[RM_PATH_BYTES],inner[RM_PATH_BYTES];unsigned directory=bracketed(RM_ADDR(RM_RAM.SelectedName));
    if(directory){
        native_runtime_strcpy((unsigned)inner,RM_ADDR(RM_RAM.SelectedName));
        unsigned closing=native_runtime_strrchr((unsigned)inner,']');RM_B(closing)=0;
        if(!native_runtime_strcmp((unsigned)inner+1,BBK_FILES_TEXT(system)) ||
           !native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_lower),8) || !native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_upper),8)){
            warning(window,BBK_FILES_TEXT(delete_protected));RM_B(closing)=']';return;
        }
    }else{
        if(!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_lower),8)||!native_runtime_strncmp(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(system_upper),8)){
            warning(window,BBK_FILES_TEXT(delete_protected));return;
        }
        unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen(RM_ADDR(RM_RAM.SelectedName));
        if(length > RM_JOIN_LIMIT){warning(window,BBK_FILES_TEXT(delete_error));return;}
        full[0]=0;native_runtime_strcat((unsigned)full,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)full,RM_ADDR(RM_RAM.SelectedName));
        if(native_fs_access(full,2)){warning(window,BBK_FILES_TEXT(file_busy));return;}
    }
    if(RM_MESSAGE_BOX(window,BBK_FILES_TEXT(confirm_delete),BBK_FILES_TEXT(notice),0x102)!=6)return;
    if(directory){
        unsigned length=native_runtime_strlen(RM_ADDR(RM_RAM.CurrentPath));length+=native_runtime_strlen((unsigned)inner+1);
        if(length > RM_JOIN_LIMIT){warning(window,BBK_FILES_TEXT(delete_error));return;}
        full[0]=0;native_runtime_strcat((unsigned)full,RM_ADDR(RM_RAM.CurrentPath));native_runtime_strcat((unsigned)full,(unsigned)inner+1);
        native_resource_DeleteDirectory(window,(unsigned)full);
    }else if(native_fs_remove(full)==-1){warning(window,BBK_FILES_TEXT(file_busy));return;}
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);native_resource_PopulateList(RM_ADDR(RM_RAM.CurrentPath));
    int count=(int)(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCOUNT,0,0);
    if(!directory && RM_RAM.DeleteSkipSelection)return;
    int selected=(short)RM_RAM.SelectedIndex;if(selected>=count)--selected;
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,(unsigned)selected,0);
}
