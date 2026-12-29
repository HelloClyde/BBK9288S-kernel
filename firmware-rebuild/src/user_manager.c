/* SPDX-License-Identifier: Apache-2.0
 * Native user management controller and dialog construction. */
#include "resource_manager_abi.h"
#define LOGIN 0x22f8b74u
#define ROLE RM_W(LOGIN+8u)
#define COUNT RM_W(LOGIN+40u)
#define PROMPT(parent,text,style) RM_MESSAGE_BOX(parent,text,0x221d138u,style)
int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
int native_options_Choose(unsigned);
int native_user_EnsureDirectory(const char *);
int native_user_ReadRecord(void *,unsigned);
int native_user_WriteLogin(const resource_login_info *);
void native_system_WarmRestart(void);
int native_user_LoginProc(int,int,unsigned,unsigned);
int native_user_EditProc(int,int,unsigned,unsigned);
int native_user_ListProc(int,int,unsigned,unsigned);

RM_FN(native_user_RunDialog)
int native_user_RunDialog(int parent,unsigned char mode)
{
    (void)parent;
    switch (mode) {
    case 0: case 4: RM_W(0x238f300)=0x221d238u; break;
    case 1: RM_W(0x238f300)=0x221d244u; break;
    case 3: RM_W(0x238f300)=0x221d250u; break;
    }
    RM_W(0x238f310)=0x238f318u;
    return native_gui_DialogBoxIndirectParam(0x238f2e8u,0,native_user_LoginProc,mode);
}

RM_FN(native_user_Edit)
int native_user_Edit(int parent,unsigned char mode)
{
    if (mode==0) {
        if (ROLE!=1) { PROMPT(parent,0x221d350u,0x100000); return -1; }
        if (COUNT>9) { PROMPT(parent,0x221d370u,0x100000); return -1; }
    }
    if (mode<=1) {
        RM_W(0x238f188)=mode ? 0x221d344u : 0x221d380u;
        RM_W(0x238f21c)&=~0x800u;
    } else if (mode==2) {
        RM_W(0x238f188)=0x221d38cu;
        RM_W(0x238f21c)|=0x800u;
    }
    RM_W(0x238f198)=0x238f1a0u;
    return native_gui_DialogBoxIndirectParam(0x238f170u,0,native_user_EditProc,mode);
}

RM_FN(native_user_List)
int native_user_List(int parent)
{
    (void)parent;
    RM_W(0x238f2b8)=0x238f2c0u;
    return native_gui_DialogBoxIndirectParam(0x238f290u,0,native_user_ListProc,0);
}

/* The original unconditionally attempts the login write, even if reading
 * record zero failed. Only a successful read initializes the local record. */
static inline void select_first(void)
{
    unsigned record[9];
    resource_login_info login;
    if (!native_user_ReadRecord(record,0)) {
        login.user=1;
        native_runtime_memcpy((unsigned)&login+4,(unsigned)record,36);
        login.count=0;
    }
    native_user_WriteLogin(&login);
}

RM_FN(native_user_manager)
int native_user_manager(int parent)
{
    (void)parent;
    if (native_user_EnsureDirectory((const char *)0x221d180u)==-2) {
        PROMPT(native_gui_GetActiveWindow(),0x221d128u,0);
        return -2;
    }
    if (!RM_W(LOGIN)) {
        if (PROMPT(native_gui_GetActiveWindow(),0x221d25cu,2)!=6) return -1;
        if (native_fs_access((const char *)0x221d144u,0))
            native_runtime_memset(LOGIN,0,44);
        if (!COUNT) {
            if (native_user_Edit(native_gui_GetActiveWindow(),1)==2) return -1;
            PROMPT(0,0x221d270u,0x100000);
        } else {
            PROMPT(0,0x221d270u,0x100000);
            select_first();
        }
        native_system_WarmRestart();
        return 2;
    }
    for (;;) {
        switch (native_options_Choose(0x238f3c8u)) {
        case -1: return 1;
        case 0: native_user_Edit(native_gui_GetActiveWindow(),0); continue;
        case 1:
            if (native_user_RunDialog(native_gui_GetActiveWindow(),1)==1)
                native_user_Edit(native_gui_GetActiveWindow(),2);
            continue;
        case 2:
            if (native_user_List(native_gui_GetActiveWindow())!=1 || ROLE) continue;
            select_first();
            break;
        case 3:
            if (!ROLE) {
                PROMPT(native_gui_GetActiveWindow(),0x221d280u,0x100000);
                continue;
            }
            if (native_user_RunDialog(native_gui_GetActiveWindow(),3)==2) continue;
            if (PROMPT(native_gui_GetActiveWindow(),0x221d2a0u,2)!=6) continue;
            native_runtime_memset(LOGIN,0,44);
            if (native_user_WriteLogin((const resource_login_info *)LOGIN)) continue;
            break;
        default: continue;
        }
        PROMPT(0,0x221d270u,0x100000);
        native_system_WarmRestart();
        return 2;
    }
}
