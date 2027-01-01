/* SPDX-License-Identifier: Apache-2.0
 * Factory AppEntry layout recovered from the SDK and HomeWndProc consumer.
 * attr is tested as a whole nonzero byte; bytes 1..3 are preserved ABI padding.
 */
#ifndef REBUILD_NATIVE_REGISTRY_H
#define REBUILD_NATIVE_REGISTRY_H
#include <stddef.h>
typedef int (*native_app_entry)(int);
typedef struct {
    char attr;
    unsigned char reserved[3];
    native_app_entry entry;
    char filename[300];
    char title[32];
    int icon;
} native_app_record;
_Static_assert(sizeof(int)==4,"native T_WORD ABI");
_Static_assert(sizeof(native_app_entry)==4,"native C33 function pointer ABI");
_Static_assert(sizeof(native_app_record)==344,"AppEntry stride");
_Static_assert(offsetof(native_app_record,entry)==4,"AppEntry PFUN offset");
_Static_assert(offsetof(native_app_record,filename)==8,"AppEntry filename offset");
_Static_assert(sizeof(((native_app_record*)0)->filename)==300,"AppEntry filename width");
_Static_assert(offsetof(native_app_record,title)==308,"AppEntry title offset");
_Static_assert(sizeof(((native_app_record*)0)->title)==32,"AppEntry title width");
_Static_assert(offsetof(native_app_record,icon)==340,"AppEntry icon offset");
#endif
