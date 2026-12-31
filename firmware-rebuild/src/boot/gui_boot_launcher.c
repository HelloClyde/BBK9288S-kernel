/* SPDX-License-Identifier: Apache-2.0 - 9288S login and foreground windows. */
#include "native_media_addresses.h"
#include "native_shell_windows.h"
#include "native_launcher_resources.h"
#include "native_gui_boot.h"
#include "native_launcher_flow.h"
#include "native_launcher_normal_mode.h"
#include "native_status_constructor.h"
#include "native_gui_ime.h"
#include "native_runtime.h"
#include "native_user_layout.h"

int native_user_EnsureDirectory(const char *);
int native_user_CheckHeader(void);
int native_user_CreateFile(int);
int native_user_RunDialog(int,unsigned char);
int native_start_proc(int,int,unsigned,unsigned);

BOOT_FN(native_gui_boot_ClearAlarmRecords)
unsigned native_gui_boot_ClearAlarmRecords(void)
{
    native_runtime_memset(BBK_MP3_CONTEXT_BASE,0,1100);
    return native_runtime_memset(BBK_MP3_CONTROLS_BASE,0,28);
}

BOOT_FN(native_gui_boot_UserLogin)
int native_gui_boot_UserLogin(void)
{
    const unsigned user=0x22f8b74u;
    native_runtime_memset(user,0,44);
    if(native_user_EnsureDirectory((const char *)0x221d180u)==0){
        int check=native_user_CheckHeader();
        if(check==0){
            struct u_FAT_FILE *file=native_fs_fopen((const char *)0x221d144u,(const char *)0x221d178u);
            if(!file)return -1;
            native_user_file_prefix record;
            native_user_file_header header;
            int read=(int)native_fs_fread(&record,sizeof record,1,file);
            native_fs_fclose(file);
            if(read>0){
                native_runtime_memcpy((unsigned)&header,(unsigned)&record.header,sizeof header);
                native_runtime_memcpy(user,(unsigned)&record.login,sizeof record.login);
                BOOT_W(user+offsetof(resource_login_info,count))=header.count;
                BOOT_W(user+offsetof(resource_login_info,resource_access))=0;
            }else native_runtime_memset(user,0,44);
        }else if(check!=-3)native_user_CreateFile(0);
    }
    if(!BOOT_W(user)){
        native_launcher_UseNormalStatusMode();
        native_status_create();
        return 0;
    }
    native_status_create();
    native_gui_InitIme();
    if(native_user_RunDialog((int)native_gui_GetActiveWindow(),0)!=1)return -1;
    native_launcher_UseNormalStatusMode();
    return 0;
}

BOOT_FN(native_gui_boot_StartDescriptor)
void native_gui_boot_StartDescriptor(volatile native_gui_main_create *out)
{
    out->style=0;
    out->exstyle=8;
    out->caption=START_TEXT(empty);
    out->menu=0;
    out->icon=0;
    out->callback=native_start_proc;
    out->left=0;
    out->top=25;
    out->right=84;
    out->bottom=219;
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;
    out->host=0;
}
BOOT_FN(native_gui_boot_CreateStart)
unsigned native_gui_boot_CreateStart(void)
{
    native_gui_main_create start;
    native_gui_boot_StartDescriptor(&start);
    unsigned window=native_gui_CreateMainWindow(&start);
    BBK_START_WINDOW=window;
    return window;
}

BOOT_FN(native_gui_boot_LauncherLoop)
int native_gui_boot_LauncherLoop(void)
{
    native_gui_main_create home;
    native_message message;
    native_launcher_main_create(&home);
    unsigned window=native_gui_CreateMainWindow(&home);
    BBK_HOME_WINDOW=window;
    if(window==~0u)return -1;
    native_launcher_visibility(1,1);
    if(BBK_HOME_WINDOW==~0u)return -1;
    while(native_gui_GetMessage(&message,BBK_HOME_WINDOW)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    return 0;
}
