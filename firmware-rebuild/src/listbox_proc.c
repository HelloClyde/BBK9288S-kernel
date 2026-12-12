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
        case 0x60:{
            state=(volatile lb_state*)native_runtime_calloc(80,1);if(!state)return 0xfffffffeu;
            state->background_bitmap=0;control->state=(lb_state*)state;
            native_gui_listbox_metrics(state,style,client);
            if(!native_gui_listbox_pool_init(state,8)){native_runtime_free((unsigned)state);return 0xffffffffu;}
            native_gui_listbox_content_reset(state);state->horizontal_skip=0;break;
        }
        case 0x26:native_gui_listbox_metrics(state,style,client);break;
        case 0x64:native_gui_listbox_content_destroy(state);native_runtime_free((unsigned)state);break;
        case 0x66:if(style&0x20000000u){native_gui_DestroyControl(window);return 0;}break;
        case 0x1:lb_mouse(window,lp,style,control);break;
        case 0x10:if(lb_key(window,wp,style,control,client)==LB_DIRECT)return 0;break;
        case 0x11:lb_character(window,wp,style,control);break;
        case 0x30:{
            if(state->word0&1u)break;
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            lb_notice(window,control,4);return 0;
        }
        case 0x31:{
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            state->word0&=~1u;lb_notice(window,control,5);return 0;
        }
        case 0x130:return state->font?state->font:(unsigned)native_gui_GetSystemFont();
        case 0x131:
            if(state->font==lp)break;
            state->font=lp;native_gui_listbox_metrics(state,style,client);lb_refresh_scroll(window,state);break;
        case 0xb1:{
            volatile DC *dc=native_gui_BeginPaint(window);
            native_gui_listbox_paint((unsigned)dc,style,state,client);native_gui_EndPaint(window,dc);break;
        }
        case 0x122:return 9;
        case 0x132:case 0x133:case 0x134:return 0xffffffffu;
        case 0x43:if(lb_vertical_scroll(window,wp,lp,state))return 0;break;
        case 0xb0:{
            if(!state->background_bitmap)break;
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            int width=lb_plus(lb_minus(rectangle.right,rectangle.left),1);
            int height=lb_plus(lb_minus(rectangle.bottom,rectangle.top),1);
            if(!listbox_backend_check_bitmap(state->background_bitmap,width,height,2))break;
            volatile struct native_gui_device_context *dc=native_gui_GetClientDC(window);
            if(lp){
                volatile lb_rect *part=(volatile lb_rect*)lp;
                int x=part->left,y=part->top;
                native_gui_backend_BasicPutSubImage((unsigned)dc,x,y,lb_plus(lb_minus(part->right,x),1),
                    lb_plus(lb_minus(part->bottom,y),1),state->background_bitmap,x,y);
            }else listbox_backend_DrawBitmap((unsigned)dc,0,0,width,height,state->background_bitmap);
            native_gui_ReleaseDC(dc);return 0;
        }
        default:break;
        }
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
