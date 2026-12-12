/* SPDX-License-Identifier: Apache-2.0
 * System-settings windows, their typed constructors and modal runners.
 * Resource addresses identify original strings/icons, never code blobs.
 */
#include "system_settings_abi.h"
#include "settings_config_abi.h"
/* C761's launcher receiver returns unsigned32. Preserve that consumer type
 * while widening the SDK U8 setting through an ordinary C conversion. */
__attribute__((used,noinline))
unsigned native_launcher_backend_return_condition(void)
{return native_settings_GetLanguage();}

FN(native_settings_MainProc)
int native_settings_MainProc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case 0x60:{
        /* ADDSTRING ignores InsPos; INSERTSTRING is the consumer of that field. */
        struct {int position;unsigned text,check,icon;} item={0,0,1,0};
        static const unsigned icons[11]={0x2211060,0x2211270,0x2211480,
            0x2211690,0x22118a0,0x2211cc0,0x2211ab0,0x2215d70,
            0x2210e50,0x2210a30,0x2210c40};
        U32(0x22f8574)=native_gui_CreateWindowEx(0x22178b8,0x22178c0,
            0x080ae201,0,0x82,0,0,(int)U32(0x23806d4),
            (int)(U32(0x23806d8)-40),window,0);
        for(unsigned i=0;i<11;i++){
            item.icon=icons[i];item.text=0x22178c4+i*12;
            native_gui_SendMessage(U32(0x22f8574),0xf180,0,(unsigned)&item);
        }
        native_gui_SendMessage(U32(0x22f8574),0xf19e,0,0);
        native_gui_SetFocus(U32(0x22f8574));
        U32(0x22f8578)=native_runtime_malloc(4);
        break;
    }
    case 0x10:
        U32(0x238f138)=1;
        break;
    case 0x12:
        if(!U32(0x238f138))return 0;
        U32(0x238f138)=0;
        if((unsigned short)wp==1)native_gui_SendMessage(window,0x66,0,0);
        break;
    case 0x120:
        if(wp>>16==7){
            U32(0x238f138)=0;
            unsigned selection=(unsigned)native_gui_SendMessage(U32(0x22f8574),0xf19f,0,0);
            if(selection==2)settings_backend_092ca();
            else{
                U32(U32(0x22f8578))=selection;
                native_settings_RunOptions(window,U32(0x22f8578));
            }
        }
        break;
    case 0x7fd:
        settings_backend_Help(window,0x22168d8);
        break;
    case 0x66:
        if(U32(0x22f8574))native_gui_DestroyControl(U32(0x22f8574));
        if(U32(0x22f8578))native_runtime_free(U32(0x22f8578));
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

FN(native_settings_BuildMain)
void native_settings_BuildMain(SettingsCreate *p)
{
    p->style=0x28000000;p->exstyle=0;p->caption=0x2217948;
    p->menu=0;p->icon=0;p->callback=native_settings_MainProc;
    p->left=0;p->top=0;p->right=(int)(U32(0x23806d4)-1);
    p->bottom=(int)(U32(0x23806d8)-21);
    p->background=native_gui_GetSysPixelIndex(15);
    p->additional=0;p->host=0;
}

FN(native_settings_RunMain)
int native_settings_RunMain(int ignored)
{
    (void)ignored;
    native_message message;SettingsCreate p;
    U32(0x2380748)=0;
    native_settings_BuildMain(&p);
    unsigned window=native_gui_CreateMainWindow(&p);
    U32(0x22a6d88)=window;
    if(window==~0u)return (int)window;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    return 0;
}

FN(native_settings_BuildOptions)
void native_settings_BuildOptions(SettingsCreate *p,unsigned host,unsigned selection)
{
    p->style=0x28000000;p->exstyle=0;p->caption=0x2217bb0;
    p->menu=0;p->icon=0;p->callback=native_settings_OptionsProc;
    p->left=0;p->top=0;p->right=(int)(U32(0x23806d4)-1);
    p->bottom=(int)(U32(0x23806d8)-21);
    p->background=native_gui_GetSysPixelIndex(15);
    p->additional=selection;p->host=host;
}

FN(native_settings_RunOptions)
unsigned native_settings_RunOptions(unsigned host,unsigned selection)
{
    native_message message;SettingsCreate p;
    native_settings_BuildOptions(&p,host,selection);
    unsigned window=native_gui_CreateMainWindow(&p);
    if(window==~0u)return window;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    return 0;
}
