/* SPDX-License-Identifier: Apache-2.0
 * Factory account creation and modification dialog. */
#include "native_user_dialogs.h"

#define EDIT_ROW 0x22f8ae4u
#define EDIT_NAME RM_W(0x22f8b08u)
#define EDIT_PASS RM_W(0x22f8b0cu)
#define EDIT_CONFIRM RM_W(0x22f8b10u)
#define EDIT_FIELD RM_B(0x22f8b14u)
#define EDIT_MODE RM_B(0x22f8b15u)
#define EDIT_PENDING RM_B(0x238f401u)
#define USER_COUNT RM_W(USER_LOGIN+40u)

static int edit_init(int window,unsigned lp)
{
    EDIT_PENDING=0;
    RM_B(0x22f8b16u)=0;
    EDIT_MODE=lp;
    if((unsigned char)lp==2){
        native_runtime_memcpy(EDIT_ROW,USER_SELECTED,sizeof(native_user_row));
        EDIT_FIELD=1;
    }else EDIT_FIELD=0;
    unsigned field=native_gui_GetDlgItem(window,103);
    EDIT_NAME=field;
    if(!field)return 0;
    field=native_gui_GetDlgItem(window,104);
    EDIT_PASS=field;
    if(!field)return 0;
    field=native_gui_GetDlgItem(window,105);
    EDIT_CONFIRM=field;
    if(!field)return 0;
    if(EDIT_MODE==2)
        native_gui_SendMessage(EDIT_NAME,0x134,0,USER_SELECTED+8u);
    native_gui_SendMessage(EDIT_NAME,0xf0c5,8,0);
    native_gui_SendMessage(EDIT_PASS,0xf0c5,8,0);
    native_gui_SendMessage(EDIT_CONFIRM,0xf0c5,8,0);
    native_gui_SetImeFilter(0x91);
    if(EDIT_MODE==2){
        native_gui_SetCurIme(16);
        native_gui_SetFocus(EDIT_PASS);
    }else{
        native_gui_SetCurIme(1);
        native_gui_SetFocus(EDIT_NAME);
    }
    native_gui_OpenImeWindow(window);
    return 1;
}

static void edit_move(unsigned key)
{
    unsigned first=EDIT_MODE==2 ? 1 : 0;
    if(key==0x6c)EDIT_FIELD=EDIT_FIELD==2 ? first : EDIT_FIELD+1;
    else EDIT_FIELD=EDIT_FIELD==first ? 2 : EDIT_FIELD-1;
    unsigned field=EDIT_FIELD;
    if(field==0){
        native_gui_SetFocus(EDIT_NAME);
        native_gui_SetCurIme(1);
    }else if(field==1){
        native_gui_SetFocus(EDIT_PASS);
        native_gui_SetCurIme(16);
    }else if(EDIT_FIELD==2){
        native_gui_SetFocus(EDIT_CONFIRM);
        native_gui_SetCurIme(16);
    }
}

static void edit_clear_passwords(unsigned char *pass,unsigned char *repeat)
{
    native_runtime_memset((unsigned)pass,0,9);
    native_runtime_memset((unsigned)repeat,0,9);
    native_gui_SendMessage(EDIT_PASS,0x134,8,(unsigned)pass);
    native_gui_SendMessage(EDIT_CONFIRM,0x134,8,(unsigned)repeat);
}

static void edit_reject_name(int window,unsigned text,char *name,
                             unsigned char *pass,unsigned char *repeat)
{
    USER_NOTICE(window,text);
    if(name){
        native_runtime_memset((unsigned)name,0,9);
        native_gui_SendMessage(EDIT_NAME,0x134,8,(unsigned)name);
    }
    edit_clear_passwords(pass,repeat);
    native_gui_SetFocus(EDIT_NAME);
    EDIT_FIELD=0;
    native_gui_SetCurIme(1);
}

static void edit_submit(int window)
{
    char name[9];
    unsigned char pass[9],repeat[9];
    native_runtime_memset((unsigned)name,0,sizeof name);
    native_runtime_memset((unsigned)pass,0,sizeof pass);
    native_runtime_memset((unsigned)repeat,0,sizeof repeat);
    native_gui_SendMessage(EDIT_NAME,0x133,8,(unsigned)name);
    native_gui_SendMessage(EDIT_PASS,0x133,8,(unsigned)pass);
    native_gui_SendMessage(EDIT_CONFIRM,0x133,8,(unsigned)repeat);
    if(!name[0] || (EDIT_MODE<=1 && !native_user_FindName(name))){
        if(!name[0])edit_reject_name(window,0x221d1c0u,0,pass,repeat);
        else edit_reject_name(window,0x221d2ccu,name,pass,repeat);
        return;
    }
    for(const char *s=name;*s;++s){
        if(*s==' '){
            edit_reject_name(window,0x221d2dcu,name,pass,repeat);
            return;
        }
    }
    if(native_runtime_strcmp((unsigned)pass,(unsigned)repeat)){
        edit_clear_passwords(pass,repeat);
        USER_NOTICE(window,0x221d2f0u);
    }else if(!native_runtime_strcmp((unsigned)pass,0x221d190u)){
        USER_NOTICE(window,0x221d304u);
        edit_clear_passwords(pass,repeat);
    }else{
        native_user_EncodeInput(pass,8);
        native_user_EncodeInput(repeat,8);
        int status;
        if(EDIT_MODE<=1){
            native_runtime_memset(EDIT_ROW,0,sizeof(native_user_row));
            RM_W(EDIT_ROW+4u)=EDIT_MODE==1;
            RM_W(EDIT_ROW)=0xffffu;
            native_runtime_strcpy(EDIT_ROW+8u,(unsigned)name);
            native_runtime_strcpy(EDIT_ROW+20u,(unsigned)pass);
            char path[520];
            native_runtime_memset((unsigned)path,0,sizeof path);
            if(native_user_PrepareDataPath(path,sizeof path,(const void *)EDIT_ROW,1)==-1){
                user_post_close(window,2,0);
                return;
            }
            if(EDIT_MODE==1){
                /* First account is logged in with index zero before appending. */
                resource_login_info login;
                native_runtime_memset((unsigned)&login,0,sizeof login);
                native_runtime_memcpy((unsigned)&login+4u,EDIT_ROW,sizeof(native_user_row));
                login.account_index=0;
                login.user=1;
                status=native_user_WriteLogin(&login);
                if(status){
                    user_post_close(window,2,status);
                    return;
                }
            }
            status=native_user_StoreRecord((void *)EDIT_ROW);
            if(!status)++USER_COUNT;
        }else if(EDIT_MODE==2){
            native_runtime_strcpy(EDIT_ROW+8u,(unsigned)name);
            native_runtime_strcpy(EDIT_ROW+20u,(unsigned)pass);
            status=native_user_StoreRecord((void *)EDIT_ROW);
            if(!status && !native_runtime_strcmp(USER_SELECTED+8u,USER_NAME)){
                native_runtime_memcpy(USER_LOGIN+4u,EDIT_ROW,sizeof(native_user_row));
                status=native_user_WriteLogin((const resource_login_info *)USER_LOGIN);
            }
        }else return;
        user_post_close(window,status ? 2 : 1,status);
        return;
    }
    native_gui_SetFocus(EDIT_PASS);
    EDIT_FIELD=1;
    native_gui_SetCurIme(16);
}

RM_FN(native_user_EditProc)
int native_user_EditProc(int window,int msg,unsigned wp,unsigned lp)
{
    if(user_filter_key(window,msg,wp,lp,&EDIT_PENDING))return 0;
    if(msg==0x123){
        if(edit_init(window,lp))return 0;
        user_post_close(window,0,0);
    }else if(msg==0x10){
        if(wp==0x6c || wp==0x67)edit_move(wp);
        else if(wp==1)user_post_close(window,2,0);
        else if(wp==0x1c)edit_submit(window);
    }else if(msg==0xb1){
        native_gui_UpdateWindow(window,1);
    }else if(msg==0x120){
        unsigned id=(unsigned short)wp,notify=wp>>16;
        if(notify==1 && id==103){
            if(EDIT_MODE==2){
                unsigned field=EDIT_FIELD;
                if(field==1)native_gui_SetFocus(EDIT_PASS);
                else if(field==2)native_gui_SetFocus(EDIT_CONFIRM);
            }else{
                EDIT_FIELD=0;
                native_gui_SetCurIme(1);
            }
        }else if(notify==1 && (id==104 || id==105)){
            EDIT_FIELD=id-103u;
            native_gui_SetCurIme(16);
        }else if(notify==0x501 && id>=103 && id<=105){
            USER_NOTICE(window,id==103 ? 0x221d194u : 0x221d1acu);
        }
    }else if(msg==0x7fd){
        unsigned mode=EDIT_MODE;
        if(mode<=1)native_gui_Help(window,(unsigned char *)0x221c82cu);
        else if(mode==2)native_gui_Help(window,(unsigned char *)0x221cca4u);
    }else if(msg==0x66){
        native_gui_messagebox_CloseIME();
        if(!wp)wp=2;
        if(wp==1){
            unsigned mode=EDIT_MODE;
            if(mode<=1)USER_NOTICE(window,0x221d32cu);
            else if(mode==2)USER_NOTICE(window,0x221d338u);
        }
        native_gui_EndDialog(window,wp);
        return 0;
    }
    return native_gui_DefaultDialogProc(window,msg,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_user_EditProc),native_proc4),
               "factory edit dialog ABI");
