/* SPDX-License-Identifier: Apache-2.0
 * Modal constructors, filename validation and secondary window messages. */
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
#define FN(n) __attribute__((section(".c_" #n)))
#define HALF(a) (*(volatile unsigned short*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
extern int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
extern unsigned native_gui_GetFocus(void);
#include "native_runtime_bytes.h"
#include "native_gui_caret_dialog.h"
#include "native_gui_messagebox_api.h"
#include "native_gui_help.h"
#include "native_gui_ime.h"

FN(native_gui_FileDialog)
int native_gui_FileDialog(int host,FileDialogInfo *info)
{
    (void)host;
    FD_WINDOWS.open.title=info->bOpenFileDlg==1u?BBK_FD_ROM(open):BBK_FD_ROM(save_as);
    FD_WINDOWS.open.controls=FD_WINDOW_ADDR(fields);
    return native_gui_DialogBoxIndirectParam(FD_WINDOW_ADDR(open),0,native_filedlg_MainProc,(unsigned)info);
}

FN(native_filedlg_AccessPath)
int native_filedlg_AccessPath(unsigned path)
{return native_fs_access((const char*)path,0)?-1:0;}

FN(native_filedlg_PrepareFilter)
unsigned native_filedlg_PrepareFilter(unsigned filter)
{
    unsigned result=1;
    if(filter && *(volatile signed char*)filter){
        native_runtime_memset(FD_ADDRESS(FilterOffsets),0,sizeof(FD_RAM.FilterOffsets));
        unsigned char part=1;
        unsigned short offset=0;
        unsigned char segment[100];
        for(;;){
            do {unsigned at=offset;offset=(unsigned short)(offset+1u);
                if(*(volatile signed char*)(filter+at)==124)break;
            } while(1);
            native_runtime_memset((unsigned)segment,0,100);
            HALF(FD_ADDRESS(FilterOffsets)+(unsigned)part*2u)=offset;
            unsigned previous=HALF(FD_ADDRESS(FilterOffsets)+((unsigned)part-1u)*2u);
            if((unsigned)offset-previous==1u){
                HALF(FD_ADDRESS(FilterOffsets)+(unsigned)part*2u)=65535;
                result=0;break;
            }
            native_runtime_memcpy((unsigned)segment,filter+previous,(unsigned)offset-previous-1u);
            if(!native_runtime_strcmp((unsigned)segment,BBK_FD_ROM(all_files))){result=1;break;}
            part=(unsigned char)(part+1u);
        }
    }
    FD_WINDOWS.filter_match=result;
    return result;
}

FN(native_filedlg_RunNameDialog)
int native_filedlg_RunNameDialog(unsigned host,unsigned name,unsigned filter)
{
    if(name && *(volatile signed char*)name && (int)native_runtime_strlen(name)>90){
        if(native_gui_MessageBox((int)host,(const signed char*)BBK_FD_ROM(truncated),
                (const signed char*)BBK_FD_ROM(notice),2)!=6)return 2;
    }
    FD_WINDOWS.other.controls=FD_WINDOW_ADDR(other_fields);
    FD_WINDOWS.name_filter=filter;
    return native_gui_DialogBoxIndirectParam(FD_WINDOW_ADDR(other),0,native_filedlg_NameProc,name);
}

/* The original extension scratch at local offset8 can overwrite the saved
 * window/message/parameter fields beginning at16. Keep that coupling within
 * one complete C object, instead of indexing beyond a smaller char array. */
typedef union {
    unsigned char bytes[44];
    struct {
        unsigned char pattern[8];
        unsigned extension_word0,extension_word1;
        unsigned hwnd,message,parameter,token_length,entry_count,selected,state;
    } field;
} NameWorkingRecord;
_Static_assert(sizeof(NameWorkingRecord)==44,"native filename working record");
_Static_assert(__builtin_offsetof(NameWorkingRecord,field.extension_word0)==0x8,"native extension_word0 offset");
_Static_assert(__builtin_offsetof(NameWorkingRecord,field.hwnd)==16,"native scratch overlap");

enum { FD_EXTENSION_OFFSET=__builtin_offsetof(NameWorkingRecord,field.extension_word0) };
FN(native_filedlg_NameProc)
int native_filedlg_NameProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    volatile NameWorkingRecord frame;
    frame.field.hwnd=window;frame.field.message=message;frame.field.parameter=lp;
    switch(message){
    case BBK_MSG_INITDIALOG: {
        FD_RAM.NameDialog.text=frame.field.parameter;
        if(!frame.field.parameter)
            native_gui_SendMessage(frame.field.hwnd,BBK_MSG_CLOSE,2,frame.field.parameter);
        else native_runtime_strcpy(FD_ADDRESS(OriginalName),FD_RAM.NameDialog.text);
        frame.field.selected=0;
        native_runtime_memset((unsigned)&frame,0,6);
        unsigned dot=native_runtime_strrchr(FD_RAM.NameDialog.text,46);
        if(dot && native_runtime_strlen(dot)==4){
            frame.bytes[0]=42;
            native_runtime_strcpy((unsigned)&frame+1u,dot);
            native_filedlg_Lowercase((unsigned)&frame);
        }
        frame.field.token_length=0;frame.field.entry_count=0;
        unsigned length=native_runtime_strlen(FD_WINDOWS.name_filter);
        unsigned source=FD_WINDOWS.name_filter,scanned=0;
        native_runtime_memset(FD_ADDRESS(Extensions),0,sizeof(FD_RAM.Extensions));
        if((int)scanned<(int)(length-1u)){
            do {
                unsigned next=frame.field.token_length+1u;
                if(*(volatile signed char*)(source+frame.field.token_length)==124){
                    unsigned entry=FD_ADDRESS(Extensions)+frame.field.entry_count*sizeof(FD_RAM.Extensions[0]);
                    native_runtime_memcpy(entry,source,frame.field.token_length);
                    if(!native_runtime_strcmp((unsigned)&frame,entry))frame.field.selected=frame.field.entry_count;
                    scanned+=frame.field.token_length+1u;
                    source+=frame.field.token_length+1u;
                    frame.field.token_length=0;
                    frame.field.entry_count+=1u;
                }else frame.field.token_length=next;
            }while((int)scanned<(int)(length-1u) && (int)frame.field.entry_count<=19);
        }
        FD_RAM.NameDialog.edit=native_gui_GetDlgItem(frame.field.hwnd,FD_ID_NAME_EDIT);
        if(!FD_RAM.NameDialog.edit)native_gui_SendMessage(frame.field.hwnd,BBK_MSG_CLOSE,2,0);
        FD_RAM.NameDialog.list=native_gui_GetDlgItem(frame.field.hwnd,FD_ID_EXTENSIONS);
        if(!FD_RAM.NameDialog.list)native_gui_SendMessage(frame.field.hwnd,BBK_MSG_CLOSE,2,0);
        for(unsigned index=0;(int)index<(int)frame.field.entry_count;++index)
            native_gui_SendMessage(FD_RAM.NameDialog.list,BBK_MSG_LB_ADDSTRING,0,FD_ADDRESS(Extensions)+index*sizeof(FD_RAM.Extensions[0]));
        native_gui_SendMessage(FD_RAM.NameDialog.list,BBK_MSG_LB_SETCURSEL,frame.field.selected,0);
        native_gui_SendMessage(FD_RAM.NameDialog.edit,CONTROL_MSG_EDIT_LIMITTEXT,86,0);
        native_gui_SendMessage(FD_RAM.NameDialog.edit,BBK_MSG_SETTEXT,0,FD_RAM.NameDialog.text);
        native_gui_SendMessage(FD_RAM.NameDialog.edit,CONTROL_MSG_EDIT_MOVECARET,0,0);
        native_gui_SetFocus(FD_RAM.NameDialog.edit);
        native_gui_SetCurIme(1);native_gui_SetImeFilter(65535);
        native_gui_OpenImeWindow((int)frame.field.hwnd);
        return 0;
    }
    case BBK_MSG_CHAR:
        if(FD_RAM.NameDialog.edit==native_gui_GetFocus() &&
           (wp==92||wp==47||wp==42||wp==63||wp==34||wp==60||wp==62||wp==124||wp==58)){
            native_gui_MessageBox((int)frame.field.hwnd,(const signed char*)BBK_FD_ROM(bad_name),
                (const signed char*)BBK_FD_ROM(notice),0x100000u);
            return 0;
        }
        break;
    case BBK_MSG_COMMAND:
        if((unsigned short)wp==FD_ID_NAME_EDIT && (wp>>16)==BBK_SIG_EDIT_MAXTEXT)
            native_gui_MessageBox((int)frame.field.hwnd,(const signed char*)BBK_FD_ROM(input_full),
                (const signed char*)BBK_FD_ROM(notice),0x100000u);
        break;
    case BBK_MSG_KEYDOWN:
        if(wp==BBK_SCANCODE_ENTER){
            frame.field.state=0;
            native_gui_SendMessage(FD_RAM.NameDialog.edit,BBK_MSG_GETTEXT,3000,FD_RAM.NameDialog.text);
            unsigned length=native_runtime_strlen(FD_RAM.NameDialog.text);
            if((int)length>0){
                if(*(volatile signed char*)FD_RAM.NameDialog.text==46){
                    native_gui_MessageBox((int)frame.field.hwnd,(const signed char*)BBK_FD_ROM(leading_dot),
                        (const signed char*)BBK_FD_ROM(notice),0x100000u);
                    native_gui_SendMessage(FD_RAM.NameDialog.edit,BBK_MSG_SETTEXT,frame.field.state,FD_ADDRESS(OriginalName));
                    break;
                }
                unsigned index=length-1u;
                while(index!=~0u){
                    if(*(volatile signed char*)(FD_RAM.NameDialog.text+index)==46){
                        if(!BYTE(FD_RAM.NameDialog.text+index+1u))break;
                        unsigned count=(unsigned)native_gui_SendMessage(FD_RAM.NameDialog.list,BBK_MSG_LB_GETCOUNT,0,0);
                        for(unsigned item=0;(int)item<(int)count;++item){
                            if(!native_runtime_strcmp(FD_RAM.NameDialog.text+index,FD_ADDRESS(Extensions[0][1])+item*sizeof(FD_RAM.Extensions[0]))){
                                frame.field.state=1;break;
                            }
                        }
                        break;
                    }
                    --index;
                }
                /* State2 has no producer in this routine. Keep the native
                 * branch for callback aliasing of its actual working record. */
                if(frame.field.state==2){
                    native_gui_MessageBox((int)frame.field.hwnd,(const signed char*)BBK_FD_ROM(extension_error),
                        (const signed char*)BBK_FD_ROM(notice),0x100000u);
                    native_gui_InvalidateRect(frame.field.hwnd,0,1);
                    native_gui_SendMessage(FD_RAM.NameDialog.edit,BBK_MSG_SETTEXT,0,BBK_FD_ROM(empty));
                    break;
                }
                if(!frame.field.state){
                    unsigned selected=(unsigned)native_gui_SendMessage(FD_RAM.NameDialog.list,BBK_MSG_LB_GETCURSEL,0,0);
                    if(selected!=~0u){
                        native_gui_SendMessage(FD_RAM.NameDialog.list,BBK_MSG_LB_GETTEXT,selected,(unsigned)&frame+FD_EXTENSION_OFFSET);
                        if(native_runtime_strcmp((unsigned)&frame+FD_EXTENSION_OFFSET,BBK_FD_ROM(all_files)))
                            native_runtime_strcat(FD_RAM.NameDialog.text,(unsigned)&frame+FD_EXTENSION_OFFSET+1u);
                    }
                }
            }
            native_gui_SendMessage(frame.field.hwnd,BBK_MSG_CLOSE,1,0);
            return 0;
        }
        if(wp==BBK_SCANCODE_ESCAPE){native_gui_SendMessage(frame.field.hwnd,BBK_MSG_CLOSE,2,0);return 0;}
        break;
    case BBK_MSG_HELP:
        native_gui_Help((int)frame.field.hwnd,(unsigned char*)BBK_FD_ROM(edit_help));
        break;
    case BBK_MSG_CLOSE:
        native_gui_messagebox_CloseIME();
        native_gui_EndDialog(frame.field.hwnd,wp?wp:2u);
        return 0;
    }
    return (unsigned)native_gui_DefaultDialogProc(frame.field.hwnd,frame.field.message,wp,frame.field.parameter);
}

__attribute__((used,aligned(4),section(".bss.native_filedlg_windows")))
volatile struct FileWindows native_filedlg_windows;
