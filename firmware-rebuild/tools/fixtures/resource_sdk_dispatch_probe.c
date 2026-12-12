/* Test-only typed indirect callers. No resource/FS/GUI algorithm substitute. */
#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include <stddef.h>
int resource_backend_format(char *destination,const char *format,...);
int resource_backend_MessageBox(int,const signed char*,const signed char*,unsigned);
void resource_backend_DrawBitmap(int,int,int,int,int,unsigned char*);
void resource_backend_DrawBackground(int,int,int,int,int);
void resource_backend_Help(int,unsigned char*);
unsigned char resource_backend_PushScreen(void),resource_backend_PopScreen(void);
void resource_backend_IME_SetMask(int);
void resource_backend_IME_Enable(int);
unsigned resource_backend_IME_Attach(int);
void resource_backend_IME_Detach(void);

extern int native_resource_manager(int);
extern unsigned char native_resource_HasPermission(void);
extern void native_resource_ResetAutoPowerCountdown(void);
extern void native_resource_ResetBacklightCountdown(void);
extern void native_resource_SetStandbyEnabled(unsigned char);
_Static_assert(__builtin_types_compatible_p(PFUN,__typeof__(&native_resource_manager)),"real SDK PFUN int(int)");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->JudgeUser),__typeof__(&native_resource_HasPermission)),"SDK U8 permission");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->ResetAutoCloseTimer),__typeof__(&native_resource_ResetAutoPowerCountdown)),"timer void(void)");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->ResetAutoCloseLED),__typeof__(&native_resource_ResetBacklightCountdown)),"LED void(void)");
_Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->EnableStandBy),__typeof__(&native_resource_SetStandbyEnabled)),"standby void(U8)");
_Static_assert(sizeof(T_GUI_MainWinCreate)==52 && offsetof(T_GUI_MainWinCreate,MainWindowProc)==24 && offsetof(T_GUI_MainWinCreate,hHosting)==20,"SDK constructor52/24/20");
_Static_assert(offsetof(T_GUI_RelocationTable,JudgeUser)==0x6e4,"JudgeUser slot");
_Static_assert(offsetof(T_GUI_RelocationTable,ResetAutoCloseTimer)==0x6b8,"timer slot");
_Static_assert(offsetof(T_GUI_RelocationTable,ResetAutoCloseLED)==0x6c0,"LED slot");
_Static_assert(offsetof(T_GUI_RelocationTable,EnableStandBy)==0x6fc,"standby slot");
#define SDK_MATCH(field,provider) _Static_assert(__builtin_types_compatible_p(__typeof__(((T_GUI_RelocationTable*)0)->field),__typeof__(&provider)),"SDK imported " #field)
SDK_MATCH(MessageBox,resource_backend_MessageBox);
SDK_MATCH(PutImageArea,resource_backend_DrawBitmap);
SDK_MATCH(FillBox,resource_backend_DrawBackground);
SDK_MATCH(Help,resource_backend_Help);
SDK_MATCH(SaveScreen,resource_backend_PushScreen);
SDK_MATCH(RestoreScreen,resource_backend_PopScreen);
SDK_MATCH(SetImeFilter,resource_backend_IME_SetMask);
SDK_MATCH(SetCurIme,resource_backend_IME_Enable);
SDK_MATCH(OpenImeWindow,resource_backend_IME_Attach);
SDK_MATCH(CloseIMEWindow,resource_backend_IME_Detach);
_Static_assert(__builtin_types_compatible_p(__typeof__(&resource_backend_format),int(*)(char*,const char*,...)),"actual C33 sprintf two fixed parameters");
int resource_probe_app(PFUN *slot,int parent){return (*slot)(parent);}
unsigned char resource_probe_permission(T_GUI_RelocationTable *table){return table->JudgeUser();}
void resource_probe_timer(T_GUI_RelocationTable *table){table->ResetAutoCloseTimer();}
void resource_probe_LED(T_GUI_RelocationTable *table){table->ResetAutoCloseLED();}
void resource_probe_standby(T_GUI_RelocationTable *table,unsigned input){volatile unsigned char byte=input;table->EnableStandBy(byte);}
