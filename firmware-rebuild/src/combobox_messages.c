/* SPDX-License-Identifier: Apache-2.0 - original ComboBox child-message policy. */
#include "native_combo_edit.h"
#include "basic_controls_abi.h"
static unsigned list_message(volatile ce_combo_state *state,unsigned message,unsigned wp,unsigned lp)
{return (unsigned)native_gui_SendMessage(state->list,message,wp,lp);}
CE_FN(native_gui_combobox_messages)
unsigned native_gui_combobox_messages(unsigned window,unsigned message,unsigned wp,unsigned lp)
{
    volatile ce_control *control=(volatile ce_control*)native_gui_internal_ControlByKind(window);
    volatile ce_combo_state *state=(volatile ce_combo_state*)control->state;
    unsigned selected;
    switch(message){
    case 0xf143:
        state->item_count=(int)((unsigned)state->item_count+1u);
        list_message(state,0xf180,wp,lp);
        native_gui_SendMessage(window,0xf14e,0,lp);return 0;
    case 0xf144:
        if(list_message(state,0xf182,wp,lp))return 0xffffffffu;
        state->item_count=(int)((unsigned)state->item_count-1u);return 0;
    case 0xf145:return list_message(state,0xf18d,wp,lp);
    case 0xf14c:return list_message(state,0xf18f,wp,lp);
    case 0xf158:return list_message(state,0xf1a2,wp,lp);
    case 0xf146:return list_message(state,0xf18b,wp,lp);
    case 0xf147:return list_message(state,0xf188,wp,lp);
    case 0xf150:return list_message(state,0xf199,wp,lp);
    case 0xf154:return list_message(state,0xf1a1,wp,lp);
    case 0xf148:return list_message(state,0xf189,wp,lp);
    case 0xf149:return list_message(state,0xf18a,wp,lp);
    case 0xf14a:return list_message(state,0xf181,wp,lp);
    case 0xf151:return list_message(state,0xf19a,wp,lp);
    case 0xf140:return (unsigned)native_gui_SendMessage(state->edit,0x133,wp,lp);
    case 0xf141:return (unsigned)native_gui_SendMessage(state->edit,0xf0c5,wp,lp);
    case 0xf142:return (unsigned)native_gui_SendMessage(state->edit,0xf0b1,wp,lp);
    case 0x132:case 0x133:case 0x134:return (unsigned)native_gui_SendMessage(state->edit,message,wp,lp);
    case 0xf152:
        native_gui_CopyRect((volatile Rect*)lp,(const volatile Rect*)&state->list_left);break;
    case 0xf157:return state->flags&1u;
    case 0xf156:return 0xffffffffu;
    case 0xf14b:
        list_message(state,0xf184,0,0);
        if(state->edit)native_gui_SetWindowText(state->edit,0x2099518);
        break;
    case 0xf14e:
        list_message(state,0xf186,wp,lp);
        selected=list_message(state,0xf188,wp,lp);
        if(selected==0xffffffffu)return selected;
        goto copy_selection;
    case 0xf14d:
        selected=list_message(state,0xf1a2,wp,lp);
        if(selected==0xffffffffu)return selected;
copy_selection:{
        int length=(int)list_message(state,0xf18a,selected,0);
        if(length<=0)return 0xffffffffu;
        unsigned buffer=native_runtime_malloc((unsigned)length+1u);
        if(!buffer)return 0xfffffffeu;
        list_message(state,0xf189,selected,buffer);
        unsigned edit=state->edit;
        if(edit)native_gui_SetWindowText(edit,buffer);
        native_runtime_free(buffer);break;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
