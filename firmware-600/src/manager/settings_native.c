/* SPDX-License-Identifier: Apache-2.0; GUI-only settings, no IRQ filesystem. */
#include "fm_native.h"
#include "runtime_settings.h"
typedef unsigned U;
#define W(a) (*(volatile U*)(a))
extern U fs_22(U,U,U,U);
extern int d88_file_pending(void);
rs_config runtime_settings={7,0,0,3,"A:\\","","",3,""};
volatile U runtime_usb_light=1;
/* version, load result, save result, successful changed saves */
volatile U runtime_settings_diagnostic[9]={1};
static U loaded;
static int ready(void){int context=fm_native_context(),pending;U busy;
 runtime_settings_diagnostic[4]=context;
 if(!context)return 0;
 pending=d88_file_pending();busy=resource_manager_busy();
 runtime_settings_diagnostic[5]=pending;runtime_settings_diagnostic[6]=busy;runtime_settings_diagnostic[7]=W(0x2391888);runtime_settings_diagnostic[8]=W(0x2308c08);
 if(pending||busy)return 0;
 if(W(0x2391888))return 1;
 return (int)fs_22(0,0,0,0)>=0&&W(0x2391888)!=0;
}
int runtime_settings_load(void){rs_config c;int e;if(!ready())return 0;if(loaded)return 1;
 rs_defaults(&c);e=rs_load(&fm_native_fs,&c);runtime_settings_diagnostic[1]=(U)e;
 if(e<0)return 0;runtime_settings=c;runtime_usb_light=!!(c.flags&RS_USB_LIGHT);loaded=1;return 1;
}
int runtime_settings_save(const rs_config*c){int e;if(!ready()||!rs_valid(c))return 0;
 e=rs_save(&fm_native_fs,c);runtime_settings_diagnostic[2]=(U)e;if(e!=1)return 0;
 runtime_settings=*c;runtime_usb_light=!!(c->flags&RS_USB_LIGHT);loaded=1;runtime_settings_diagnostic[3]++;return 1;
}
void runtime_remember(const char*path,U sort,U reverse){rs_config c;U i;
 if(!runtime_settings_load())return;c=runtime_settings;
 if(c.flags&RS_DIRECTORY){for(i=0;i<FM_PATH&&path[i];i++)c.directory[i]=path[i];if(i==FM_PATH)return;c.directory[i]=0;}
 if(c.flags&RS_SORT){c.sort=sort;c.reverse=reverse;}
 (void)runtime_settings_save(&c);
}
