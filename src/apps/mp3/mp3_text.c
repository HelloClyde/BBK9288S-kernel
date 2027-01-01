/* SPDX-License-Identifier: Apache-2.0
 * Factory player text window. Lines use byte cells, respecting DBCS boundaries. */
#include "native_mp3_rom.h"
#include "native_mp3_actions.h"
#define OVERLAY_COLUMNS RM_H(BBK_MP3_DISPLAY_COLUMNS_ADDR)
#define OVERLAY_ROWS RM_H(BBK_MP3_DISPLAY_ROWS_ADDR)

static void paint_overlay(int window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
    TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
    native_gui_DrawSkinImage((int)dc,0,0,0,0,RM_H(MP3_LAYOUT+BBK_MP3_SKIN_OFF(image_ids[19])));
    unsigned char rows=(unsigned char)native_runtime_map_divide(MP3_MEDIA->text_length,OVERLAY_COLUMNS);
    if(native_runtime_signed_remainder(MP3_MEDIA->text_length,OVERLAY_COLUMNS))++rows;
    unsigned short offset=0;
    if(rows>OVERLAY_ROWS)rows=RM_B(BBK_MP3_DISPLAY_ROWS_ADDR);
    for(unsigned char i=0;i<rows;++i){
        unsigned char line[200];
        const unsigned char *text=(const unsigned char *)((unsigned)MP3_MEDIA+20+offset);
        unsigned short n=native_mp3_CopyDisplayText(line,text,OVERLAY_COLUMNS);
        offset+=n;
        line[n]=0;
        unsigned skin=MP3_LAYOUT;
        int x=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[16].left))+3u*(OVERLAY_COLUMNS-n);
        int y=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[16].top))+7u*(OVERLAY_ROWS-rows)+14u*i;
        native_gui_TextOutLen((int)dc,x,y,(const signed char *)line,-1);
    }
    if(font)native_gui_DestroyLogFont(font);
    native_gui_EndPaint(window,dc);
}

RM_FN(native_mp3_OverlayProc)
int native_mp3_OverlayProc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned skin;
    switch(message){
    case 0x60:
        RM_B(BBK_MP3_DISPLAY_OVERLAY_RESET_ADDR)=0;
        skin=MP3_LAYOUT;
        OVERLAY_ROWS=native_runtime_map_divide(RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[16].bottom))-RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[16].top)),14);
        OVERLAY_COLUMNS=24;
        break;
    case 0xb1:paint_overlay(window);break;
    case 1:case 2:{
        int x=(unsigned short)lp,y=lp>>16;
        skin=MP3_LAYOUT;
        if(x>=(int)(RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[17].left))-2u) && x<=(int)RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[17].right)) &&
           y>=(int)RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[17].top)) && y<=(int)(RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[17].bottom))+2u))
            native_gui_PostMessage(window,0x66,0,0);
        break;
    }
    case 0x10:if(wp==1)native_gui_PostMessage(window,0x66,0,0);break;
    case 0x66:
        native_gui_ThrowAwayMessages(window);
        native_gui_DestroyMainWindow(window);
        native_gui_MainWindowCleanup(window);
        MP3_UI->popover=0;
        break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

RM_FN(native_mp3_OpenOverlay)
unsigned native_mp3_OpenOverlay(int parent)
{
    unsigned skin=MP3_LAYOUT;
    native_gui_main_create create={
        .style=0x08000000u,.exstyle=8,.caption=MP3_MESSAGE(empty),.menu=0,.icon=0,.host=parent,
        .callback=native_mp3_OverlayProc,
        .left=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[15].left)),.top=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[15].top)),
        .right=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[15].right)),.bottom=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[15].bottom)),
        .background=native_gui_GetSysPixelIndex(15),.additional_data=0
    };
    unsigned window=native_gui_CreateMainWindow(&create);
    return window==~0u ? 0 : window;
}
