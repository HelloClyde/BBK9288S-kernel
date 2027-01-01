/* SPDX-License-Identifier: Apache-2.0 - original resource manager dispatch. */
#include "native_resource_window_rom.h"
#include "native_screen_layout.h"
#include "resource_manager_abi.h"
#include "resource_state.h"

static void mouse_position(unsigned position)
{RM_RAM.Toolbar.x=(unsigned short)position;RM_RAM.Toolbar.y=(unsigned short)(position>>16);}
static unsigned selected_text(unsigned output)
{
    unsigned selected=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
    RM_RAM.SelectedIndex=(unsigned short)selected;
    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETTEXT,(unsigned)(short)selected,output);
    return selected;
}

RM_FN(native_resource_window_proc)
int native_resource_window_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:{
        RM_RAM.RescanOnClose=0;RM_RAM.ToolbarPressed=0;
        RM_RAM.VolumeCount.directories=0;RM_RAM.VolumeCount.files=0;RM_RAM.SelectionHistory[0]=0;RM_RAM.Depth=0;
        native_resource_PaintBackground(window);RM_RAM.Toolbar.press_item=0xffffffffu;
        native_runtime_strcpy(RM_ADDR(RM_RAM.CurrentPath),BBK_FILES_TEXT(root_upper));
        RM_RAM.NavigationName[0]=0;RM_RAM.Activation.current=0;RM_RAM.Activation.previous=0;
        RM_RAM.ClipboardPath[0]=0;RM_RAM.ClipboardName[0]=0;
        RM_RAM.ListHandle=native_resource_CreateList(window);
        native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_RESETCONTENT,0,0);
        native_resource_PopulateList(BBK_FILES_TEXT(root_lower));
        native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_SETCURSEL,0,0);RM_RAM.AtRoot=1;
        unsigned width=RM_W(BBK_SCREEN_WIDTH_ADDR);
        unsigned edit=native_gui_CreateWindowEx(BBK_FILES_TEXT(edit),BBK_FILES_TEXT(empty),
            BBK_WS_CHILD | BBK_WS_VISIBLE | BBK_STY_EDIT_BASELINE,0,RM_ID_PATH,0,0,(int)width,RM_PATH_HEIGHT,window,0);
        RM_RAM.PathEdit=edit;if(edit==0xffffffffu)return edit;
        native_gui_SendMessage(edit,BBK_MSG_EDIT_LIMITTEXT,RM_PATH_BYTES,1);
        native_gui_SendMessage(RM_RAM.PathEdit,BBK_MSG_SETTEXT,1,BBK_FILES_TEXT(root_upper));
        native_gui_SetFocus(RM_RAM.ListHandle);break;
    }
    case BBK_MSG_PAINT:
        native_resource_PaintBitmap(window,BBK_FILES_IMAGE(toolbar),0,RM_BAR_TOP,RM_BAR_WIDTH,RM_BAR_HEIGHT);break;
    case BBK_MSG_LBUTTONDOWN:{
        native_gui_SendMessage(window,BBK_MSG_PAINT,0,0);mouse_position(lp);
        int item=native_resource_HitToolbar(RM_RAM.Toolbar.x,RM_RAM.Toolbar.y);
        RM_RAM.Toolbar.press_item=(unsigned)item;
        if(item!=-1){RM_RAM.ToolbarPressed=1;native_resource_PaintToolbar(window,(unsigned)item);}
        break;
    }
    case BBK_MSG_MOUSEMOVEIN:{
        mouse_position(lp);
        int item=native_resource_HitToolbar((unsigned short)lp,(unsigned short)(lp>>16));
        if(item==-1 && RM_RAM.ToolbarPressed==1)native_gui_InvalidateRect(window,0,1);
        break;
    }
    case BBK_MSG_LBUTTONUP:{
        if(RM_RAM.Toolbar.press_item==0xffffffffu)break;
        RM_RAM.ToolbarPressed=0;mouse_position(lp);
        unsigned current=(unsigned)native_resource_HitToolbar(RM_RAM.Toolbar.x,RM_RAM.Toolbar.y);
        RM_RAM.Toolbar.release_item=current;unsigned previous=RM_RAM.Toolbar.press_item;
        if(previous==current && previous<=RM_TOOL_RENAME){
            switch(previous){
            case RM_TOOL_COPY:native_resource_StageClipboard(window);native_gui_InvalidateRect(window,0,1);break;
            case RM_TOOL_PASTE:
                native_resource_SetStandbyEnabled(0);native_resource_PasteSelection(window);native_resource_SetStandbyEnabled(1);
                RM_RAM.RescanOnClose=1;RM_RAM.VolumeCount.directories=0;RM_RAM.VolumeCount.files=0;
                native_gui_InvalidateRect(window,0,1);break;
            case RM_TOOL_DELETE:
                native_resource_SetStandbyEnabled(0);native_resource_DeleteSelection(window);native_resource_SetStandbyEnabled(1);
                RM_RAM.RescanOnClose=1;RM_RAM.VolumeCount.directories=0;RM_RAM.VolumeCount.files=0;
                native_gui_InvalidateRect(window,0,1);break;
            case RM_TOOL_PROPERTIES:
                selected_text(RM_ADDR(native_resource_SelectedName));
                if(!native_runtime_strcmp(RM_ADDR(native_resource_SelectedName),BBK_FILES_TEXT(parent)))break;
                native_resource_RunPropertiesWindow();native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_MOVETOLEFT,0,0);
                native_gui_InvalidateRect(window,0,1);break;
            case RM_TOOL_RENAME:
                native_resource_RenameSelection(window);RM_RAM.RescanOnClose=1;
                native_gui_InvalidateRect(window,0,1);native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_MOVETOLEFT,0,0);break;
            }
        }
        native_gui_SendMessage(RM_RAM.PathEdit,BBK_MSG_SETTEXT,1,RM_ADDR(RM_RAM.CurrentPath));
        native_gui_SetFocus(RM_RAM.ListHandle);native_gui_InvalidateRect(window,0,1);break;
    }
    case BBK_MSG_KEYDOWN:
        if((unsigned short)wp==BBK_SCANCODE_ENTER){
            RM_RAM.Activation.previous=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
            /* Preserve the ID-only post. It does not synthesize SIG_LB_CLICKED. */
            native_gui_PostMessage(window,BBK_MSG_COMMAND,RM_ID_LIST,0);
        }else if((unsigned short)wp==BBK_SCANCODE_ESCAPE){
            if(RM_RAM.AtRoot==1)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
            else native_resource_Navigate(window,BBK_FILES_TEXT(parent));
        }
        break;
    case BBK_MSG_KILLFOCUS:native_gui_SendMessage(window,BBK_MSG_LBUTTONUP,0,0);break;
    case BBK_MSG_COMMAND:
        if((unsigned short)wp==RM_ID_LIST){
            unsigned notification=wp>>16;
            if(notification==BBK_SIG_LB_SELCHANGE)RM_RAM.Activation.previous=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
            else if(notification==BBK_SIG_LB_CLICKED){
                RM_RAM.Activation.current=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);
                if(RM_RAM.Activation.current==RM_RAM.Activation.previous){
                    unsigned selected=(unsigned)native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETCURSEL,0,0);RM_RAM.Activation.current=selected;
                    native_gui_SendMessage(RM_RAM.ListHandle,BBK_MSG_LB_GETTEXT,selected,RM_ADDR(RM_RAM.NavigationName));
                    native_resource_Navigate(window,RM_ADDR(RM_RAM.NavigationName));
                }
                RM_RAM.Activation.previous=RM_RAM.Activation.current;
            }
        }
        break;
    case BBK_MSG_HELP:RM_HELP(window,BBK_TIME_AND_HELP(file_help));break;
    case BBK_MSG_CLOSE:
        native_gui_DestroyControl(RM_RAM.ListHandle);native_gui_DestroyControl(RM_RAM.PathEdit);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

static void message_loop(unsigned window,unsigned all_windows)
{
    native_message message;
    while(native_gui_GetMessage(&message,all_windows?0:window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
}
RM_FN(native_resource_RunPropertiesWindow)
void native_resource_RunPropertiesWindow(void)
{
    native_gui_main_create create;native_resource_BuildPropertiesWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window!=0xffffffffu)message_loop(window,1);
}
RM_FN(native_resource_RunRenameWindow)
void native_resource_RunRenameWindow(void)
{
    native_gui_main_create create;native_resource_BuildRenameWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window!=0xffffffffu)message_loop(window,0);
}
RM_FN(native_resource_manager)
int native_resource_manager(int unused_parent)
{
    (void)unused_parent;
    if(!(unsigned char)native_resource_HasPermission())return RM_MESSAGE_BOX(0,BBK_FILES_ACTION(denied),BBK_FILES_TEXT(notice),0x100000);
    native_gui_main_create create;native_resource_BuildMainWindow(&create);
    unsigned window=native_gui_CreateMainWindow(&create);if(window==0xffffffffu)return -1;
    message_loop(window,1);int result=native_fs_chdir((const char*)BBK_FILES_TEXT(root_upper));
    if(RM_RAM.RescanOnClose==1){
        native_launcher_scan_downloaded();
        /* Home ignores this PFUN return. The original carries the last void
         * callee's private R4; no return meaning is established for that
         * branch. C returns deterministic zero, separately reported. */
        return 0;
    }
    return result;
}

/* Original NOLOAD state. Keep the explicit initialization order. */
__attribute__((used,aligned(4),section(".bss.native_resource_DeleteSkipSelection")))
__typeof__(native_resource_DeleteSkipSelection) native_resource_DeleteSkipSelection;
_Static_assert(sizeof(native_resource_DeleteSkipSelection)==4,"resource_DeleteSkipSelection extent");
__attribute__((used,aligned(4),section(".bss.native_resource_ListSetup")))
__typeof__(native_resource_ListSetup) native_resource_ListSetup;
_Static_assert(sizeof(native_resource_ListSetup)==24,"resource_ListSetup extent");
__attribute__((used,aligned(4),section(".bss.native_resource_Toolbar")))
__typeof__(native_resource_Toolbar) native_resource_Toolbar;
_Static_assert(sizeof(native_resource_Toolbar)==12,"resource_Toolbar extent");
__attribute__((used,aligned(4),section(".bss.native_resource_NavigationName")))
__typeof__(native_resource_NavigationName) native_resource_NavigationName;
_Static_assert(sizeof(native_resource_NavigationName)==600,"resource_NavigationName extent");
__attribute__((used,aligned(4),section(".bss.native_resource_Activation")))
__typeof__(native_resource_Activation) native_resource_Activation;
_Static_assert(sizeof(native_resource_Activation)==8,"resource_Activation extent");
__attribute__((used,aligned(1),section(".bss.native_resource_ToolbarPressed")))
__typeof__(native_resource_ToolbarPressed) native_resource_ToolbarPressed;
_Static_assert(sizeof(native_resource_ToolbarPressed)==1,"resource_ToolbarPressed extent");
__attribute__((used,aligned(4),section(".bss.native_resource_RenameEdit")))
__typeof__(native_resource_RenameEdit) native_resource_RenameEdit;
_Static_assert(sizeof(native_resource_RenameEdit)==4,"resource_RenameEdit extent");
__attribute__((used,aligned(4),section(".bss.native_resource_CurrentPath")))
__typeof__(native_resource_CurrentPath) native_resource_CurrentPath;
_Static_assert(sizeof(native_resource_CurrentPath)==600,"resource_CurrentPath extent");
__attribute__((used,aligned(2),section(".bss.native_resource_SelectedIndex")))
__typeof__(native_resource_SelectedIndex) native_resource_SelectedIndex;
_Static_assert(sizeof(native_resource_SelectedIndex)==2,"resource_SelectedIndex extent");
__attribute__((used,aligned(4),section(".bss.native_resource_SelectedName")))
__typeof__(native_resource_SelectedName) native_resource_SelectedName;
_Static_assert(sizeof(native_resource_SelectedName)==600,"resource_SelectedName extent");
__attribute__((used,aligned(4),section(".bss.native_resource_ListHandle")))
__typeof__(native_resource_ListHandle) native_resource_ListHandle;
_Static_assert(sizeof(native_resource_ListHandle)==4,"resource_ListHandle extent");
__attribute__((used,aligned(4),section(".bss.native_resource_ClipboardName")))
__typeof__(native_resource_ClipboardName) native_resource_ClipboardName;
_Static_assert(sizeof(native_resource_ClipboardName)==600,"resource_ClipboardName extent");
__attribute__((used,aligned(4),section(".bss.native_resource_ClipboardPath")))
__typeof__(native_resource_ClipboardPath) native_resource_ClipboardPath;
_Static_assert(sizeof(native_resource_ClipboardPath)==600,"resource_ClipboardPath extent");
__attribute__((used,aligned(4),section(".bss.native_resource_EntryCount")))
__typeof__(native_resource_EntryCount) native_resource_EntryCount;
_Static_assert(sizeof(native_resource_EntryCount)==8,"resource_EntryCount extent");
__attribute__((used,aligned(4),section(".bss.native_resource_AtRoot")))
__typeof__(native_resource_AtRoot) native_resource_AtRoot;
_Static_assert(sizeof(native_resource_AtRoot)==4,"resource_AtRoot extent");
__attribute__((used,aligned(4),section(".bss.native_resource_SelectionHistory")))
__typeof__(native_resource_SelectionHistory) native_resource_SelectionHistory;
_Static_assert(sizeof(native_resource_SelectionHistory)==240,"resource_SelectionHistory extent");
__attribute__((used,aligned(4),section(".bss.native_resource_Depth")))
__typeof__(native_resource_Depth) native_resource_Depth;
_Static_assert(sizeof(native_resource_Depth)==4,"resource_Depth extent");
__attribute__((used,aligned(4),section(".bss.native_resource_RenameText")))
__typeof__(native_resource_RenameText) native_resource_RenameText;
_Static_assert(sizeof(native_resource_RenameText)==600,"resource_RenameText extent");
__attribute__((used,aligned(1),section(".bss.native_resource_RenameAccepted")))
__typeof__(native_resource_RenameAccepted) native_resource_RenameAccepted;
_Static_assert(sizeof(native_resource_RenameAccepted)==1,"resource_RenameAccepted extent");
__attribute__((used,aligned(1),section(".bss.native_resource_RescanOnClose")))
__typeof__(native_resource_RescanOnClose) native_resource_RescanOnClose;
_Static_assert(sizeof(native_resource_RescanOnClose)==1,"resource_RescanOnClose extent");
__attribute__((used,aligned(4),section(".bss.native_resource_PathEdit")))
__typeof__(native_resource_PathEdit) native_resource_PathEdit;
_Static_assert(sizeof(native_resource_PathEdit)==4,"resource_PathEdit extent");
__attribute__((used,aligned(4),section(".bss.native_resource_PropertiesEdit")))
__typeof__(native_resource_PropertiesEdit) native_resource_PropertiesEdit;
_Static_assert(sizeof(native_resource_PropertiesEdit)==4,"resource_PropertiesEdit extent");
__attribute__((used,aligned(4),section(".bss.native_resource_VolumeCount")))
__typeof__(native_resource_VolumeCount) native_resource_VolumeCount;
_Static_assert(sizeof(native_resource_VolumeCount)==8,"resource_VolumeCount extent");
