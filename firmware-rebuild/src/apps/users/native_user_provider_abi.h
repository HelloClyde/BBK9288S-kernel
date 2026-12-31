/* SPDX-License-Identifier: Apache-2.0
 * C33 interface to the original, separately supplied account service.
 * This declaration belongs to both callers and the implementation. The
 * implementation remains outside the C source archive.
 */
#ifndef BBK_NATIVE_USER_PROVIDER_ABI_H
#define BBK_NATIVE_USER_PROVIDER_ABI_H

typedef void native_user_recovery_provider_fn(unsigned char *, unsigned char *);
typedef int native_user_apply_recovery_fn(void *);

void native_user_RecoveryProvider(unsigned char *, unsigned char *);
int native_user_ApplyRecovery(void *);

_Static_assert(sizeof(int) == 4 && sizeof(void *) == 4, "C33 service ABI");
_Static_assert(_Generic(&native_user_RecoveryProvider,
                        native_user_recovery_provider_fn *: 1, default: 0),
               "recovery provider signature");
_Static_assert(_Generic(&native_user_ApplyRecovery,
                        native_user_apply_recovery_fn *: 1, default: 0),
               "recovery result signature");

#endif
