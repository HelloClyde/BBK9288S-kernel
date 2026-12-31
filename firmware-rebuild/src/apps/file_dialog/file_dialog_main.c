/* SPDX-License-Identifier: Apache-2.0
 * FileDialog main procedure, ordered message/selection state and painting. */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "file_dialog_controls.h"
#include "native_file_windows.h"
#include "file_dialog_state.h"
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#include "fs_attributes_abi.h"
#undef FN
#define FN(n) __attribute__((section(".c_" #n)))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define INFO ((FileDialogInfo*)FD_ADDRESS(Info.sdk))
#define LIST FD_RAM.Controls.list
#define EDIT FD_RAM.Controls.edit
#define DIRECTORY_EDIT FD_RAM.Controls.directory_edit
extern volatile struct native_gui_device_context *native_gui_BeginPaint(unsigned);
extern void native_gui_EndPaint(unsigned,volatile struct native_gui_device_context*);
#include "native_runtime_bytes.h"
#include "native_gui_caret_dialog.h"
#include "native_gui_help.h"
#include "native_gui_image_area.h"

static int in_rectangle(FileButtonAddress address,int x,int y,enum FileDialogRightEdge edge)
{
    return file_dialog_hit(FD_BOX_AT(address),x,y,edge);
}
static void part(unsigned dc,FileButtonAddress rectangle,unsigned image,unsigned width_add,unsigned height_add,int source_x,int source_y)
{
    unsigned right=(unsigned)FD_BOX_AT(rectangle)->right,left=(unsigned)FD_BOX_AT(rectangle)->left;
    unsigned width=right-left+width_add;
    unsigned bottom=(unsigned)FD_BOX_AT(rectangle)->bottom,top=(unsigned)FD_BOX_AT(rectangle)->top;
    unsigned height=bottom-top+height_add;
    native_gui_PutSubImageArea((int)dc,(int)left,(int)top,(int)width,(int)height,
                                     (unsigned char*)image,source_x,source_y);
}
static void paint(unsigned window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_PutImageArea((int)(unsigned)dc,0,0,160,200,(unsigned char*)BBK_FD_IMAGE(background));
    if(FD_RAM.Info.words.open){
        if(FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT){
            if(FD_RAM.MultiSelect)part((unsigned)dc,BBK_FD_BOUNDS(BBK_FD_TOGGLE),BBK_FD_IMAGE(multi_pressed),1,1,0,0);
        }else native_gui_PutImageArea((int)(unsigned)dc,FD_BUTTON(BBK_FD_MULTI_BAR)->left,
                    FD_BUTTON(BBK_FD_MULTI_BAR)->top,0,0,(unsigned char*)BBK_FD_IMAGE(open));
    }else native_gui_PutImageArea((int)(unsigned)dc,FD_BUTTON(BBK_FD_BAR)->left,
                    FD_BUTTON(BBK_FD_BAR)->top,0,0,(unsigned char*)BBK_FD_IMAGE(save));
    native_gui_EndPaint(window,dc);
    native_gui_UpdateWindow(DIRECTORY_EDIT,1);
    native_gui_UpdateWindow(EDIT,1);
    native_gui_UpdateWindow(LIST,1);
}
static void hover(unsigned window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    int x=(int)FD_RAM.Action.x,y=(int)FD_RAM.Action.y;
    if(in_rectangle(FD_WINDOW_ADDR(upper),x,y,FD_RIGHT_INCLUDED))
        part((unsigned)dc,FD_WINDOW_ADDR(upper),BBK_FD_IMAGE(upper),0,0,0,0);
    else {
        FileButtonAddress chosen=0;
        unsigned image=0;
        int source_x=0;
        if(FD_RAM.Info.words.open==1u && (FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT)){
            if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_MULTI_OK),x,y,FD_RIGHT_INCLUDED)) {
                chosen=BBK_FD_BOUNDS(BBK_FD_MULTI_OK);
                source_x=(int)((unsigned)FD_BOX_AT(chosen)->left-(unsigned)FD_BUTTON(BBK_FD_MULTI_BAR)->left);
            }
            else if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_TOGGLE),x,y,FD_RIGHT_EXCLUDED))
                chosen=BBK_FD_BOUNDS(BBK_FD_TOGGLE);
            else if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL),x,y,FD_RIGHT_EXCLUDED)) {
                chosen=BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL);
                source_x=(int)((unsigned)FD_BOX_AT(chosen)->left-(unsigned)FD_BUTTON(BBK_FD_MULTI_BAR)->left);
            }
            if(chosen)image=BBK_FD_IMAGE(multi);
        }
        if(!chosen && FD_RAM.Info.words.open==1u && !(FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT)){
            if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_OK),x,y,FD_RIGHT_INCLUDED))chosen=BBK_FD_BOUNDS(BBK_FD_OK);
            else if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,FD_RIGHT_INCLUDED))chosen=BBK_FD_BOUNDS(BBK_FD_CANCEL);
            if(chosen) {
                image=BBK_FD_IMAGE(open);
                source_x=(int)((unsigned)FD_BOX_AT(chosen)->left-(unsigned)FD_BUTTON(BBK_FD_BAR)->left);
            }
        }
        if(!chosen && !FD_RAM.Info.words.open){
            if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_OK),x,y,FD_RIGHT_INCLUDED))chosen=BBK_FD_BOUNDS(BBK_FD_OK);
            else if(in_rectangle(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,FD_RIGHT_INCLUDED))chosen=BBK_FD_BOUNDS(BBK_FD_CANCEL);
            if(chosen) {
                image=BBK_FD_IMAGE(save);
                source_x=(int)((unsigned)FD_BOX_AT(chosen)->left-(unsigned)FD_BUTTON(BBK_FD_BAR)->left);
            }
        }
        if(chosen)part((unsigned)dc,chosen,image,1,1,source_x,0);
    }
    FD_RAM.Action.y=0;FD_RAM.Action.x=0;
    native_gui_SetInstantPaint(0);native_gui_EndPaint(window,dc);
}
static void send_completion(unsigned window,int result,unsigned post)
{
    unsigned selected;
    if(result==-2 || result==-4)selected=2;
    else if(result==2)selected=1;
    else return;
    unsigned detail=selected==2u?(unsigned)result:0;
    if(post)native_gui_PostMessage(window,BBK_MSG_CLOSE,selected,detail);
    else native_gui_SendMessage(window,BBK_MSG_CLOSE,selected,detail);
}
static int initialize(unsigned window,unsigned parameter)
{
    FD_RAM.AllowNotification=1;FD_RAM.ReturnDown=0;FD_RAM.AwaitSecondClick=0;FD_RAM.PointerDown=0;
    FD_RAM.Action.selected=~0u;FD_RAM.Action.previous=~0u;FD_RAM.ResetAfterBuffer=0;
    FD_RAM.ListEnabled=1;FD_WINDOWS.path_kind=1;FD_WINDOWS.parent_enabled=1;
    FD_RAM.DirectoryBytes=0;FD_RAM.ResetAfterBytes=0;FD_RAM.Paths.working=0;
    FD_RAM.MultiSelect=0;FD_RAM.ResetAfterMode=0;FD_WINDOWS.reload_pending=0;
    FD_RAM.Counts.directories=0;FD_RAM.Counts.files=0;FD_WINDOWS.filter_match=0;
    FD_RAM.SelectedFiles=0;FD_RAM.FolderSuffix=0;BYTE(FD_ADDRESS(LastDirectory))=0;
    native_runtime_memset(((unsigned)&native_filedlg_FilterOffsets),0,sizeof(native_filedlg_FilterOffsets));
    FD_RAM.Action.y=0;FD_RAM.Action.x=0;
    LIST=native_gui_GetDlgItem(window,FD_ID_FILES);if(!LIST)native_gui_EndDialog(window,2);
    DIRECTORY_EDIT=native_gui_GetDlgItem(window,FD_ID_DIRECTORY);if(!DIRECTORY_EDIT)native_gui_EndDialog(window,2);
    EDIT=native_gui_GetDlgItem(window,FD_ID_FILENAME);if(!EDIT)native_gui_EndDialog(window,2);
    FD_RAM.Request=parameter;
    volatile FileDialogInfo *source=(volatile FileDialogInfo*)parameter;
    if(!source->defualtDir)FD_RAM.Directory=0;
    else {
        if(native_fs_access(source->defualtDir,0)==-1)
            ((volatile FileDialogInfo*)FD_RAM.Request)->defualtDir=(char*)BBK_FD_ROM(root);
        unsigned path=(unsigned)((volatile FileDialogInfo*)FD_RAM.Request)->defualtDir;
        unsigned bytes=FD_RAM.DirectoryBytes+1u+native_runtime_strlen(path);
        FD_RAM.DirectoryBytes=bytes;
        FD_RAM.Directory=native_runtime_malloc(bytes);
        if(!FD_RAM.Directory){native_gui_SendMessage(window,BBK_MSG_CLOSE,(unsigned)-2,0);return 0;}
        native_runtime_strcpy(FD_RAM.Directory,(unsigned)((volatile FileDialogInfo*)FD_RAM.Request)->defualtDir);
    }
    source=(volatile FileDialogInfo*)FD_RAM.Request;
    FD_RAM.Info.words.attrib=source->attrib;FD_RAM.Info.words.open=source->bOpenFileDlg;
    FD_RAM.Info.words.flags=(unsigned)source->dwFlags;FD_RAM.Info.words.extension=(unsigned)source->ext;
    FD_RAM.Info.words.name=(unsigned)source->fileName;FD_RAM.Info.words.limit=(unsigned)source->num;
    FD_RAM.Info.words.filter=(unsigned)source->filter;FD_RAM.Info.words.directory=FD_RAM.Directory;
    unsigned bytes=native_runtime_strlen(FD_RAM.Info.words.directory);
    BYTE(FD_RAM.Info.words.directory+bytes-1u)=0;
    bytes=native_runtime_strlen(FD_RAM.Info.words.directory);BYTE(FD_RAM.Info.words.directory+bytes)=92;
    int result=(int)native_filedlg_ClassifyPath(FD_RAM.Info.words.directory);FD_WINDOWS.path_kind=(unsigned)result;
    if(result==-2)native_gui_SendMessage(window,BBK_MSG_CLOSE,2,(unsigned)result);
    native_filedlg_PrepareFilter(FD_RAM.Info.words.filter);
    result=native_filedlg_ScanDirectory(window,INFO,0);
    if(result==-2)native_gui_SendMessage(window,BBK_MSG_CLOSE,2,(unsigned)result);
    native_gui_SetFocus(LIST);return 1;
}
static int reload(unsigned window)
{
    unsigned top=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETTOPINDEX,0,0);
    unsigned selection=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETCURSEL,0,0);
    native_gui_SendMessage(LIST,BBK_MSG_LB_RESETCONTENT,0,0);
    int result=native_filedlg_ScanDirectory(window,INFO,0);
    if(result==-2){native_gui_SendMessage(window,BBK_MSG_CLOSE,2,(unsigned)result);return 0;}
    native_gui_SendMessage(LIST,BBK_MSG_LB_SETTOPINDEX,top,0);
    native_gui_SendMessage(LIST,BBK_MSG_LB_SETCURSEL,selection,0);
    return 1;
}
static void selected_names(unsigned window)
{
    int result=native_filedlg_SyncSelectedNames(LIST,EDIT);
    if(result==-2)native_gui_SendMessage(window,BBK_MSG_CLOSE,2,(unsigned)result);
}
static void command(unsigned window,unsigned wp)
{
    if(FD_RAM.ReturnDown==1)return;
    unsigned id=(unsigned short)wp,notification=wp>>16;
    if(id==FD_ID_FILENAME && notification==CONTROL_SIG_EDIT_CLICKED){
        native_runtime_memset(FD_ADDRESS(EditBuffer),0,sizeof(FD_RAM.EditBuffer));
        native_gui_SendDlgItemMessage((int)window,(int)id,BBK_MSG_GETTEXT,3000,FD_ADDRESS(EditBuffer));
        if(*(volatile signed char*)FD_ADDRESS(EditBuffer)==34)return;
        if(native_filedlg_RunNameDialog(window,FD_ADDRESS(EditBuffer),FD_RAM.Info.words.filter)==1){
            native_gui_SendMessage(EDIT,BBK_MSG_SETTEXT,0,FD_ADDRESS(EditBuffer));
            native_gui_SendMessage(EDIT,CONTROL_MSG_EDIT_MOVECARET,0,0);
        }
        native_gui_SetFocus(LIST);return;
    }
    if(id!=FD_ID_FILES)return;
    if(notification==BBK_SIG_LB_SELCHANGE){
        if(!FD_RAM.AllowNotification){FD_RAM.AllowNotification=1;return;}
        if(FD_RAM.ListEnabled==1u){
            unsigned item=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETCURSEL,0,0);FD_RAM.Action.selected=item;
            if(item!=FD_RAM.Action.previous){FD_RAM.AwaitSecondClick=0;FD_RAM.Action.previous=item;}
        }
        if(FD_WINDOWS.reload_pending==1){
            if((int)(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETSELCOUNT,0,0)>1 && !reload(window))return;
            FD_WINDOWS.reload_pending=0;
        }
        selected_names(window);return;
    }
    if(notification!=BBK_SIG_LB_CLICKED)return;
    unsigned count=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETSELCOUNT,0,0);
    if(FD_WINDOWS.reload_pending==1 && (int)count>1 && !reload(window))return;
    if(FD_RAM.ListEnabled==1u){
        if(!FD_RAM.AwaitSecondClick){
            FD_RAM.AwaitSecondClick=1;
            unsigned item=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETCURSEL,0,0);
            FD_RAM.Action.previous=item;FD_RAM.Action.selected=item;
        }else if(FD_RAM.AwaitSecondClick==1){
            unsigned item=(unsigned)native_gui_SendMessage(LIST,BBK_MSG_LB_GETCURSEL,0,0);FD_RAM.Action.selected=item;
            if(item!=~0u && item==FD_RAM.Action.previous){
                send_completion(window,native_filedlg_CommitSelection(window,INFO),1);
                FD_RAM.AllowNotification=0;FD_RAM.AwaitSecondClick=0;
                FD_RAM.Action.previous=~0u;FD_RAM.Action.selected=~0u;
                return;
            }
        }
    }
    if(!FD_RAM.ListEnabled || FD_RAM.Action.previous==~0u || FD_RAM.Action.selected==~0u){
        FD_RAM.AwaitSecondClick=0;FD_RAM.Action.previous=~0u;FD_RAM.Action.selected=~0u;
    }else if(FD_RAM.Action.selected!=FD_RAM.Action.previous)FD_RAM.Action.previous=FD_RAM.Action.selected;
    FD_WINDOWS.reload_pending=0;selected_names(window);
}

FN(native_filedlg_MainProc)
int native_filedlg_MainProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_INITDIALOG:if(initialize(window,lp))return 1;break;
    case BBK_MSG_PAINT:paint(window);break;
    case BBK_MSG_MOUSEMOVEIN:if(!wp)hover(window);break;
    case BBK_MSG_LBUTTONDOWN: {
        FD_RAM.Action.x=(unsigned short)lp;FD_RAM.Action.y=lp>>16;FD_RAM.PointerDown=1;
        int result=native_filedlg_HandlePointer(window,message,wp,lp);
        if(result==-2 || result==-4)send_completion(window,result,1);
        break;
    }
    case BBK_MSG_LBUTTONUP:
        if(FD_RAM.PointerDown){
            FD_RAM.PointerDown=0;send_completion(window,native_filedlg_HandlePointer(window,message,wp,lp),1);
        }
        break;
    case BBK_MSG_COMMAND:command(window,wp);break;
    case FD_MSG_ENABLE_MULTIPLE:
        if(FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT)native_gui_IncludeWindowStyle(LIST,BBK_STY_LB_MULTIPLESEL);
        FD_RAM.ListEnabled=0;break;
    case FD_MSG_DISABLE_MULTIPLE:
        if(FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT)native_gui_ExcludeWindowStyle(LIST,BBK_STY_LB_MULTIPLESEL);
        FD_WINDOWS.reload_pending=1;FD_RAM.ListEnabled=1;break;
    case BBK_MSG_KEYDOWN:
        if(wp==BBK_SCANCODE_ENTER)FD_RAM.ReturnDown=1;
        else if(wp==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_CLOSE,2,0);
        break;
    case BBK_MSG_KEYUP:
        if(FD_RAM.ReturnDown==1 && wp==BBK_SCANCODE_ENTER)send_completion(window,native_filedlg_CommitSelection(window,INFO),0);
        FD_RAM.ReturnDown=0;break;
    case BBK_MSG_HELP: {
        unsigned help;
        if(FD_RAM.Info.words.open)help=(FD_RAM.Info.words.flags&FD_ALLOW_MULTISELECT)?BBK_FD_ROM(multi_open_help):BBK_FD_ROM(open_help);
        else help=BBK_FD_ROM(save_help);
        native_gui_Help((int)window,(unsigned char*)help);break;
    }
    case BBK_MSG_CLOSE:
        if(FD_RAM.Directory){native_runtime_free(FD_RAM.Directory);FD_RAM.Directory=0;}
        if(!wp)wp=2;
        if(wp==2){
            native_gui_FDlg_MemFree((FileDialogPath*)FD_RAM.Paths.working);
            FD_RAM.Paths.working=0;FD_RAM.Paths.head=0;
        }else{FD_RAM.Paths.head=FD_RAM.Paths.working;FD_RAM.Paths.working=0;}
        native_gui_EndDialog(window,wp);return 0;
    }
    return (unsigned)native_gui_DefaultDialogProc(window,message,wp,lp);
}

/* Per-object NOLOAD storage. No implicit reset or clearing. */
__attribute__((used,aligned(4),section(".bss.native_filedlg_Controls")))
__typeof__(native_filedlg_Controls) native_filedlg_Controls;
_Static_assert(sizeof(native_filedlg_Controls)==12,"native_filedlg_Controls extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_EditBuffer")))
__typeof__(native_filedlg_EditBuffer) native_filedlg_EditBuffer;
_Static_assert(sizeof(native_filedlg_EditBuffer)==1024,"native_filedlg_EditBuffer extent");
__attribute__((used,aligned(1),section(".bss.native_filedlg_ResetAfterBuffer")))
__typeof__(native_filedlg_ResetAfterBuffer) native_filedlg_ResetAfterBuffer;
_Static_assert(sizeof(native_filedlg_ResetAfterBuffer)==1,"native_filedlg_ResetAfterBuffer extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Action")))
__typeof__(native_filedlg_Action) native_filedlg_Action;
_Static_assert(sizeof(native_filedlg_Action)==16,"native_filedlg_Action extent");
__attribute__((used,aligned(1),section(".bss.native_filedlg_PointerDown")))
__typeof__(native_filedlg_PointerDown) native_filedlg_PointerDown;
_Static_assert(sizeof(native_filedlg_PointerDown)==1,"native_filedlg_PointerDown extent");
__attribute__((used,aligned(1),section(".bss.native_filedlg_ReturnDown")))
__typeof__(native_filedlg_ReturnDown) native_filedlg_ReturnDown;
_Static_assert(sizeof(native_filedlg_ReturnDown)==1,"native_filedlg_ReturnDown extent");
__attribute__((used,aligned(1),section(".bss.native_filedlg_AllowNotification")))
__typeof__(native_filedlg_AllowNotification) native_filedlg_AllowNotification;
_Static_assert(sizeof(native_filedlg_AllowNotification)==1,"native_filedlg_AllowNotification extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_NameDialog")))
__typeof__(native_filedlg_NameDialog) native_filedlg_NameDialog;
_Static_assert(sizeof(native_filedlg_NameDialog)==20,"native_filedlg_NameDialog extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Extensions")))
__typeof__(native_filedlg_Extensions) native_filedlg_Extensions;
_Static_assert(sizeof(native_filedlg_Extensions)==400,"native_filedlg_Extensions extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_OriginalName")))
__typeof__(native_filedlg_OriginalName) native_filedlg_OriginalName;
_Static_assert(sizeof(native_filedlg_OriginalName)==1024,"native_filedlg_OriginalName extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Info")))
__typeof__(native_filedlg_Info) native_filedlg_Info;
_Static_assert(sizeof(native_filedlg_Info)==32,"native_filedlg_Info extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Request")))
__typeof__(native_filedlg_Request) native_filedlg_Request;
_Static_assert(sizeof(native_filedlg_Request)==4,"native_filedlg_Request extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Paths")))
__typeof__(native_filedlg_Paths) native_filedlg_Paths;
_Static_assert(sizeof(native_filedlg_Paths)==12,"native_filedlg_Paths extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Counts")))
__typeof__(native_filedlg_Counts) native_filedlg_Counts;
_Static_assert(sizeof(native_filedlg_Counts)==8,"native_filedlg_Counts extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_FilterOffsets")))
__typeof__(native_filedlg_FilterOffsets) native_filedlg_FilterOffsets;
_Static_assert(sizeof(native_filedlg_FilterOffsets)==100,"native_filedlg_FilterOffsets extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_MultiSelect")))
__typeof__(native_filedlg_MultiSelect) native_filedlg_MultiSelect;
_Static_assert(sizeof(native_filedlg_MultiSelect)==4,"native_filedlg_MultiSelect extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_ResetAfterMode")))
__typeof__(native_filedlg_ResetAfterMode) native_filedlg_ResetAfterMode;
_Static_assert(sizeof(native_filedlg_ResetAfterMode)==4,"native_filedlg_ResetAfterMode extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_Directory")))
__typeof__(native_filedlg_Directory) native_filedlg_Directory;
_Static_assert(sizeof(native_filedlg_Directory)==4,"native_filedlg_Directory extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_DirectoryBytes")))
__typeof__(native_filedlg_DirectoryBytes) native_filedlg_DirectoryBytes;
_Static_assert(sizeof(native_filedlg_DirectoryBytes)==4,"native_filedlg_DirectoryBytes extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_ResetAfterBytes")))
__typeof__(native_filedlg_ResetAfterBytes) native_filedlg_ResetAfterBytes;
_Static_assert(sizeof(native_filedlg_ResetAfterBytes)==4,"native_filedlg_ResetAfterBytes extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_SelectedFiles")))
__typeof__(native_filedlg_SelectedFiles) native_filedlg_SelectedFiles;
_Static_assert(sizeof(native_filedlg_SelectedFiles)==4,"native_filedlg_SelectedFiles extent");
__attribute__((used,aligned(1),section(".bss.native_filedlg_AwaitSecondClick")))
__typeof__(native_filedlg_AwaitSecondClick) native_filedlg_AwaitSecondClick;
_Static_assert(sizeof(native_filedlg_AwaitSecondClick)==1,"native_filedlg_AwaitSecondClick extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_LastDirectory")))
__typeof__(native_filedlg_LastDirectory) native_filedlg_LastDirectory;
_Static_assert(sizeof(native_filedlg_LastDirectory)==1024,"native_filedlg_LastDirectory extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_FolderSuffix")))
__typeof__(native_filedlg_FolderSuffix) native_filedlg_FolderSuffix;
_Static_assert(sizeof(native_filedlg_FolderSuffix)==4,"native_filedlg_FolderSuffix extent");
__attribute__((used,aligned(4),section(".bss.native_filedlg_ListEnabled")))
__typeof__(native_filedlg_ListEnabled) native_filedlg_ListEnabled;
_Static_assert(sizeof(native_filedlg_ListEnabled)==4,"native_filedlg_ListEnabled extent");
