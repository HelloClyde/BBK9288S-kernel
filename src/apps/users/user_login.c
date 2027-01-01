/* SPDX-License-Identifier: Apache-2.0
 * Factory login dialog and original account, role and retry handling. */
#include "native_user_dialogs.h"

#define NAME_FIELD RM_W(0x22f8accu)
#define PASS_FIELD RM_W(0x22f8ad0u)
#define FIELD RM_B(0x22f8ad4u)
#define MODE RM_B(0x22f8ad5u)
#define RETRIES RM_B(0x22f8ae0u)
#define PENDING RM_B(0x238f400u)
#define LOGIN_INPUT 0x22f8adcu

static int login_init(int window,unsigned lp)
{
    PENDING=0;
    RETRIES=2;
    MODE=lp;
    native_runtime_memset(USER_SELECTED,0,sizeof(native_user_row));
    unsigned name=native_gui_GetDlgItem(window,100);
    NAME_FIELD=name;
    if(!name)return 0;
    unsigned pass=native_gui_GetDlgItem(window,101);
    PASS_FIELD=pass;
    if(!pass)return 0;
    native_runtime_strcpy(LOGIN_INPUT,0x221d190u);
    native_user_EncodeInput((unsigned char *)LOGIN_INPUT,8);
    native_gui_SendMessage(NAME_FIELD,0xf0c5,8,0);
    native_gui_SendMessage(NAME_FIELD,0x134,8,USER_NAME);
    native_gui_SendMessage(PASS_FIELD,0xf0c5,8,0);
    native_gui_SetImeFilter(0x91);
    if(RM_B(USER_NAME)){
        native_gui_SetFocus(PASS_FIELD);
        FIELD=1;
        native_gui_SetCurIme(16);
    }else{
        native_gui_SetFocus(NAME_FIELD);
        FIELD=0;
        native_gui_SetCurIme(1);
    }
    native_gui_OpenImeWindow(window);
    return 1;
}

static void login_clear(char *name,unsigned char *pass)
{
    if(name)native_runtime_memset((unsigned)name,0,9);
    native_runtime_memset((unsigned)pass,0,9);
    if(name)native_gui_SendMessage(NAME_FIELD,0x134,8,(unsigned)name);
    native_gui_SendMessage(PASS_FIELD,0x134,8,(unsigned)pass);
    native_gui_SetFocus(NAME_FIELD);
    FIELD=0;
    native_gui_SetCurIme(1);
}

static void login_submit(int window)
{
    native_user_row row;
    char name[12];
    unsigned char pass[9];
    native_runtime_memset((unsigned)&row,0,sizeof row);
    native_runtime_memset((unsigned)pass,0,sizeof pass);
    native_gui_SendMessage(NAME_FIELD,0x133,8,(unsigned)name);
    native_gui_SendMessage(PASS_FIELD,0x133,8,(unsigned)pass);
    native_user_EncodeInput(pass,8);
    if(!native_runtime_strcmp((unsigned)pass,LOGIN_INPUT)){
        unsigned mode=MODE;
        if(mode==0 || mode==3){
            native_gui_messagebox_CloseIME();
            if(native_user_OpenRecovery()==1){
                if(!MODE){
                    RM_W(USER_LOGIN)=0;
                    native_runtime_memset(USER_LOGIN+4u,0,sizeof row);
                }
                user_post_close(window,1,0);
            }else{
                native_gui_SetImeFilter(0x91);
                native_gui_SetCurIme(16);
                native_gui_OpenImeWindow(window);
                native_runtime_memset((unsigned)pass,0,sizeof pass);
                native_gui_SendMessage(PASS_FIELD,0x134,8,(unsigned)pass);
            }
            return;
        }
    }
    if(!name[0]){
        USER_NOTICE(window,0x221d1c0u);
        login_clear(0,pass);
        return;
    }
    if(MODE==1 && !USER_ROLE && native_runtime_strcmp(USER_NAME,(unsigned)name)){
        USER_NOTICE(window,0x221d1d0u);
        login_clear(name,pass);
        return;
    }
    int status=native_user_MatchRecord(name,(const char *)pass,&row);
    if(status==-3){
        user_post_close(window,2,status);
        return;
    }
    if(status==0){
        unsigned mode=MODE;
        if(mode==0 || mode==2){
            native_runtime_memcpy(USER_LOGIN+4u,(unsigned)&row,sizeof row);
            status=native_user_WriteLogin((const resource_login_info *)USER_LOGIN);
            if(status==-3){
                user_post_close(window,2,status);
                return;
            }
        }else if(mode==1){
            native_runtime_memcpy(USER_SELECTED,(unsigned)&row,sizeof row);
        }else if(mode==3 && row.role!=1){
            USER_NOTICE(window,0x221d1e8u);
            login_clear(name,pass);
            return;
        }
        user_post_close(window,1,0);
        return;
    }
    if(!RETRIES){
        user_post_close(window,2,0);
        return;
    }
    --RETRIES;
    if(status==-6){
        native_runtime_memset((unsigned)name,0,9);
        USER_NOTICE(window,0x221d1fcu);
        native_gui_SetCurIme(1);
    }else if(status==-8){
        USER_NOTICE(window,0x221d20cu);
        native_gui_SetCurIme(16);
    }
    native_runtime_memset((unsigned)pass,0,sizeof pass);
    native_gui_SendMessage(PASS_FIELD,0x134,8,(unsigned)pass);
    if(status==-6){
        native_gui_SendMessage(NAME_FIELD,0x134,8,(unsigned)name);
        native_gui_SetFocus(NAME_FIELD);
    }else if(status==-8)native_gui_SetFocus(PASS_FIELD);
}

RM_FN(native_user_LoginProc)
int native_user_LoginProc(int window,int msg,unsigned wp,unsigned lp)
{
    if(user_filter_key(window,msg,wp,lp,&PENDING))return 0;
    if(msg==0x123){
        if(login_init(window,lp))return 1;
        user_post_close(window,0,0);
    }else if(msg==0xb1){
        volatile struct native_gui_device_context *dc=native_gui_BeginPaint(window);
        RM_DRAW_BITMAP(dc,0,0,160,152,0x2218804u);
        native_gui_EndPaint(window,dc);
        native_gui_UpdateWindow(NAME_FIELD,1);
        native_gui_UpdateWindow(PASS_FIELD,1);
    }else if(msg==0x120){
        unsigned id=(unsigned short)wp,notify=wp>>16;
        if(notify==1 && (id==100 || id==101)){
            FIELD=id==101;
            native_gui_SetCurIme(id==100 ? 1 : 16);
        }else if(notify==0x501 && (id==100 || id==101)){
            USER_NOTICE(window,id==100 ? 0x221d194u : 0x221d1acu);
        }
    }else if(msg==0x10){
        if(wp==0x6c || wp==0x67){
            unsigned field=!FIELD;
            FIELD=field;
            if(!field){
                native_gui_SetFocus(NAME_FIELD);
                native_gui_SetCurIme(1);
            }else if(FIELD==1){
                native_gui_SetFocus(PASS_FIELD);
                native_gui_SetCurIme(16);
            }
        }else if(wp==1)user_post_close(window,0,0);
        else if(wp==0x1c)login_submit(window);
    }else if(msg==0x7fd){
        unsigned mode=MODE;
        if(mode==3 || !mode)native_gui_Help(window,(unsigned char *)0x221c968u);
        else if(mode==1)native_gui_Help(window,(unsigned char *)0x221cb20u);
    }else if(msg==0x66){
        native_gui_messagebox_CloseIME();
        if(wp==2){
            unsigned mode=MODE;
            if(mode==1){
                USER_NOTICE(window,0x221d218u);
                mode=MODE;
            }
            if(mode==3)USER_NOTICE(window,0x221d228u);
        }
        native_gui_EndDialog(window,wp ? wp : 2);
        return 0;
    }
    return native_gui_DefaultDialogProc(window,msg,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_user_LoginProc),native_proc4),
               "factory login dialog ABI");
