/* SPDX-License-Identifier: Apache-2.0 - native Toolbar WndProc, no native proxy. */
#include "native_gui_toolbar.h"
FN(native_gui_toolbar_proc)
int native_gui_toolbar_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp)
{
    unsigned window=(unsigned)sdk_window,message=(unsigned)sdk_message;
    switch(message){
    case 0x60:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_runtime_calloc(1,48);
        if(!state)return -2;
        state->count=0;state->last=0;state->first=0;state->background=0;state->opaque32=0;
        state->pressed=-1;state->opaque40=0;state->opaque44=0;
        native_gui_ExcludeWindowStyle(window,0x400000);
        unsigned style=native_gui_GetWindowStyle(window);
        if(style&1)state->width=state->height=36;
        else if(style&2){unsigned dimensions=native_gui_GetWindowAdditionalData(window);state->width=(unsigned short)dimensions;state->height=dimensions>>16;}
        else state->width=state->height=20;
        unsigned caption=native_gui_GetWindowCaption(window);
        if((style&4)&&*(volatile signed char*)caption){
            state->background=(T_GUI_Bitmap*)native_runtime_calloc(1,28);
            if(!state->background)return -2;
            if(native_gui_LoadBitmapFromBmpMemory(0,state->background,(const unsigned char*)caption)<0){
                native_runtime_free((unsigned)state->background);state->background=0;
                /* Preserve the original early failure ownership/return path. */
                break;
            }
        }
        native_gui_SetWindowAdditionalData2((int)window,(unsigned)state);break;
    }
    case 0x25:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        volatile Rect *input=(volatile Rect*)wp,*output=(volatile Rect*)lp;
        output->left=input->left;output->top=input->top;output->right=input->right;
        output->bottom=input->top+state->height+4;return 0;
    }
    case 0x26:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        volatile Rect *output=(volatile Rect*)lp;output->bottom=output->top+state->height+4;return 0;
    }
    case 0x64:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        if(state->background)native_runtime_free((unsigned)state->background);
        volatile ToolbarItem *item=state->first;
        while(item){volatile ToolbarItem *next=item->next;native_runtime_free((unsigned)item);item=next;}
        native_runtime_free((unsigned)state);break;
    }
    case 0xb1:{
        unsigned state=native_gui_GetWindowAdditionalData2((int)window);
        volatile DC *dc=native_gui_BeginPaint(window);native_gui_toolbar_Paint(window,(unsigned)dc,state);native_gui_EndPaint(window,dc);break;
    }
    case 0xfe00:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        const volatile ToolbarItemInput *input=(const volatile ToolbarItemInput*)lp;
        volatile ToolbarItem *item=(volatile ToolbarItem*)native_runtime_calloc(1,116);
        if(!item)return -2;
        Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
        item->id=input->id;item->position=input->position;item->enabled=1;item->type=input->type;item->hint[0]=0;
        if(input->caption){native_runtime_strncpy((unsigned)item->caption,(unsigned)input->caption,10);item->caption[10]=0;}
        else item->caption[0]=0;
        item->bitmap=input->bitmap;native_gui_toolbar_LayoutItem(window,(unsigned)state,(unsigned)item);item->next=0;
        if(state->count==0){state->last=(ToolbarItem*)item;state->first=(ToolbarItem*)item;}
        else if(state->count>0){state->last->next=(ToolbarItem*)item;state->last=(ToolbarItem*)item;}
        state->count=state->count+1;native_gui_InvalidateRect(window,0,0);break;
    }
    case 1:{
        unsigned address=native_gui_GetWindowAdditionalData2((int)window);
        volatile ToolbarState *state=(volatile ToolbarState*)address;
        int x=(short)lp,y=(int)lp>>16;
        if(native_gui_GetCapture()==window)break;
        native_gui_SetCapture(window);
        volatile ToolbarItem *item=(volatile ToolbarItem*)native_gui_toolbar_HitTest(x,y,address);
        if(!item)break;
        state->pressed=(int)item->position;native_gui_SetInstantPaint(1);
        native_gui_toolbar_DrawDown(window,native_gui_toolbar_HitTest(x,y,address));native_gui_SetInstantPaint(0);break;
    }
    case 2:{
        unsigned address=native_gui_GetWindowAdditionalData2((int)window);
        volatile ToolbarState *state=(volatile ToolbarState*)address;
        if(native_gui_GetCapture()!=window)break;
        native_gui_ReleaseCapture();
        volatile ToolbarItem *item=(volatile ToolbarItem*)native_gui_toolbar_FindPressed(address);
        if(!item)break;
        native_gui_SetInstantPaint(1);native_gui_toolbar_ErasePressed(window);native_gui_SetInstantPaint(0);
        native_gui_InvalidateRect(window,0,0);
        unsigned parent=native_gui_GetParent(window),control=native_gui_GetDlgCtrlID(window);
        native_gui_SendMessage((int)parent,0x120,(unsigned short)control|((unsigned)(unsigned short)item->id<<16),window);
        state->pressed=-1;break;
    }
    case 8:case 0x31:native_gui_toolbar_ErasePressed(window);break;
    case 0xfe01:case 0xfe02:{
        unsigned address=native_gui_GetWindowAdditionalData2((int)window);
        native_gui_toolbar_SetEnabled(address,lp,message==0xfe02?1:0);
        native_gui_InvalidateRect(window,0,1);break;
    }
    default:break;
    }
    return native_gui_DefaultControlProc(sdk_window,sdk_message,wp,lp);
}
