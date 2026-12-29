/* SPDX-License-Identifier: Apache-2.0
 * Pointer press/release, parent navigation and selection-button lifecycle. */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_file_panel_rom.h"
#include "native_file_windows.h"
#include "file_dialog_state.h"
#include "file_dialog_abi.h"
#include "native_runtime.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define WORD(a) (*(volatile unsigned*)(a))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define INFO ((FileDialogInfo*)FD_ADDRESS(Info.sdk))
extern volatile struct native_gui_device_context *native_gui_GetClientDC(unsigned);
#include "native_gui_image_area.h"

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
    native_gui_PutImageArea((int)dc,(int)WORD(rectangle),(int)WORD(rectangle+4u),0,0,(unsigned char*)image);
}
static void subpart(unsigned dc,unsigned rectangle,unsigned image,unsigned origin)
{
    unsigned left=WORD(rectangle),top=WORD(rectangle+4u);
    unsigned right=WORD(rectangle+8u),bottom=WORD(rectangle+12u);
    native_gui_PutSubImageArea((int)dc,(int)left,(int)top,(int)(right-left+1u),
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
        FD_RAM.DirectoryBytes=index+2u;
        unsigned allocation=native_runtime_malloc(index+2u);FD_RAM.Directory=allocation;
        if(!allocation)return -2;
        unsigned count=working->fields.last_separator-index-1u;
        native_runtime_memcpy(removed,(unsigned)INFO->defualtDir+index+1u,count);
        BYTE(removed+count)=0;BYTE((unsigned)INFO->defualtDir+index+1u)=0;
        native_runtime_strcpy(FD_RAM.Directory,(unsigned)INFO->defualtDir);
        native_runtime_free((unsigned)INFO->defualtDir);
        INFO->defualtDir=(char*)FD_RAM.Directory;
        break;
    }
    int result=(int)native_filedlg_ClassifyPath((unsigned)INFO->defualtDir);
    FD_WINDOWS.path_kind=(unsigned)result;
    if(result==-2)return result;
    if(FD_RAM.MultiSelect && (INFO->dwFlags&2)){
        native_gui_ExcludeWindowStyle(working->fields.list,8);
        FD_RAM.MultiSelect=0;FD_RAM.ListEnabled=1;
        whole(working->fields.dc,BBK_FD_BOUNDS(BBK_FD_MULTI_BAR),BBK_FD_IMAGE(multi));
    }
    result=native_filedlg_ScanDirectory(working->fields.window,INFO,2);
    working->fields.result=(unsigned)result;
    if(!result)FD_RAM.AwaitSecondClick=0;
    unsigned index=0;
    while(index<FD_RAM.Counts.directories){
        native_gui_SendMessage(working->fields.list,0xf189,index,entry);
        if(!native_runtime_strcmp(removed,entry))break;
        ++index;
    }
    if(index==FD_RAM.Counts.directories)index=0;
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
        FD_RAM.NameDialog.x=(unsigned)x;FD_RAM.NameDialog.y=(unsigned)y;
        if(contains(FD_WINDOW_ADDR(upper),x,y,1))whole(working.fields.dc,FD_WINDOW_ADDR(upper),BBK_FD_IMAGE(upper_pressed));
        else{
            unsigned rectangle=0,image=0,origin=0;
            if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2)){
                if(contains(BBK_FD_BOUNDS(BBK_FD_MULTI_OK),x,y,1))rectangle=BBK_FD_BOUNDS(BBK_FD_MULTI_OK);
                else if(contains(BBK_FD_BOUNDS(BBK_FD_TOGGLE),x,y,0))rectangle=BBK_FD_BOUNDS(BBK_FD_TOGGLE);
                else if(contains(BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL),x,y,0))rectangle=BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL);
                if(rectangle){image=BBK_FD_IMAGE(multi_pressed);origin=BBK_FD_BOUNDS(BBK_FD_MULTI_BAR);}
            }
            if(!rectangle && INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2)){
                if(contains(BBK_FD_BOUNDS(BBK_FD_OK),x,y,1))rectangle=BBK_FD_BOUNDS(BBK_FD_OK);
                else if(contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,1))rectangle=BBK_FD_BOUNDS(BBK_FD_CANCEL);
                if(rectangle){image=BBK_FD_IMAGE(open_pressed);origin=BBK_FD_BOUNDS(BBK_FD_BAR);}
            }
            if(!rectangle && !INFO->bOpenFileDlg){
                if(contains(BBK_FD_BOUNDS(BBK_FD_OK),x,y,1))rectangle=BBK_FD_BOUNDS(BBK_FD_OK);
                else if(contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,1))rectangle=BBK_FD_BOUNDS(BBK_FD_CANCEL);
                if(rectangle){image=BBK_FD_IMAGE(save_pressed);origin=BBK_FD_BOUNDS(BBK_FD_BAR);}
            }
            if(rectangle)subpart(working.fields.dc,rectangle,image,origin);
            else working.fields.result=(unsigned)-3;
        }
    }else if(working.fields.message==2){
        int initial_x=(int)FD_RAM.NameDialog.x,initial_y=(int)FD_RAM.NameDialog.y;
        if(contains(FD_WINDOW_ADDR(upper),initial_x,initial_y,1)){
            working.fields.list=native_gui_GetDlgItem(working.fields.window,0x67);
            whole(working.fields.dc,FD_WINDOW_ADDR(upper),BBK_FD_IMAGE(upper));
            if(contains(FD_WINDOW_ADDR(upper),x,y,1) && FD_WINDOWS.parent_enabled==1)
                working.fields.result=(unsigned)parent_directory(&working);
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(BBK_FD_BOUNDS(BBK_FD_TOGGLE),initial_x,initial_y,1)){
            unsigned list=native_gui_GetDlgItem(working.fields.window,0x67);
            if(!list)working.fields.result=(unsigned)-4;
            else{
                unsigned state=FD_RAM.MultiSelect;
                if(!state){
                    if(contains(BBK_FD_BOUNDS(BBK_FD_TOGGLE),x,y,1))
                        native_gui_SendMessage(working.fields.window,0x829,0,0);
                    else whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_MULTI_BAR),BBK_FD_IMAGE(multi));
                }else if(state==1){
                    if((INFO->dwFlags&2) && contains(BBK_FD_BOUNDS(BBK_FD_TOGGLE),x,y,1))
                        native_gui_SendMessage(working.fields.window,0x82a,0,0);
                    whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_MULTI_BAR),BBK_FD_IMAGE(multi));
                }
                FD_RAM.MultiSelect=FD_RAM.MultiSelect?0:1;
            }
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(BBK_FD_BOUNDS(BBK_FD_MULTI_OK),initial_x,initial_y,1)){
            subpart(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_MULTI_OK),BBK_FD_IMAGE(multi),BBK_FD_BOUNDS(BBK_FD_MULTI_BAR));
            if(contains(BBK_FD_BOUNDS(BBK_FD_MULTI_OK),x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(INFO->bOpenFileDlg==1 && (INFO->dwFlags&2) &&
                 contains(BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL),initial_x,initial_y,1)){
            whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_MULTI_BAR),BBK_FD_IMAGE(multi));
            if(contains(BBK_FD_BOUNDS(BBK_FD_MULTI_CANCEL),x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else if(INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2) &&
                 contains(BBK_FD_BOUNDS(BBK_FD_OK),initial_x,initial_y,1)){
            whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_BAR),BBK_FD_IMAGE(open));
            if(contains(BBK_FD_BOUNDS(BBK_FD_OK),x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(INFO->bOpenFileDlg==1 && !(INFO->dwFlags&2) &&
                 contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),initial_x,initial_y,1)){
            whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_BAR),BBK_FD_IMAGE(open));
            if(contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else if(!INFO->bOpenFileDlg && contains(BBK_FD_BOUNDS(BBK_FD_OK),initial_x,initial_y,1)){
            whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_BAR),BBK_FD_IMAGE(save));
            if(contains(BBK_FD_BOUNDS(BBK_FD_OK),x,y,1))
                working.fields.result=(unsigned)native_filedlg_CommitSelection(working.fields.window,INFO);
        }else if(!INFO->bOpenFileDlg && contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),initial_x,initial_y,1)){
            whole(working.fields.dc,BBK_FD_BOUNDS(BBK_FD_BAR),BBK_FD_IMAGE(save));
            if(contains(BBK_FD_BOUNDS(BBK_FD_CANCEL),x,y,1))native_gui_PostMessage(working.fields.window,0x66,2,0);
        }else working.fields.result=(unsigned)-3;
    }
    native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC((volatile struct native_gui_device_context*)working.fields.dc);
    return (int)working.fields.result;
}
