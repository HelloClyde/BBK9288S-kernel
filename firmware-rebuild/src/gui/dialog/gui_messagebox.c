/* SPDX-License-Identifier: Apache-2.0 - factory modal template and lifetime. */
#include "native_gui_core_resources.h"
#include "native_gui_messagebox.h"
#include "native_messagebox_protocol.h"
#include "native_gui_dialog_state.h"
#include "native_gui_text_draw.h"
#include "native_gui_system_font_metrics.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
void native_launcher_gui_gate_close(void),native_launcher_gui_gate_open(void);
int native_launcher_restore_input(void);
#include "native_runtime_bytes.h"
int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
static int plus(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int minus(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static const unsigned char *label(enum NativeGuiDialogLabel id)
{return native_gui_messagebox_Translate(native_gui_locale_original[id]);}

FN(native_gui_MessageBox)
int native_gui_MessageBox(int parent,const signed char *text,const signed char *caption,unsigned style)
{
    native_gui_dialog_template dialog;
    native_gui_control_data controls[5];
    native_runtime_memset((unsigned)&dialog,0,sizeof(dialog));
    dialog.style=MBOX_WS_CAPTION|BBK_WS_BORDER;dialog.exstyle=MBOX_WS_EX_TOPMOST;
    native_runtime_memset((unsigned)controls,0,sizeof(controls));
    controls[0].class_name=controls[1].class_name=controls[2].class_name=GUI_MESSAGE_TEXT(button);
    controls[0].style=MBOX_WS_VISIBLE|MBOX_WS_GROUP|MBOX_WS_TABSTOP;
    controls[1].style=controls[2].style=MBOX_WS_VISIBLE|MBOX_WS_TABSTOP;
    if(native_gui_messagebox_busy)return MESSAGE_BOX_BUSY;
    native_gui_messagebox_busy=1;
    dialog.caption=(unsigned)(caption?caption:(const signed char*)GUI_MESSAGE_TEXT(caption));
    switch(style&MBOX_MB_TYPEMASK){
    case MBOX_MB_OK:dialog.control_count=1;controls[0].caption=(unsigned)label(GUI_LABEL_OK);controls[0].id=MBOX_IDOK;break;
    case MBOX_MB_OKCANCEL:
        dialog.control_count=2;controls[0].caption=(unsigned)label(GUI_LABEL_OK);controls[0].id=MBOX_IDOK;
        controls[1].caption=(unsigned)label((style&MBOX_MB_CANCELASBACK)?GUI_LABEL_PREVIOUS:GUI_LABEL_CANCEL);controls[1].id=MBOX_IDCANCEL;break;
    case MBOX_MB_YESNO:
        dialog.control_count=2;controls[0].caption=(unsigned)label(GUI_LABEL_YES);controls[0].id=MBOX_IDYES;
        controls[1].caption=(unsigned)label(GUI_LABEL_NO);controls[1].id=MBOX_IDNO;break;
    case MBOX_MB_RETRYCANCEL:
        dialog.control_count=2;controls[0].caption=(unsigned)label(GUI_LABEL_RETRY);controls[0].id=MBOX_IDRETRY;
        controls[1].caption=(unsigned)label((style&MBOX_MB_CANCELASBACK)?GUI_LABEL_PREVIOUS:GUI_LABEL_CANCEL);controls[1].id=MBOX_IDCANCEL;break;
    case MBOX_MB_ABORTRETRYIGNORE:
        dialog.control_count=3;controls[0].caption=(unsigned)label(GUI_LABEL_ABORT);controls[0].id=MBOX_IDABORT;
        controls[1].caption=(unsigned)label(GUI_LABEL_RETRY);controls[1].id=MBOX_IDRETRY;
        controls[2].caption=(unsigned)label(GUI_LABEL_IGNORE);controls[2].id=MBOX_IDIGNORE;break;
    case MBOX_MB_YESNOCANCEL:
        dialog.control_count=3;controls[0].caption=(unsigned)label(GUI_LABEL_YES);controls[0].id=MBOX_IDYES;
        controls[1].caption=(unsigned)label(GUI_LABEL_NO);controls[1].id=MBOX_IDNO;
        controls[2].caption=(unsigned)label((style&MBOX_MB_CANCELASBACK)?GUI_LABEL_PREVIOUS:GUI_LABEL_CANCEL);controls[2].id=MBOX_IDCANCEL;break;
    }
    switch(style&MBOX_MB_DEFMASK){
    case MBOX_MB_DEFBUTTON1:controls[0].style|=MBOX_STY_BTN_DEFPUSHBUTTON;break;
    case MBOX_MB_DEFBUTTON2:if(dialog.control_count>1)controls[1].style|=MBOX_STY_BTN_DEFPUSHBUTTON;break;
    case MBOX_MB_DEFBUTTON3:if(dialog.control_count>2)controls[2].style|=MBOX_STY_BTN_DEFPUSHBUTTON;break;
    }
    native_gui_messagebox_auto_close=(style&(MBOX_MB_AUTOCLOSE|MBOX_MB_TYPEMASK))==MBOX_MB_AUTOCLOSE;
    int buttons=dialog.control_count;
    T_GUI_Rect row={0,0,52*buttons-2,22};
    T_GUI_Rect icon={0,0,0,0};
    if(style&MBOX_MB_ICONMASK){
        native_gui_control_data *item=&controls[buttons];
        item->class_name=GUI_MESSAGE_TEXT(static_class);item->style=MBOX_WS_VISIBLE|MBOX_WS_GROUP|MBOX_STY_STATIC_ICON;
        item->x=1;item->y=1;item->width=16;item->height=16;
        item->id=MBOX_IDC_STATIC;item->caption=GUI_MESSAGE_TEXT(default_text);
        int index=-1;
        switch(style&MBOX_MB_ICONMASK){
        case MBOX_MB_ICONHAND:index=MBOX_IDI_HAND;break;
        case MBOX_MB_ICONQUESTION:index=MBOX_IDI_QUESTION;break;
        case MBOX_MB_ICONEXCLAMATION:index=MBOX_IDI_EXCLAMATION;break;
        case MBOX_MB_ICONASTERISK:index=MBOX_IDI_ASTERISK;break;
        }
        if(index!=-1)item->additional_data=(unsigned)native_gui_messagebox_GetSmallSystemIcon(index);
        icon.right=icon.bottom=16;++dialog.control_count;
    }
    int text_right=(int)(native_runtime_strlen((unsigned)text)*8u+5u);
    if(text_right>144)text_right=144;
    T_GUI_Rect text_box={5,0,text_right,native_gui_GetSysCharHeight()};
    native_gui_DrawTextEx(0,(const signed char*)text,-1,&text_box,0,
        MBOX_DT_CALCRECT|MBOX_DT_EXPANDTABS|MBOX_DT_WORDBREAK);
    native_gui_control_data *item=&controls[dialog.control_count];
    item->class_name=GUI_MESSAGE_TEXT(static_class);item->style=MBOX_WS_VISIBLE|MBOX_WS_GROUP;
    item->x=plus(minus(icon.right,icon.left),3);item->y=5;
    item->width=plus(minus(text_box.right,text_box.left),1);
    item->height=plus(minus(text_box.bottom,text_box.top),1);
    item->id=MBOX_IDC_STATIC;item->caption=(unsigned)text;item->additional_data=0;
    ++dialog.control_count;
    int caption_width=(int)(native_runtime_strlen(dialog.caption)*(unsigned)native_gui_GetSysCharWidth());
    caption_width=plus(caption_width,native_gui_messagebox_GetMainWinMetrics(MBOX_MWM_ICONY));
    int text_width=plus(minus(text_box.right,text_box.left),1);
    int width=plus(minus(row.right,row.left),1);
    if(width<text_width)width=text_width;
    if(width<caption_width)width=caption_width;
    width=plus(width,1);width=plus(width,minus(icon.right,icon.left));
    width=plus(width,plus((int)((unsigned)native_gui_messagebox_GetMainWinMetrics(MBOX_MWM_BORDER)*2),2));
    int border=native_gui_messagebox_GetMainWinMetrics(MBOX_MWM_BORDER);
    int title=native_gui_messagebox_GetMainWinMetrics(MBOX_MWM_CAPTIONY);
    int text_height=plus(minus(text_box.bottom,text_box.top),1);
    int height=plus(minus(icon.bottom,icon.top),1);
    if(height<text_height)height=text_height;
    height=plus(height,1);height=plus(height,minus(row.bottom,row.top));
    height=plus(height,plus((int)((unsigned)border*2),3));height=plus(height,title);
    int origin=minus(minus(width,1),minus(row.right,row.left))>>1;
    for(int index=0;index<buttons;++index){
        controls[index].x=plus(origin,52*index);
        int y=plus(minus(text_box.bottom,text_box.top),1);
        int icon_height=plus(minus(icon.bottom,icon.top),1);
        if(y<icon_height)y=icon_height;
        controls[index].y=plus(y,10);controls[index].width=50;controls[index].height=28;
    }
    dialog.width=plus(width,4);dialog.height=plus(height,20);
    native_gui_messagebox_Position(parent,style,&dialog);dialog.controls=(unsigned)controls;
    native_launcher_gui_gate_close();
    unsigned filtered=(unsigned char)native_gui_messagebox_InputFiltered();
    if(filtered)native_gui_messagebox_CloseIME();
    int result=native_gui_DialogBoxIndirectParam((unsigned)&dialog,(unsigned)parent,native_gui_messagebox_Proc,style);
    if(native_gui_messagebox_hook){
        native_gui_messagebox_UnregisterHook((int)native_gui_messagebox_hook);native_gui_messagebox_hook=0;
    }
    native_launcher_gui_gate_open();
    if(filtered)native_launcher_restore_input();
    native_gui_messagebox_busy=0;return result;
}
