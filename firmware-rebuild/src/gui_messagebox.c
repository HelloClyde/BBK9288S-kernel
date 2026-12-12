/* SPDX-License-Identifier: Apache-2.0 - factory modal template and lifetime. */
#include "native_gui_messagebox.h"
#include "native_gui_text_draw.h"
#include "native_gui_system_font_metrics.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BYTE(a) (*(volatile unsigned char*)(a))
#define WORD(a) (*(volatile unsigned*)(a))
void native_launcher_gui_gate_close(void),native_launcher_gui_gate_open(void);
int native_launcher_restore_input(void);
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
static int plus(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int minus(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static const unsigned char *label(unsigned address)
{return native_gui_messagebox_Translate(*(const unsigned char *volatile*)address);}

FN(native_gui_MessageBox)
int native_gui_MessageBox(int parent,const signed char *text,const signed char *caption,unsigned style)
{
    native_gui_dialog_template dialog;
    native_gui_control_data controls[5];
    native_runtime_memset((unsigned)&dialog,0,sizeof(dialog));
    dialog.style=0x20400000;dialog.exstyle=8;
    native_runtime_memset((unsigned)controls,0,sizeof(controls));
    controls[0].class_name=controls[1].class_name=controls[2].class_name=0x209a6b0;
    controls[0].style=0x08030000;controls[1].style=controls[2].style=0x08010000;
    if(BYTE(0x2380246))return 105;
    BYTE(0x2380246)=1;
    dialog.caption=(unsigned)(caption?caption:(const signed char*)0x209a6b8);
    switch(style&7){
    case 0:dialog.control_count=1;controls[0].caption=(unsigned)label(0x238052c);controls[0].id=1;break;
    case 1:
        dialog.control_count=2;controls[0].caption=(unsigned)label(0x238052c);controls[0].id=1;
        controls[1].caption=(unsigned)label((style&8)?0x2380538:0x2380534);controls[1].id=2;break;
    case 2:
        dialog.control_count=2;controls[0].caption=(unsigned)label(0x238053c);controls[0].id=6;
        controls[1].caption=(unsigned)label(0x2380540);controls[1].id=7;break;
    case 3:
        dialog.control_count=2;controls[0].caption=(unsigned)label(0x2380548);controls[0].id=4;
        controls[1].caption=(unsigned)label((style&8)?0x2380538:0x2380534);controls[1].id=2;break;
    case 4:
        dialog.control_count=3;controls[0].caption=(unsigned)label(0x2380544);controls[0].id=3;
        controls[1].caption=(unsigned)label(0x2380548);controls[1].id=4;
        controls[2].caption=(unsigned)label(0x238054c);controls[2].id=5;break;
    case 5:
        dialog.control_count=3;controls[0].caption=(unsigned)label(0x238053c);controls[0].id=6;
        controls[1].caption=(unsigned)label(0x2380540);controls[1].id=7;
        controls[2].caption=(unsigned)label((style&8)?0x2380538:0x2380534);controls[2].id=2;break;
    }
    switch(style&0xf00){
    case 0:controls[0].style|=1;break;
    case 0x100:if(dialog.control_count>1)controls[1].style|=1;break;
    case 0x200:if(dialog.control_count>2)controls[2].style|=1;break;
    }
    BYTE(0x2380244)=(style&0x100007)==0x100000;
    int buttons=dialog.control_count;
    T_GUI_Rect row={0,0,52*buttons-2,22};
    T_GUI_Rect icon={0,0,0,0};
    if(style&0xf0){
        native_gui_control_data *item=&controls[buttons];
        item->class_name=0x209a6c0;item->style=0x08020003;
        item->x=1;item->y=1;item->width=16;item->height=16;
        item->id=0;item->caption=0x209a6c8;
        int index=-1;
        switch(style&0xf0){case 0x10:index=1;break;case 0x20:index=2;break;case 0x30:index=3;break;case 0x40:index=4;break;}
        if(index!=-1)item->additional_data=(unsigned)native_gui_messagebox_GetSmallSystemIcon(index);
        icon.right=icon.bottom=16;++dialog.control_count;
    }
    int text_right=(int)(native_runtime_strlen((unsigned)text)*8u+5u);
    if(text_right>144)text_right=144;
    T_GUI_Rect text_box={5,0,text_right,native_gui_GetSysCharHeight()};
    native_gui_DrawTextEx(0,(const signed char*)text,-1,&text_box,0,0x450);
    native_gui_control_data *item=&controls[dialog.control_count];
    item->class_name=0x209a6c0;item->style=0x08020000;
    item->x=plus(minus(icon.right,icon.left),3);item->y=5;
    item->width=plus(minus(text_box.right,text_box.left),1);
    item->height=plus(minus(text_box.bottom,text_box.top),1);
    item->id=0;item->caption=(unsigned)text;item->additional_data=0;
    ++dialog.control_count;
    int caption_width=(int)(native_runtime_strlen(dialog.caption)*(unsigned)native_gui_GetSysCharWidth());
    caption_width=plus(caption_width,native_gui_messagebox_GetMainWinMetrics(7));
    int text_width=plus(minus(text_box.right,text_box.left),1);
    int width=plus(minus(row.right,row.left),1);
    if(width<text_width)width=text_width;
    if(width<caption_width)width=caption_width;
    width=plus(width,1);width=plus(width,minus(icon.right,icon.left));
    width=plus(width,plus((int)((unsigned)native_gui_messagebox_GetMainWinMetrics(2)*2),2));
    int border=native_gui_messagebox_GetMainWinMetrics(2);
    int title=native_gui_messagebox_GetMainWinMetrics(5);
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
    if(WORD(0x2292f14)){
        native_gui_messagebox_UnregisterHook((int)WORD(0x2292f14));WORD(0x2292f14)=0;
    }
    native_launcher_gui_gate_open();
    if(filtered)native_launcher_restore_input();
    BYTE(0x2380246)=0;return result;
}
