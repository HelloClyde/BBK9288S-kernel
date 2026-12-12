/* SPDX-License-Identifier: Apache-2.0
 * FileDialog main procedure, ordered message/selection state and painting. */
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#include "fs_attributes_abi.h"
#undef FN
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define INFO ((FileDialogInfo*)0x22f8048u)
#define LIST WORD(0x22f7630u)
#define EDIT WORD(0x22f7634u)
#define DIRECTORY_EDIT WORD(0x22f7638u)
extern volatile struct native_gui_device_context *native_gui_BeginPaint(unsigned);
extern void native_gui_EndPaint(unsigned,volatile struct native_gui_device_context*);
extern unsigned native_gui_GetDlgItem(unsigned,unsigned);
extern unsigned native_gui_SetFocus(unsigned);
extern unsigned native_runtime_memset(unsigned,unsigned,unsigned);
extern int filedialog_backend_SendDlgItemMessage(int,int,int,unsigned,unsigned);
extern void filedialog_backend_Help(int,unsigned char*);
#include "native_gui_image_area.h"
static inline void filedialog_backend_PutImageArea(int a0,int a1,int a2,int a3,int a4,unsigned char* a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
extern void filedialog_backend_PutSubImageArea(int,int,int,int,int,unsigned char*,int,int);

static int in_rectangle(unsigned rectangle,int x,int y,unsigned right_inclusive)
{
    if(x<(int)WORD(rectangle))return 0;
    int right=(int)WORD(rectangle+8u);
    if(right_inclusive?x>right:x>=right)return 0;
    if(y<(int)WORD(rectangle+4u))return 0;
    return y<=(int)WORD(rectangle+12u);
}
static void part(unsigned dc,unsigned rectangle,unsigned image,unsigned width_add,unsigned height_add,int source_x,int source_y)
{
    unsigned right=WORD(rectangle+8u),left=WORD(rectangle);
    unsigned width=right-left+width_add;
    unsigned bottom=WORD(rectangle+12u),top=WORD(rectangle+4u);
    unsigned height=bottom-top+height_add;
    filedialog_backend_PutSubImageArea((int)dc,(int)left,(int)top,(int)width,(int)height,
                                     (unsigned char*)image,source_x,source_y);
}
static void paint(unsigned window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    filedialog_backend_PutImageArea((int)(unsigned)dc,0,0,160,200,(unsigned char*)0x2209c64u);
    if(WORD(0x22f804cu)){
        if(WORD(0x22f8050u)&2u){
            if(WORD(0x22f80e4u))part((unsigned)dc,0x220fd68u,0x220e19cu,1,1,0,0);
        }else filedialog_backend_PutImageArea((int)(unsigned)dc,(int)WORD(0x220fd58u),
                    (int)WORD(0x220fd5cu),0,0,(unsigned char*)0x220e46cu);
    }else filedialog_backend_PutImageArea((int)(unsigned)dc,(int)WORD(0x220fd98u),
                    (int)WORD(0x220fd9cu),0,0,(unsigned char*)0x220ea0cu);
    native_gui_EndPaint(window,dc);
    native_gui_UpdateWindow(DIRECTORY_EDIT,1);
    native_gui_UpdateWindow(EDIT,1);
    native_gui_UpdateWindow(LIST,1);
}
static void hover(unsigned window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    int x=(int)WORD(0x22f7a48u),y=(int)WORD(0x22f7a4cu);
    if(in_rectangle(0x238ef98u,x,y,1))part((unsigned)dc,0x238ef98u,0x220ddfcu,0,0,0,0);
    else {
        unsigned chosen=0,image=0;int source_x=0;
        if(WORD(0x22f804cu)==1u && (WORD(0x22f8050u)&2u)){
            if(in_rectangle(0x220fd78u,x,y,1)){chosen=0x220fd78u;source_x=(int)(WORD(chosen)-WORD(0x220fd58u));}
            else if(in_rectangle(0x220fd68u,x,y,0))chosen=0x220fd68u;
            else if(in_rectangle(0x220fd88u,x,y,0)){chosen=0x220fd88u;source_x=(int)(WORD(chosen)-WORD(0x220fd58u));}
            if(chosen)image=0x220deccu;
        }
        if(!chosen && WORD(0x22f804cu)==1u && !(WORD(0x22f8050u)&2u)){
            if(in_rectangle(0x220fda8u,x,y,1))chosen=0x220fda8u;
            else if(in_rectangle(0x220fdb8u,x,y,1))chosen=0x220fdb8u;
            if(chosen){image=0x220e46cu;source_x=(int)(WORD(chosen)-WORD(0x220fd98u));}
        }
        if(!chosen && !WORD(0x22f804cu)){
            if(in_rectangle(0x220fda8u,x,y,1))chosen=0x220fda8u;
            else if(in_rectangle(0x220fdb8u,x,y,1))chosen=0x220fdb8u;
            if(chosen){image=0x220ea0cu;source_x=(int)(WORD(chosen)-WORD(0x220fd98u));}
        }
        if(chosen)part((unsigned)dc,chosen,image,1,1,source_x,0);
    }
    WORD(0x22f7a4cu)=0;WORD(0x22f7a48u)=0;
    native_gui_SetInstantPaint(0);native_gui_EndPaint(window,dc);
}
static void send_completion(unsigned window,int result,unsigned post)
{
    unsigned selected;
    if(result==-2 || result==-4)selected=2;
    else if(result==2)selected=1;
    else return;
    unsigned detail=selected==2u?(unsigned)result:0;
    if(post)native_gui_PostMessage(window,0x66,selected,detail);
    else native_gui_SendMessage(window,0x66,selected,detail);
}
static int initialize(unsigned window,unsigned parameter)
{
    BYTE(0x22f7a52u)=1;BYTE(0x22f7a51u)=0;BYTE(0x22f80fcu)=0;BYTE(0x22f7a50u)=0;
    WORD(0x22f7a40u)=~0u;WORD(0x22f7a44u)=~0u;BYTE(0x22f7a3cu)=0;
    WORD(0x22f8504u)=1;WORD(0x238eedcu)=1;WORD(0x238eee0u)=1;
    WORD(0x22f80f0u)=0;WORD(0x22f80f4u)=0;WORD(0x22f8070u)=0;
    WORD(0x22f80e4u)=0;WORD(0x22f80e8u)=0;BYTE(0x238f0d9u)=0;
    WORD(0x22f8078u)=0;WORD(0x22f807cu)=0;WORD(0x238eee4u)=0;
    WORD(0x22f80f8u)=0;WORD(0x22f8500u)=0;BYTE(0x22f8100u)=0;
    native_runtime_memset(0x22f8080u,0,100);
    WORD(0x22f7a4cu)=0;WORD(0x22f7a48u)=0;
    LIST=native_gui_GetDlgItem(window,0x67);if(!LIST)native_gui_EndDialog(window,2);
    DIRECTORY_EDIT=native_gui_GetDlgItem(window,0x64);if(!DIRECTORY_EDIT)native_gui_EndDialog(window,2);
    EDIT=native_gui_GetDlgItem(window,0x65);if(!EDIT)native_gui_EndDialog(window,2);
    WORD(0x22f8068u)=parameter;
    volatile FileDialogInfo *source=(volatile FileDialogInfo*)parameter;
    if(!source->defualtDir)WORD(0x22f80ecu)=0;
    else {
        if(native_fs_access(source->defualtDir,0)==-1)
            ((volatile FileDialogInfo*)WORD(0x22f8068u))->defualtDir=(char*)0x220fdecu;
        unsigned path=(unsigned)((volatile FileDialogInfo*)WORD(0x22f8068u))->defualtDir;
        unsigned bytes=WORD(0x22f80f0u)+1u+native_runtime_strlen(path);
        WORD(0x22f80f0u)=bytes;
        WORD(0x22f80ecu)=native_runtime_malloc(bytes);
        if(!WORD(0x22f80ecu)){native_gui_SendMessage(window,0x66,(unsigned)-2,0);return 0;}
        native_runtime_strcpy(WORD(0x22f80ecu),(unsigned)((volatile FileDialogInfo*)WORD(0x22f8068u))->defualtDir);
    }
    source=(volatile FileDialogInfo*)WORD(0x22f8068u);
    BYTE(0x22f8054u)=source->attrib;WORD(0x22f804cu)=source->bOpenFileDlg;
    WORD(0x22f8050u)=(unsigned)source->dwFlags;WORD(0x22f8060u)=(unsigned)source->ext;
    WORD(0x22f8064u)=(unsigned)source->fileName;WORD(0x22f8048u)=(unsigned)source->num;
    WORD(0x22f805cu)=(unsigned)source->filter;WORD(0x22f8058u)=WORD(0x22f80ecu);
    unsigned bytes=native_runtime_strlen(WORD(0x22f8058u));
    BYTE(WORD(0x22f8058u)+bytes-1u)=0;
    bytes=native_runtime_strlen(WORD(0x22f8058u));BYTE(WORD(0x22f8058u)+bytes)=92;
    int result=(int)native_filedlg_ClassifyPath(WORD(0x22f8058u));WORD(0x238eedcu)=(unsigned)result;
    if(result==-2)native_gui_SendMessage(window,0x66,2,(unsigned)result);
    native_filedlg_PrepareFilter(WORD(0x22f805cu));
    result=native_filedlg_ScanDirectory(window,INFO,0);
    if(result==-2)native_gui_SendMessage(window,0x66,2,(unsigned)result);
    native_gui_SetFocus(LIST);return 1;
}
static int reload(unsigned window)
{
    unsigned top=(unsigned)native_gui_SendMessage(LIST,0xf18e,0,0);
    unsigned selection=(unsigned)native_gui_SendMessage(LIST,0xf188,0,0);
    native_gui_SendMessage(LIST,0xf184,0,0);
    int result=native_filedlg_ScanDirectory(window,INFO,0);
    if(result==-2){native_gui_SendMessage(window,0x66,2,(unsigned)result);return 0;}
    native_gui_SendMessage(LIST,0xf197,top,0);
    native_gui_SendMessage(LIST,0xf186,selection,0);
    return 1;
}
static void selected_names(unsigned window)
{
    int result=native_filedlg_SyncSelectedNames(LIST,EDIT);
    if(result==-2)native_gui_SendMessage(window,0x66,2,(unsigned)result);
}
static void command(unsigned window,unsigned wp)
{
    if(BYTE(0x22f7a51u)==1)return;
    unsigned id=(unsigned short)wp,notification=wp>>16;
    if(id==0x65u && notification==1u){
        native_runtime_memset(0x22f763cu,0,1024);
        filedialog_backend_SendDlgItemMessage((int)window,(int)id,0x133,3000,0x22f763cu);
        if(*(volatile signed char*)0x22f763cu==34)return;
        if(native_filedlg_RunNameDialog(window,0x22f763cu,WORD(0x22f805cu))==1){
            native_gui_SendMessage(EDIT,0x134,0,0x22f763cu);
            native_gui_SendMessage(EDIT,0xf0da,0,0);
        }
        native_gui_SetFocus(LIST);return;
    }
    if(id!=0x67u)return;
    if(notification==1u){
        if(!BYTE(0x22f7a52u)){BYTE(0x22f7a52u)=1;return;}
        if(WORD(0x22f8504u)==1u){
            unsigned item=(unsigned)native_gui_SendMessage(LIST,0xf188,0,0);WORD(0x22f7a40u)=item;
            if(item!=WORD(0x22f7a44u)){BYTE(0x22f80fcu)=0;WORD(0x22f7a44u)=item;}
        }
        if(BYTE(0x238f0d9u)==1){
            if((int)(unsigned)native_gui_SendMessage(LIST,0xf190,0,0)>1 && !reload(window))return;
            BYTE(0x238f0d9u)=0;
        }
        selected_names(window);return;
    }
    if(notification!=7u)return;
    unsigned count=(unsigned)native_gui_SendMessage(LIST,0xf190,0,0);
    if(BYTE(0x238f0d9u)==1 && (int)count>1 && !reload(window))return;
    if(WORD(0x22f8504u)==1u){
        if(!BYTE(0x22f80fcu)){
            BYTE(0x22f80fcu)=1;
            unsigned item=(unsigned)native_gui_SendMessage(LIST,0xf188,0,0);
            WORD(0x22f7a44u)=item;WORD(0x22f7a40u)=item;
        }else if(BYTE(0x22f80fcu)==1){
            unsigned item=(unsigned)native_gui_SendMessage(LIST,0xf188,0,0);WORD(0x22f7a40u)=item;
            if(item!=~0u && item==WORD(0x22f7a44u)){
                send_completion(window,native_filedlg_CommitSelection(window,INFO),1);
                BYTE(0x22f7a52u)=0;BYTE(0x22f80fcu)=0;
                WORD(0x22f7a44u)=~0u;WORD(0x22f7a40u)=~0u;
                return;
            }
        }
    }
    if(!WORD(0x22f8504u) || WORD(0x22f7a44u)==~0u || WORD(0x22f7a40u)==~0u){
        BYTE(0x22f80fcu)=0;WORD(0x22f7a44u)=~0u;WORD(0x22f7a40u)=~0u;
    }else if(WORD(0x22f7a40u)!=WORD(0x22f7a44u))WORD(0x22f7a44u)=WORD(0x22f7a40u);
    BYTE(0x238f0d9u)=0;selected_names(window);
}

FN(native_filedlg_MainProc)
int native_filedlg_MainProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x123:if(initialize(window,lp))return 1;break;
    case 0xb1:paint(window);break;
    case 0x50:if(!wp)hover(window);break;
    case 1: {
        WORD(0x22f7a48u)=(unsigned short)lp;WORD(0x22f7a4cu)=lp>>16;BYTE(0x22f7a50u)=1;
        int result=native_filedlg_HandlePointer(window,message,wp,lp);
        if(result==-2 || result==-4)send_completion(window,result,1);
        break;
    }
    case 2:
        if(BYTE(0x22f7a50u)){
            BYTE(0x22f7a50u)=0;send_completion(window,native_filedlg_HandlePointer(window,message,wp,lp),1);
        }
        break;
    case 0x120:command(window,wp);break;
    case 0x829:
        if(WORD(0x22f8050u)&2u)native_gui_IncludeWindowStyle(LIST,8);
        WORD(0x22f8504u)=0;break;
    case 0x82a:
        if(WORD(0x22f8050u)&2u)native_gui_ExcludeWindowStyle(LIST,8);
        BYTE(0x238f0d9u)=1;WORD(0x22f8504u)=1;break;
    case 0x10:
        if(wp==28)BYTE(0x22f7a51u)=1;
        else if(wp==1)native_gui_SendMessage(window,0x66,2,0);
        break;
    case 0x12:
        if(BYTE(0x22f7a51u)==1 && wp==28)send_completion(window,native_filedlg_CommitSelection(window,INFO),0);
        BYTE(0x22f7a51u)=0;break;
    case 0x7fd: {
        unsigned help;
        if(WORD(0x22f804cu))help=(WORD(0x22f8050u)&2u)?0x220f0ecu:0x220f454u;
        else help=0x220f6c0u;
        filedialog_backend_Help((int)window,(unsigned char*)help);break;
    }
    case 0x66:
        if(WORD(0x22f80ecu)){native_runtime_free(WORD(0x22f80ecu));WORD(0x22f80ecu)=0;}
        if(!wp)wp=2;
        if(wp==2){
            native_gui_FDlg_MemFree((FileDialogPath*)WORD(0x22f8070u));
            WORD(0x22f8070u)=0;WORD(0x22f8074u)=0;
        }else{WORD(0x22f8074u)=WORD(0x22f8070u);WORD(0x22f8070u)=0;}
        native_gui_EndDialog(window,wp);return 0;
    }
    return (unsigned)native_gui_DefaultDialogProc(window,message,wp,lp);
}
