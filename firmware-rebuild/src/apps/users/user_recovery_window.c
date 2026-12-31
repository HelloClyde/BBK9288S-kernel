/* SPDX-License-Identifier: Apache-2.0
 * Stock account prompts and recovery window. The two account recovery
 * providers retain their original firmware implementation and policy. */
#include "native_user_dialogs.h"
#include "rtc_driver_abi.h"
#include "native_user_provider_abi.h"

#define RECOVERY_DISPLAY RM_W(0x22f8b48u)
#define RECOVERY_INPUT RM_W(0x22f8b4cu)
#define RECOVERY_RESULT RM_W(0x22f8b50u)
#define RECOVERY_ATTEMPTS RM_B(0x22f8b55u)
#define RECOVERY_PROMPT 0x22f8b64u
#define RECOVERY_STATE 0x22f8b58u
#define RECOVERY_PENDING RM_B(0x238f402u)

int native_user_RunDialog(int,unsigned char);
unsigned native_runtime_Random(void);
void native_runtime_SeedRandom(unsigned);

RM_FN(native_user_ResumeLogin)
int native_user_ResumeLogin(void)
{
    if(!RM_W(USER_LOGIN))return 0;
    return native_user_RunDialog(0,4)==1 ? 0 : -1;
}

RM_FN(native_user_ConfirmSwitch)
int native_user_ConfirmSwitch(int parent)
{
    if(RM_MESSAGE_BOX(parent,0x221d3ecu,0x221d138u,2)!=6)return 2;
    return native_user_RunDialog(parent,2)==2 ? 2 : 1;
}

RM_FN(native_user_ReadCalendarByte)
unsigned native_user_ReadCalendarByte(void)
{
    _Alignas(4) time_settings_rtc_time time;
    _Alignas(4) time_settings_rtc_date date;
    native_rtc_GetCurrDateTime(&time,&date);
    return (unsigned char)date.year;
}

static void recovery_refresh(unsigned len)
{
    for(unsigned i=0;i<12;++i){
        unsigned digit=native_runtime_signed_remainder(native_runtime_Random(),10);
        RM_B(RECOVERY_PROMPT+i)='0'+digit;
    }
    native_user_RecoveryProvider((unsigned char *)RECOVERY_PROMPT,
                                 (unsigned char *)RECOVERY_STATE);
    native_gui_SendMessage(RECOVERY_DISPLAY,0x134,len,RECOVERY_PROMPT);
}

static void recovery_create(int window)
{
    RECOVERY_ATTEMPTS=0;
    RM_B(0x22f8b54u)=0;
    RECOVERY_PENDING=0;
    RECOVERY_RESULT=native_gui_GetWindowAdditionalData(window);
    unsigned field=native_gui_CreateWindowEx(0x221d100u,0x221d0b4u,0x48000800u,0,
                                              106,27,45,108,24,window,0);
    RECOVERY_DISPLAY=field;
    if(!field){
        user_post_close(window,0,0);
        return;
    }
    field=native_gui_CreateWindowEx(0x221d100u,0x221d0b4u,0x48000020u,0,
                                     107,27,115,108,24,window,0);
    RECOVERY_INPUT=field;
    if(!field){
        user_post_close(window,0,0);
        return;
    }
    native_runtime_memset(RECOVERY_STATE,0,9);
    native_runtime_memset(RECOVERY_PROMPT,0,13);
    unsigned seed=native_user_ReadCalendarByte();
    RM_B(0x22f8b54u)=seed;
    native_runtime_SeedRandom((unsigned char)seed);
    recovery_refresh(12);
    native_gui_SendMessage(RECOVERY_INPUT,0xf0c5,8,0);
    native_gui_SetImeFilter(0x91);
    native_gui_SetCurIme(16);
    native_gui_OpenImeWindow(window);
    native_gui_SetFocus(RECOVERY_INPUT);
}

static void recovery_submit(int window)
{
    unsigned char input[9];
    native_runtime_memset((unsigned)input,0,sizeof input);
    native_gui_SendMessage(RECOVERY_INPUT,0x133,8,(unsigned)input);
    if(native_runtime_strcmp((unsigned)input,RECOVERY_STATE)){
        ++RECOVERY_ATTEMPTS;
        USER_NOTICE(native_gui_GetActiveWindow(),0x221d20cu);
        native_runtime_memset((unsigned)input,0,sizeof input);
        native_gui_SendMessage(RECOVERY_INPUT,0x134,0,(unsigned)input);
        if(RECOVERY_ATTEMPTS>2){
            RECOVERY_ATTEMPTS=0;
            recovery_refresh(0);
        }
        return;
    }
    if(RM_MESSAGE_BOX(window,0x221d474u,0x221d138u,2)==6){
        native_user_row row;
        int status=native_user_ApplyRecovery(&row);
        if(!status){
            char message[200];
            native_runtime_strcpy((unsigned)message,0x221d488u);
            native_runtime_strcat((unsigned)message,(unsigned)row.name);
            native_runtime_strcat((unsigned)message,0x221d490u);
            native_runtime_strcat((unsigned)message,(unsigned)row.name);
            native_runtime_strcat((unsigned)message,0x221d4b0u);
            RM_MESSAGE_BOX(window,message,0x221d138u,0);
        }else if(status==-4)USER_NOTICE(window,0x221d4d4u);
    }
    user_post_close(window,1,0);
}

RM_FN(native_user_RecoveryProc)
int native_user_RecoveryProc(int window,int msg,unsigned wp,unsigned lp)
{
    if(user_filter_key(window,msg,wp,lp,&RECOVERY_PENDING))return 0;
    if(msg==0x60)recovery_create(window);
    else if(msg==0xb1){
        volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
        RM_DRAW_BITMAP(dc,0,0,160,152,0x221ad14u);
        native_gui_EndPaint(window,dc);
        native_gui_UpdateWindow(RECOVERY_DISPLAY,1);
        native_gui_UpdateWindow(RECOVERY_INPUT,1);
    }else if(msg==0x10){
        if(wp==1)user_post_close(window,0,0);
        else if(wp==0x1c)recovery_submit(window);
    }else if(msg==0x7fd)native_gui_Help(window,(unsigned char *)0x221cf70u);
    else if(msg==0x66){
        RM_W(RECOVERY_RESULT)=wp==1 ? 1 : 2;
        native_gui_messagebox_CloseIME();
        unsigned control=RECOVERY_DISPLAY;
        if(control)native_gui_DestroyControl(control);
        control=RECOVERY_INPUT;
        if(control)native_gui_DestroyControl(control);
        native_gui_DestroyMainWindow(window);
        native_gui_PostQuitMessage(window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,msg,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_user_RecoveryProc),native_proc4),
               "factory account recovery window ABI");
