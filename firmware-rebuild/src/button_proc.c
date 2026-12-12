/* Full native button window procedure. Geometry, state, messages and drawing
 * policy are C; only declared final primitives/font/resource backends remain. */
#include "basic_controls_abi.h"
typedef struct {Rect bounds,content,mark;} ButtonRects;
static u32 state(u32 c){return W32(W32(c,112),0);}
static void status_or(u32 c,u32 bits){u32 p=W32(c,112);W32(p,0)=W32(p,0)|bits;}
static void status_and(u32 c,u32 bits){u32 p=W32(c,112);W32(p,0)=W32(p,0)&bits;}
static void notify(u32 c,u32 window,unsigned code)
{u32 parent=native_gui_GetParent(window);native_gui_SendNotifyMessage(parent,0x120,RAW16(c+124)|(code<<16),window);}
static void auto_check(u32 c,u32 window)
{
    unsigned type=W32(c,36)&15;
    if(type==9){if(!(state(c)&1))native_gui_SendMessage(window,0xf0f1,1,0);}
    else if(type==3)native_gui_SendMessage(window,0xf0f1,(state(c)&1)?0:1,0);
    else if(type==6)native_gui_SendMessage(window,0xf0f1,2-(state(c)&3),0);
}
static void calc(u32 window,u32 style,ButtonRects *r)
{native_gui_button_CalcRects(window,style,&r->bounds,&r->content,&r->mark);}
static void pressed(u32 c,u32 dc,u32 style,ButtonRects *r)
{native_gui_button_DrawPressed(c,dc,style,&r->bounds,&r->content,&r->mark);}
static void normal_frame(u32 c,u32 dc,u32 style,ButtonRects *r)
{
    if(state(c)&1)native_gui_button_DrawCheck(c,dc,style,&r->bounds,&r->content,&r->mark);
    else if(state(c)&2)native_gui_button_DrawThreeState(c,dc,style,&r->bounds,&r->content,&r->mark);
    else native_gui_button_DrawFrame(c,dc,style,&r->bounds,&r->content,&r->mark);
}
static void content(u32 c,u32 dc,u32 style,ButtonRects *r)
{native_gui_button_DrawContent(c,dc,style,&r->content);}
static void focus(u32 c,u32 dc,u32 style,ButtonRects *r)
{native_gui_button_DrawFocus(c,dc,style,&r->bounds,&r->content,&r->mark);}
static void render_pressed(u32 c,u32 window,u32 style)
{
    u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
    pressed(c,dc,style,&r);content(c,dc,style,&r);focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
}
static unsigned release_paint(u32 c,u32 window,u32 style)
{
    if((style&15)==11){
        if(!(state(c)&8))return 0;
        status_and(c,~8u);u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
    }else{native_gui_InvalidateRect(window,0,0);native_gui_SendMessage(window,0xb1,0,0);}
    notify(c,window,0);return 1;
}
static void parent_point(u32 window,u32 packed,volatile int *x,volatile int *y)
{*x=(short)packed;*y=(int)packed>>16;native_gui_ScreenToClient(native_gui_GetParent(window),x,y);}
FN(native_gui_button_proc)
int native_gui_button_proc(int sdk_window,int sdk_message,u32 wp,u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    u32 window=(u32)sdk_window; u32 message=(u32)sdk_message;

    u32 c=native_gui_internal_ControlByKind(window),style=W32(c,36);unsigned type=style&15;
    switch(message){
    case 0x60:{
        u32 data=native_runtime_calloc(8,1);if(!data)return (u32)-2;
        unsigned image=style&0xf0;u32 value=0;
        if(image==0x80 || image==0x40 || image==0x90){if(!lp)return (u32)-1;value=lp;}
        W32(data,4)=value;W32(c,112)=data;W32(data,0)=0;break;
    }
    case 0x64:native_runtime_free(W32(c,112));break;
    case 0xb0:return 0;
    case 0x21:return native_gui_PtInRect((void*)(c+20),(int)wp,(int)lp)?12:1;
    case 0x122:
        switch(type){case 0:case 11:return 0x200;case 1:return 0x100;case 2:case 3:return 0x2008;
        case 4:case 9:return 0x2400;case 5:case 6:return 0x800;default:return 0;}
    case 0xf0f0:
        if(type==5 || type==6){if(state(c)&2)return 2;return state(c)&1;}
        if(type==2 || type==3 || type==4 || type==9)return state(c)&1;
        return 0;
    case 0xf0f2:return state(c);
    case 0xf0f1:{
        u32 old=state(c);
        if(type==2 || type==3){if(wp&1)status_or(c,1);else status_and(c,~1u);}
        else if(type==4 || type==9){
            if(!(state(c)&1)){
                if(wp&1){status_or(c,1);native_gui_button_ClearRadioGroup(c);}
                else if(state(c)&1)status_and(c,~1u);
            }else if(!(wp&1))status_and(c,~1u);
        }else if((type==5 || type==6)&&wp<=2){status_and(c,~3u);u32 data=W32(c,112);W32(data,0)=W32(data,0)+(wp&3);}
        if(old!=state(c))native_gui_InvalidateRect(window,0,1);break;
    }
    case 0xf0f3:{
        u32 data=W32(c,112),old=W32(data,0),bit=old&4;W32(data,0)=wp?old|4:old&~4u;
        if(bit!=(state(c)&4))native_gui_InvalidateRect(window,0,1);break;
    }
    case 0xf0f4:
        W32(c,36)=(W32(c,36)&0xffff0000u)|(wp&0xffffu);if((unsigned short)lp)native_gui_InvalidateRect(window,0,1);break;
    case 0xf0f5:auto_check(c,window);native_gui_InvalidateRect(window,0,0);notify(c,window,0);break;
    case 0xf0f6:
        if((wp==1&&(style&0x80)) || (wp==2&&((style&0x40)||(style&0x90))))return W32(W32(c,112),4);
        break;
    case 0xf0f7:
        if((wp==1&&(style&0x80)) || (wp==2&&((style&0x40)||(style&0x90)))){
            u32 data=W32(c,112),old=W32(data,4);W32(data,4)=lp;native_gui_InvalidateRect(window,0,1);return old;
        }break;
    case 0x134:{
        unsigned length=native_runtime_strlen(lp);native_gui_caption_free(W32(c,120));u32 text=native_gui_caption_alloc((int)length);W32(c,120)=text;
        if((int)length>0)native_runtime_strcpy(text,lp);native_gui_InvalidateRect(window,0,1);break;
    }
    case 0x135:
        if(wp){if(!(style&0x04000000u))return 0;W32(c,36)=W32(c,36)&~0x04000000u;}
        else{if(style&0x04000000u)return 0;W32(c,36)=W32(c,36)|0x04000000u;}
        native_gui_InvalidateRect(window,0,1);return 0;
    case 0x11:
        if(((wp>>8)&255)==0 && (type==2 || type==3)){
            u32 old=state(c);int key=(signed char)wp;
            if(key==43 || key==61)status_or(c,1);else if(key==45)status_and(c,~1u);
            if(old!=state(c))native_gui_InvalidateRect(window,0,1);
        }break;
    case 0x30:{
        if(type==11)break;if(lp)native_gui_SetInstantPaint(1);status_or(c,8);
        u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&4){pressed(c,dc,style,&r);content(c,dc,style,&r);}focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        if(type==4 || type==9)notify(c,window,6);if(lp)native_gui_SetInstantPaint(0);break;
    }
    case 0x31:{
        native_gui_SetInstantPaint(1);status_and(c,~8u);
        if(native_gui_GetCapture()==window){native_gui_ReleaseCapture();status_and(c,~4u);}
        u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&4){pressed(c,dc,style,&r);content(c,dc,style,&r);}if(type!=11)focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        if(style&0x4000)notify(c,window,7);native_gui_SetInstantPaint(0);break;
    }
    case 0x10:
        if(wp!=28)break;
        native_gui_SetInstantPaint(1);status_or(c,4);status_or(c,8);render_pressed(c,window,style);notify(c,window,2);native_gui_SetInstantPaint(0);
        native_gui_SetInstantPaint(1);status_and(c,~4u);auto_check(c,window);
        if(!release_paint(c,window,style))return 0;notify(c,window,3);native_gui_SetInstantPaint(0);break;
    case 1:
        native_gui_SetInstantPaint(1);if(native_gui_GetCapture()==window)break;
        native_gui_SetCapture(window);status_or(c,4);status_or(c,8);render_pressed(c,window,style);native_gui_SetInstantPaint(0);break;
    case 2:{
        if(native_gui_GetCapture()!=window)break;
        native_gui_SetInstantPaint(1);native_gui_ReleaseCapture();int x,y;parent_point(window,lp,&x,&y);
        if(native_gui_PtInRect((void*)(c+20),x,y)){
            auto_check(c,window);status_and(c,~4u);if(!release_paint(c,window,style))return 0;
        }
        native_gui_SetInstantPaint(0);return 0;
    }
    case 3:if(type==4 || type==11)notify(c,window,5);break;
    case 4:{
        if(native_gui_GetCapture()!=window)break;
        native_gui_SetInstantPaint(1);int x,y;parent_point(window,lp,&x,&y);
        if(native_gui_PtInRect((void*)(c+20),x,y)){
            if(type==11)break;
            if(!(state(c)&4)){status_or(c,4);render_pressed(c,window,style);}
        }else if(state(c)&4){
            status_and(c,~4u);u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
            if(type==11){focus(c,dc,style,&r);status_and(c,~8u);native_gui_ReleaseDC((void*)dc);break;}
            normal_frame(c,dc,style,&r);content(c,dc,style,&r);focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        }
        native_gui_SetInstantPaint(0);break;
    }
    case 0xb1:{
        if((state(c)&8)&&type==11)break;
        u32 dc=(u32)native_gui_BeginPaint(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&4)pressed(c,dc,style,&r);else normal_frame(c,dc,style,&r);
        content(c,dc,style,&r);if(state(c)&8)focus(c,dc,style,&r);native_gui_EndPaint(window,(void*)dc);break;
    }
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
