/* SPDX-License-Identifier: Apache-2.0
 * Verified prefixes and native ABI bindings, not complete object definitions.
 * The fields named opaque remain unrecovered. Compile with the C33 ABI.
 */
#ifndef NATIVE_SUBSYSTEMS_H
#define NATIVE_SUBSYSTEMS_H
#include <stddef.h>
typedef unsigned native_u32;
typedef unsigned short native_u16;
typedef unsigned char native_u8;
typedef unsigned native_addr32;
typedef int (*native_proc4)(int,int,unsigned,unsigned);
_Static_assert(sizeof(native_u32)==4&&sizeof(void*)==4,"native C33 ABI required");

typedef struct {
    native_addr32 window;
    int message;
    native_u32 wp,lp,time;
    int x,y;
} native_message;
typedef struct {
    native_u8 opaque0[16];
    native_addr32 ring;
    native_u32 capacity,read_index,write_index;
} native_message_queue_prefix;
typedef struct {
    native_u32 type_tag;
    native_u8 opaque04[0x3c-4];
    native_addr32 private_dc;
    native_u8 opaque40[0x74-0x40];
    native_proc4 proc;
    native_addr32 caption;
    native_u8 opaque7c[0xb8-0x7c];
    native_addr32 owner_or_host;
} native_window_prefix;
typedef struct {
    native_window_prefix common;
    native_u8 opaquebc[0xd4-0xbc];
    native_addr32 first_hosted,next_hosted,queue;
} native_main_window_prefix;
typedef struct {
    native_u8 opaque00[16];
    native_addr32 saved_sp,initial_sp,entry;
    native_u8 opaque1c[32];
    native_u8 priority_index,opaque3d,opaque3e,state;
    native_u8 opaque40[8];
} native_tcb;
typedef struct __attribute__((packed)) {
    native_u32 signature,tag,transfer_bytes;
    native_u8 flags,lun,cdb_length,cdb[16];
} native_usb_cbw;
typedef struct __attribute__((packed)) {
    native_u32 signature,tag,residue;
    native_u8 status;
} native_usb_csw;
/* Prefix only. Native findfirst needs its complete caller-owned buffer. */
typedef struct __attribute__((packed)) {
    native_u32 handle,size,attributes;
    native_u16 time,date,opaque10;
    native_u8 name_start[1];
} native_find_prefix;

_Static_assert(sizeof(native_message)==28,"message stride");
_Static_assert(sizeof(native_message_queue_prefix)==32,"queue prefix");
_Static_assert(offsetof(native_window_prefix,proc)==0x74,"window proc");
_Static_assert(offsetof(native_window_prefix,caption)==0x78,"window caption");
_Static_assert(offsetof(native_window_prefix,owner_or_host)==0xb8,"control owner");
_Static_assert(offsetof(native_main_window_prefix,queue)==0xdc,"main queue");
_Static_assert(sizeof(native_tcb)==72,"native TCB stride");
_Static_assert(offsetof(native_tcb,entry)==24,"task entry");
_Static_assert(offsetof(native_tcb,priority_index)==60,"stored priority index");
_Static_assert(offsetof(native_tcb,state)==63,"task state");
_Static_assert(sizeof(native_usb_cbw)==31,"BOT CBW wire layout");
_Static_assert(sizeof(native_usb_csw)==13,"BOT CSW wire layout");
_Static_assert(offsetof(native_find_prefix,name_start)==18,"native find name");

/* Direct ELF bindings to recovered original implementations, no Hook shim. */
int native_gui_GetMessage(native_message*,native_addr32);
int native_gui_PostMessage(int,int,native_u32,native_u32);
int native_gui_SendMessage(int,int,native_u32,native_u32);
int native_gui_DispatchMessage(native_message*);
native_addr32 native_gui_GetActiveWindow(void);
native_proc4 native_gui_GetWindowCallbackProc(int);
native_proc4 native_gui_SetWindowCallbackProc(int,native_proc4);
int native_gui_GetWindowClassInfo(void*);
native_addr32 native_gui_CreateMainWindow(void*);
int native_gui_DestroyMainWindow(native_addr32);
int native_ros_sta_tsk(int,int);
int native_ros_sus_tsk(int);
int native_ros_rsm_tsk(int);
int native_ros_loc_cpu(void);
int native_ros_unl_cpu(void);
int native_ros_dly_tsk(int);
int native_ros_vcre_tsk(int,void(*)(int),int,unsigned);
void native_ros_ext_tsk(void);
struct u_FAT_FILE;
struct u_FAT_FILE *native_fs_fopen(const char*,const char*);
int native_fs_fclose(struct u_FAT_FILE*);
unsigned long native_fs_fread(void*,unsigned long,unsigned long,struct u_FAT_FILE*);
unsigned long native_fs_fwrite(const void*,unsigned long,unsigned long,struct u_FAT_FILE*);
long native_fs_fseek(struct u_FAT_FILE*,long,int);
int native_fs_update(struct u_FAT_FILE*);
struct ffblk;
int native_fs_findfirst(const char*,unsigned,struct ffblk*);
int native_fs_findnext(struct ffblk*);
int native_fs_findclose(struct ffblk*);

extern volatile native_addr32 native_home_hwnd,native_status_hwnd,native_application_list;
extern volatile native_u32 native_category,native_application_count;
extern volatile native_addr32 native_active_hwnd,native_tcb_base,native_current_tcb;
extern volatile native_u32 native_system_tick;
extern volatile native_u8 native_cpu_lock_depth,native_ros_status;
extern volatile native_usb_cbw native_usb_cbw_buffer;
int native_fs_remove(const char*);
int native_fs_rename(const char*,const char*);
int native_fs_mkdir(const char*);
int native_fs_rmdir(const char*);
/* FS absolute/cluster reads and fixed-volume/directory queries. */
struct diskfree_t;
int native_fs_read_cluster(int,unsigned short,unsigned long,void*);
unsigned long native_fs_abs_read(void*,unsigned long,unsigned long,struct u_FAT_FILE*);
int native_fs_get_free(unsigned char,struct diskfree_t*);
int native_fs_getfn(const char*,unsigned long*);
int native_fs_init(void);
int native_fs_format(const char*,int(*)(int));
#endif
