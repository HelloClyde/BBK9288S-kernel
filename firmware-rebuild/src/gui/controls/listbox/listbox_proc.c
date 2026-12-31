/* SPDX-License-Identifier: Apache-2.0 - original ListBox window service. */
#include "listbox_proc_input.h"
LB_FN(native_gui_listbox_proc)
int native_gui_listbox_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    lb_rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    volatile lb_control *control=(volatile lb_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;
    int action;unsigned result=lb_property_message(window,message,wp,lp,style,control,client,&action);
    if(action==LB_DIRECT)return result;
    if(action==LB_UNHANDLED){
        volatile lb_state *state=control->state;
        switch(message){
        case BBK_MSG_CREATE:{
            state=(volatile lb_state*)native_runtime_calloc(sizeof(lb_state),1);if(!state)return 0xfffffffeu;
            state->background_bitmap=0;control->state=(lb_state*)state;
            native_gui_listbox_metrics(state,style,client);
            if(!native_gui_listbox_pool_init(state,8)){native_runtime_free((unsigned)state);return 0xffffffffu;}
            native_gui_listbox_content_reset(state);state->horizontal_skip=0;break;
        }
        case BBK_MSG_SIZECHANGED:native_gui_listbox_metrics(state,style,client);break;
        case BBK_MSG_DESTROY:native_gui_listbox_content_destroy(state);native_runtime_free((unsigned)state);break;
        case BBK_MSG_CLOSE:if(style&BBK_WS_CAPTION){native_gui_DestroyControl(window);return 0;}break;
        case BBK_MSG_LBUTTONDOWN:lb_mouse(window,lp,style,control);break;
        case BBK_MSG_KEYDOWN:if(lb_key(window,wp,style,control,client)==LB_DIRECT)return 0;break;
        case BBK_MSG_CHAR:lb_character(window,wp,style,control);break;
        case BBK_MSG_SETFOCUS:{
            if(state->focus_flags&NATIVE_LIST_FOCUS_GUARD)break;
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            lb_notice(window,control,BBK_SIG_LB_SETFOCUS);return 0;
        }
        case BBK_MSG_KILLFOCUS:{
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            state->focus_flags&=~(unsigned)NATIVE_LIST_FOCUS_GUARD;lb_notice(window,control,BBK_SIG_LB_KILLFOCUS);return 0;
        }
        case BBK_MSG_GETFONT:return (unsigned)(state->font?state->font:native_gui_GetSystemFont());
        case BBK_MSG_SETFONT:
            if(state->font==(struct T_GUI_LogFont *)lp)break;
            state->font=(struct T_GUI_LogFont *)lp;native_gui_listbox_metrics(state,style,client);lb_refresh_scroll(window,state);break;
        case BBK_MSG_PAINT:{
            volatile DC *dc=native_gui_BeginPaint(window);
            native_gui_listbox_paint((unsigned)dc,style,state,client);native_gui_EndPaint(window,dc);break;
        }
        case BBK_MSG_GETDLGCODE:return 9;
        case BBK_MSG_GETTEXTLENGTH:case BBK_MSG_GETTEXT:case BBK_MSG_SETTEXT:return 0xffffffffu;
        case BBK_MSG_VSCROLL:if(lb_vertical_scroll(window,wp,lp,state))return 0;break;
        case BBK_MSG_ERASEBKGND:{
            if(!state->background_bitmap)break;
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            int width=lb_plus(lb_minus(rectangle.right,rectangle.left),1);
            int height=lb_plus(lb_minus(rectangle.bottom,rectangle.top),1);
            if(!native_gui_image_CheckFormat((unsigned)state->background_bitmap,width,height,2))break;
            volatile struct native_gui_device_context *dc=native_gui_GetClientDC(window);
            if(lp){
                volatile lb_rect *part=(volatile lb_rect*)lp;
                int x=part->left,y=part->top;
                native_gui_PutSubImageArea((int)(unsigned)dc,x,y,lb_plus(lb_minus(part->right,x),1),
                    lb_plus(lb_minus(part->bottom,y),1),state->background_bitmap,x,y);
            }else native_gui_PutImageArea((int)(unsigned)dc,0,0,width,height,state->background_bitmap);
            native_gui_ReleaseDC(dc);return 0;
        }
        default:break;
        }
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
