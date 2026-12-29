/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_USER_DIALOGS_H
#define NATIVE_USER_DIALOGS_H
#include "resource_manager_abi.h"
#include "native_gui_ime.h"

#define USER_LOGIN 0x22f8b74u
#define USER_ROLE RM_W(USER_LOGIN+8u)
#define USER_NAME (USER_LOGIN+12u)
#define USER_SELECTED 0x22f8ba0u
#define USER_NOTICE(window,text) RM_MESSAGE_BOX(window,text,0x221d138u,0x100000u)

int native_user_WriteLogin(const resource_login_info *);
int native_user_StoreRecord(void *);
int native_user_FindName(const char *);
int native_user_MatchRecord(const char *,const char *,void *);
void native_user_EncodeInput(unsigned char *,unsigned char);
int native_user_OpenRecovery(void);
int native_user_PrepareDataPath(char *,unsigned,const void *,unsigned char);
int native_user_LoginProc(int,int,unsigned,unsigned);
int native_user_EditProc(int,int,unsigned,unsigned);

/* Both dialogs consume the modifier pair and restrict character input. */
static inline int user_filter_key(int window,int msg,unsigned wp,unsigned lp,
                                  volatile unsigned char *pending)
{
    if(msg==0x10 && wp==0xe && lp==0xff){
        *pending=1;
        return 1;
    }
    if(msg==0x12 && wp==0xe && lp==0xff && *pending==1)return 1;
    if(msg==0x11){
        if(wp-'a'>25u && wp-'A'>25u && wp-'0'>9u)return 1;
        if(*pending==1){
            *pending=0;
            native_gui_SendMessage(window,0x10,0x6f,0);
            native_gui_SendMessage(window,0x12,0x6f,0);
        }
    }
    return 0;
}
static inline void user_post_close(int window,unsigned result,int code)
{
    native_gui_PostMessage(window,0x66,result,(unsigned)code);
}
#endif
