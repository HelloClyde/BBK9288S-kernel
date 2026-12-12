/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RESOURCE_MANAGER_ABI_H
#define NATIVE_RESOURCE_MANAGER_ABI_H
#include "native_launcher.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#include "fs_attributes_abi.h"
#include "fs_read_queries_abi.h"
#define RM_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define RM_W(a) (*(volatile unsigned *)(unsigned)(a))
#define RM_H(a) (*(volatile unsigned short *)(unsigned)(a))
#define RM_B(a) (*(volatile unsigned char *)(unsigned)(a))
#define RM_ADDR(p) ((unsigned)(p))
/* Actual shared account getter copies eleven words. The SDK's later
 * User_GetUserLoginInfo_dummy(void) placeholder is not this contract. */
typedef struct resource_login_info {unsigned user,opaque04,resource_access;unsigned char opaque12[32];} resource_login_info;
_Static_assert(sizeof(resource_login_info)==44 && offsetof(resource_login_info,resource_access)==8,"actual login44 prefix");
_Static_assert(sizeof(native_gui_main_create)==52 && offsetof(native_gui_main_create,callback)==24,"constructor callback ABI");
_Static_assert(sizeof(struct ffblk)==544 && offsetof(struct ffblk,ff_name)==18,"native complete enumeration record");
_Static_assert(sizeof(struct _stat)==24 && offsetof(struct _stat,st_size)==8,"SDK stat24");

/* Explicit original interfaces not provided by fixed C761. */
/* C33 places the last named variadic parameter on the caller stack. */
int resource_backend_format(char *destination,const char *format,...);
#include "native_gui_messagebox_api.h"
static inline int resource_backend_MessageBox(int w,const signed char*t,const signed char*c,unsigned s)
{return native_gui_MessageBox((int)w,(const signed char*)t,(const signed char*)c,s);}
#include "native_gui_image_area.h"
static inline void resource_backend_DrawBitmap(int a0,int a1,int a2,int a3,int a4,unsigned char* a5)
{native_gui_PutImageArea((int)a0,(int)a1,(int)a2,(int)a3,(int)a4,(unsigned char*)a5);}
void resource_backend_DrawBackground(int,int,int,int,int);
void resource_backend_Help(int,unsigned char*);
#include "native_gui_system_actions.h"
static inline unsigned char resource_backend_PushScreen(void){return native_gui_SaveScreen();}
static inline unsigned char resource_backend_PopScreen(void){return native_gui_RestoreScreen();}
void resource_backend_IME_SetMask(int);
void resource_backend_IME_Enable(int);
unsigned resource_backend_IME_Attach(int);
void resource_backend_IME_Detach(void);
#define RM_FORMAT(d,f,...) resource_backend_format((char*)(unsigned)(d),(const char*)(unsigned)(f),__VA_ARGS__)
#define RM_MESSAGE_BOX(w,t,c,s) resource_backend_MessageBox((int)(w),(const signed char*)(unsigned)(t),(const signed char*)(unsigned)(c),(unsigned)(s))
#define RM_DRAW_BITMAP(d,x,y,w,h,b) resource_backend_DrawBitmap((int)(d),(int)(x),(int)(y),(int)(w),(int)(h),(unsigned char*)(unsigned)(b))
#define RM_DRAW_BACKGROUND(d,x,y,w,h) resource_backend_DrawBackground((int)(d),(int)(x),(int)(y),(int)(w),(int)(h))
#define RM_HELP(w,t) resource_backend_Help((int)(w),(unsigned char*)(unsigned)(t))
unsigned native_gui_DestroyControl(unsigned);
unsigned native_gui_TranslateMessage(native_message*);
int native_fs_access(const char*,int);
long native_fs_ftell(struct u_FAT_FILE*);
int native_fs_flush_cache(void);

void native_user_CopyLoginInfo(resource_login_info*);
unsigned char native_resource_HasPermission(void);
void native_resource_ResetAutoPowerCountdown(void),native_resource_ResetBacklightCountdown(void);
void native_resource_SetStandbyEnabled(unsigned char);
void native_resource_CountEntries(unsigned);
int native_resource_PropertiesWindowProc(int,int,unsigned,unsigned);
void native_resource_BuildPropertiesWindow(volatile native_gui_main_create*);
void native_resource_RunPropertiesWindow(void);
unsigned native_resource_CopyFile(unsigned,unsigned,unsigned,unsigned,unsigned);
void native_resource_PasteSelection(unsigned);
void native_resource_StageClipboard(unsigned);
void native_resource_DeleteDirectory(unsigned,unsigned);
void native_resource_ScanDirectoryCounts(unsigned,unsigned,unsigned*,unsigned*);
void native_resource_DeleteSelection(unsigned);
void native_resource_PopulateList(unsigned);
unsigned native_resource_PopulateAndSelect(unsigned,unsigned);
unsigned native_resource_DestinationExists(unsigned,unsigned);
void native_resource_Navigate(unsigned,unsigned);
unsigned native_resource_CreateList(unsigned);
int native_resource_window_proc(int,int,unsigned,unsigned);
void native_resource_BuildMainWindow(volatile native_gui_main_create*);
void native_resource_PaintBackground(unsigned);
int native_resource_manager(int);
int native_resource_HitToolbar(unsigned short,unsigned short);
void native_resource_PaintToolbar(unsigned,unsigned);
int native_resource_InvalidateBox(unsigned,unsigned short,unsigned short,unsigned short,unsigned short);
unsigned native_resource_PaintBitmap(unsigned,unsigned,unsigned short,unsigned short,unsigned short,unsigned short);
int native_resource_RenameWindowProc(int,int,unsigned,unsigned);
void native_resource_BuildRenameWindow(volatile native_gui_main_create*);
void native_resource_RunRenameWindow(void);
void native_resource_RenameSelection(unsigned);
#endif
