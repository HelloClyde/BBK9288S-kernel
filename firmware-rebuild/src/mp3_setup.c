/* SPDX-License-Identifier: Apache-2.0
 * Factory equalizer and playback-mode dialog. Equalizer changes apply on
 * selection and are reverted on cancel. Preview mode is not persisted. */
#include "native_mp3_rom.h"
#include "native_mp3_menus.h"

#define SETUP_KIND RM_B(BBK_MP3_SETUP_KIND_ADDR)
#define SETUP_INDEX RM_B(BBK_MP3_SETUP_INDEX_ADDR)
#define SETUP_INITIAL RM_H(BBK_MP3_SETUP_INITIAL_ADDR)
#define SETUP_TOP RM_W(BBK_MP3_SETUP_TOP_ADDR)
#define SETUP_BOTTOM RM_W(BBK_MP3_SETUP_BOTTOM_ADDR)
#define SETUP_PAINTED RM_B(BBK_MP3_SETUP_PAINTED_BASE)
#define SETUP_X RM_W(BBK_MP3_SETUP_DOWN_X_ADDR)
#define SETUP_Y RM_W(BBK_MP3_SETUP_DOWN_Y_ADDR)

static void setup_items(int window,int repaint)
{
    unsigned first,last;
    if(!SETUP_KIND){first=400;last=404;}
    else if(SETUP_KIND==1){first=500;last=505;}
    else return;
    for(unsigned id=first;id<=last;++id){
        unsigned item=native_gui_GetDlgItem(window,id);
        if(repaint)native_gui_UpdateWindow(item,1);
        else native_gui_SetWindowBkColor(item,native_gui_GetSysPixelIndex(15));
    }
}
static void setup_create(int window,unsigned lp)
{
    SETUP_PAINTED=0;
    SETUP_INDEX=0;
    SETUP_INITIAL=lp;
    SETUP_KIND=lp>>16;
    if(!(unsigned char)(lp>>16))SETUP_INDEX=(unsigned char)(RM_B(BBK_MP3_SETUP_INITIAL_ADDR)+0x70);
    else if(SETUP_KIND==1)SETUP_INDEX=(unsigned char)(RM_B(BBK_MP3_SETUP_INITIAL_ADDR)+0x0c);
    SETUP_TOP=RM_W(MP3_PANEL(buttons[0].top))-30;
    SETUP_BOTTOM=RM_W(MP3_PANEL(buttons[0].bottom))-30;
    SETUP_X=0;
    SETUP_Y=0;
    native_gui_SetWindowBkColor(window,native_gui_GetSysPixelIndex(15));
    setup_items(window,0);
    unsigned selected=native_gui_GetDlgItem(window,SETUP_INITIAL);
    native_gui_SendMessage(selected,0xf0f1,1,0);
    native_gui_SetFocus(native_gui_GetDlgItem(window,SETUP_INITIAL));
}
static int setup_button(int x,unsigned y)
{
    for(int i=0;i<2;i++){
        unsigned box=MP3_PANEL(buttons[0].left)+16u*i;
        if(x>=(int)RM_W(box) && x<(int)RM_W(box+8u) && y>=SETUP_TOP && y<=SETUP_BOTTOM)
            return i+1;
    }
    return 0;
}
static void setup_highlight(int window,int pressed,int cancel)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    native_gui_SetInstantPaint(1);
    int button=setup_button(SETUP_X,SETUP_Y);
    if(button){
        unsigned box=button==1 ? MP3_PANEL(buttons[0].left) : MP3_PANEL(buttons[1].left);
        native_gui_DrawSkinImage((int)dc,RM_W(box),SETUP_TOP,0,0,(button==1?30:28)+pressed);
    }
    if(cancel){
        SETUP_Y=0;
        SETUP_X=0;
    }
    native_gui_SetInstantPaint(0);
    native_gui_EndPaint(window,dc);
}
static void setup_accept(int window)
{
    if(!SETUP_KIND && SETUP_INITIAL-400!=SETUP_INDEX){
        MP3_CFG->mode=SETUP_INDEX;
        if(SETUP_INDEX!=4)native_mp3_WriteSettings(MP3_PATH,MP3_CFG);
    }else if(SETUP_KIND==1 && SETUP_INITIAL-500!=SETUP_INDEX){
        MP3_CFG->eq=SETUP_INDEX;
        native_mp3_WriteSettings(MP3_PATH,MP3_CFG);
    }
    native_gui_EndDialog(window,SETUP_INDEX);
}
static void setup_cancel(int window)
{
    if(SETUP_KIND==1)native_audio_DriverSetEQ(SETUP_INITIAL-500);
    native_gui_EndDialog(window,~0u);
}

RM_FN(native_mp3_SetupProc)
int native_mp3_SetupProc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 0x123:setup_create(window,lp);return 1;
    case 0xb1:{
        volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
        native_gui_DrawSkinImage((int)dc,RM_W(MP3_PANEL(buttons[0].left)),SETUP_TOP,0,0,30);
        native_gui_DrawSkinImage((int)dc,RM_W(MP3_PANEL(buttons[1].left)),SETUP_TOP,0,0,28);
        native_gui_EndPaint(window,dc);
        setup_items(window,1);
        SETUP_PAINTED=1;
        break;
    }
    case 1:
        SETUP_X=(unsigned short)lp;
        SETUP_Y=lp>>16;
        setup_highlight(window,1,0);
        break;
    case 0x50:
        if(!wp)setup_highlight(window,0,1);
        break;
    case 2:{
        setup_highlight(window,0,0);
        int button=setup_button((unsigned short)lp,lp>>16);
        if(button && button==setup_button(SETUP_X,SETUP_Y)){
            if(button==1)setup_accept(window);
            else setup_cancel(window);
        }
        SETUP_Y=0;
        SETUP_X=0;
        break;
    }
    case 0x120:
        if(!SETUP_KIND && !(wp>>16))SETUP_INDEX=wp+0x70;
        else if(SETUP_KIND==1 && !(wp>>16)){
            unsigned char selected=wp+12;
            SETUP_INDEX=selected;
            native_audio_DriverSetEQ(selected);
        }
        break;
    case 0x10:
        if(wp==0x1c)setup_accept(window);
        else if(wp==1)setup_cancel(window);
        break;
    case 0x7fd:{
        unsigned kind=SETUP_KIND;
        if(!kind)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_mode));
        else if(kind==1)native_gui_Help(window,(unsigned char *)MP3_PANEL(help_sound));
        break;
    }
    case 0x66:setup_cancel(window);return 0;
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
