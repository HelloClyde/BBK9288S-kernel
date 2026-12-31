/* SPDX-License-Identifier: Apache-2.0
 * Secondary control and IME helpers that are separate from DrawKeyboard. */
#include "native_ime_state_ram.h"
#include "native_ime_resources.h"
#include "native_gui_treeview.h"
#include "native_gui_messagebox_api.h"
#include "native_gui_image_area.h"
void native_gui_MoveTo(int,int,int);
void native_gui_LineTo(int,int,int);

FN(native_gui_multiedit_FirstLF)
int native_gui_multiedit_FirstLF(unsigned text)
{
    for(int i=0;i<(int)native_runtime_strlen(text);++i)
        if(*(const unsigned char*)(text+(unsigned)i)==10)return i;
    return -1;
}

FN(native_gui_tree_ExpandBranch)
void native_gui_tree_ExpandBranch(unsigned node)
{
    volatile TreeItem *item=(volatile TreeItem*)node;
    if(!item)return;
    item->flags&=~4u;
    for(volatile TreeItem *child=item->child;child;child=child->next)
        native_gui_tree_ExpandBranch((unsigned)child);
}

static void keyboard_panel(int dc,int y,unsigned asset)
{
    native_gui_PutImageArea(dc,0,y,160,48,(unsigned char*)asset);
}

/* At 0203defe R7 is not consumed. Only a low-byte 0xff in R8 redraws.
 * The mode-zero branch draws once, then falls into the mode-one test. */
FN(native_gui_ime_RedrawPanel)
int native_gui_ime_RedrawPanel(int dc,unsigned unused,unsigned action)
{
    (void)unused;
    if((unsigned char)action!=255)return 1;
    unsigned mode=*(volatile unsigned*)IME_MODE_ADDR(mode);
    switch(mode){
    case 0:
        keyboard_panel(dc,0,IME_IMAGE(lowercase));
        /* fall through */
    case 1:
        if(*(volatile unsigned char*)IME_WINDOW_ADDR(lowercase)==1)return 1;
        if(!*(volatile unsigned char*)IME_WINDOW_ADDR(lowercase))keyboard_panel(dc,0,IME_IMAGE(uppercase));
        break;
    case 2:case 4:case 8:
        native_gui_MoveTo(dc,0,0);
        native_gui_LineTo(dc,159,0);
        native_gui_MoveTo(dc,0,15);
        native_gui_LineTo(dc,159,15);
        native_gui_PutImageArea(dc,0,0,16,16,(unsigned char*)IME_IMAGE(previous_page));
        native_gui_PutImageArea(dc,144,0,16,16,(unsigned char*)IME_IMAGE(next_page));
        keyboard_panel(dc,32,mode==8?IME_IMAGE(strokes):IME_IMAGE(lowercase));
        break;
    case 16:
        keyboard_panel(dc,0,IME_IMAGE(digits));
        break;
    case 32:
        keyboard_panel(dc,0,*(volatile unsigned char*)IME_MODE_ADDR(layout)==1?IME_IMAGE(punctuation_b):IME_IMAGE(punctuation_a));
        break;
    default:return 0;
    }
    return 1;
}

FN(native_gui_ime_InvalidateArea)
int native_gui_ime_InvalidateArea(unsigned window,int x,int y,int width,int height)
{
    Rect area={x,y,add32(x,width),add32(y,height)};
    native_gui_InvalidateRect(window,&area,1);
    return 1;
}

FN(native_gui_ime_Notify)
int native_gui_ime_Notify(int window,const signed char *message,const signed char *caption)
{
    native_gui_MessageBox(window,message,caption,0);
    return 1;
}
