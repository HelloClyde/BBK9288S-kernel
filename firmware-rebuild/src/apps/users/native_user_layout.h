/* SPDX-License-Identifier: Apache-2.0
 * 9288S account file and the shared login buffer. See 02062ef6 (writer),
 * 020632e8 (reordering), 0206360e (startup) and 02065ac0 (GUI copy).
 */
#ifndef NATIVE_USER_LAYOUT_H
#define NATIVE_USER_LAYOUT_H
#include <stddef.h>

typedef struct {
    char name[16],version[16];
    unsigned count,records_offset;
} native_user_file_header;

typedef struct {
    unsigned index,role;
    char name[12],password[16];
} native_user_row;

/* The inner 36 bytes match a row. The first and last words belong only
 * to the login snapshot. Startup refreshes count from the file header. */
typedef struct resource_login_info {
    unsigned user,account_index,resource_access;
    char name[12],password[16];
    unsigned count;
} resource_login_info;

typedef struct {
    native_user_file_header header;
    resource_login_info login;
} native_user_file_prefix;

_Static_assert(sizeof(native_user_file_header)==40 &&
               offsetof(native_user_file_header,version)==16 &&
               offsetof(native_user_file_header,count)==32 &&
               offsetof(native_user_file_header,records_offset)==36,"user header");
_Static_assert(sizeof(native_user_row)==36 && offsetof(native_user_row,index)==0 &&
               offsetof(native_user_row,role)==4 && offsetof(native_user_row,name)==8 &&
               offsetof(native_user_row,password)==20,"account record ABI");
_Static_assert(sizeof(resource_login_info)==44 &&
               offsetof(resource_login_info,user)==0 &&
               offsetof(resource_login_info,account_index)==4 &&
               offsetof(resource_login_info,resource_access)==8 &&
               offsetof(resource_login_info,name)==12 &&
               offsetof(resource_login_info,password)==24 &&
               offsetof(resource_login_info,count)==40,"actual login44 layout");
_Static_assert(sizeof(native_user_file_prefix)==84 &&
               offsetof(native_user_file_prefix,login)==40,"startup account read");
_Static_assert(sizeof(native_user_row)*10u==360u,"reordered account table");
#endif
