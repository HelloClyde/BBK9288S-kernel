/* Genuine SDK application input. Ordinary queue posts only; no provider,
 * CPU, active frame, output or ROM replacement. */
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U *)0x270b000u;
int native_dictionary_SelectSource(int,unsigned);
int native_dictionary_SourceSelectorProc(int,int,U,U);
int native_gui_help_Proc(int,int,U,U);
static const signed char caption[]="Selector test";
static const unsigned char short_help[]="First line\r\nSecond line\r\nThird line";
static T_GUI_RelocationTable *gui(void)
{return *(T_GUI_RelocationTable *volatile *)0x2000204u;}

__attribute__((used,noinline)) void selector_application_checkpoint(U window,U phase)
{state[16]=window;state[17]=phase;++state[18];}

static int selector_application_parent(int window,int message,U wp,U lp)
{return gui()->DefaultMainWinProc(window,message,wp,lp);}

static void selector_application_idle(T_MSG_pMsgQueue queue,T_BOOL can_return)
{
    U window=(U)gui()->GetActiveWindow();
    ++state[2];state[6]=window;state[20]=(U)queue;state[21]=(U)can_return;
    if(state[2]>32){state[3]=1;selector_application_checkpoint(window,0xdead0001u);return;}
    if(!window){state[3]=2;selector_application_checkpoint(window,0xdead0002u);return;}
    U callback=*(volatile U *)(window+116u);
    if(callback==(U)native_gui_help_Proc){
        static const U keys[]={109,104,106,105,108,103,28,1};
        U phase=state[11]++;
        selector_application_checkpoint(window,0x200u+phase);
        if(phase>=sizeof(keys)/sizeof(keys[0])){state[3]=3;return;}
        gui()->PostMessage((int)window,0x10,state[0]==18?1:keys[phase],0);
    }else if(callback==(U)native_dictionary_SourceSelectorProc){
        U phase=state[1]++,scenario=state[0],key=1;
        selector_application_checkpoint(window,0x100u+phase);
        if(scenario==20 && phase==0){gui()->PostMessage((int)window,0x7fd,0,0);return;}
        if(scenario==15){gui()->PostMessage((int)window,1,0,(80u<<16)|20u);return;}
        if(scenario==16){gui()->PostMessage((int)window,0x7fe,0,0);return;}
        if(scenario==11)key=28;
        else if(scenario==12)key=105;
        else if(scenario==13)key=106;
        else if(scenario==14){
            static const U ignored[]={103,108,104,109,1};
            if(phase>=sizeof(ignored)/sizeof(ignored[0])){state[3]=4;return;}
            key=ignored[phase];
        }
        gui()->PostMessage((int)window,0x10,key,0);
    }else{
        state[3]=5;selector_application_checkpoint(window,0xdead0003u);
    }
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&selector_application_idle),T_MSG_IdleHandler),"actual SDK idle callback");
_Static_assert(__builtin_types_compatible_p(__typeof__(&selector_application_parent),T_GUI_WndProc),"actual SDK parent callback");
_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,EmptyMessages)==0x5c,"actual EmptyMessages slot5c");
_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,Help)==0x5bc,"actual Help slot5bc");

__attribute__((used,noinline)) unsigned selector_application_API(void)
{return (U)gui();}

__attribute__((used,noinline)) int selector_application_run(U scenario)
{
    T_GUI_MainWinCreate info;
    info.dwStyle=0x08000000u;info.dwExStyle=0;info.spCaption=caption;
    info.hMenu=0;info.hIcon=0;info.hHosting=0;
    info.MainWindowProc=selector_application_parent;
    info.lx=0;info.ty=0;info.rx=159;info.by=219;
    info.iBkColor=(int)gui()->GetSysPixelIndex(15);info.dwAddData=0;
    int parent=gui()->CreateMainWindow(&info);
    state[0]=scenario;state[4]=(U)parent;
    /* Do not enter the factory's unproved bad-handle path. */
    if(parent==-1 || parent==0){state[3]=6;return -1;}
    *(volatile U *)0x2387b20u=(U)parent;
    T_MSG_pMsgQueue queue=(T_MSG_pMsgQueue)0x2293138u;
    state[5]=(U)queue->OnIdle;queue->OnIdle=selector_application_idle;
    int result=0;
    if(scenario==21 || scenario==22){
        gui()->PostMessage(parent,0x900,0x1234,0x5678);
        gui()->SendNotifyMessage(parent,0x901,0x2468,0x1357);
        state[22]=gui()->SetTimer(parent,7,100);
        selector_application_checkpoint((U)parent,0x300);
        state[13]=gui()->EmptyMessages(scenario==21?parent:0);
        selector_application_checkpoint((U)parent,0x301);
        (void)gui()->KillTimer(parent,7);
    }else if(scenario>=17 && scenario<=19){
        unsigned char *text=scenario==17?0:scenario==18?(unsigned char *)short_help:(unsigned char *)0x2205a98u;
        gui()->Help(parent,text);
        selector_application_checkpoint((U)parent,0x400);
    }else{
        U index=scenario<11?scenario:scenario==14?1:scenario==15?2:scenario==16?3:scenario==20?4:0;
        *(volatile unsigned char *)0x22e9520u=(unsigned char)index;
        *(const unsigned char *volatile *)0x22f5c78u=(const unsigned char *)0x2205a98u;
        result=native_dictionary_SelectSource(parent,scenario<11?(scenario&1):scenario==11||scenario==12||scenario==13||scenario==15||scenario==20);
        state[7]=(U)result;
        T_GUI_Msg message;
        state[23]=(U)gui()->GetMessage(&message,parent);
        state[8]=(U)message.message;state[9]=(U)message.wParam;state[10]=(U)message.lParam;
        selector_application_checkpoint((U)parent,0x500);
    }
    queue->OnIdle=(T_MSG_IdleHandler)state[5];
    gui()->DestroyMainWindow(parent);gui()->MainWindowCleanup(parent);
    ++state[19];return result;
}
