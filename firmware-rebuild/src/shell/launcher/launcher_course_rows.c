/* SPDX-License-Identifier: Apache-2.0 */
#include "native_launcher_commands.h"
#include "native_shell_resources.h"
#include "native_launcher_resources.h"
#include "native_launcher_catalog.h"
#include "native_launcher_row_layout.h"
void native_gui_ClientToScreen(unsigned,volatile int*,volatile int*);
void native_gui_SaveScreenBox(int,int,int,int,unsigned);
void native_gui_PutSavedBoxOnScreen(int,int,int,int,void*);
void native_usb_init(void);

LAUNCH_FN(native_launcher_InvertClientBox)
void native_launcher_InvertClientBox(unsigned window,unsigned bytes,int x,int y,int width,int height)
{
    unsigned length=(unsigned)width*(unsigned)height*bytes;
    unsigned char *pixels=(unsigned char*)native_runtime_malloc(length);
    if(!pixels)return;
    native_gui_ClientToScreen(window,&x,&y);
    native_gui_SaveScreenBox(x,y,width,height,L_ADDR(pixels));
    for(unsigned i=0;i<length;++i)pixels[i]=(unsigned char)~pixels[i];
    native_gui_PutSavedBoxOnScreen(x,y,width,height,pixels);
    native_runtime_free(L_ADDR(pixels));
}

LAUNCH_FN(native_launcher_NotifyUSBOpen)
int native_launcher_NotifyUSBOpen(void)
{
    native_usb_init();
    return native_gui_MessageBox(0,(const signed char*)START_TEXT(usb_open),(const signed char*)START_TEXT(empty),0);
}

__attribute__((used,aligned(4),section(".bss.native_launcher_word_0874")))
volatile unsigned native_launcher_word_0874;
LAUNCH_FN(native_launcher_Word0874)
int native_launcher_Word0874(int value)
{
    if(value==-1)return (int)native_launcher_word_0874;
    native_launcher_word_0874=(unsigned)value;
    return -1;
}

LAUNCH_FN(native_launcher_AddCourseRows)
int native_launcher_AddCourseRows(unsigned window,unsigned category)
{
    /* This helper checks the writing flag even for the course list.
     * The regular population path checks each category separately. */
    if(!native_launcher_course_slots.writing)return 0;
    unsigned base,count;
    if(category==3){base=LAUNCH_COURSE(0);count=WRITING_ROWS;}
    else if(category==6){base=LAUNCH_COURSE(WRITING_ROWS);count=COURSE_ROWS;}
    else return 0;
    lb_item_info row={.check_mark=BBK_FLAG_CM_CHECKED};
    for(unsigned i=0;i<count;++i){
        unsigned record=base+i*LAUNCH_ROW_BYTES;
        char title[sizeof(((native_app_record*)0)->title)];
        native_runtime_strcpy(L_ADDR(title),record+LAUNCH_ROW_TITLE);
        row.string=(unsigned char*)(record+LAUNCH_ROW_TITLE);
        row.icon=(int)L_W(record+LAUNCH_ROW_ICON);
        if(!row.icon)row.icon=(int)BBK_FALLBACK_ICON;
        unsigned list=native_gui_GetDlgItem(window,LAUNCHER_LIST_ID);
        native_gui_SendMessage((int)list,BBK_MSG_LB_ADDSTRING,0,L_ADDR(&row));
    }
    return 1;
}

__attribute__((used,aligned(4),section(".bss.native_launcher_word_0878")))
volatile unsigned native_launcher_word_0878;
LAUNCH_FN(native_launcher_Word0878)
int native_launcher_Word0878(int value)
{
    if(value==-1)return (int)native_launcher_word_0878;
    native_launcher_word_0878=(unsigned)value;
    return -1;
}
