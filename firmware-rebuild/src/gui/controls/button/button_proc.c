/* Full native button window procedure. Geometry, state, messages and drawing
 * policy are C; only declared final primitives/font/resource backends remain. */
#include "native_button_data.h"
#include "native_button_progress_protocol.h"
#include "native_control_notify.h"
typedef struct {Rect bounds,content,mark;} ButtonRects;
static u32 state(u32 c){return BUTTON_DATA_WORD(GUI_WINDOW_WORD(c,control_state),status);}
static void status_or(u32 c,u32 bits){u32 p=GUI_WINDOW_WORD(c,control_state);BUTTON_DATA_WORD(p,status)=BUTTON_DATA_WORD(p,status)|bits;}
static void status_and(u32 c,u32 bits){u32 p=GUI_WINDOW_WORD(c,control_state);BUTTON_DATA_WORD(p,status)=BUTTON_DATA_WORD(p,status)&bits;}
static void notify(u32 c,u32 window,unsigned code)
{u32 parent=native_gui_GetParent(window);native_gui_SendNotifyMessage(parent,GUI_NOTIFY_COMMAND,gui_notify_parameter(c,code),window);}
static void auto_check(u32 c,u32 window)
{
    unsigned type=GUI_WINDOW_WORD(c,style)&BBK_STY_BTN_TYPEMASK;
    if(type==BBK_STY_BTN_AUTORADIOBUTTON){
        if(!(state(c)&BBK_STA_BTN_CHECKED))
            native_gui_SendMessage(window,BBK_MSG_BTN_SETCHECK,BBK_STA_BTN_CHECKED,0);
    }else if(type==BBK_STY_BTN_AUTOCHECKBOX){
        unsigned next=(state(c)&BBK_STA_BTN_CHECKED)?BBK_STA_BTN_UNCHECKED:BBK_STA_BTN_CHECKED;
        native_gui_SendMessage(window,BBK_MSG_BTN_SETCHECK,next,0);
    }else if(type==BBK_STY_BTN_AUTO3STATE){
        /* Firmware keeps 1 unchanged and exchanges 0 and 2. */
        unsigned next=BBK_STA_BTN_INDETERMINATE-(state(c)&NATIVE_BTN_CHECK_MASK);
        native_gui_SendMessage(window,BBK_MSG_BTN_SETCHECK,next,0);
    }
}
/* GETIMAGE and SETIMAGE test overlapping style bits. CREATE instead
 * compares the entire content field. A bitmap can match both queries. */
static inline __attribute__((always_inline)) unsigned matches_image(unsigned style,unsigned selector)
{
    return (selector==BBK_MSG_BTN_IMAGE_BITMAP && (style&BBK_STY_BTN_BITMAP)) ||
           (selector==BBK_MSG_BTN_IMAGE_ICON &&
            ((style&BBK_STY_BTN_ICON) || (style&BBK_STY_BTN_ICONWITHSTRING)));
}
static void calc(u32 window,u32 style,ButtonRects *r)
{native_gui_button_CalcRects(window,style,&r->bounds,&r->content,&r->mark);}
static void pressed(u32 c,u32 dc,u32 style,ButtonRects *r)
{native_gui_button_DrawPressed(c,dc,style,&r->bounds,&r->content,&r->mark);}
static void normal_frame(u32 c,u32 dc,u32 style,ButtonRects *r)
{
    if(state(c)&BBK_STA_BTN_CHECKED)native_gui_button_DrawCheck(c,dc,style,&r->bounds,&r->content,&r->mark);
    else if(state(c)&BBK_STA_BTN_INDETERMINATE)native_gui_button_DrawThreeState(c,dc,style,&r->bounds,&r->content,&r->mark);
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
    if((style&BBK_STY_BTN_TYPEMASK)==BBK_STY_BTN_OWNERDRAW){
        if(!(state(c)&BBK_STA_BTN_FOCUS))return 0;
        status_and(c,~(u32)BBK_STA_BTN_FOCUS);u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
    }else{native_gui_InvalidateRect(window,0,0);native_gui_SendMessage(window,BBK_MSG_PAINT,0,0);}
    notify(c,window,BBK_SIG_BTN_CLICKED);return 1;
}
static void parent_point(u32 window,u32 packed,int *x,int *y)
{
    *(volatile int*)x=(short)packed;
    *(volatile int*)y=(int)packed>>16;
    native_gui_ScreenToClient((int)native_gui_GetParent(window),x,y);
}
FN(native_gui_button_proc)
int native_gui_button_proc(int sdk_window,int sdk_message,u32 wp,u32 lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    u32 window=(u32)sdk_window; u32 message=(u32)sdk_message;

    u32 c=native_gui_internal_ControlByKind(window),style=GUI_WINDOW_WORD(c,style);unsigned type=style&BBK_STY_BTN_TYPEMASK;
    switch(message){
    case BBK_MSG_CREATE:{
        u32 data=native_runtime_calloc(sizeof(ButtonData),1);if(!data)return (u32)-2;
        unsigned image=style&BBK_STY_BTN_CONTENTMASK;u32 value=0;
        if(image==BBK_STY_BTN_BITMAP || image==BBK_STY_BTN_ICON || image==BBK_STY_BTN_ICONWITHSTRING){if(!lp)return (u32)-1;value=lp;}
        BUTTON_DATA_WORD(data,image)=value;
        GUI_WINDOW_WORD(c,control_state)=data;
        BUTTON_DATA_WORD(data,status)=0;
        break;
    }
    case BBK_MSG_DESTROY:native_runtime_free(GUI_WINDOW_WORD(c,control_state));break;
    case BBK_MSG_ERASEBKGND:return 0;
    case BBK_MSG_NCHITTEST:return native_gui_PtInRect((void*)GUI_WINDOW_ADDR(c,client),(int)wp,(int)lp)?12:1;
    case BBK_MSG_GETDLGCODE:
        switch(type){
        case BBK_STY_BTN_PUSHBUTTON:
        case BBK_STY_BTN_OWNERDRAW:return BBK_DLGCODE_PUSHBUTTON;
        case BBK_STY_BTN_DEFPUSHBUTTON:return BBK_DLGCODE_DEFPUSHBUTTON;
        case BBK_STY_BTN_CHECKBOX:
        case BBK_STY_BTN_AUTOCHECKBOX:return BBK_DLGCODE_BUTTON | BBK_DLGCODE_WANTCHARS;
        case BBK_STY_BTN_RADIOBUTTON:
        case BBK_STY_BTN_AUTORADIOBUTTON:return BBK_DLGCODE_BUTTON | BBK_DLGCODE_RADIOBUTTON;
        case BBK_STY_BTN_3STATE:
        case BBK_STY_BTN_AUTO3STATE:return BBK_DLGCODE_3STATE;
        default:return 0;
        }
    case BBK_MSG_BTN_GETCHECK:
        if(type==BBK_STY_BTN_3STATE || type==BBK_STY_BTN_AUTO3STATE){
            if(state(c)&BBK_STA_BTN_INDETERMINATE)return BBK_STA_BTN_INDETERMINATE;
            return state(c)&BBK_STA_BTN_CHECKED;
        }
        if(type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX ||
           type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_AUTORADIOBUTTON)
            return state(c)&BBK_STA_BTN_CHECKED;
        return BBK_STA_BTN_UNCHECKED;
    case BBK_MSG_BTN_GETSTATE:return state(c);
    case BBK_MSG_BTN_SETCHECK:{
        u32 old=state(c);
        if(type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX){
            if(wp&BBK_STA_BTN_CHECKED)status_or(c,BBK_STA_BTN_CHECKED);
            else status_and(c,~(u32)BBK_STA_BTN_CHECKED);
        }else if(type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_AUTORADIOBUTTON){
            /* Keep the original second volatile status read. */
            if(!(state(c)&BBK_STA_BTN_CHECKED)){
                if(wp&BBK_STA_BTN_CHECKED){
                    status_or(c,BBK_STA_BTN_CHECKED);
                    native_gui_button_ClearRadioGroup(c);
                }else if(state(c)&BBK_STA_BTN_CHECKED)status_and(c,~(u32)BBK_STA_BTN_CHECKED);
            }else if(!(wp&BBK_STA_BTN_CHECKED))status_and(c,~(u32)BBK_STA_BTN_CHECKED);
        }else if((type==BBK_STY_BTN_3STATE || type==BBK_STY_BTN_AUTO3STATE) &&
                 wp<=BBK_STA_BTN_INDETERMINATE){
            status_and(c,~(u32)NATIVE_BTN_CHECK_MASK);
            u32 data=GUI_WINDOW_WORD(c,control_state);
            BUTTON_DATA_WORD(data,status)=BUTTON_DATA_WORD(data,status)+(wp&NATIVE_BTN_CHECK_MASK);
        }
        if(old!=state(c))native_gui_InvalidateRect(window,0,1);
        break;
    }
    case BBK_MSG_BTN_SETSTATE:{
        u32 data=GUI_WINDOW_WORD(c,control_state),old=BUTTON_DATA_WORD(data,status);
        u32 bit=old&BBK_STA_BTN_PUSHED;
        BUTTON_DATA_WORD(data,status)=wp?old|BBK_STA_BTN_PUSHED:old&~(u32)BBK_STA_BTN_PUSHED;
        if(bit!=(state(c)&BBK_STA_BTN_PUSHED))native_gui_InvalidateRect(window,0,1);
        break;
    }
    case BBK_MSG_BTN_SETSTYLE:
        GUI_WINDOW_WORD(c,style)=(GUI_WINDOW_WORD(c,style)&0xffff0000u)|(wp&0xffffu);if((unsigned short)lp)native_gui_InvalidateRect(window,0,1);break;
    case BBK_MSG_BTN_CLICK:auto_check(c,window);native_gui_InvalidateRect(window,0,0);notify(c,window,BBK_SIG_BTN_CLICKED);break;
    case BBK_MSG_BTN_GETIMAGE:
        if(matches_image(style,wp))return BUTTON_DATA_WORD(GUI_WINDOW_WORD(c,control_state),image);
        break;
    case BBK_MSG_BTN_SETIMAGE:
        if(matches_image(style,wp)){
            u32 data=GUI_WINDOW_WORD(c,control_state),old=BUTTON_DATA_WORD(data,image);BUTTON_DATA_WORD(data,image)=lp;native_gui_InvalidateRect(window,0,1);return old;
        }break;
    case BBK_MSG_SETTEXT:{
        unsigned length=native_runtime_strlen(lp);native_gui_caption_free(GUI_WINDOW_WORD(c,caption));u32 text=native_gui_caption_alloc((int)length);GUI_WINDOW_WORD(c,caption)=text;
        if((int)length>0)native_runtime_strcpy(text,lp);native_gui_InvalidateRect(window,0,1);break;
    }
    case BBK_MSG_ENABLE:
        if(wp){if(!(style&BBK_WS_DISABLED))return 0;GUI_WINDOW_WORD(c,style)=GUI_WINDOW_WORD(c,style)&~BBK_WS_DISABLED;}
        else{if(style&BBK_WS_DISABLED)return 0;GUI_WINDOW_WORD(c,style)=GUI_WINDOW_WORD(c,style)|BBK_WS_DISABLED;}
        native_gui_InvalidateRect(window,0,1);return 0;
    case BBK_MSG_CHAR:
        if(((wp>>8)&255)==0 && (type==BBK_STY_BTN_CHECKBOX || type==BBK_STY_BTN_AUTOCHECKBOX)){
            u32 old=state(c);int key=(signed char)wp;
            if(key=='+' || key=='=')status_or(c,BBK_STA_BTN_CHECKED);else if(key=='-')status_and(c,~(u32)BBK_STA_BTN_CHECKED);
            if(old!=state(c))native_gui_InvalidateRect(window,0,1);
        }break;
    case BBK_MSG_SETFOCUS:{
        if(type==BBK_STY_BTN_OWNERDRAW)break;if(lp)native_gui_SetInstantPaint(1);status_or(c,BBK_STA_BTN_FOCUS);
        u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&BBK_STA_BTN_PUSHED){pressed(c,dc,style,&r);content(c,dc,style,&r);}focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        if(type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_AUTORADIOBUTTON)notify(c,window,BBK_SIG_BTN_SETFOCUS);if(lp)native_gui_SetInstantPaint(0);break;
    }
    case BBK_MSG_KILLFOCUS:{
        native_gui_SetInstantPaint(1);status_and(c,~(u32)BBK_STA_BTN_FOCUS);
        if(native_gui_GetCapture()==window){native_gui_ReleaseCapture();status_and(c,~(u32)BBK_STA_BTN_PUSHED);}
        u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&BBK_STA_BTN_PUSHED){pressed(c,dc,style,&r);content(c,dc,style,&r);}if(type!=BBK_STY_BTN_OWNERDRAW)focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        if(style&BBK_STY_BTN_NOTIFY)notify(c,window,BBK_SIG_BTN_KILLFOCUS);native_gui_SetInstantPaint(0);break;
    }
    case BBK_MSG_KEYDOWN:
        if(wp!=BBK_SCANCODE_ENTER)break;
        native_gui_SetInstantPaint(1);status_or(c,BBK_STA_BTN_PUSHED);status_or(c,BBK_STA_BTN_FOCUS);render_pressed(c,window,style);notify(c,window,BBK_SIG_BTN_HILITE);native_gui_SetInstantPaint(0);
        native_gui_SetInstantPaint(1);status_and(c,~(u32)BBK_STA_BTN_PUSHED);auto_check(c,window);
        if(!release_paint(c,window,style))return 0;notify(c,window,BBK_SIG_BTN_UNHILITE);native_gui_SetInstantPaint(0);break;
    case BBK_MSG_LBUTTONDOWN:
        native_gui_SetInstantPaint(1);if(native_gui_GetCapture()==window)break;
        native_gui_SetCapture(window);status_or(c,BBK_STA_BTN_PUSHED);status_or(c,BBK_STA_BTN_FOCUS);render_pressed(c,window,style);native_gui_SetInstantPaint(0);break;
    case BBK_MSG_LBUTTONUP:{
        if(native_gui_GetCapture()!=window)break;
        native_gui_SetInstantPaint(1);native_gui_ReleaseCapture();int x,y;parent_point(window,lp,&x,&y);
        if(native_gui_PtInRect((void*)GUI_WINDOW_ADDR(c,client),x,y)){
            auto_check(c,window);status_and(c,~(u32)BBK_STA_BTN_PUSHED);if(!release_paint(c,window,style))return 0;
        }
        native_gui_SetInstantPaint(0);return 0;
    }
    case BBK_MSG_LBUTTONDBLCLK:if(type==BBK_STY_BTN_RADIOBUTTON || type==BBK_STY_BTN_OWNERDRAW)notify(c,window,BBK_SIG_BTN_DOUBLECLICKED);break;
    case BBK_MSG_MOUSEMOVE:{
        if(native_gui_GetCapture()!=window)break;
        native_gui_SetInstantPaint(1);int x,y;parent_point(window,lp,&x,&y);
        if(native_gui_PtInRect((void*)GUI_WINDOW_ADDR(c,client),x,y)){
            if(type==BBK_STY_BTN_OWNERDRAW)break;
            if(!(state(c)&BBK_STA_BTN_PUSHED)){status_or(c,BBK_STA_BTN_PUSHED);render_pressed(c,window,style);}
        }else if(state(c)&BBK_STA_BTN_PUSHED){
            status_and(c,~(u32)BBK_STA_BTN_PUSHED);u32 dc=(u32)native_gui_GetClientDC(window);ButtonRects r;calc(window,style,&r);
            if(type==BBK_STY_BTN_OWNERDRAW){focus(c,dc,style,&r);status_and(c,~(u32)BBK_STA_BTN_FOCUS);native_gui_ReleaseDC((void*)dc);break;}
            normal_frame(c,dc,style,&r);content(c,dc,style,&r);focus(c,dc,style,&r);native_gui_ReleaseDC((void*)dc);
        }
        native_gui_SetInstantPaint(0);break;
    }
    case BBK_MSG_PAINT:{
        if((state(c)&BBK_STA_BTN_FOCUS)&&type==BBK_STY_BTN_OWNERDRAW)break;
        u32 dc=(u32)native_gui_BeginPaint(window);ButtonRects r;calc(window,style,&r);
        if(state(c)&BBK_STA_BTN_PUSHED)pressed(c,dc,style,&r);else normal_frame(c,dc,style,&r);
        content(c,dc,style,&r);if(state(c)&BBK_STA_BTN_FOCUS)focus(c,dc,style,&r);native_gui_EndPaint(window,(void*)dc);break;
    }
    }
    return (unsigned)native_gui_DefaultControlProc(window,message,wp,lp);
}
