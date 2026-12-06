/* SPDX-License-Identifier: GPL-3.0-only */
#include "app_refresh.h"
#include "file_protocol.h"
#include "file_native.h"
#include "gui_jobs.h"
#include "app_refresh_profile.h"
typedef unsigned U;typedef unsigned char B;typedef U(*F)(U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define BYTE(a) (*(volatile B*)(a))
#define FN(a) ((F)(a))
extern U fs_21(U,U,U,U);
volatile U app_refresh_diagnostic[10];
static int same(U at,const B*expected,U n){U i;for(i=0;i<n;i++)if(BYTE(at+i)!=expected[i])return 0;return 1;}
int d88_app_refresh_available(void) {
 return d88_file_native_available()&&W(0x2000200)==0x2000a7c&&W(0x2000204)==0x2000324&&
  W(0x2000a0c)==0x203fb08&&W(0x2000360)==0x2037f76&&
  same(0x203fb08,scan_head,sizeof(scan_head))&&same(0x203fed0,scan_tail,sizeof(scan_tail))&&
  same(0x2040102,home_head,sizeof(home_head));
}
static int idle(U home){return home>=0x2000000&&home<=0x27fff20&&!(home&3)&&
 W(home)==0x00110001&&W(home+0x74)==0x2040102&&W(0x22931dc)==home&&W(0x238066c)==home;}
static int counts(U*total,U*games){U i,n;*total=*games=0;
 for(i=0;i<10;i++){n=W(0x22e2ed8+4*i);if(n>32)return 0;*total+=n;if(i==8)*games=n;}return *total<=320;}
int d88_app_refresh_execute(d88_app_refresh_result *r) {
 static const char directory[]="A:\\\xcf\xb5\xcd\xb3\\\xb3\xcc\xd0\xf2\\";
 U i,home,hook,queue,stat[6]={0};int result;
 if(!r)return D88_FILE_E_ARGUMENT;
 for(i=0;i<8;i++)((U*)r)[i]=0;
 for(i=0;i<10;i++)app_refresh_diagnostic[i]=0;
 if(!d88_gui_jobs_context()||!d88_app_refresh_available())return D88_FILE_E_PROFILE;
 home=W(0x238066c);r->home=home;if(!idle(home))return D88_FILE_E_BUSY;
 if(!d88_file_native_ready())return D88_FILE_E_IO;
 if((int)fs_21((U)directory,(U)stat,0,0)||!(stat[0]&0x40000000u))return D88_FILE_E_NOT_FOUND;
 if(!counts(&r->before_total,&r->before_cat8))return D88_FILE_E_PROFILE;
 hook=W(0x22932e4);queue=W(home+0xdc);
 r->scanner_calls=1;FN(0x203fb08)(0,0,0,0);
 result=0;
 if(!d88_gui_jobs_context()||!d88_app_refresh_available()||!idle(home)||W(0x22932e4)!=hook||W(home+0xdc)!=queue||
    !counts(&r->after_total,&r->after_cat8))result=D88_FILE_E_PROFILE;
 else {r->post_calls=1;r->post_result=FN(0x2037f76)(home,0xb1,0,0);if(r->post_result)result=D88_FILE_E_IO;}
 for(i=0;i<8;i++)app_refresh_diagnostic[i]=((U*)r)[i];
 app_refresh_diagnostic[8]=(U)result;app_refresh_diagnostic[9]=1;
 return result;
}
