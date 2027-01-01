/* SPDX-License-Identifier: Apache-2.0 - actual byte/DBCS rename editor policy. */
#include "native_resource_window_rom.h"
#include "resource_manager_abi.h"
#include "resource_state.h"
static void trim_initial_name(void)
{
    unsigned name=RM_ADDR(RM_RAM.RenameText),length=native_runtime_strlen(name);
    if(length<=RM_RENAME_LIMIT)return;
    unsigned extension=0;
    if(RM_B(name+length-4u)=='.')extension=4;
    if(RM_B(name+length-3u)=='.')extension=3;
    if(RM_B(name+length-2u)=='.')extension=2;
    unsigned i=0;
    if(!extension){
        while(RM_B(name+i)){
            if((signed char)RM_B(name+i)<0){
                i+=2;if(i==RM_RENAME_LIMIT){RM_B(name+RM_RENAME_LIMIT)=0;return;}
                if(i>RM_RENAME_LIMIT){RM_B(name+i-2u)=0;return;}
            }else{
                ++i;if(i >= RM_RENAME_LIMIT){RM_B(name+i)=0;return;}
            }
        }
        return;
    }
    unsigned limit=RM_RENAME_LIMIT - extension;
    while(RM_B(name+i)){
        unsigned wide=(signed char)RM_B(name+i)<0;i+=wide?2u:1u;
        if(i<limit)continue;
        unsigned start=(wide && i>limit)?i-2u:i;
        for(unsigned j=0;j<extension;++j){
            /* Re-read the live length for every byte, as the original does;
             * this retains overlapping source/destination suffix order. */
            unsigned source=name+native_runtime_strlen(name)-extension+j;
            RM_B(name+start+j)=RM_B(source);
        }
        RM_B(name+start+extension)=0;return;
    }
}
static void get_editor_text(unsigned destination)
{native_gui_SendMessage(RM_RAM.RenameEdit,BBK_MSG_GETTEXT,RM_RENAME_LIMIT,destination);}
static unsigned close_editor(unsigned window)
{
    get_editor_text(RM_ADDR(RM_RAM.RenameText));
    unsigned accepted=0;
    if(native_runtime_strcmp(RM_ADDR(native_resource_SelectedName),RM_ADDR(RM_RAM.RenameText)))
        accepted=RM_MESSAGE_BOX(window,BBK_FILES_ACTION(save),BBK_FILES_TEXT(notice),2)==6;
    RM_RAM.RenameAccepted=accepted;
    native_gui_messagebox_CloseIME();native_gui_DestroyControl(RM_RAM.RenameEdit);
    native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
}
RM_FN(native_resource_RenameWindowProc)
int native_resource_RenameWindowProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:{
        unsigned edit=native_gui_CreateWindowEx(BBK_FILES_TEXT(multiline),BBK_FILES_TEXT(empty),
            BBK_WS_CHILD | BBK_WS_VISIBLE | BBK_WS_THINFRAME | BBK_WS_VSCROLL |
            BBK_STY_EDIT_AUTOWRAP | BBK_STY_EDIT_BASELINE,0,RM_ID_RENAME,0,0,RM_RENAME_WIDTH,RM_RENAME_HEIGHT,window,0);
        RM_RAM.RenameEdit=edit;if(edit==0xffffffffu)return edit;
        native_gui_SendMessage(edit,BBK_MSG_EDIT_LIMITTEXT,RM_RENAME_LIMIT,1);
        if(native_runtime_strlen(RM_ADDR(RM_RAM.RenameText))>RM_RENAME_LIMIT){
            RM_MESSAGE_BOX(window,BBK_FILES_ACTION(truncated),BBK_FILES_TEXT(notice),0x100000);trim_initial_name();
        }
        native_gui_SendMessage(RM_RAM.RenameEdit,BBK_MSG_SETTEXT,0,RM_ADDR(RM_RAM.RenameText));
        native_gui_SetImeFilter(0xffff);native_gui_SetCurIme(1);native_gui_OpenImeWindow(window);
        native_gui_SetFocus(RM_RAM.RenameEdit);break;
    }
    case BBK_MSG_PAINT:{volatile DC *dc=native_gui_BeginPaint(window);native_gui_EndPaint(window,dc);break;}
    case BBK_MSG_LBUTTONDOWN:native_gui_SendMessage(window,BBK_MSG_PAINT,0,0);break;
    case BBK_MSG_COMMAND:
        if((unsigned short)wp==RM_ID_RENAME){
            unsigned notification=wp>>16;
            if(notification==BBK_SIG_EDIT_MAX_LINE_TEXT)RM_MESSAGE_BOX(window,BBK_FILES_ACTION(empty_name),BBK_FILES_TEXT(notice),0x100000);
            else if(notification==BBK_SIG_EDIT_CHANGE){
                char text[RM_PATH_BYTES];get_editor_text((unsigned)text);unsigned bad=0;
                for(unsigned i=0;i<native_runtime_strlen((unsigned)text);++i){
                    unsigned c=(unsigned char)text[i];
                    if(c=='\\'||c=='/'||c==':'||c=='*'||c=='?'||c=='"'||c=='<'||c=='>'||c=='|'||c=='['||c==']'){bad=1;break;}
                }
                if(bad){
                    RM_MESSAGE_BOX(window,BBK_FILES_ACTION(invalid_name),BBK_FILES_TEXT(notice),0x100000);
                    native_gui_SendMessage(RM_RAM.RenameEdit,BBK_MSG_SETTEXT,0,RM_ADDR(RM_RAM.RenameText));
                }
                get_editor_text(RM_ADDR(RM_RAM.RenameText));
            }
        }
        break;
    case BBK_MSG_KEYDOWN:
        if((unsigned short)wp==BBK_SCANCODE_ESCAPE || (unsigned short)wp==BBK_SCANCODE_ENTER)return close_editor(window);
        break;
    case BBK_MSG_CLOSE:return close_editor(window);
    case BBK_MSG_HELP:RM_HELP(window,BBK_TIME_AND_HELP(rename_help));break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
