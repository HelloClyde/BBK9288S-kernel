/* SPDX-License-Identifier: Apache-2.0 - native Toolbar WndProc, no native proxy. */
#include "native_gui_toolbar.h"
FN(native_gui_toolbar_proc)
int native_gui_toolbar_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp)
{
    unsigned window=(unsigned)sdk_window,message=(unsigned)sdk_message;
    switch(message){
    case BBK_MSG_CREATE:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_runtime_calloc(1,sizeof(ToolbarState));
        if(!state)return BBK_TB_ERRSPACE;
        state->count=0;state->last=0;state->first=0;state->background=0;state->opaque32=0;
        state->pressed=-1;state->opaque40=0;state->opaque44=0;
        native_gui_ExcludeWindowStyle(window,BBK_WS_BORDER);
        unsigned style=native_gui_GetWindowStyle(window);
        if(style&BBK_STY_TB_BMP_32X32)state->width=state->height=36;
        else if(style&BBK_STY_TB_BMP_CUSTOM){unsigned dimensions=native_gui_GetWindowAdditionalData(window);state->width=(unsigned short)dimensions;state->height=dimensions>>16;}
        else state->width=state->height=20;
        unsigned caption=native_gui_GetWindowCaption(window);
        if((style&BBK_STY_TB_USEBKBMP)&&*(volatile signed char*)caption){
            state->background=(T_GUI_Bitmap*)native_runtime_calloc(1,sizeof(T_GUI_Bitmap));
            if(!state->background)return BBK_TB_ERRSPACE;
            if(native_gui_LoadBitmapFromBmpMemory(0,state->background,(const unsigned char*)caption)<0){
                native_runtime_free((unsigned)state->background);state->background=0;
                /* Preserve the original early failure ownership/return path. */
                break;
            }
        }
        native_gui_SetWindowAdditionalData2((int)window,(unsigned)state);break;
    }
    case BBK_MSG_SIZECHANGING:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        volatile Rect *input=(volatile Rect*)wp,*output=(volatile Rect*)lp;
        output->left=input->left;output->top=input->top;output->right=input->right;
        output->bottom=input->top+state->height+4;return 0;
    }
    case BBK_MSG_SIZECHANGED:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        volatile Rect *output=(volatile Rect*)lp;output->bottom=output->top+state->height+4;return 0;
    }
    case BBK_MSG_DESTROY:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        if(state->background)native_runtime_free((unsigned)state->background);
        volatile ToolbarItem *item=state->first;
        while(item){volatile ToolbarItem *next=item->next;native_runtime_free((unsigned)item);item=next;}
        native_runtime_free((unsigned)state);break;
    }
    case BBK_MSG_PAINT:{
        unsigned state=native_gui_GetWindowAdditionalData2((int)window);
        volatile DC *dc=native_gui_BeginPaint(window);native_gui_toolbar_Paint(window,(unsigned)dc,state);native_gui_EndPaint(window,dc);break;
    }
    case BBK_MSG_TB_ADDITEM:{
        volatile ToolbarState *state=(volatile ToolbarState*)native_gui_GetWindowAdditionalData2((int)window);
        const volatile ToolbarItemInput *input=(const volatile ToolbarItemInput*)lp;
        volatile ToolbarItem *item=(volatile ToolbarItem*)native_runtime_calloc(1,sizeof(ToolbarItem));
        if(!item)return BBK_TB_ERRSPACE;
        Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
        item->id=input->id;item->position=input->position;item->draw_disabled=1;item->type=input->type;item->hint[0]=0;
        if(input->caption){native_runtime_strncpy((unsigned)item->caption,(unsigned)input->caption,sizeof item->caption-1);item->caption[sizeof item->caption-1]=0;}
        else item->caption[0]=0;
        item->bitmap=input->bitmap;native_gui_toolbar_LayoutItem(window,(unsigned)state,(unsigned)item);item->next=0;
        if(state->count==0){state->last=(ToolbarItem*)item;state->first=(ToolbarItem*)item;}
        else if(state->count>0){state->last->next=(ToolbarItem*)item;state->last=(ToolbarItem*)item;}
        state->count=state->count+1;native_gui_InvalidateRect(window,0,0);break;
    }
    case BBK_MSG_LBUTTONDOWN:{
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
    case BBK_MSG_LBUTTONUP:{
        unsigned address=native_gui_GetWindowAdditionalData2((int)window);
        volatile ToolbarState *state=(volatile ToolbarState*)address;
        if(native_gui_GetCapture()!=window)break;
        native_gui_ReleaseCapture();
        volatile ToolbarItem *item=(volatile ToolbarItem*)native_gui_toolbar_FindPressed(address);
        if(!item)break;
        native_gui_SetInstantPaint(1);native_gui_toolbar_ErasePressed(window);native_gui_SetInstantPaint(0);
        native_gui_InvalidateRect(window,0,0);
        unsigned parent=native_gui_GetParent(window),control=native_gui_GetDlgCtrlID(window);
        native_gui_SendMessage((int)parent,BBK_MSG_COMMAND,(unsigned short)control|((unsigned)(unsigned short)item->id<<16),window);
        state->pressed=-1;break;
    }
    case BBK_MSG_NCLBUTTONDOWN:case BBK_MSG_KILLFOCUS:native_gui_toolbar_ErasePressed(window);break;
    case BBK_MSG_TB_ENABLE:case BBK_MSG_TB_DISABLE:{
        unsigned address=native_gui_GetWindowAdditionalData2((int)window);
        native_gui_toolbar_SetEnabled(address,lp,message==BBK_MSG_TB_DISABLE?1:0);
        native_gui_InvalidateRect(window,0,1);break;
    }
    default:break;
    }
    return native_gui_DefaultControlProc(sdk_window,sdk_message,wp,lp);
}
