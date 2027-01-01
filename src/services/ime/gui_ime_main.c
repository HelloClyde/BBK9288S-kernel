/* SPDX-License-Identifier: Apache-2.0 - actual IME main-window state machine.
 * Ordinary C recovery WIP. Draw, mouse hook, post queue, selector and application
 * receiver are real consumers; no test fixture supplies their return values. */
#include "native_gui_message_calls.h"
#include "native_shell_windows.h"
#include "native_retained_ram.h"
#include "native_ime_state_ram.h"
#include "native_boot_io.h"
#include "native_ime_input.h"
#include "native_gui_ime.h"
#include "basic_controls_abi.h"
#include "native_gui_lifecycle.h"
#include "native_gui_focus.h"
#include "native_gui_frames.h"
#include "native_gui_fillbox.h"
#include "native_gui_text_font.h"
#include "native_gui_messagebox.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
#include "native_runtime_bytes.h"
unsigned native_gui_SetWindowBkColor(unsigned,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define MW(a) (*(volatile unsigned*)(a))
#define MI(a) (*(volatile int*)(a))
#define MB(a) (*(volatile unsigned char*)(a))
#define MH(a) (*(volatile unsigned short*)(a))

static int is_handwriting(void){return MW(IME_MODE_ADDR(mode))==BIM_IME_SHOUXIE||MW(IME_MODE_ADDR(mode))==BIM_IME_QPSHOUXIE;}
static void invalidate(int window){native_gui_InvalidateRect((unsigned)window,0,1);}
static void post_owner(int message,unsigned word,unsigned longword)
{native_gui_PostMessage((int)MW(IME_RECOGNITION_ADDR(owner)),message,word,longword);}
static void key_pair(unsigned key,unsigned extra)
{post_owner(BIM_MSG_KEYDOWN,key,extra);post_owner(BKI_MSG_KEYUP,key,extra);}
static unsigned main_mode_number(unsigned mode)
{
    if(!mode)return 0;
    for(unsigned i=0;i<IME_MODE_COUNT;++i)if(MW(IME_KEY(mode_masks)+i*4u)==mode)return i+1;
    return 0; /* original invalid-mode miss left a saved register undefined */
}
static void setup_main_handwriting(unsigned mode)
{
    MB(BBK_IO_POINTER_SAMPLING_MODE)=1;MW(IME_WINDOW_ADDR(area))=mode==BIM_IME_SHOUXIE?0:1;
    native_pen_SetWord5fb8(mode==BIM_IME_SHOUXIE?0:1);
    if(mode==BIM_IME_SHOUXIE)native_pen_AppendFourWords((int)MW(IME_KEY(key_areas[6].left)),(int)MW(IME_KEY(key_areas[6].top)),
                                        (int)MW(IME_KEY(key_areas[6].right)),(int)MW(IME_KEY(key_areas[6].bottom)));
    unsigned choice=MB(IME_RECOGNITION_ADDR(choice)),available=MW(IME_RECOGNITION_ADDR(available));
    if(!choice)MB(IME_RECOGNITION_ADDR(mask))=(unsigned char)available;
    else if(choice==1&&(available&2u))MB(IME_RECOGNITION_ADDR(mask))=2;
    else if(choice==2&&(available&4u))MB(IME_RECOGNITION_ADDR(mask))=4;
    native_pen_SetWord5fc0((int)MW(IME_BOOT_ADDR(pen_masks)+MB(IME_RECOGNITION_ADDR(mask))*4u));
    MH(IME_CANDIDATES_ADDR)=0;MB(IME_MODE_ADDR(count))=0;
}
static void main_create(int window)
{
    MW(IME_WINDOW_ADDR(mouse_hook))=0;MB(IME_RECOGNITION_ADDR(accept_key))=1;MW(IME_WINDOW_ADDR(area))=0;MW(IME_RECOGNITION_ADDR(key_gate))=1;
    MB(IME_BOOT_ADDR(length))=0;MB(IME_MODE_ADDR(alternate))=0;MH(IME_MODE_ADDR(selection))=0;MB(IME_MODE_ADDR(code))=0;
    MB(IME_MODE_ADDR(layout))=0;MB(IME_PAINT_ADDR(redraw))=1;MB(IME_PAINT_ADDR(action))=0;MW(IME_WINDOW_ADDR(construction))=0;
    MB(IME_CAPTURE_ADDR)=0;MB(IME_WINDOW_ADDR(lowercase))=1;MW(IME_BOOT_ADDR(selector))=0;MB(IME_BOOT_ADDR(selector_visible))=0;MB(IME_WINDOW_ADDR(selector_pending))=0;
    native_runtime_memset(IME_CODE_ADDR,0,sizeof(native_ime_code));native_runtime_memset(IME_STROKES_ADDR,0,sizeof(native_ime_strokes));
    native_runtime_memset(IME_RECOGNITION_ADDR(characters),0,20);native_runtime_memset(IME_CANDIDATES_ADDR,0,sizeof(native_ime_candidates));
    MW(IME_RECOGNITION_ADDR(owner))=(unsigned)native_gui_GetHosting(window);
    native_gui_ime_ResetCharacterPage();
    MW(IME_WINDOW_ADDR(mouse_hook))=(unsigned)native_gui_messagebox_RegisterMouseHook(window,native_gui_ime_MouseHook);
    if(is_handwriting())setup_main_handwriting(MW(IME_MODE_ADDR(mode)));
    MW(IME_BOOT_ADDR(selector))=native_gui_ime_CreateSelector(window);
    if(MW(IME_BOOT_ADDR(selector))==~0u){
        MW(IME_BOOT_ADDR(selector))=0;native_gui_SendMessage(window,BIM_MSG_CLOSE,0,0);return;
    }
    unsigned number=main_mode_number(MW(IME_MODE_ADDR(mode)));
    if(BBK_STATUS_WINDOW)native_gui_SendMessage((int)BBK_STATUS_WINDOW,BIM_MSG_IMECHANGE,number,MW(IME_MODE_ADDR(mode)));
    native_gui_SetWindowBkColor((unsigned)window,native_gui_GetSysPixelIndex(15));
}
static void paint_main(int window)
{
    volatile DC *context=native_gui_BeginPaint((unsigned)window);int dc=(int)context;
    unsigned mode=MW(IME_MODE_ADDR(mode));
    if(mode==BIM_IME_BIHUA||mode==BIM_IME_PINYIN||mode==BIM_IME_WUBI){
        unsigned text=mode==BIM_IME_BIHUA?IME_STROKES_ADDR:IME_CODE_ADDR;
        native_gui_FillBox((unsigned)dc,16,0,128,16);
        unsigned x=(160u-native_runtime_strlen(text)*6u)>>1;
        native_gui_TextOutLen(dc,(int)x,0,(const signed char*)text,-1);
    }
    mode=MW(IME_MODE_ADDR(mode));
    if(mode==BIM_IME_PINYIN||mode==BIM_IME_WUBI||mode==BIM_IME_BIHUA){
        native_gui_MoveTo(dc,16,0);native_gui_LineTo(dc,145,0);
        native_gui_MoveTo(dc,16,15);native_gui_LineTo(dc,144,15);
        native_gui_FillBox((unsigned)dc,0,16,160,16);
        native_gui_TextOutLen(dc,0,16,(const signed char*)IME_CANDIDATES_ADDR,-1);
    }
    native_gui_ime_DrawKeyboard(dc);MB(IME_PAINT_ADDR(redraw))=0;
    native_gui_ime_PaintPage((unsigned)window);
    mode=MW(IME_MODE_ADDR(mode));
    if(mode==BIM_IME_SHOUXIE){
        unsigned bytes=native_runtime_strlen(IME_CANDIDATES_ADDR);if(bytes>18)bytes=18;
        for(unsigned i=0;i<bytes;i+=2){
            unsigned short text[2]={MH(IME_CANDIDATES_ADDR+i),0};
            int x=MI(IME_KEY(key_areas[3].left))+(int)((i%6u)/2u)*18+1;
            int y=MI(IME_KEY(key_areas[3].top))+(int)(i/6u)*18+1;
            native_gui_TextOutLen(dc,x,y,(const signed char*)text,-1);
        }
    }else if(mode==BIM_IME_QPSHOUXIE){
        int x=MI(IME_KEY(key_areas[0].left)),y=MI(IME_KEY(key_areas[0].top));
        native_gui_FillBox((unsigned)dc,x,y,MI(IME_KEY(key_areas[0].right))-x+1,MI(IME_KEY(key_areas[0].bottom))-y+1);
        native_gui_TextOutLen(dc,x,y,(const signed char*)IME_CANDIDATES_ADDR,-1);
    }
    native_gui_EndPaint((unsigned)window,context);
}
static void select_character(int window,unsigned *wparam)
{
    if(is_handwriting())*wparam=MH(IME_MODE_ADDR(selection));
    else{*wparam=MH(IME_CANDIDATES_ADDR+(MH(IME_SELECTOR_ADDR(key_x))>>4)*2u);if(*wparam)MH(IME_MODE_ADDR(selection))=(unsigned short)*wparam;}
    if(!*wparam)return;
    post_owner(BKI_MSG_CHAR,*wparam,0);
    native_runtime_memset(IME_CODE_ADDR,0,sizeof(native_ime_code));native_runtime_memset(IME_STROKES_ADDR,0,sizeof(native_ime_strokes));
    MB(IME_BOOT_ADDR(length))=0;MB(IME_MODE_ADDR(alternate))=0;
    /* The native performs this volatile read even immediately after writing
     * zero. Preserve its ordering rather than inventing a related-word mode. */
    if(MB(IME_MODE_ADDR(alternate))==1){native_gui_ime_ResetCharacterPage();return;}
    if(is_handwriting()&&MB(IME_RECOGNITION_ADDR(accept_key))!=1){invalidate(window);return;}
    MB(IME_MODE_ADDR(alternate))=1;native_gui_ime_UpdateCharacterPage();invalidate(window);
}
static int handwriting_selection(unsigned key,int window)
{
    if(key==255){
        unsigned code=MH(IME_MODE_ADDR(selection)),lo=code&255u,hi=code>>8;
        int ordinary=0;
        if(hi==32){MH(IME_MODE_ADDR(selection))=(unsigned short)lo;ordinary=1;}
        else if((unsigned)(lo-161u)<=8u&&hi>160&&hi<=254)ordinary=1;
        else if((unsigned)(lo-168u)<=1u&&hi>63&&hi<=160)ordinary=1;
        if(ordinary){
            if(!MW(IME_RECOGNITION_ADDR(key_gate))){MW(IME_RECOGNITION_ADDR(key_gate))=1;return 0;}
        }else{
            if(MB(IME_RECOGNITION_ADDR(accept_key)))return 0;
            MB(IME_RECOGNITION_ADDR(accept_key))=1;if(!MW(IME_RECOGNITION_ADDR(key_gate)))return 0;
        }
        key_pair(14,255);return 0;
    }
    if(key==254)return 1;
    if(MB(IME_RECOGNITION_ADDR(accept_key))==1&&(key==0||key==7)){
        MB(IME_PAINT_ADDR(action))=(unsigned char)(key==0?1:2);
        native_gui_ime_UpdateCharacterPage();invalidate(window);return 1;
    }
    if((unsigned char)(key-1u)<=2u){
        unsigned choice=(unsigned char)(key-1u),available=MW(IME_RECOGNITION_ADDR(available));
        if(!choice){MB(IME_RECOGNITION_ADDR(choice))=0;MB(IME_RECOGNITION_ADDR(mask))=(unsigned char)available;}
        else if(choice==1&&(available&2u)){MB(IME_RECOGNITION_ADDR(choice))=1;MB(IME_RECOGNITION_ADDR(mask))=2;}
        else if(choice==2&&(available&4u)){MB(IME_RECOGNITION_ADDR(choice))=2;MB(IME_RECOGNITION_ADDR(mask))=4;}
        native_pen_SetWord5fc0((int)MW(IME_BOOT_ADDR(pen_masks)+MB(IME_RECOGNITION_ADDR(mask))*4u));return 1;
    }
    if(key==32){MW(IME_RECOGNITION_ADDR(key_gate))=0;post_owner(BKI_MSG_CHAR,key,0);return 1;}
    if(key==14||key==28){if(key==14)MW(IME_RECOGNITION_ADDR(key_gate))=0;key_pair(key,0);return 1;}
    return 1;
}
static void release_key(int window,unsigned *wparam)
{
    unsigned key=native_gui_ime_TranslatePoint(MH(IME_SELECTOR_ADDR(key_x)),MH(IME_SELECTOR_ADDR(key_y)));
    native_gui_ime_PaintKey((unsigned)window,MH(IME_SELECTOR_ADDR(key_x)),MH(IME_SELECTOR_ADDR(key_y)),1);
    if(is_handwriting()&&handwriting_selection(key,window))return;
    if(key==251)return;
    unsigned pending=MB(IME_MODE_ADDR(code)),mode=MW(IME_MODE_ADDR(mode));
    if(pending==14||pending==28){key_pair(pending,0);return;}
    if(mode==BIM_IME_ENGLISH&&pending==58){
        MB(IME_WINDOW_ADDR(lowercase))=(unsigned char)!MB(IME_WINDOW_ADDR(lowercase));MB(IME_PAINT_ADDR(redraw))=1;invalidate(window);return;
    }
    if(mode==BIM_IME_FUHAO){
        if(key==35){MB(IME_MODE_ADDR(layout))=(unsigned char)!MB(IME_MODE_ADDR(layout));MB(IME_PAINT_ADDR(redraw))=1;invalidate(window);return;}
        if(!MB(IME_MODE_ADDR(layout))){
            if((unsigned)(key-32u)<=2u){key_pair(14,0);return;}
            *wparam=*(unsigned char*)native_gui_ime_ReadCharacterTable(IME_OFFSET(punctuation)+key);
        }else{
            if(key==34){key_pair(14,0);return;}
            native_gui_ime_ReadCharacterTable(IME_OFFSET(paired_punctuation)+key*2u);*wparam=MH(IME_RECOGNITION_ADDR(characters));
        }
        post_owner(BKI_MSG_CHAR,*wparam,0);return;
    }
    if(mode==BIM_IME_SHUZI||mode==BIM_IME_ENGLISH){post_owner(BKI_MSG_CHAR,pending,0);return;}
    if(key==255){select_character(window,wparam);return;}
    if(mode==BIM_IME_BIHUA){
        if(key==5){post_owner(BKI_MSG_CHAR,32,0);return;}
        if(key==7){key_pair(28,0);return;}
        if(key==6){key_pair(14,0);return;}
    }
    if(pending==32){post_owner(BKI_MSG_CHAR,pending,0);return;}
    if(pending==58)return;
    MB(IME_MODE_ADDR(alternate))=0;
    if(key==254&&!MB(IME_BOOT_ADDR(length))){native_gui_ime_ResetCharacterPage();invalidate(window);return;}
    if(key==252)MB(IME_PAINT_ADDR(action))=1;else if(key==253)MB(IME_PAINT_ADDR(action))=2;
    native_gui_ime_UpdateCharacterPage();invalidate(window);
}

FN(native_gui_ime_MainProc)
int native_gui_ime_MainProc(int window,int message,unsigned wparam,unsigned lparam)
{
    switch(message){
    case BKI_MSG_NCCREATE:native_gui_SendMessage(0,BKI_MSG_IME_REGISTER,(unsigned)window,0);break;
    case BIM_MSG_CREATE:main_create(window);break;
    case BIM_MSG_PAINT:paint_main(window);break;
    case BKI_MSG_ERASEBKGND:return 0;
    case BIM_MSG_KEYDOWN:case BKI_MSG_KEYUP:
        if(wparam==BKI_SCANCODE_ENTER||wparam==BKI_SCANCODE_PAGEDOWN||wparam==BKI_SCANCODE_PAGEUP||
           wparam==BKI_SCANCODE_CURSORBLOCKDOWN||wparam==BKI_SCANCODE_CURSORBLOCKUP||
           wparam==BKI_SCANCODE_CURSORBLOCKLEFT||wparam==BKI_SCANCODE_CURSORBLOCKRIGHT||
           wparam==BIM_SCANCODE_ESCAPE){
            unsigned target=MB(IME_BOOT_ADDR(selector_visible))&&MW(IME_BOOT_ADDR(selector))?MW(IME_BOOT_ADDR(selector)):MW(IME_RECOGNITION_ADDR(owner));
            native_gui_PostMessage((int)target,message,wparam,0);
        }
        break;
    case BKI_MSG_MOUSEACTIVE:
        if(MW(IME_BOOT_ADDR(selector))&&MB(IME_BOOT_ADDR(selector_visible))){
            native_gui_ShowWindow(MW(IME_BOOT_ADDR(selector)),BIM_SW_HIDE);MB(IME_PAINT_ADDR(redraw))=1;MB(IME_BOOT_ADDR(selector_visible))=0;invalidate(window);
        }
        break;
    case IME_PEN_RESULT_MESSAGE:{
        native_runtime_strcpy(IME_CANDIDATES_ADDR,lparam);MB(IME_RECOGNITION_ADDR(accept_key))=0;MB(IME_MODE_ADDR(count))=0;MB(IME_MODE_ADDR(page))=0;
        unsigned code=MH(IME_CANDIDATES_ADDR);
        if(code){
            if((code&65280u)==8192)code&=255u;
            post_owner(BKI_MSG_CHAR,(unsigned short)code,0);if(!MW(IME_RECOGNITION_ADDR(key_gate)))MW(IME_RECOGNITION_ADDR(key_gate))=1;
        }
        invalidate(window);break;
    }
    case BIM_MSG_LBUTTONDOWN:
        MB(IME_CAPTURE_ADDR)=1;MH(IME_SELECTOR_ADDR(key_x))=(unsigned short)lparam;MH(IME_SELECTOR_ADDR(key_y))=(unsigned short)(lparam>>16);
        native_gui_ime_PaintKey((unsigned)window,MH(IME_SELECTOR_ADDR(key_x)),MH(IME_SELECTOR_ADDR(key_y)),0);
        native_gui_SetCapture((unsigned)window);break;
    case BKI_MSG_LBUTTONUP:
        if(MB(IME_CAPTURE_ADDR)){
            MB(IME_CAPTURE_ADDR)=0;native_gui_ReleaseCapture();
            MH(IME_SELECTOR_ADDR(pointer_x))=(unsigned short)lparam;MH(IME_SELECTOR_ADDR(pointer_y))=(unsigned short)(lparam>>16);
            if(native_gui_ime_AdjustY(IME_SELECTOR_ADDR(pointer_x),(unsigned short*)IME_SELECTOR_ADDR(pointer_y))==-1){
                native_gui_ime_PaintKey((unsigned)window,MH(IME_SELECTOR_ADDR(key_x)),MH(IME_SELECTOR_ADDR(key_y)),2);break;
            }
            MB(IME_MODE_ADDR(code))=0;release_key(window,&wparam);
        }
        break;
    case BKI_MSG_IME:
        if(MW(IME_BOOT_ADDR(selector)))native_gui_ShowWindow(MW(IME_BOOT_ADDR(selector)),BIM_SW_SHOWNORMAL);break;
    case BIM_MSG_IMECHANGE:
        if(lparam==BIM_IME_PINYIN||lparam==BIM_IME_WUBI||lparam==BIM_IME_BIHUA)BBK_RETAINED.ime.mode=lparam;
        if(BBK_STATUS_WINDOW)native_gui_SendMessage((int)BBK_STATUS_WINDOW,message,wparam,lparam);
        if(MW(IME_RECOGNITION_ADDR(owner)))native_gui_SendMessage((int)MW(IME_RECOGNITION_ADDR(owner)),message,wparam,lparam);
        break;
    case BIM_MSG_CLOSE:
        native_gui_ReleaseCapture();
        if(BBK_STATUS_WINDOW)native_gui_SendMessage((int)BBK_STATUS_WINDOW,BIM_MSG_IMECHANGE,0,0);
        if(MW(IME_RECOGNITION_ADDR(owner)))post_owner(BIM_MSG_IMECHANGE,0,0);
        if(MW(IME_BOOT_ADDR(selector)))native_gui_SendMessage((int)MW(IME_BOOT_ADDR(selector)),BIM_MSG_CLOSE,0,0);
        if(is_handwriting())MB(BBK_IO_POINTER_SAMPLING_MODE)=0;
        if(MW(IME_WINDOW_ADDR(mouse_hook))){native_gui_messagebox_UnregisterHook(MW(IME_WINDOW_ADDR(mouse_hook)));MW(IME_WINDOW_ADDR(mouse_hook))=0;}
        native_gui_SendMessage(0,BKI_MSG_IME_UNREGISTER,(unsigned)window,0);
        native_gui_ThrowAwayMessages((unsigned)window);native_gui_DestroyMainWindow((unsigned)window);
        native_gui_MainWindowCleanup((unsigned)window);MW(IME_BOOT_ADDR(window))=0;BBK_PINNED_WINDOW=0;return 0;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
