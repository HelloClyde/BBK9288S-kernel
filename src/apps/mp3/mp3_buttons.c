/* SPDX-License-Identifier: Apache-2.0
 * Player skin hit testing and press/release repaint. The source skin keeps
 * signed inclusive rectangles and pairs of 16-bit resource identifiers. */
#include "native_mp3.h"

static int inside(unsigned skin,unsigned rect,const volatile mp3_point *point)
{
    int x=point->x;
    if(x<(int)RM_W(skin+rect) || x>(int)RM_W(skin+rect+8u))return 0;
    int y=point->y;
    return y>=(int)RM_W(skin+rect+4u) && y<=(int)RM_W(skin+rect+12u);
}

static void paint(int dc,unsigned skin,unsigned rect,unsigned icon)
{
    unsigned id=RM_H(skin+icon);
    int x=RM_W(skin+rect),y=RM_W(skin+rect+4u);
    native_gui_DrawSkinImage(dc,x,y,0,0,id);
}

static void invalidate(int window,unsigned rect,unsigned erase)
{
    native_gui_InvalidateRect(window,(const volatile native_gui_rectangle *)(MP3_LAYOUT+rect),erase);
}

static int paint_hit(int window,int dc,const volatile mp3_point *p,unsigned released)
{
    unsigned skin=MP3_LAYOUT;
    unsigned rect,icon;
    if(RM_W(skin+BBK_MP3_SKIN_OFF(options[1])) && inside(skin,0x44,p)){
        rect=0x44; icon=0x1a6;
    }else if(inside(skin,0xb4,p)){
        rect=0xb4; icon=0x1b6;
    }else if(inside((skin=MP3_LAYOUT),0xa4,p)){
        if(!released){
            if(MP3_MEDIA->stop_pending<=1)paint(dc,skin,0xa4,0x1ac);
            else if(MP3_MEDIA->stop_pending==2)paint(dc,MP3_LAYOUT,0xa4,0x1b0);
        }else if(released==1){
            icon=MP3_MEDIA->stop_pending==0 ? 0x1ae : 0x1aa;
            paint(dc,MP3_LAYOUT,0xa4,icon);
            invalidate(window,0xa4,0);
        }
        return 0;
    }else if(inside(skin,0xe4,p)){
        if(released==1 && MP3_MEDIA->stop_pending==1){
            paint(dc,MP3_LAYOUT,0xa4,0x1aa);
            invalidate(window,0xa4,0);
        }
        rect=0xe4; icon=0x1b2;
    }else if(inside((skin=MP3_LAYOUT),0xf4,p)){
        rect=0xf4; icon=0x1ba;
    }else if(RM_W(skin+BBK_MP3_SKIN_OFF(options[6])) && inside(skin,0xc4,p)){
        rect=0xc4; icon=0x1be;
    }else if(RM_W((skin=MP3_LAYOUT)+0x1cu) && inside(skin,0xd4,p)){
        rect=0xd4; icon=0x1c2;
    }else if(RM_W(skin+BBK_MP3_SKIN_OFF(options[8])) && inside(skin,0x104,p)){
        rect=0x104; icon=0x1c6;
    }else if(RM_W((skin=MP3_LAYOUT)+0x2cu) && inside(skin,0x174,p)){
        rect=0x174; icon=0x1d4;
    }else if(RM_W(skin+BBK_MP3_SKIN_OFF(options[11])) && inside(skin,0x184,p)){
        rect=0x184; icon=0x1d8;
    }else if(RM_W((skin=MP3_LAYOUT)+0x2cu) && inside(skin,0x194,p)){
        rect=0x194; icon=0x1dc;
    }else if(RM_W(skin+BBK_MP3_SKIN_OFF(options[12])) && inside(skin,0x164,p)){
        rect=0x164; icon=0x1d0;
    }else if(inside((skin=MP3_LAYOUT),0x154,p)){
        rect=0x154; icon=0x1cc;
    }else return -7;
    if(!released){
        if(rect>=0x174){
            if((rect!=0x174 || RM_W(BBK_MP3_SKIN_KIND_ADDR)) && MP3_MEDIA->has_text){
                unsigned overlay=MP3_UI->popover;
                if(overlay)native_gui_PostMessage(overlay,0x66,0,0);
            }
            skin=MP3_LAYOUT;
        }
        paint(dc,skin,rect,icon+2u);
    }else if(released==1){
        paint(dc,MP3_LAYOUT,rect,icon);
        if(rect!=0x164)invalidate(window,rect==0x154 ? 0x194 : rect,rect==0x104);
    }
    return 0;
}

RM_FN(native_mp3_PaintButton)
int native_mp3_PaintButton(int window,const volatile mp3_point *point,unsigned char released)
{
    volatile struct native_gui_device_context *dc=native_gui_GetClientDC(window);
    if(!released)native_gui_SetInstantPaint(1);
    int result=paint_hit(window,(int)dc,point,released);
    if(!released)native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC(dc);
    return result;
}
