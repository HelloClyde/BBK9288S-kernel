/* SPDX-License-Identifier: Apache-2.0 - original ComboBox child-message policy. */
#include "native_rom_tail_views.h"
#include "native_combo_edit.h"
#include "native_gui_combo_protocol.h"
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
    case BBK_MSG_CB_ADDSTRING:
        state->item_count=(int)((unsigned)state->item_count+1u);
        list_message(state,BBK_MSG_LB_ADDSTRING,wp,lp);
        native_gui_SendMessage(window,BBK_MSG_CB_SETCURSEL,0,lp);return 0;
    case BBK_MSG_CB_DELETESTRING:
        if(list_message(state,BBK_MSG_LB_DELETESTRING,wp,lp))return 0xffffffffu;
        state->item_count=(int)((unsigned)state->item_count-1u);return 0;
    case BBK_MSG_CB_DIR:return list_message(state,BBK_MSG_LB_DIR,wp,lp);
    case BBK_MSG_CB_FINDSTRING:return list_message(state,BBK_MSG_LB_FINDSTRING,wp,lp);
    case BBK_MSG_CB_FINDSTRINGEXACT:return list_message(state,BBK_MSG_LB_FINDSTRINGEXACT,wp,lp);
    case BBK_MSG_CB_GETCOUNT:return list_message(state,BBK_MSG_LB_GETCOUNT,wp,lp);
    case BBK_MSG_CB_GETCURSEL:return list_message(state,BBK_MSG_LB_GETCURSEL,wp,lp);
    case BBK_MSG_CB_GETITEMDATA:return list_message(state,BBK_MSG_LB_GETITEMDATA,wp,lp);
    case BBK_MSG_CB_GETITEMHEIGHT:return list_message(state,BBK_MSG_LB_GETITEMHEIGHT,wp,lp);
    case BBK_MSG_CB_GETLBTEXT:return list_message(state,BBK_MSG_LB_GETTEXT,wp,lp);
    case BBK_MSG_CB_GETLBTEXTLEN:return list_message(state,BBK_MSG_LB_GETTEXTLEN,wp,lp);
    case BBK_MSG_CB_INSERTSTRING:return list_message(state,BBK_MSG_LB_INSERTSTRING,wp,lp);
    case BBK_MSG_CB_SETITEMDATA:return list_message(state,BBK_MSG_LB_SETITEMDATA,wp,lp);
    case BBK_MSG_CB_GETEDITSEL:return (unsigned)native_gui_SendMessage(state->edit,BBK_MSG_GETTEXT,wp,lp);
    case BBK_MSG_CB_LIMITTEXT:return (unsigned)native_gui_SendMessage(state->edit,BBK_MSG_EDIT_LIMITTEXT,wp,lp);
    case BBK_MSG_CB_SETEDITSEL:return (unsigned)native_gui_SendMessage(state->edit,BBK_MSG_EDIT_SETSEL,wp,lp);
    case BBK_MSG_GETTEXTLENGTH:case BBK_MSG_GETTEXT:case BBK_MSG_SETTEXT:return (unsigned)native_gui_SendMessage(state->edit,message,wp,lp);
    case BBK_MSG_CB_GETDROPPEDCONTROLRECT:
        native_gui_CopyRect((volatile Rect*)lp,(const volatile Rect*)&state->list_left);break;
    case BBK_MSG_CB_GETDROPPEDSTATE:return state->flags&NATIVE_COMBO_QUERY_BIT;
    case BBK_MSG_CB_GETEXTENDEDUI:return 0xffffffffu;
    case BBK_MSG_CB_RESETCONTENT:
        list_message(state,BBK_MSG_LB_RESETCONTENT,0,0);
        if(state->edit)native_gui_SetWindowText(state->edit,BBK_ROM_EDIT(initial_text));
        break;
    case BBK_MSG_CB_SETCURSEL:
        list_message(state,BBK_MSG_LB_SETCURSEL,wp,lp);
        selected=list_message(state,BBK_MSG_LB_GETCURSEL,wp,lp);
        if(selected==0xffffffffu)return selected;
        goto copy_selection;
    case BBK_MSG_CB_SELECTSTRING:
        selected=list_message(state,BBK_MSG_LB_FINDSTRINGEXACT,wp,lp);
        if(selected==0xffffffffu)return selected;
copy_selection:{
        int length=(int)list_message(state,BBK_MSG_LB_GETTEXTLEN,selected,0);
        if(length<=0)return 0xffffffffu;
        unsigned buffer=native_runtime_malloc((unsigned)length+1u);
        if(!buffer)return 0xfffffffeu;
        list_message(state,BBK_MSG_LB_GETTEXT,selected,buffer);
        unsigned edit=state->edit;
        if(edit)native_gui_SetWindowText(edit,buffer);
        native_runtime_free(buffer);break;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
