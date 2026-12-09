/* SPDX-License-Identifier: Apache-2.0; pinned 9288S ROS/window/audio adapter.
 * End requests use application WM_CLOSE, native AudioStop or Debug cleanup.
 * No ter_tsk, TCB edits, heap frees or scheduling-queue writes are performed.
 */
#include "tm_native.h"
typedef unsigned U;typedef unsigned short H;typedef unsigned char B;
#ifdef TM_TEST
extern U tm_test_read(U,U);
extern int tm_test_context(void),tm_test_lock(void),tm_test_unlock(void);
extern int tm_test_post(U),tm_test_audio(U,U*),tm_test_stop_audio(U),tm_test_stop_debug(void);
#define W(a) tm_test_read(a,4)
#define R16(a) tm_test_read(a,2)
#define R8(a) tm_test_read(a,1)
#define CONTEXT() tm_test_context()
#define LOCK() tm_test_lock()
#define UNLOCK() tm_test_unlock()
#define POST(h) tm_test_post(h)
#define AUDIO(h,p) tm_test_audio(h,p)
#define STOP_AUDIO(h) tm_test_stop_audio(h)
#define STOP_DEBUG() tm_test_stop_debug()
#else
#define W(a) (*(volatile U*)(a))
#define R16(a) (*(volatile H*)(a))
#define R8(a) (*(volatile B*)(a))
extern int debug_stop(void);
static int ordinary(void){U x;__asm__ volatile("ld.w %0, %%psr":"=r"(x)::"memory");
 return (x&0x710)==0x10&&!R8(0x2319e00)&&!(R8(0x2319e01)&7);}
#define CONTEXT() ordinary()
#define LOCK() ((int(*)(void))0x20927de)()
#define UNLOCK() ((int(*)(void))0x2092808)()
#define POST(h) ((int(*)(U,U,U,U))0x2037f76)(h,0x66,0,0)
#define AUDIO(h,p) ((int(*)(U,U*))0x208897e)(h,p)
#define STOP_AUDIO(h) ((int(*)(U))0x20888b6)(h)
#define STOP_DEBUG() debug_stop()
#endif
extern volatile U debug_state,debug_task_created,debug_generation;
extern void debug_worker(void);
#ifdef TM_TEST
#define THEMED_SYSTEM(p) 0
#else
extern U theme_start_proc(U,U,U,U),theme_status_proc(U,U,U,U);
#define THEMED_SYSTEM(p) ((p)==(U)theme_start_proc||(p)==(U)theme_status_proc)
#endif
/* Filled from the already-patched native tools records by the builder. */
U task_tools_records[7*344/4];
static int ram(U a,U n){return !(a&3)&&a>=0x2000000&&a<=0x2800000-n;}
static int profile(void){U base=W(0x22523f8);
 return ram(base,9*72)&&W(0x225243c)==base&&W(0x2252440)==base&&
  W(base+72+24)==0x203863e&&W(0x2000200)==0x2000a7c&&W(0x2000204)==0x2000324&&
  W(0x2000360)==0x2037f76&&W(0x2000ad8)==0x20927de&&W(0x2000adc)==0x2092808&&
  W(0x200020c)==0x2000234&&W(0x2000260)==0x208897e&&W(0x2000254)==0x20888b6;
}
int tm_context(void){return CONTEXT()&&profile()&&W(0x2319df8)==W(0x22523f8)+72;}
static int enter(void){if(!tm_context()||LOCK())return TM_E_CONTEXT;
 if(!profile()||W(0x2319df8)!=W(0x22523f8)+72){(void)UNLOCK();return TM_E_CONTEXT;}return 0;}
static int leave(int result){return UNLOCK()?TM_E_CONTEXT:result;}
static void zero(void*p,U n){B*b=p;while(n--)*b++=0;}
static void text(char*d,const char*s){U i=0;while(s[i]&&i<47){d[i]=s[i];i++;}d[i]=0;}
static int main_window(U w){return ram(w,0xe0)&&W(w)==0x110001;}
static int protected_window(U h,U own){U p=W(h+0x74);
 return h==own||h==W(0x238066c)||p==0x2040102||p==0x2040aaa||p==0x2041c14||THEMED_SYSTEM(p)||p<0x2040000||p>=0x2800000||(p&1);
}
static int caption(tm_row*r,U h){U p=W(h+0x78),i=0,k=0,a,b;
 if(p<0x2000000||p>=0x27fff00)return 0;
 while(i<128&&(a=R8(p+i))!=0){b=R8(p+i+1);
  if(a>=0x81&&a<=0xfe&&b>=0x40&&b<=0xfe&&b!=0x7f){if(k+2<48){r->name[k++]=(char)a;r->name[k++]=(char)b;}i+=2;}
  else{if(k+1<48)r->name[k++]=(char)a;i++;}
 }r->name[k]=0;r->token=p;r->state=2166136261u;
 for(k=0;k<i;k++)r->state=(r->state^R8(p+k))*16777619u;
 return r->name[0]!=0&&i<128;
}
/* Native GetFirstHosted/GetNextHosted establish root 22931e4 and D4/D8.
 * Bound both visits and rows; reject corrupt/cyclic/foreign queue links. */
static int windows(tm_snapshot*s,U own,const tm_row*target){U pending[64],seen[64],n=0,visited=0,i,h,queue;tm_row row;
 h=W(0x22931e4);if(h)pending[n++]=h;
 while(n&&visited<64){h=pending[--n];if(!main_window(h))continue;
  for(i=0;i<visited;i++)if(seen[i]==h)break;if(i<visited)continue;seen[visited++]=h;
  if(n<63&&main_window(W(h+0xd8)))pending[n++]=W(h+0xd8);
  if(n<63&&main_window(W(h+0xd4)))pending[n++]=W(h+0xd4);
  if(protected_window(h,own))continue;
  queue=W(h+0xdc);if(queue!=0x2293138)continue; /* only ordinary GUI1 applications */
  zero(&row,sizeof(row));if(!caption(&row,h))continue;
  row.kind=TM_APP;row.id=h;row.entry=W(h+0x74);row.queue=queue;row.can_end=1;
  if(target&&target->id==h)return target->entry==row.entry&&target->queue==row.queue&&target->token==row.token&&
   target->state==row.state?1:0;
  if(s&&s->count<TM_MAX)s->rows[s->count++]=row;
 }return 0;
}
static int debug_owned(U base){
#ifdef TM_TEST
 return debug_task_created&&W(base+8*72+24)==0x2419000;
#else
 return debug_task_created&&W(base+8*72+24)==(U)debug_worker;
#endif
}
int tm_collect(tm_snapshot*s,U own){U base,i,t,at,raw[16],backend,object;tm_row*r;int e;
 if(!s)return TM_E_CONTEXT;e=enter();if(e)return e;zero(s,sizeof(*s));base=W(0x22523f8);s->current=1;
 (void)windows(s,own,0);
 for(i=1;i<=8&&s->count<TM_MAX;i++){
  r=&s->rows[s->count++];t=base+i*72;r->kind=TM_TASK;r->id=i;r->entry=W(t+24);r->sp=W(t+16);r->top=W(t+20);
  r->state=R8(t+63);r->priority=R8(t+60);
  text(r->name,i==1?"桌面与应用界面":i==3?"USB磁盘服务":i==5?"音频服务":i==6?"系统空闲任务":"扩展任务");
  if(i==8&&debug_owned(base)){text(r->name,"USB Debug");r->token=debug_state;r->queue=debug_generation;r->can_end=debug_state==1||debug_state==2;}
 }
 e=leave(0);if(e)return e;
 /* Driver status calls run unlocked. Retain native handles; stopping a
  * channel does not free a handle still used by its owning application. */
 for(i=1;i<=10&&s->count<TM_MAX;i++){
  at=0x2319630+(i-1)*64;backend=W(at);object=W(at-4);if(backend>9)continue;
  zero(raw,sizeof(raw));if(!AUDIO(i,raw)||!(raw[0]&0xffff))continue;
  if(W(at)!=backend||W(at-4)!=object)continue;
  r=&s->rows[s->count++];r->kind=TM_AUDIO;r->id=i;r->token=backend;r->entry=object;
  r->state=raw[0]>>16;r->can_end=r->state==2||r->state==3;text(r->name,"音频通道");
 }return 0;
}
int tm_end(const tm_row*r,U own){U base,at;int e,allowed;
 if(!r)return TM_E_STALE;e=enter();if(e)return e;base=W(0x22523f8);
 if(r->kind==TM_APP){allowed=windows(0,own,r);if(!allowed)return leave(TM_E_STALE);return leave(POST(r->id)?TM_E_IO:TM_OK);}
 if(r->kind==TM_TASK){
  if(r->id!=8||!debug_owned(base))return leave(TM_E_PROTECTED);
  if(r->queue!=debug_generation)return leave(TM_E_STALE);
  if(debug_state!=1&&debug_state!=2)return leave(TM_E_STALE);
  e=leave(0);return e?e:STOP_DEBUG();
 }
 if(r->kind!=TM_AUDIO||r->id<1||r->id>10)return leave(TM_E_PROTECTED);
 at=0x2319630+(r->id-1)*64;
 if(W(at)!=r->token||W(at-4)!=r->entry||W(at)>9)return leave(TM_E_STALE);
 e=leave(0);if(e)return e;return STOP_AUDIO(r->id)?TM_OK:TM_E_IO;
}
const char *tm_state(const tm_row*r){
 if(r->kind==TM_APP)return "已打开";
 if(r->kind==TM_AUDIO)return r->state==2?"运行中":r->state==3?"已暂停":r->state==1?"已停止":"就绪";
 if(r->id==8&&r->entry&&r->token)return r->token==1?"启动中":r->token==2?"调试中":r->token==3?"停止中":r->token==5?"异常":"已退出";
 if(!r->entry||!r->state)return "未创建";
 if(r->state&16)return "已退出";
 if(r->state&8)return r->state&4?"等待/暂停":"已暂停";
 if(r->state&4)return "等待中";
 return r->id==1?"运行中":"就绪";
}
#ifndef TM_TEST
unsigned task_tools_menu(U a,U b,U c,U d){
 if(b==9&&tm_context()&&(W(0x23808f8)==6||W(0x23808f8)==7))W(0x23808f8)=7;
 return ((U(*)(U,U,U,U))0x203f9b0)(a,b,c,d);
}
#endif
