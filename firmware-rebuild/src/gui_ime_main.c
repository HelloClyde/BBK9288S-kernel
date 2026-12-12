/* SPDX-License-Identifier: Apache-2.0 - actual IME main-window state machine.
 * Ordinary C recovery WIP. Draw, mouse hook, post queue, selector and application
 * receiver are real consumers; no test fixture supplies their return values. */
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
unsigned native_runtime_memset(unsigned,unsigned,unsigned);
unsigned native_runtime_strlen(unsigned);
unsigned native_runtime_strcpy(unsigned,unsigned);
unsigned native_gui_SetWindowBkColor(unsigned,unsigned);
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define MW(a) (*(volatile unsigned*)(a))
#define MI(a) (*(volatile int*)(a))
#define MB(a) (*(volatile unsigned char*)(a))
#define MH(a) (*(volatile unsigned short*)(a))

static int is_handwriting(void){return MW(0x22a4264u)==64||MW(0x22a4264u)==128;}
static void invalidate(int window){native_gui_InvalidateRect((unsigned)window,0,1);}
static void post_owner(int message,unsigned word,unsigned longword)
{native_gui_PostMessage((int)MW(0x22a4218u),message,word,longword);}
static void key_pair(unsigned key,unsigned extra)
{post_owner(0x10,key,extra);post_owner(0x12,key,extra);}
static unsigned main_mode_number(unsigned mode)
{
    if(!mode)return 0;
    for(unsigned i=0;i<=8;++i)if(MW(0x21cd6e0u+i*4u)==mode)return i+1;
    return 0; /* original invalid-mode miss left a saved register undefined */
}
static void setup_main_handwriting(unsigned mode)
{
    MB(0x23800bcu)=1;MW(0x22a4284u)=mode==64?0:1;
    native_pen_SetWord5fb8(mode==64?0:1);
    if(mode==64)native_pen_AppendFourWords((int)MW(0x21cd5d4u),(int)MW(0x21cd5d8u),
                                        (int)MW(0x21cd5dcu),(int)MW(0x21cd5e0u));
    unsigned choice=MB(0x22a4210u),available=MW(0x22a420cu);
    if(!choice)MB(0x22a4211u)=(unsigned char)available;
    else if(choice==1&&(available&2u))MB(0x22a4211u)=2;
    else if(choice==2&&(available&4u))MB(0x22a4211u)=4;
    native_pen_SetWord5fc0((int)MW(0x23806f0u+MB(0x22a4211u)*4u));
    MH(0x22a4238u)=0;MB(0x22a426du)=0;
}
static void main_create(int window)
{
    MW(0x22a4288u)=0;MB(0x22a4212u)=1;MW(0x22a4284u)=0;MW(0x22a4214u)=1;
    MB(0x2380740u)=0;MB(0x22a426eu)=0;MH(0x22a4270u)=0;MB(0x22a4272u)=0;
    MB(0x22a4273u)=0;MB(0x22a4274u)=1;MB(0x22a4275u)=0;MW(0x22a427cu)=0;
    MB(0x22a4208u)=0;MB(0x22a4280u)=1;MW(0x2380738u)=0;MB(0x2380741u)=0;MB(0x22a4282u)=0;
    native_runtime_memset(0x22a425cu,0,7);native_runtime_memset(0x22a4250u,0,12);
    native_runtime_memset(0x22a4220u,0,20);native_runtime_memset(0x22a4238u,0,22);
    MW(0x22a4218u)=(unsigned)native_gui_GetHosting(window);
    native_gui_ime_ResetCharacterPage();
    MW(0x22a4288u)=(unsigned)native_gui_messagebox_RegisterMouseHook(window,native_gui_ime_MouseHook);
    if(is_handwriting())setup_main_handwriting(MW(0x22a4264u));
    MW(0x2380738u)=native_gui_ime_CreateSelector(window);
    if(MW(0x2380738u)==~0u){
        MW(0x2380738u)=0;native_gui_SendMessage(window,0x66,0,0);return;
    }
    unsigned number=main_mode_number(MW(0x22a4264u));
    if(MW(0x2380668u))native_gui_SendMessage((int)MW(0x2380668u),0x7f7,number,MW(0x22a4264u));
    native_gui_SetWindowBkColor((unsigned)window,native_gui_GetSysPixelIndex(15));
}
static void paint_main(int window)
{
    volatile DC *context=native_gui_BeginPaint((unsigned)window);int dc=(int)context;
    unsigned mode=MW(0x22a4264u);
    if(mode==8||mode==2||mode==4){
        unsigned text=mode==8?0x22a4250u:0x22a425cu;
        native_gui_FillBox((unsigned)dc,16,0,128,16);
        unsigned x=(160u-native_runtime_strlen(text)*6u)>>1;
        native_gui_TextOutLen(dc,(int)x,0,(const signed char*)text,-1);
    }
    mode=MW(0x22a4264u);
    if(mode==2||mode==4||mode==8){
        native_gui_MoveTo(dc,16,0);native_gui_LineTo(dc,145,0);
        native_gui_MoveTo(dc,16,15);native_gui_LineTo(dc,144,15);
        native_gui_FillBox((unsigned)dc,0,16,160,16);
        native_gui_TextOutLen(dc,0,16,(const signed char*)0x22a4238u,-1);
    }
    native_gui_ime_DrawKeyboard(dc);MB(0x22a4274u)=0;
    native_gui_ime_PaintPage((unsigned)window);
    mode=MW(0x22a4264u);
    if(mode==64){
        unsigned bytes=native_runtime_strlen(0x22a4238u);if(bytes>18)bytes=18;
        for(unsigned i=0;i<bytes;i+=2){
            unsigned short text[2]={MH(0x22a4238u+i),0};
            int x=MI(0x21cd5a4u)+(int)((i%6u)/2u)*18+1;
            int y=MI(0x21cd5a8u)+(int)(i/6u)*18+1;
            native_gui_TextOutLen(dc,x,y,(const signed char*)text,-1);
        }
    }else if(mode==128){
        int x=MI(0x21cd574u),y=MI(0x21cd578u);
        native_gui_FillBox((unsigned)dc,x,y,MI(0x21cd57cu)-x+1,MI(0x21cd580u)-y+1);
        native_gui_TextOutLen(dc,x,y,(const signed char*)0x22a4238u,-1);
    }
    native_gui_EndPaint((unsigned)window,context);
}
static void select_character(int window,unsigned *wparam)
{
    if(is_handwriting())*wparam=MH(0x22a4270u);
    else{*wparam=MH(0x22a4238u+(MH(0x22a41e0u)>>4)*2u);if(*wparam)MH(0x22a4270u)=(unsigned short)*wparam;}
    if(!*wparam)return;
    post_owner(0x11,*wparam,0);
    native_runtime_memset(0x22a425cu,0,7);native_runtime_memset(0x22a4250u,0,12);
    MB(0x2380740u)=0;MB(0x22a426eu)=0;
    /* The native performs this volatile read even immediately after writing
     * zero. Preserve its ordering rather than inventing a related-word mode. */
    if(MB(0x22a426eu)==1){native_gui_ime_ResetCharacterPage();return;}
    if(is_handwriting()&&MB(0x22a4212u)!=1){invalidate(window);return;}
    MB(0x22a426eu)=1;native_gui_ime_UpdateCharacterPage();invalidate(window);
}
static int handwriting_selection(unsigned key,int window)
{
    if(key==255){
        unsigned code=MH(0x22a4270u),lo=code&255u,hi=code>>8;
        int ordinary=0;
        if(hi==32){MH(0x22a4270u)=(unsigned short)lo;ordinary=1;}
        else if((unsigned)(lo-161u)<=8u&&hi>160&&hi<=254)ordinary=1;
        else if((unsigned)(lo-168u)<=1u&&hi>63&&hi<=160)ordinary=1;
        if(ordinary){
            if(!MW(0x22a4214u)){MW(0x22a4214u)=1;return 0;}
        }else{
            if(MB(0x22a4212u))return 0;
            MB(0x22a4212u)=1;if(!MW(0x22a4214u))return 0;
        }
        key_pair(14,255);return 0;
    }
    if(key==254)return 1;
    if(MB(0x22a4212u)==1&&(key==0||key==7)){
        MB(0x22a4275u)=(unsigned char)(key==0?1:2);
        native_gui_ime_UpdateCharacterPage();invalidate(window);return 1;
    }
    if((unsigned char)(key-1u)<=2u){
        unsigned choice=(unsigned char)(key-1u),available=MW(0x22a420cu);
        if(!choice){MB(0x22a4210u)=0;MB(0x22a4211u)=(unsigned char)available;}
        else if(choice==1&&(available&2u)){MB(0x22a4210u)=1;MB(0x22a4211u)=2;}
        else if(choice==2&&(available&4u)){MB(0x22a4210u)=2;MB(0x22a4211u)=4;}
        native_pen_SetWord5fc0((int)MW(0x23806f0u+MB(0x22a4211u)*4u));return 1;
    }
    if(key==32){MW(0x22a4214u)=0;post_owner(0x11,key,0);return 1;}
    if(key==14||key==28){if(key==14)MW(0x22a4214u)=0;key_pair(key,0);return 1;}
    return 1;
}
static void release_key(int window,unsigned *wparam)
{
    unsigned key=native_gui_ime_TranslatePoint(MH(0x22a41e0u),MH(0x22a41e2u));
    native_gui_ime_PaintKey((unsigned)window,MH(0x22a41e0u),MH(0x22a41e2u),1);
    if(is_handwriting()&&handwriting_selection(key,window))return;
    if(key==251)return;
    unsigned pending=MB(0x22a4272u),mode=MW(0x22a4264u);
    if(pending==14||pending==28){key_pair(pending,0);return;}
    if(mode==1&&pending==58){
        MB(0x22a4280u)=(unsigned char)!MB(0x22a4280u);MB(0x22a4274u)=1;invalidate(window);return;
    }
    if(mode==32){
        if(key==35){MB(0x22a4273u)=(unsigned char)!MB(0x22a4273u);MB(0x22a4274u)=1;invalidate(window);return;}
        if(!MB(0x22a4273u)){
            if((unsigned)(key-32u)<=2u){key_pair(14,0);return;}
            *wparam=*(unsigned char*)native_gui_ime_ReadCharacterTable(222876u+key);
        }else{
            if(key==34){key_pair(14,0);return;}
            native_gui_ime_ReadCharacterTable(222908u+key*2u);*wparam=MH(0x22a4220u);
        }
        post_owner(0x11,*wparam,0);return;
    }
    if(mode==16||mode==1){post_owner(0x11,pending,0);return;}
    if(key==255){select_character(window,wparam);return;}
    if(mode==8){
        if(key==5){post_owner(0x11,32,0);return;}
        if(key==7){key_pair(28,0);return;}
        if(key==6){key_pair(14,0);return;}
    }
    if(pending==32){post_owner(0x11,pending,0);return;}
    if(pending==58)return;
    MB(0x22a426eu)=0;
    if(key==254&&!MB(0x2380740u)){native_gui_ime_ResetCharacterPage();invalidate(window);return;}
    if(key==252)MB(0x22a4275u)=1;else if(key==253)MB(0x22a4275u)=2;
    native_gui_ime_UpdateCharacterPage();invalidate(window);
}

FN(native_gui_ime_MainProc)
int native_gui_ime_MainProc(int window,int message,unsigned wparam,unsigned lparam)
{
    switch(message){
    case 0x61:native_gui_SendMessage(0,0x151,(unsigned)window,0);break;
    case 0x60:main_create(window);break;
    case 0xb1:paint_main(window);break;
    case 0xb0:return 0;
    case 0x10:case 0x12:
        if(wparam==28||wparam==109||wparam==104||wparam==108||wparam==103||wparam==105||wparam==106||wparam==1){
            unsigned target=MB(0x2380741u)&&MW(0x2380738u)?MW(0x2380738u):MW(0x22a4218u);
            native_gui_PostMessage((int)target,message,wparam,0);
        }
        break;
    case 0x32:
        if(MW(0x2380738u)&&MB(0x2380741u)){
            native_gui_ShowWindow(MW(0x2380738u),0);MB(0x22a4274u)=1;MB(0x2380741u)=0;invalidate(window);
        }
        break;
    case 0x842:{
        native_runtime_strcpy(0x22a4238u,lparam);MB(0x22a4212u)=0;MB(0x22a426du)=0;MB(0x22a426cu)=0;
        unsigned code=MH(0x22a4238u);
        if(code){
            if((code&65280u)==8192)code&=255u;
            post_owner(0x11,(unsigned short)code,0);if(!MW(0x22a4214u))MW(0x22a4214u)=1;
        }
        invalidate(window);break;
    }
    case 1:
        MB(0x22a4208u)=1;MH(0x22a41e0u)=(unsigned short)lparam;MH(0x22a41e2u)=(unsigned short)(lparam>>16);
        native_gui_ime_PaintKey((unsigned)window,MH(0x22a41e0u),MH(0x22a41e2u),0);
        native_gui_SetCapture((unsigned)window);break;
    case 2:
        if(MB(0x22a4208u)){
            MB(0x22a4208u)=0;native_gui_ReleaseCapture();
            MH(0x22a41e4u)=(unsigned short)lparam;MH(0x22a41e6u)=(unsigned short)(lparam>>16);
            if(native_gui_ime_AdjustY(0x22a41e4u,(unsigned short*)0x22a41e6u)==-1){
                native_gui_ime_PaintKey((unsigned)window,MH(0x22a41e0u),MH(0x22a41e2u),2);break;
            }
            MB(0x22a4272u)=0;release_key(window,&wparam);
        }
        break;
    case 0x7f9:
        if(MW(0x2380738u))native_gui_ShowWindow(MW(0x2380738u),0x100);break;
    case 0x7f7:
        if(lparam==2||lparam==4||lparam==8)MW(0x3fd8u)=lparam;
        if(MW(0x2380668u))native_gui_SendMessage((int)MW(0x2380668u),message,wparam,lparam);
        if(MW(0x22a4218u))native_gui_SendMessage((int)MW(0x22a4218u),message,wparam,lparam);
        break;
    case 0x66:
        native_gui_ReleaseCapture();
        if(MW(0x2380668u))native_gui_SendMessage((int)MW(0x2380668u),0x7f7,0,0);
        if(MW(0x22a4218u))post_owner(0x7f7,0,0);
        if(MW(0x2380738u))native_gui_SendMessage((int)MW(0x2380738u),0x66,0,0);
        if(is_handwriting())MB(0x23800bcu)=0;
        if(MW(0x22a4288u)){native_gui_messagebox_UnregisterHook(MW(0x22a4288u));MW(0x22a4288u)=0;}
        native_gui_SendMessage(0,0x152,(unsigned)window,0);
        native_gui_ThrowAwayMessages((unsigned)window);native_gui_DestroyMainWindow((unsigned)window);
        native_gui_MainWindowCleanup((unsigned)window);MW(0x238073cu)=0;MW(0x22931e8u)=0;return 0;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
