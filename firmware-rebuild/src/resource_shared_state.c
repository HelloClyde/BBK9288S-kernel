/* SPDX-License-Identifier: Apache-2.0 - exact resource permission/countdown policy. */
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
{RM_B(0x2380003)=RM_B(0x22f8569);RM_B(0x2380004)=0;}
RM_FN(native_resource_ResetBacklightCountdown)
void native_resource_ResetBacklightCountdown(void)
{RM_B(0x2380007)=RM_B(0x22f8554);RM_B(0x2380008)=0;}
RM_FN(native_resource_SetStandbyEnabled)
void native_resource_SetStandbyEnabled(unsigned char mode)
{RM_B(0x2380009)=mode;RM_B(0x2380006)=0;RM_B(0x2380005)=RM_B(0x22f856a);}
