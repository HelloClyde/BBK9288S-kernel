/* SPDX-License-Identifier: Apache-2.0 - original composite-control lifecycle and input policy. */
#include "native_rom_tail_views.h"
#include "native_gui_core_resources.h"
#include "native_combo_edit.h"
#include "native_gui_combo_protocol.h"
#include "basic_controls_abi.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "paint_abi.h"
/* Shared across controls in the original focus protocol. */
__attribute__((used,section(".bss.native_gui_saved_combo_background")))
volatile unsigned native_gui_saved_combo_background;
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
unsigned native_gui_GetWindowText(unsigned,unsigned,unsigned);
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int subtract(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static void notify(unsigned window,volatile ce_control *control,unsigned code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage(parent,BBK_MSG_COMMAND,control->identifier|(code<<16),window);
}
static void close_list(volatile ce_combo_state *state)
{native_gui_ShowWindow(state->list,BBK_SW_HIDE);state->flags&=(unsigned short)~NATIVE_COMBO_POPUP_BIT;}
static void create_children(unsigned window,unsigned style,volatile ce_control *control,volatile ce_combo_state *state)
{
    Rect client;native_gui_GetClientRect(window,(unsigned*)&client);
    int edit_height=add(native_gui_messagebox_GetMainWinMetrics(BBK_MWM_ICONY),4);
    int client_width=subtract(client.right,client.left);
    int arrow_width=native_gui_messagebox_GetMainWinMetrics(BBK_MWM_ICONX);
    int edit_width=subtract(subtract(client_width,arrow_width),2);
    unsigned additional=control->additional_data;
    int list_height=additional?(int)additional:60;
    state->bitmap=(unsigned char*)GUI_CONTROL_IMAGE(down);
    state->list_left=client.left;state->list_right=client.right;
    state->list_top=add(client.top,edit_height);
    state->list_bottom=add(add(client.top,edit_height),list_height);
    int screen_x=client.right,screen_bottom=state->list_bottom;
    native_gui_ClientToScreen(window,&screen_x,&screen_bottom);
    if(screen_bottom>native_gui_desktop_outer.bottom){
        state->list_left=client.left;state->list_right=client.right;
        state->list_top=subtract(client.top,list_height);state->list_bottom=client.top;
    }
    unsigned edit=native_gui_CreateWindowEx(BBK_ROM_EDIT(child_edit),BBK_ROM_EDIT(initial_text),
        BBK_WS_CHILD|BBK_WS_VISIBLE|BBK_WS_BORDER,0,NATIVE_COMBO_EDIT_ID,
        client.left,client.top,edit_width,edit_height,window,0);
    state->edit=edit;
    if(style&BBK_STY_CB_READONLY)native_gui_EnableWindow(edit,0);
    style&=~(BBK_WS_VISIBLE|BBK_WS_BORDER);
    state->list=native_gui_CreateWindowEx(BBK_ROM_EDIT(child_listbox),BBK_ROM_EDIT(child_listbox),
        style|BBK_WS_THINFRAME|BBK_WS_VSCROLL|BBK_STY_LB_NOTIFY,
        BBK_WS_EX_CTRLASMAINWIN,NATIVE_COMBO_LIST_ID,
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
    case BBK_MSG_CREATE:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)native_runtime_malloc(sizeof(ce_combo_state));
        if(!state){native_runtime_fprintf(native_console_stderr,(const char*)BBK_ROM_EDIT(combo_error));return 0xfffffffeu;}
        native_runtime_memset((unsigned)state,0,sizeof *state);state->flags=0;state->item_count=0;
        control->state=(ce_edit_state*)state;create_children(window,style,control,state);break;
    }
    case BBK_MSG_DESTROY:
        native_gui_DestroyAllControls(window);native_runtime_free((unsigned)control->state);break;
    case BBK_MSG_SIZECHANGING:{
        int height=add(native_gui_messagebox_GetMainWinMetrics(BBK_MWM_ICONY),4);
        volatile Rect *input=(volatile Rect*)wp,*output=(volatile Rect*)lp;
        output->left=input->left;output->top=input->top;output->right=input->right;
        output->bottom=add(input->top,height);return 0;
    }
    case BBK_MSG_CHILDHIDDEN:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        unsigned short flags=state->flags;if(flags&NATIVE_COMBO_POPUP_BIT)state->flags=flags&(unsigned short)~NATIVE_COMBO_POPUP_BIT;break;
    }
    case BBK_MSG_LBUTTONDOWN:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(!native_gui_PtInRect((const volatile Rect*)&state->button_left,(short)lp,(short)(lp>>16)))break;
        if(state->flags&NATIVE_COMBO_POPUP_BIT)close_list(state);
        else{native_gui_ShowWindow(state->list,BBK_SW_SHOW);state->flags|=NATIVE_COMBO_POPUP_BIT;}break;
    }
    case BBK_MSG_SETFOCUS:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        unsigned color=native_gui_GetSysPixelIndex(9);
        native_gui_saved_combo_background=native_gui_SetWindowBkColor(state->edit,color);
        native_gui_InvalidateRect(state->edit,0,1);break;
    }
    case BBK_MSG_KILLFOCUS:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        native_gui_SetWindowBkColor(state->edit,native_gui_saved_combo_background);
        native_gui_InvalidateRect(state->edit,0,1);
        if(state->flags&NATIVE_COMBO_POPUP_BIT)close_list(state);break;
    }
    case BBK_MSG_KEYDOWN:{
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(wp==BBK_SCANCODE_ESCAPE || wp==BBK_SCANCODE_ENTER){
            if(state->flags&NATIVE_COMBO_POPUP_BIT){close_list(state);notify(window,control,wp==BBK_SCANCODE_ESCAPE?BBK_SIG_CB_SELENDCANCEL:BBK_SIG_CB_SELENDOK);}
        }else if(wp==BBK_SCANCODE_CURSORBLOCKUP || wp==BBK_SCANCODE_PAGEUP || wp==BBK_SCANCODE_CURSORBLOCKDOWN || wp==BBK_SCANCODE_PAGEDOWN){
            if(!(style&BBK_STY_CB_SIMPLE) && !(state->flags&NATIVE_COMBO_POPUP_BIT)){
                native_gui_ShowWindow(state->list,BBK_SW_SHOW);state->flags|=NATIVE_COMBO_POPUP_BIT;
            }
            native_gui_SendMessage(state->list,message,wp,lp);
        }
        break;
    }
    case BBK_MSG_COMMAND:{
        unsigned child=(unsigned short)wp,code=wp>>16;
        volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
        if(child==NATIVE_COMBO_LIST_ID){
            if(code==BBK_SIG_LB_CLICKED || code==BBK_SIG_LB_KILLFOCUS)close_list(state);
            else if(code==BBK_SIG_LB_SELCHANGE){
                int selected=(int)(unsigned)native_gui_SendMessage(state->list,BBK_MSG_LB_GETCURSEL,0,0);
                if(selected>=0){
                    unsigned length=(unsigned)native_gui_SendMessage(state->list,BBK_MSG_LB_GETTEXTLEN,(unsigned)selected,0);
                    unsigned buffer=native_runtime_malloc(length+1u);if(!buffer)return 0xfffffffeu;
                    native_gui_SendMessage(state->list,BBK_MSG_LB_GETTEXT,(unsigned)selected,buffer);
                    native_gui_SendMessage(state->edit,BBK_MSG_SETTEXT,0,buffer);
                    native_runtime_free(buffer);
                }
                notify(window,control,BBK_SIG_CB_SELCHANGE);
            }
        }else if(child==NATIVE_COMBO_EDIT_ID){
            if(code==BBK_SIG_EDIT_CHANGE){
                /* Valid GetWindowText receivers terminate this buffer. The
                 * first byte is defined for a rejecting receiver as well. */
                unsigned char text[20];text[0]=0;
                native_gui_GetWindowText(state->edit,(unsigned)text,20);
                if(text[0]){
                    int found=(int)(unsigned)native_gui_SendMessage(state->list,BBK_MSG_LB_FINDSTRING,0,(unsigned)text);
                    if(found>=0)native_gui_SendMessage(state->list,BBK_MSG_LB_SETCURSEL,(unsigned)found,0);
                }
            }else if(code==BBK_SIG_EDIT_MAXTEXT)notify(window,control,BBK_SIG_CB_EDITMAXTEXT);
        }
        break;
    }
    case BBK_MSG_GETDLGCODE:return BBK_DLGCODE_STATIC;
    case BBK_MSG_PAINT:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_combobox_draw_button(window,(unsigned)dc);native_gui_EndPaint(window,dc);break;
    }
    default:break;
    }
    return native_gui_combobox_messages(window,message,wp,lp);
}
