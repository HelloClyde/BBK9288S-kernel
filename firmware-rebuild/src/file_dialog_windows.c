/* SPDX-License-Identifier: Apache-2.0
 * Modal constructors, filename validation and secondary window messages. */
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#include "fs_attributes_abi.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define HALF(a) (*(volatile unsigned short*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
extern int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
extern unsigned native_gui_GetDlgItem(unsigned,unsigned);
extern unsigned native_gui_GetFocus(void);
extern unsigned native_gui_SetFocus(unsigned);
extern unsigned native_runtime_memset(unsigned,unsigned,unsigned);
extern int filedialog_backend_SendDlgItemMessage(int,int,int,unsigned,unsigned);
#include "native_gui_messagebox_api.h"
static inline int filedialog_backend_MessageBox(int w,const signed char*t,const signed char*c,unsigned s)
{return native_gui_MessageBox(w,(const signed char*)t,(const signed char*)c,s);}
extern void filedialog_backend_Help(int,unsigned char*);
extern void filedialog_backend_SetCurIme(int);
extern void filedialog_backend_SetImeFilter(int);
extern unsigned filedialog_backend_OpenImeWindow(int);
extern void filedialog_backend_CloseIMEWindow(void);

FN(native_gui_FileDialog)
int native_gui_FileDialog(int host,FileDialogInfo *info)
{
    (void)host;
    WORD(0x238ef08u)=info->bOpenFileDlg==1u?0x220fdf0u:0x220fdf8u;
    WORD(0x238ef18u)=0x238ef20u;
    return native_gui_DialogBoxIndirectParam(0x238eef0u,0,native_filedlg_MainProc,(unsigned)info);
}

FN(native_filedlg_AccessPath)
int native_filedlg_AccessPath(unsigned path)
{return native_fs_access((const char*)path,0)?-1:0;}

FN(native_filedlg_PrepareFilter)
unsigned native_filedlg_PrepareFilter(unsigned filter)
{
    unsigned result=1;
    if(filter && *(volatile signed char*)filter){
        native_runtime_memset(0x22f8080u,0,100);
        unsigned char part=1;
        unsigned short offset=0;
        unsigned char segment[100];
        for(;;){
            do {unsigned at=offset;offset=(unsigned short)(offset+1u);
                if(*(volatile signed char*)(filter+at)==124)break;
            } while(1);
            native_runtime_memset((unsigned)segment,0,100);
            HALF(0x22f8080u+(unsigned)part*2u)=offset;
            unsigned previous=HALF(0x22f8080u+((unsigned)part-1u)*2u);
            if((unsigned)offset-previous==1u){
                HALF(0x22f8080u+(unsigned)part*2u)=65535;
                result=0;break;
            }
            native_runtime_memcpy((unsigned)segment,filter+previous,(unsigned)offset-previous-1u);
            if(!native_runtime_strcmp((unsigned)segment,0x220fe00u)){result=1;break;}
            part=(unsigned char)(part+1u);
        }
    }
    WORD(0x238eee4u)=result;
    return result;
}

FN(native_filedlg_RunNameDialog)
int native_filedlg_RunNameDialog(unsigned host,unsigned name,unsigned filter)
{
    if(name && *(volatile signed char*)name && (int)native_runtime_strlen(name)>90){
        if(filedialog_backend_MessageBox((int)host,(const signed char*)0x220ff40u,
                (const signed char*)0x220fe10u,2)!=6)return 2;
    }
    WORD(0x238f030u)=0x238f038u;
    WORD(0x238eeecu)=filter;
    return native_gui_DialogBoxIndirectParam(0x238f008u,0,native_filedlg_NameProc,name);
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
_Static_assert(__builtin_offsetof(NameWorkingRecord,field.hwnd)==16,"native scratch overlap");

FN(native_filedlg_NameProc)
int native_filedlg_NameProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    volatile NameWorkingRecord frame;
    frame.field.hwnd=window;frame.field.message=message;frame.field.parameter=lp;
    switch(message){
    case 0x123: {
        WORD(0x22f7a80u)=frame.field.parameter;
        if(!frame.field.parameter)
            native_gui_SendMessage(frame.field.hwnd,0x66,2,frame.field.parameter);
        else native_runtime_strcpy(0x22f7c3cu,WORD(0x22f7a80u));
        frame.field.selected=0;
        native_runtime_memset((unsigned)&frame,0,6);
        unsigned dot=native_runtime_strrchr(WORD(0x22f7a80u),46);
        if(dot && native_runtime_strlen(dot)==4){
            frame.bytes[0]=42;
            native_runtime_strcpy((unsigned)&frame+1u,dot);
            native_filedlg_Lowercase((unsigned)&frame);
        }
        frame.field.token_length=0;frame.field.entry_count=0;
        unsigned length=native_runtime_strlen(WORD(0x238eeecu));
        unsigned source=WORD(0x238eeecu),scanned=0;
        native_runtime_memset(0x22f7aacu,0,400);
        if((int)scanned<(int)(length-1u)){
            do {
                unsigned next=frame.field.token_length+1u;
                if(*(volatile signed char*)(source+frame.field.token_length)==124){
                    unsigned entry=0x22f7aacu+frame.field.entry_count*20u;
                    native_runtime_memcpy(entry,source,frame.field.token_length);
                    if(!native_runtime_strcmp((unsigned)&frame,entry))frame.field.selected=frame.field.entry_count;
                    scanned+=frame.field.token_length+1u;
                    source+=frame.field.token_length+1u;
                    frame.field.token_length=0;
                    frame.field.entry_count+=1u;
                }else frame.field.token_length=next;
            }while((int)scanned<(int)(length-1u) && (int)frame.field.entry_count<=19);
        }
        WORD(0x22f7a78u)=native_gui_GetDlgItem(frame.field.hwnd,0x66);
        if(!WORD(0x22f7a78u))native_gui_SendMessage(frame.field.hwnd,0x66,2,0);
        WORD(0x22f7a7cu)=native_gui_GetDlgItem(frame.field.hwnd,0x6b);
        if(!WORD(0x22f7a7cu))native_gui_SendMessage(frame.field.hwnd,0x66,2,0);
        for(unsigned index=0;(int)index<(int)frame.field.entry_count;++index)
            native_gui_SendMessage(WORD(0x22f7a7cu),0xf180,0,0x22f7aacu+index*20u);
        native_gui_SendMessage(WORD(0x22f7a7cu),0xf186,frame.field.selected,0);
        native_gui_SendMessage(WORD(0x22f7a78u),0xf0c5,86,0);
        native_gui_SendMessage(WORD(0x22f7a78u),0x134,0,WORD(0x22f7a80u));
        native_gui_SendMessage(WORD(0x22f7a78u),0xf0da,0,0);
        native_gui_SetFocus(WORD(0x22f7a78u));
        filedialog_backend_SetCurIme(1);filedialog_backend_SetImeFilter(65535);
        filedialog_backend_OpenImeWindow((int)frame.field.hwnd);
        return 0;
    }
    case 0x11:
        if(WORD(0x22f7a78u)==native_gui_GetFocus() &&
           (wp==92||wp==47||wp==42||wp==63||wp==34||wp==60||wp==62||wp==124||wp==58)){
            filedialog_backend_MessageBox((int)frame.field.hwnd,(const signed char*)0x220feecu,
                (const signed char*)0x220fe10u,0x100000u);
            return 0;
        }
        break;
    case 0x120:
        if((unsigned short)wp==0x66u && (wp>>16)==0x501u)
            filedialog_backend_MessageBox((int)frame.field.hwnd,(const signed char*)0x220ff08u,
                (const signed char*)0x220fe10u,0x100000u);
        break;
    case 0x10:
        if(wp==28){
            frame.field.state=0;
            native_gui_SendMessage(WORD(0x22f7a78u),0x133,3000,WORD(0x22f7a80u));
            unsigned length=native_runtime_strlen(WORD(0x22f7a80u));
            if((int)length>0){
                if(*(volatile signed char*)WORD(0x22f7a80u)==46){
                    filedialog_backend_MessageBox((int)frame.field.hwnd,(const signed char*)0x220ff14u,
                        (const signed char*)0x220fe10u,0x100000u);
                    native_gui_SendMessage(WORD(0x22f7a78u),0x134,frame.field.state,0x22f7c3cu);
                    break;
                }
                unsigned index=length-1u;
                while(index!=~0u){
                    if(*(volatile signed char*)(WORD(0x22f7a80u)+index)==46){
                        if(!BYTE(WORD(0x22f7a80u)+index+1u))break;
                        unsigned count=(unsigned)native_gui_SendMessage(WORD(0x22f7a7cu),0xf18b,0,0);
                        for(unsigned item=0;(int)item<(int)count;++item){
                            if(!native_runtime_strcmp(WORD(0x22f7a80u)+index,0x22f7aadu+item*20u)){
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
                    filedialog_backend_MessageBox((int)frame.field.hwnd,(const signed char*)0x220ff30u,
                        (const signed char*)0x220fe10u,0x100000u);
                    native_gui_InvalidateRect(frame.field.hwnd,0,1);
                    native_gui_SendMessage(WORD(0x22f7a78u),0x134,0,0x220fd24u);
                    break;
                }
                if(!frame.field.state){
                    unsigned selected=(unsigned)native_gui_SendMessage(WORD(0x22f7a7cu),0xf188,0,0);
                    if(selected!=~0u){
                        native_gui_SendMessage(WORD(0x22f7a7cu),0xf189,selected,(unsigned)&frame+8u);
                        if(native_runtime_strcmp((unsigned)&frame+8u,0x220fe00u))
                            native_runtime_strcat(WORD(0x22f7a80u),(unsigned)&frame+9u);
                    }
                }
            }
            native_gui_SendMessage(frame.field.hwnd,0x66,1,0);
            return 0;
        }
        if(wp==1){native_gui_SendMessage(frame.field.hwnd,0x66,2,0);return 0;}
        break;
    case 0x7fd:
        filedialog_backend_Help((int)frame.field.hwnd,(unsigned char*)0x220f9a4u);
        break;
    case 0x66:
        filedialog_backend_CloseIMEWindow();
        native_gui_EndDialog(frame.field.hwnd,wp?wp:2u);
        return 0;
    }
    return (unsigned)native_gui_DefaultDialogProc(frame.field.hwnd,frame.field.message,wp,frame.field.parameter);
}
