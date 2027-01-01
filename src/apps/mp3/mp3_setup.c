/* SPDX-License-Identifier: Apache-2.0
 * Factory equalizer and playback-mode dialog. Equalizer changes apply on
 * selection and are reverted on cancel. Preview mode is not persisted. */
#include "native_mp3_rom.h"
#include "native_mp3_menus.h"
#include "native_mp3_dialog_images.h"

#include "native_button_progress_protocol.h"

enum { MODE_FIRST=400, MODE_LAST=404, EQ_FIRST=500, EQ_LAST=505 };
/* WM_INITDIALOG stores a complete control ID, then reads only its
 * low byte on the little-endian board. Keep this volatile access narrow.
 * Comparing the complete ID at acceptance is a separate operation. */
static inline unsigned char initial_id_byte(void)
{
    return *(const volatile unsigned char *)&native_mp3_ram_setup.initial;
}

static void setup_items(int window,int repaint)
{
    unsigned first,last;
    if(!native_mp3_ram_setup.kind){first=MODE_FIRST;last=MODE_LAST;}
    else if(native_mp3_ram_setup.kind==1){first=EQ_FIRST;last=EQ_LAST;}
    else return;
    for(unsigned id=first;id<=last;++id){
        unsigned item=native_gui_GetDlgItem(window,id);
        if(repaint)native_gui_UpdateWindow(item,1);
        else native_gui_SetWindowBkColor(item,native_gui_GetSysPixelIndex(15));
    }
}
static void setup_create(int window,unsigned lp)
{
    native_mp3_ram_setup_painted=0;
    native_mp3_ram_setup.index=0;
    native_mp3_ram_setup.initial=lp;
    native_mp3_ram_setup.kind=lp>>16;
    if(!(unsigned char)(lp>>16))native_mp3_ram_setup.index=(unsigned char)(initial_id_byte()-MODE_FIRST);
    else if(native_mp3_ram_setup.kind==1)native_mp3_ram_setup.index=(unsigned char)(initial_id_byte()-EQ_FIRST);
    native_mp3_ram_setup.top=RM_W(MP3_PANEL(buttons[0].top))-30;
    native_mp3_ram_setup.bottom=RM_W(MP3_PANEL(buttons[0].bottom))-30;
    native_mp3_ram_setup_down.x=0;
    native_mp3_ram_setup_down.y=0;
    native_gui_SetWindowBkColor(window,native_gui_GetSysPixelIndex(15));
    setup_items(window,0);
    unsigned selected=native_gui_GetDlgItem(window,native_mp3_ram_setup.initial);
    native_gui_SendMessage(selected,BBK_MSG_BTN_SETCHECK,1,0);
    native_gui_SetFocus(native_gui_GetDlgItem(window,native_mp3_ram_setup.initial));
}
static int setup_button(int x,unsigned y)
{
    for(int i=0;i<2;i++){
        unsigned box=MP3_PANEL(buttons[0].left)+sizeof(struct Box)*(unsigned)i;
        if(x>=(int)RM_W(box) && x<(int)RM_W(box+offsetof(struct Box,right)) && y>=native_mp3_ram_setup.top && y<=native_mp3_ram_setup.bottom)
            return i+1;
    }
    return 0;
}
static void setup_highlight(int window,int pressed,int cancel)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    int button=setup_button(native_mp3_ram_setup_down.x,native_mp3_ram_setup_down.y);
    if(button){
        unsigned box=button==1 ? MP3_PANEL(buttons[0].left) : MP3_PANEL(buttons[1].left);
        native_gui_DrawSkinImage((int)dc,RM_W(box),native_mp3_ram_setup.top,0,0,(button==1?MP3_DIALOG_ACCEPT:MP3_DIALOG_CANCEL)+pressed);
    }
    if(cancel){
        native_mp3_ram_setup_down.y=0;
        native_mp3_ram_setup_down.x=0;
    }
    native_gui_SetInstantPaint(0);
    native_gui_EndPaint(window,dc);
}
static void setup_accept(int window)
{
    if(!native_mp3_ram_setup.kind && native_mp3_ram_setup.initial-MODE_FIRST!=native_mp3_ram_setup.index){
        MP3_CFG->mode=native_mp3_ram_setup.index;
        if(native_mp3_ram_setup.index!=4)native_mp3_WriteSettings(MP3_PATH,MP3_CFG);
    }else if(native_mp3_ram_setup.kind==1 && native_mp3_ram_setup.initial-EQ_FIRST!=native_mp3_ram_setup.index){
        MP3_CFG->eq=native_mp3_ram_setup.index;
        native_mp3_WriteSettings(MP3_PATH,MP3_CFG);
    }
    native_gui_EndDialog(window,native_mp3_ram_setup.index);
}
static void setup_cancel(int window)
{
    if(native_mp3_ram_setup.kind==1)native_audio_DriverSetEQ(native_mp3_ram_setup.initial-EQ_FIRST);
    native_gui_EndDialog(window,~0u);
}

RM_FN(native_mp3_SetupProc)
int native_mp3_SetupProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case BBK_MSG_INITDIALOG:setup_create(window,lp);return 1;
    case BBK_MSG_PAINT:{
        volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
        mp3_paint_dialog_image((int)dc,RM_W(MP3_PANEL(buttons[0].left)),
                               native_mp3_ram_setup.top,MP3_DIALOG_ACCEPT);
        mp3_paint_dialog_image((int)dc,RM_W(MP3_PANEL(buttons[1].left)),
                               native_mp3_ram_setup.top,MP3_DIALOG_CANCEL);
        native_gui_EndPaint(window,dc);
        setup_items(window,1);
        native_mp3_ram_setup_painted=1;
        break;
    }
    case BBK_MSG_LBUTTONDOWN:
        native_mp3_ram_setup_down.x=(unsigned short)lp;
        native_mp3_ram_setup_down.y=lp>>16;
        setup_highlight(window,1,0);
        break;
    case BBK_MSG_MOUSEMOVEIN:
        if(!wp)setup_highlight(window,0,1);
        break;
    case BBK_MSG_LBUTTONUP:{
        setup_highlight(window,0,0);
        int button=setup_button((unsigned short)lp,lp>>16);
        if(button && button==setup_button(native_mp3_ram_setup_down.x,native_mp3_ram_setup_down.y)){
            if(button==1)setup_accept(window);
            else setup_cancel(window);
        }
        native_mp3_ram_setup_down.y=0;
        native_mp3_ram_setup_down.x=0;
        break;
    }
    case BBK_MSG_COMMAND:
        if(!native_mp3_ram_setup.kind && !(wp>>16))native_mp3_ram_setup.index=(unsigned char)(wp-MODE_FIRST);
        else if(native_mp3_ram_setup.kind==1 && !(wp>>16)){
            unsigned char selected=(unsigned char)(wp-EQ_FIRST);
            native_mp3_ram_setup.index=selected;
            native_audio_DriverSetEQ(selected);
        }
        break;
    case BBK_MSG_KEYDOWN:
        if(wp==BBK_SCANCODE_ENTER)setup_accept(window);
        else if(wp==BBK_SCANCODE_ESCAPE)setup_cancel(window);
        break;
    case BBK_MSG_HELP:{
        unsigned kind=native_mp3_ram_setup.kind;
        if(!kind)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_mode));
        else if(kind==1)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_sound));
        break;
    }
    case BBK_MSG_CLOSE:setup_cancel(window);return 0;
    }
    return native_gui_DefaultDialogProc(window,message,wp,lp);
}

RM_FN(native_mp3_OpenSetup)
int native_mp3_OpenSetup(int window,unsigned kind,unsigned char index)
{
    unsigned dialog=kind ? BBK_MP3_WINDOW_SOUND_HEADER_ADDR : BBK_MP3_WINDOW_MODE_HEADER_ADDR;
    unsigned items=kind ? BBK_MP3_WINDOW_EQUALIZERS_ADDR : BBK_MP3_WINDOW_MODES_ADDR;
    RM_W(dialog+(unsigned)offsetof(struct DialogTemplate,controls))=items;
    unsigned id=RM_H(items+(unsigned)sizeof(struct DialogControl)*index+(unsigned)offsetof(struct DialogControl,id));
    return native_gui_DialogBoxIndirectParam(dialog,window,native_mp3_SetupProc,(kind<<16)|id);
}
