/* SPDX-License-Identifier: Apache-2.0
 * Pointer press/release, parent navigation and selection-button lifecycle. */
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define INFO ((FileDialogInfo*)0x22f8048u)
extern unsigned native_gui_GetDlgItem(unsigned,unsigned);
extern unsigned native_gui_SetFocus(unsigned);
extern volatile struct native_gui_device_context *native_gui_GetClientDC(unsigned);
#include "native_gui_image_area.h"
static inline void filedialog_backend_PutImageArea(int a0,int a1,int a2,int a3,int a4,unsigned char* a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
extern void filedialog_backend_PutSubImageArea(int,int,int,int,int,unsigned char*,int,int);

typedef union {
    unsigned char bytes[2148];
    struct {
        unsigned outgoing[4];
        unsigned char removed[1024],entry[1024];
        unsigned window,message,result,dc,last_separator,list,remaining[15];
    } fields;
} PointerWorkingRecord;
_Static_assert(__builtin_offsetof(PointerWorkingRecord,fields.window)==0x810,"native pointer saved HWND");
_Static_assert(sizeof(PointerWorkingRecord)==2148,"native pointer work object");

static int contains(unsigned rectangle,int x,int y,unsigned inclusive_right)
{
    if(x<(int)WORD(rectangle))return 0;
    if(inclusive_right?x>(int)WORD(rectangle+8u):x>=(int)WORD(rectangle+8u))return 0;
    if(y<(int)WORD(rectangle+4u))return 0;
    return y<=(int)WORD(rectangle+12u);
}
static void whole(unsigned dc,unsigned rectangle,unsigned image)
{
    filedialog_backend_PutImageArea((int)dc,(int)WORD(rectangle),(int)WORD(rectangle+4u),0,0,(unsigned char*)image);
}
static void subpart(unsigned dc,unsigned rectangle,unsigned image,unsigned origin)
{
    unsigned left=WORD(rectangle),top=WORD(rectangle+4u);
    unsigned right=WORD(rectangle+8u),bottom=WORD(rectangle+12u);
    filedialog_backend_PutSubImageArea((int)dc,(int)left,(int)top,(int)(right-left+1u),
        (int)(bottom-top+1u),(unsigned char*)image,(int)(left-WORD(origin)),0);
}
static int parent_directory(volatile PointerWorkingRecord *working)
{
    unsigned removed=(unsigned)working+0x10u,entry=(unsigned)working+0x410u;
    unsigned length=native_runtime_strlen((unsigned)INFO->defualtDir);
    unsigned separators=0;
    for(unsigned index=length-1u;index!=(unsigned)-1;--index){
        if(*(volatile signed char*)((unsigned)INFO->defualtDir+index)!=92)continue;
        if(!separators){working->fields.last_separator=index;separators=1;continue;}
        WORD(0x22f80f0u)=index+2u;
        unsigned allocation=native_runtime_malloc(index+2u);WORD(0x22f80ecu)=allocation;
        if(!allocation)return -2;
        unsigned count=working->fields.last_separator-index-1u;
        native_runtime_memcpy(removed,(unsigned)INFO->defualtDir+index+1u,count);
        BYTE(removed+count)=0;BYTE((unsigned)INFO->defualtDir+index+1u)=0;
        native_runtime_strcpy(WORD(0x22f80ecu),(unsigned)INFO->defualtDir);
        native_runtime_free((unsigned)INFO->defualtDir);
        INFO->defualtDir=(char*)WORD(0x22f80ecu);
        break;
    }
    int result=(int)native_filedlg_ClassifyPath((unsigned)INFO->defualtDir);
    WORD(0x238eedcu)=(unsigned)result;
    if(result==-2)return result;
    if(WORD(0x22f80e4u) && (INFO->dwFlags&2)){
        native_gui_ExcludeWindowStyle(working->fields.list,8);
        WORD(0x22f80e4u)=0;WORD(0x22f8504u)=1;
        whole(working->fields.dc,0x220fd58u,0x220deccu);
    }
    result=native_filedlg_ScanDirectory(working->fields.window,INFO,2);
    working->fields.result=(unsigned)result;
    if(!result)BYTE(0x22f80fcu)=0;
    unsigned index=0;
    while(index<WORD(0x22f8078u)){
        native_gui_SendMessage(working->fields.list,0xf189,index,entry);
        if(!native_runtime_strcmp(removed,entry))break;
        ++index;
    }
    if(index==WORD(0x22f8078u))index=0;
    native_gui_SendMessage(working->fields.list,0xf186,index,0);
    native_gui_SetFocus(working->fields.list);
    unsigned edit=native_gui_GetDlgItem(working->fields.window,0x64);
    native_gui_InvalidateRect(edit,0,1);
    return (int)working->fields.result;
}

FN(native_filedlg_HandlePointer)
int native_filedlg_HandlePointer(unsigned window,unsigned message,unsigned ignored,unsigned packed)
{
    (void)ignored;
    volatile PointerWorkingRecord working;
    working.fields.window=window;working.fields.message=message;
    working.fields.dc=(unsigned)native_gui_GetClientDC(window);
    working.fields.result=0;
    int x=(unsigned short)packed,y=(int)(packed>>16);
    native_gui_SetInstantPaint(1);
    if(working.fields.message==1){
        WORD(0x22f7a70u)=(unsigned)x;WORD(0x22f7a74u)=(unsigned)y;
        if(contains(0x238ef98u,x,y,1))whole(working.fields.dc,0x238ef98u,0x220de64u);
        else{
            unsigned rectangle=0,image=0,origin=0;
            if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2)){
                if(contains(0x220fd78u,x,y,1))rectangle=0x220fd78u;
                else if(contains(0x220fd68u,x,y,0))rectangle=0x220fd68u;
                else if(contains(0x220fd88u,x,y,0))rectangle=0x220fd88u;
                if(rectangle){image=0x220e19cu;origin=0x220fd58u;}
            }
            if(!rectangle && INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2)){
                if(contains(0x220fda8u,x,y,1))rectangle=0x220fda8u;
                else if(contains(0x220fdb8u,x,y,1))rectangle=0x220fdb8u;
                if(rectangle){image=0x220e73cu;origin=0x220fd98u;}
            }
            if(!rectangle && !INFO->bOpenFileDlg){
                if(contains(0x220fda8u,x,y,1))rectangle=0x220fda8u;
                else if(contains(0x220fdb8u,x,y,1))rectangle=0x220fdb8u;
                if(rectangle){image=0x220ecdcu;origin=0x220fd98u;}
            }
            if(rectangle)subpart(working.fields.dc,rectangle,image,origin);
            else working.fields.result=(unsigned)-3;
        }
    }else if(working.fields.message==2){
        int initial_x=(int)WORD(0x22f7a70u),initial_y=(int)WORD(0x22f7a74u);
        if(contains(0x238ef98u,initial_x,initial_y,1)){
            working.fields.list=native_gui_GetDlgItem(working.fields.window,0x67);
            whole(working.fields.dc,0x238ef98u,0x220ddfcu);
            if(contains(0x238ef98u,x,y,1) && WORD(0x238eee0u)==1)
                working.fields.result=(unsigned)parent_directory(&working);
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(0x220fd68u,initial_x,initial_y,1)){
            unsigned list=native_gui_GetDlgItem(working.fields.window,0x67);
            if(!list)working.fields.result=(unsigned)-4;
            else{
                unsigned state=WORD(0x22f80e4u);
                if(!state){
                    if(contains(0x220fd68u,x,y,1))
                        native_gui_SendMessage(working.fields.window,0x829,0,0);
                    else whole(working.fields.dc,0x220fd58u,0x220deccu);
                }else if(state==1){
                    if((INFO->dwFlags&2) && contains(0x220fd68u,x,y,1))
                        native_gui_SendMessage(working.fields.window,0x82a,0,0);
                    whole(working.fields.dc,0x220fd58u,0x220deccu);
                }
                WORD(0x22f80e4u)=WORD(0x22f80e4u)?0:1;
            }
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(0x220fd78u,initial_x,initial_y,1)){
            subpart(working.fields.dc,0x220fd78u,0x220deccu,0x220fd58u);
            if(contains(0x220fd78u,x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(0x220fd88u,initial_x,initial_y,1)){
            whole(working.fields.dc,0x220fd58u,0x220deccu);
            if(contains(0x220fd88u,x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else if(INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2) &&
                 contains(0x220fda8u,initial_x,initial_y,1)){
            whole(working.fields.dc,0x220fd98u,0x220e46cu);
            if(contains(0x220fda8u,x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2) &&
                 contains(0x220fdb8u,initial_x,initial_y,1)){
            whole(working.fields.dc,0x220fd98u,0x220e46cu);
            if(contains(0x220fdb8u,x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else if(!INFO->bOpenFileDlg && contains(0x220fda8u,initial_x,initial_y,1)){
            whole(working.fields.dc,0x220fd98u,0x220ea0cu);
            if(contains(0x220fda8u,x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(!INFO->bOpenFileDlg && contains(0x220fdb8u,initial_x,initial_y,1)){
            whole(working.fields.dc,0x220fd98u,0x220ea0cu);
            if(contains(0x220fdb8u,x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else working.fields.result=(unsigned)-3;
    }
    native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)working.fields.dc);
    return (int)working.fields.result;
}
