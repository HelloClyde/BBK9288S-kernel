/* SPDX-License-Identifier: Apache-2.0 - original composite-control lifecycle and input policy. */
#include "native_combo_edit.h"
#include "basic_controls_abi.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "paint_abi.h"
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
unsigned native_gui_GetWindowText(unsigned,unsigned,unsigned);
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int subtract(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static void notify(unsigned window,volatile ce_control *control,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage(parent,0x120,control->identifier|(code<<16),window);
}
static void close_list(volatile ce_combo_state *state)
{native_gui_ShowWindow(state->list,0);state->flags&=0xffdfu;}
static void create_children(unsigned window,unsigned style,volatile ce_control *control,volatile ce_combo_state *state)
{
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    int edit_height=add(combo_edit_backend_Metric(7),4);
    int client_width=subtract(client.right,client.left);
    int arrow_width=combo_edit_backend_Metric(6);
    int edit_width=subtract(subtract(client_width,arrow_width),2);
    unsigned additional=control->additional_data;
    int list_height=additional?(int)additional:60;
    state->bitmap=(unsigned char*)0x209a750;
    state->list_left=client.left;state->list_right=client.right;
    state->list_top=add(client.top,edit_height);
    state->list_bottom=add(add(client.top,edit_height),list_height);
    int screen_x=client.right,screen_bottom=state->list_bottom;
    native_gui_ClientToScreen(window,&screen_x,&screen_bottom);
    if(screen_bottom>combo_edit_desktop_bottom){
        state->list_left=client.left;state->list_right=client.right;
        state->list_top=subtract(client.top,list_height);state->list_bottom=client.top;
    }
    unsigned edit=native_gui_CreateWindowEx(0x2099510,0x2099518,0x48400000u,0,100,
        client.left,client.top,edit_width,edit_height,window,0);
    state->edit=edit;
    if(style&0x8000u)native_gui_EnableWindow(edit,0);
    style&=~0x08400000u;
    state->list=native_gui_CreateWindowEx(0x209951c,0x209951c,style|0x00180001u,0x40000000u,101,
        state->list_left,state->list_top,client_width,list_height,window,0);
    state->button_left=subtract(client.right,arrow_width);state->button_right=client.right;
    state->button_top=client.top;state->button_bottom=add(client.top,edit_height);
}
CE_FN(native_gui_combobox_proc)
int native_gui_combobox_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    volatile ce_control *control=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;
    switch(message){
    case 0x60:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)native_runtime_malloc(64);
        if(!state){combo_edit_backend_fprintf(combo_edit_stderr,(const char*)0x20994ec);return 0xfffffffeu;}
        native_runtime_memset((unsigned)state,0,64);state->flags=0;state->item_count=0;
        control->state=(ce_edit_state*)state;create_children(window,style,control,state);break;
    }
    case 0x64:
        native_gui_DestroyAllControls(window);native_runtime_free((unsigned)control->state);break;
    case 0x25:{
        int height=add(combo_edit_backend_Metric(7),4);
        volatile Rect *input=(volatile Rect*)wp,*output=(volatile Rect*)lp;
        output->left=input->left;output->top=input->top;output->right=input->right;
        output->bottom=add(input->top,height);return 0;
    }
    case 0x34:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        unsigned short flags=state->flags;if(flags&0x20u)state->flags=flags&0xffdfu;break;
    }
    case 1:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(!native_gui_PtInRect((const volatile Rect*)&state->button_left,(short)lp,(short)(lp>>16)))break;
        if(state->flags&0x20u)close_list(state);
        else{native_gui_ShowWindow(state->list,16);state->flags|=0x20u;}break;
    }
    case 0x30:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        unsigned color=native_gui_GetSysPixelIndex(9);
        combo_edit_saved_background=native_gui_SetWindowBkColor(state->edit,color);
        native_gui_InvalidateRect(state->edit,0,1);break;
    }
    case 0x31:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        native_gui_SetWindowBkColor(state->edit,combo_edit_saved_background);
        native_gui_InvalidateRect(state->edit,0,1);
        if(state->flags&0x20u)close_list(state);break;
    }
    case 0x10:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(wp==1 || wp==0x1c){
            if(state->flags&0x20u){close_list(state);notify(window,control,wp==1?10:9);}
        }else if(wp==0x67 || wp==0x68 || wp==0x6c || wp==0x6d){
            if(!(style&1u) && !(state->flags&0x20u)){
                native_gui_ShowWindow(state->list,16);state->flags|=0x20u;
            }
            native_gui_SendMessage(state->list,message,wp,lp);
        }
        break;
    }
    case 0x120:{
        unsigned child=(unsigned short)wp,code=wp>>16;
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(child==101){
            if(code==7 || code==5)close_list(state);
            else if(code==1){
                int selected=(int)(unsigned)native_gui_SendMessage(state->list,0xf188,0,0);
                if(selected>=0){
                    unsigned length=(unsigned)native_gui_SendMessage(state->list,0xf18a,(unsigned)selected,0);
                    unsigned buffer=native_runtime_malloc(length+1u);if(!buffer)return 0xfffffffeu;
                    native_gui_SendMessage(state->list,0xf189,(unsigned)selected,buffer);
                    native_gui_SendMessage(state->edit,0x134,0,buffer);
                    native_runtime_free(buffer);
                }
                notify(window,control,1);
            }
        }else if(child==100){
            if(code==0x300){
                /* Valid GetWindowText receivers terminate this buffer. The
                 * first byte is defined for a rejecting receiver as well. */
                unsigned char text[20];text[0]=0;
                native_gui_GetWindowText(state->edit,(unsigned)text,20);
                if(text[0]){
                    int found=(int)(unsigned)native_gui_SendMessage(state->list,0xf18f,0,(unsigned)text);
                    if(found>=0)native_gui_SendMessage(state->list,0xf186,(unsigned)found,0);
                }
            }else if(code==0x501)notify(window,control,11);
        }
        break;
    }
    case 0x122:return 0x1000;
    case 0xb1:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_combobox_draw_button(window,(unsigned)dc);native_gui_EndPaint(window,dc);break;
    }
    default:break;
    }
    return native_gui_combobox_messages(window,message,wp,lp);
}
