/* SPDX-License-Identifier: Apache-2.0
 * Stock filename marquee, elapsed and total time labels. */
#include "native_mp3_rom.h"
#include "native_mp3_playlist.h"
#include "native_gui_fillbox.h"

#define MARQUEE_TICKS RM_B(BBK_MP3_RUNTIME_MARQUEE_TICKS_ADDR)
#define MARQUEE_DONE RM_B(BBK_MP3_RUNTIME_MARQUEE_DONE_ADDR)
#define MARQUEE_OFFSET RM_H(BBK_MP3_RUNTIME_MARQUEE_OFFSET_ADDR)
#define MARQUEE_WIDTH RM_B(BBK_MP3_DISPLAY_MARQUEE_WIDTH_ADDR)

RM_FN(native_mp3_CopyDisplayText)
int native_mp3_CopyDisplayText(unsigned char *dst,const unsigned char *src,int limit)
{
    int count=0;
    while(*src && count<limit){
        if(*src>0x80){
            if(count+2>limit)return count;
            *dst++=*src++;
            ++count;
        }
        *dst++=*src++;
        ++count;
    }
    return count;
}

static void paint_text(int dc,unsigned off,const void *text)
{
    unsigned skin=MP3_LAYOUT;
    int x=RM_W(skin+off),y=RM_W(skin+off+4u);
    native_gui_TextOutLen(dc,x,y,(const signed char *)text,-1);
}

static void paint_clock(int dc,unsigned off,int millis,char *line)
{
    int time=(int)native_runtime_map_divide((unsigned)millis,1000);
    int seconds=(int)native_runtime_signed_remainder((unsigned)time,60);
    int minutes=(int)native_runtime_map_divide((unsigned)time,60);
    line[0]=0;
    if(minutes<=99){
        native_runtime_sprintf(line,MP3_FMT(MP3_MESSAGE(format_minutes)),minutes,seconds);
        line[5]=0;
    }else if(minutes<=999){
        native_runtime_sprintf(line,MP3_FMT(MP3_STATUS_TEXT(minutes_long)),minutes,seconds);
        line[5]=0;
    }else if(minutes<=9999){
        native_runtime_sprintf(line,MP3_FMT(MP3_STATUS_TEXT(minute_counter)),minutes);
        line[4]=0;
    }
    paint_text(dc,off,line);
}

static void marquee_advance(const unsigned char *line)
{
    if((signed char)line[0]>=0 && line[1]>0x80)MARQUEE_OFFSET+=1;
    else MARQUEE_OFFSET+=2;
}
static void marquee_pad(unsigned char *line,unsigned n)
{
    line[n]=' ';
    line[n+1]=0;
}
static void marquee(int dc,unsigned char *name,unsigned char *line,unsigned mode)
{
    unsigned n=(unsigned short)native_runtime_strlen((unsigned)name);
    if(!mode){
        MARQUEE_TICKS=0;
        MARQUEE_OFFSET=0;
        MARQUEE_DONE=0;
        MARQUEE_WIDTH=22;
    }
    native_runtime_memset((unsigned)line,0,30);
    unsigned ticks=MARQUEE_TICKS;
    if(ticks){
        if(ticks>5)MARQUEE_TICKS=0;
        else ++MARQUEE_TICKS;
        return;
    }
    if(n<=MARQUEE_WIDTH){
        if(MARQUEE_DONE)return;
        MARQUEE_DONE=1;
        unsigned skin=MP3_LAYOUT;
        unsigned right=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].right)),origin=RM_W(MP3_PANEL(controls[22].left));
        unsigned bottom=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].bottom)),top=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].top));
        int x=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].left)),y=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].top));
        native_gui_FillBox(dc,x,y,right-origin,bottom-top);
        skin=MP3_LAYOUT;
        unsigned indent=3u*(MARQUEE_WIDTH-n);
        x=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].left))+indent;
        y=RM_W(skin+BBK_MP3_SKIN_OFF(rectangles[2].top));
        native_gui_TextOutLen(dc,x,y,(const signed char *)name,-1);
        MARQUEE_OFFSET=0;
        return;
    }
    unsigned rest=(unsigned short)native_runtime_strlen((unsigned)name+MARQUEE_OFFSET);
    unsigned width=MARQUEE_WIDTH;
    if(rest>=width){
        ++MARQUEE_TICKS;
        int copied=native_mp3_CopyDisplayText(line,name+MARQUEE_OFFSET,width);
        if((int)width>copied)
            marquee_pad(line,(unsigned short)native_runtime_strlen((unsigned)line));
        marquee_advance(line);
    }else if(rest){
        ++MARQUEE_TICKS;
        native_mp3_CopyDisplayText(line,name+MARQUEE_OFFSET,rest);
        native_runtime_strcat((unsigned)line,MP3_STATUS_TEXT(space));
        native_mp3_CopyDisplayText(line+rest+1u,name,(int)(MARQUEE_WIDTH-rest-1u));
        if(rest>1)marquee_advance(line);
        else MARQUEE_OFFSET=0;
        if(native_runtime_strlen((unsigned)line)<MARQUEE_WIDTH)
            marquee_pad(line,(unsigned char)native_runtime_strlen((unsigned)line));
    }else{
        MARQUEE_OFFSET=0;
        MARQUEE_TICKS=0;
        return;
    }
    paint_text(dc,0x54,line);
}

RM_FN(native_mp3_PaintStatus)
int native_mp3_PaintStatus(int window,int current,int total,unsigned char mode)
{
    volatile struct native_gui_device_context *dc=native_gui_GetClientDC(window);
    TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
    if(mode)native_gui_SetInstantPaint(1);
    unsigned char line[30],name[1024];
    native_runtime_memset((unsigned)line,0,sizeof line);
    native_runtime_memset((unsigned)name,0,sizeof name);
    if(!MP3_MEDIA->current){
        if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[2]))))paint_text((int)dc,0x54,(const void *)MP3_STATUS_TEXT(no_tracks));
        total=0;
        current=0;
    }else if(MP3_OPTION(((int)BBK_MP3_SKIN_OFF(options[2]))) && mode<=1){
        if(native_mp3_BaseName((const char *)MP3_MEDIA->current->payload_address,(char *)name)==-1){
            total=0;
            current=0;
        }else marquee((int)dc,name,line,mode);
    }
    paint_clock((int)dc,0x64,current,(char *)line);
    paint_clock((int)dc,0x74,total,(char *)line);
    if(!mode){
        unsigned icon=MP3_MEDIA->stop_pending ? 0x1aa : 0x1ae;
        unsigned skin=MP3_LAYOUT;
        unsigned id=RM_H(skin+icon);
        int x=RM_W(skin+((int)BBK_MP3_SKIN_OFF(rectangles[7].left))),y=RM_W(skin+((int)BBK_MP3_SKIN_OFF(rectangles[7].top)));
        native_gui_DrawSkinImage((int)dc,x,y,0,0,id);
    }
    if(font)native_gui_DestroyLogFont(font);
    native_gui_ReleaseDC(dc);
    if(mode)native_gui_SetInstantPaint(0);
    return 0;
}
