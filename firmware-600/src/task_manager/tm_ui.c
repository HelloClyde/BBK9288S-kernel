/* SPDX-License-Identifier: Apache-2.0; builtin 160x240 task manager. */
#include "tm_native.h"
#include "fm_gui_offsets.h"
typedef unsigned U;typedef int I;typedef unsigned char B;
typedef U(*F4)(U,U,U,U);typedef U(*F5)(U,U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define G4(n,a,b,c,d) ((F4)W(0x2000324+FM_G_##n))((U)(a),(U)(b),(U)(c),(U)(d))
#define G5(n,a,b,c,d,e) ((F5)W(0x2000324+FM_G_##n))((U)(a),(U)(b),(U)(c),(U)(d),(U)(e))
typedef struct{U hwnd;I message;U wp,lp,time;I x,y;}Message;
typedef struct{U style,exstyle;const char*caption;U menu,icon,hosting;U(*proc)(U,U,U,U);I x,y,r,b;I background;U data;}Create;
typedef struct{U window,quit,modal,valid,tab,count,position,scroll,visible[TM_MAX],pressed,pending_app;tm_row pending;tm_snapshot snapshot;char status[96];}Manager;
static Manager*m;
volatile U task_manager_diagnostic[16]={1};
static void zero(void*p,U n){B*b=p;while(n--)*b++=0;}
static U length(const char*s){U n=0;while(s[n])n++;return n;}
static void append(char*d,const char*s,U cap){U n=length(d);while(*s&&n+1<cap)d[n++]=*s++;d[n]=0;}
static void number(char*d,U v,U cap){char b[12];U n=0;do{b[n++]=(char)('0'+v%10);v/=10;}while(v);while(n){char c[2]={b[--n],0};append(d,c,cap);}}
static void hex(char*d,U v,U cap){I i;append(d,"0x",cap);for(i=7;i>=0;i--){char c[2]={"0123456789ABCDEF"[(v>>(i*4))&15],0};append(d,c,cap);}}
static void status(const char*s){m->status[0]=0;append(m->status,s,sizeof(m->status));}
static void diag(void){task_manager_diagnostic[1]=m->window;task_manager_diagnostic[2]=(U)&m->snapshot;
 task_manager_diagnostic[3]=m->tab;task_manager_diagnostic[4]=m->count;task_manager_diagnostic[5]=m->position;
 task_manager_diagnostic[6]=m->valid;task_manager_diagnostic[7]++;
}
static void repaint(void){G4(InvalidateRect,m->window,0,1,0);}
static void visible(void){if(m->position>=m->count)m->position=m->count?m->count-1:0;
 if(m->position<m->scroll)m->scroll=m->position;if(m->position>=m->scroll+6)m->scroll=m->position-5;}
static void refresh(void){U i,old_id=0,old_kind=0;int e;tm_row*r;
 if(m->valid&&m->position<m->count){r=&m->snapshot.rows[m->visible[m->position]];old_id=r->id;old_kind=r->kind;}
 e=tm_collect(&m->snapshot,m->window);m->valid=e==0;task_manager_diagnostic[8]=(U)e;
 if(e){status("暂时无法读取任务状态。");diag();return;}m->count=0;
 for(i=0;i<m->snapshot.count;i++){r=&m->snapshot.rows[i];
  if((m->tab==0&&r->kind==TM_APP)||(m->tab==2&&r->kind==TM_TASK)||
   (m->tab==1&&(r->kind==TM_AUDIO||(r->kind==TM_TASK&&r->id==8&&((r->token>=1&&r->token<=3)||r->token==5))))){
   if(r->id==old_id&&r->kind==old_kind)m->position=m->count;m->visible[m->count++]=i;
  }
 }visible();diag();
}
static void detail(void){char s[300]={0};tm_row*r;if(!m->valid||!m->count)return;r=&m->snapshot.rows[m->visible[m->position]];
 append(s,r->name,sizeof(s));append(s,"\n状态：",sizeof(s));append(s,tm_state(r),sizeof(s));
 if(r->kind==TM_TASK){append(s,"\n任务ID：",sizeof(s));number(s,r->id,sizeof(s));append(s,"\n优先级：",sizeof(s));number(s,r->priority,sizeof(s));
  append(s,"\n保存SP：",sizeof(s));hex(s,r->sp,sizeof(s));}
 else if(r->kind==TM_AUDIO){append(s,"\n通道：",sizeof(s));number(s,r->id,sizeof(s));}
 append(s,r->can_end?(r->kind==TM_APP?"\n可请求应用自行退出。":"\n可停止此后台服务。"):
  "\n系统任务受保护，或尚未运行。",sizeof(s));
 m->modal=1;G4(MessageBox,m->window,s,"任务详情",0);m->modal=0;
}
static void end_selected(void){tm_row row;char s[140]={0};int e;if(!m->valid||!m->count)return;row=m->snapshot.rows[m->visible[m->position]];
 if(!row.can_end){m->modal=1;G4(MessageBox,m->window,"此系统任务不能单独结束，或当前没有运行。","任务管理",0);m->modal=0;return;}
 append(s,row.kind==TM_APP?"请求退出：":"停止：",sizeof(s));append(s,row.name,sizeof(s));
 append(s,row.kind==TM_APP?"？\n未保存的内容可能丢失。":"？",sizeof(s));
 m->modal=1;e=(int)G4(MessageBox,m->window,s,"任务管理",0x22);m->modal=0;if(e!=6)return;
 /* Native applications share GUI1 and nested GetMessage loops. Close this
  * manager before posting WM_CLOSE, so their quit/cleanup runs in the owning
  * loop instead of being consumed by this nested loop. */
 if(row.kind==TM_APP){m->pending=row;m->pending_app=1;m->quit=1;return;}
 e=tm_end(&row,m->window);task_manager_diagnostic[9]=(U)e;task_manager_diagnostic[10]=row.kind;task_manager_diagnostic[11]=row.id;task_manager_diagnostic[12]++;
 if(e==0)status(row.kind==TM_APP?"已请求退出，等待应用处理。":row.kind==TM_AUDIO?"已发送音频停止请求。":"Debug已停止。");
 else status(e==TM_E_STALE?"任务已变化，请刷新后重试。":e==TM_E_PROTECTED?"此系统任务不能结束。":"停止未完成，请查看当前状态。");
 refresh();repaint();
}
static void print(U dc,I x,I y,const char*s,U max){U n=0,k;while(s[n]){B a=s[n],b=s[n+1];k=a>=0x81&&a<=0xfe&&b>=0x40&&b<=0xfe&&b!=0x7f?2:1;if(n+k>max)break;n+=k;}G5(TextOutLen,dc,x,y,s,n);}
static void fill(U dc,I x,I y,I w,I h,U color){G4(SetBrushColor,dc,color,0,0);G5(FillBox,dc,x,y,w,h);}
static void button(U dc,I x,I y,I width,const char*text,U black,U white){fill(dc,x,y,width,19,black);fill(dc,x+1,y+1,width-2,17,white);G4(SetTextColor,dc,black,0,0);print(dc,x+4,y+3,text,10);}
static void paint(void){U dc=G4(BeginPaint,m->window,0,0,0),white=G4(RGB2Pixel,dc,255,255,255),black=G4(RGB2Pixel,dc,0,0,0),i,index;tm_row*r;char s[80];
 G4(SetHdcFont,dc,0,0,0);G4(SetBkMode,dc,1,0,0);fill(dc,0,0,160,200,white);G4(SetTextColor,dc,black,0,0);
 for(i=0;i<3;i++)button(dc,(I)i*53,0,52,i==0?"应用":i==1?"后台":"系统",black,white);
 fill(dc,(I)m->tab*53,18,52,2,black);
 for(i=0;i<6;i++){index=m->scroll+i;if(index>=m->count)break;r=&m->snapshot.rows[m->visible[index]];s[0]=0;
  append(s,index==m->position?">":" ",sizeof(s));append(s,r->name,sizeof(s));
  if(r->kind==TM_AUDIO||r->kind==TM_TASK){append(s," #",sizeof(s));number(s,r->id,sizeof(s));}
  print(dc,1,23+(I)i*24,s,25);s[0]=0;append(s,tm_state(r),sizeof(s));
  append(s,r->can_end?(r->kind==TM_APP?"  可退出":"  可停止"):"  受保护",sizeof(s));print(dc,8,35+(I)i*24,s,24);
 }
 if(!m->count)print(dc,4,30,m->tab==1?"没有活动的后台服务。":"没有可显示的应用。",24);
 print(dc,1,166,m->status,26);
 for(i=0;i<4;i++)button(dc,(I)i*40,178,39,i==0?"详情":i==1?"结束":i==2?"刷新":"退出",black,white);
 G4(EndPaint,m->window,dc,0,0);
}
static void click(I x,I y){if(y<20){m->tab=(U)x/53;if(m->tab>2)m->tab=2;m->valid=0;m->position=m->scroll=0;refresh();}
 else if(y>=178){if(x<40)detail();else if(x<80)end_selected();else if(x<120)refresh();else m->quit=1;}
 else if(y>=22&&y<166){U index=m->scroll+(U)(y-22)/24;if(index<m->count)m->position=index;}
 diag();repaint();}
static U procedure(U hwnd,U msg,U wp,U lp){U scan=wp&65535;I x=(I)(short)lp,y=(I)(short)(lp>>16);
 if(!m)return G4(DefaultMainWinProc,hwnd,msg,wp,lp);
 if(msg==0x60){m->window=hwnd;return 0;}if(msg==0xb1){paint();return 0;}
 if(msg==0x66){m->quit=1;return 0;}
 if(msg==0x144&&!m->modal){refresh();repaint();return 0;}
 if(msg==1||msg==3){m->pressed=1;return 0;}if(msg==2){if(m->pressed)click(x,y);m->pressed=0;return 0;}
 if(msg==0x10){if(scan==1)m->quit=1;else if(scan==103&&m->position)m->position--;else if(scan==108&&m->position+1<m->count)m->position++;
  else if(scan==105||scan==106){m->tab=(m->tab+(scan==105?2:1))%3;m->valid=0;m->position=m->scroll=0;refresh();}
  else if(scan==28)detail();else if(scan==111)end_selected();else if(scan==63)refresh();visible();diag();repaint();return 0;}
 return G4(DefaultMainWinProc,hwnd,msg,wp,lp);
}
unsigned task_manager(U a,U b,U c,U d){Create create;Message msg;U window;int e=0;(void)a;(void)b;(void)c;(void)d;
 if(m||!tm_context())return ~0u;m=(Manager*)((F4)0x20972b4)(sizeof(*m),0,0,0);if(!m)return ~0u;
 zero(m,sizeof(*m));m->tab=1;zero(&create,sizeof(create));create.style=0x38c00000;create.caption="任务管理";create.proc=procedure;create.r=160;create.b=220;
 window=G4(CreateMainWindow,&create,0,0,0);if(!window||window==~0u){((F4)0x2097514)((U)m,0,0,0);m=0;return ~0u;}
 m->window=window;status("选择项目后查看详情或结束。");refresh();G4(SetActiveWindow,window,0,0,0);G4(SetTimer,window,92,10,0);
 while(!m->quit){I result=(I)G4(GetMessage,&msg,window,0,0);if(result<=0)break;G4(TranslateMessage,&msg,0,0,0);G4(DispatchMessage,&msg,0,0,0);}
 G4(KillTimer,window,92,0,0);G4(DestroyMainWindow,window,0,0,0);G4(MainWindowCleanup,window,0,0,0);
 if(m->pending_app){e=tm_end(&m->pending,0);task_manager_diagnostic[9]=(U)e;task_manager_diagnostic[10]=TM_APP;task_manager_diagnostic[11]=m->pending.id;task_manager_diagnostic[12]++;}
 ((F4)0x2097514)((U)m,0,0,0);m=0;task_manager_diagnostic[1]=0;return (U)e;
}
