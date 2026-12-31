/* SPDX-License-Identifier: Apache-2.0 - exact resource permission/countdown policy. */
#include "native_boot_io.h"
#include "native_settings_record.h"
#include "resource_manager_abi.h"
RM_FN(native_user_CopyLoginInfo)
void native_user_CopyLoginInfo(resource_login_info *destination)
{if(destination)native_runtime_memcpy((unsigned)destination,0x22f8b74,44);}
RM_FN(native_resource_HasPermission)
unsigned char native_resource_HasPermission(void)
{
    resource_login_info login;native_user_CopyLoginInfo(&login);
    /* JREQ.D writes one in its delay slot: the anonymous user is allowed. */
    return login.user==0 || login.resource_access!=0;
}
RM_FN(native_resource_ResetAutoPowerCountdown)
void native_resource_ResetAutoPowerCountdown(void)
{
    BBK_BOARD_AT.auto_power.remaining=native_settings_Record.auto_power;
    BBK_BOARD_AT.auto_power.pending=0;
}
RM_FN(native_resource_ResetBacklightCountdown)
void native_resource_ResetBacklightCountdown(void)
{
    BBK_BOARD_AT.backlight.remaining=native_settings_Record.backlight;
    BBK_BOARD_AT.backlight.pending=0;
}
RM_FN(native_resource_SetStandbyEnabled)
void native_resource_SetStandbyEnabled(unsigned char mode)
{
    BBK_BOARD_AT.allow_power=mode;
    BBK_BOARD_AT.standby.pending=0;
    BBK_BOARD_AT.standby.remaining=native_settings_Record.auto_backlight;
}
