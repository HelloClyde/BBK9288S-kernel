/* SPDX-License-Identifier: Apache-2.0; builtin 160x240 resource manager.
 * The builder encodes non-ASCII string literals as GBK for the native GUI. */
#include "fm_native.h"
#include "runtime_settings.h"
#include "fm_gui_offsets.h"
typedef unsigned U;typedef int I;typedef unsigned char B;
typedef U(*F4)(U,U,U,U);typedef U(*F5)(U,U,U,U,U);
typedef U(*F11)(U,U,U,U,U,U,U,U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define API(off,a,b,c,d) ((F4)W(0x2000324+(off)))((U)(a),(U)(b),(U)(c),(U)(d))
#define G4(n,a,b,c,d) ((F4)W(0x2000324+FM_G_##n))((U)(a),(U)(b),(U)(c),(U)(d))
#define G5(n,a,b,c,d,e) ((F5)W(0x2000324+FM_G_##n))((U)(a),(U)(b),(U)(c),(U)(d),(U)(e))
#define ROWS 6
#define LIST_Y 48
#define ROW_H 18
#define LIST_END (LIST_Y+ROWS*ROW_H)
typedef struct {char path[FM_PATH];fm_info info;U selected;} Item;
typedef struct {U hwnd;I message;U wp,lp,time;I x,y;} Message;
typedef struct {U style,exstyle;const char*caption;U menu,icon,hosting;U(*proc)(U,U,U,U);I x,y,r,b;I background;U data;} Create;
typedef struct {const char*cls;U style;I x,y,w,h,id;const char*caption;U data,exstyle;} Control;
typedef struct {U style,exstyle;I x,y,w,h;const char*caption;U icon,menu;I count;Control*controls;U data;} Dialog;
typedef struct {char text[20];} MenuItem;
typedef struct {U count;MenuItem*items;U x,y,down,style,extended,selected,rectangle,liststyle;} Menu;
typedef struct {
 U window,quit,close_after,modal,scanning,find_open,search_mode,search_next_b;
 U count,capacity,position,scroll,offset,multi,sort,reverse,clip_count,clip_move,op_kind;
 I pressed_y,pressed_scroll;U pressed,dragged,job_active;
 U font,button_proc,buttons[8],button_state;
 char path[FM_PATH],input[FM_PATH],status[160],query[FM_PATH];
 char sources[FM_BATCH][FM_PATH],clipboard[FM_BATCH][FM_PATH];
 Item*items;fm_find find;fm_job job;
} Manager;
static Manager *m;
static U input_window,input_edit_proc;
static const char*input_caption;
volatile U resource_manager_diagnostic[24]={2};
static U window_proc(U,U,U,U);
static void zero(void*p,U n){B*b=p;while(n--)*b++=0;}
static U len(const char*s){U n=0;while(s[n])n++;return n;}
/* These small quotients avoid a compiler-runtime division dependency. */
static U quotient(U n,U d){U q=0;while(n>=d){n-=d;q++;}return q;}
static void text_copy(char*d,const char*s,U cap){U i=0;while(s[i]&&i+1<cap){d[i]=s[i];i++;}d[i]=0;}
static U charbytes(const char*s){B a=(B)s[0],b=(B)s[1];return a>=0x81&&a<=0xfe&&b>=0x40&&b<=0xfe&&b!=0x7f?2u:1u;}
static void append(char*d,const char*s,U cap){U n=len(d);if(n<cap)text_copy(d+n,s,cap-n);}
static void number(char*d,U n,U cap){char tmp[11];U i=0,k=len(d);do{tmp[i++]=(char)('0'+n%10);n/=10;}while(n);while(i&&k+1<cap)d[k++]=tmp[--i];d[k]=0;}
static void status(const char*s){text_copy(m->status,s,sizeof(m->status));}
static void repaint(void){G4(InvalidateRect,m->window,0,1,0);}
static void diag(void){U i,n=0;for(i=0;i<m->count;i++)n+=m->items[i].selected!=0;
 resource_manager_diagnostic[1]=m->window;resource_manager_diagnostic[2]=(U)m->path;
 resource_manager_diagnostic[3]=m->count;resource_manager_diagnostic[4]=m->position;
 resource_manager_diagnostic[5]=n;resource_manager_diagnostic[6]=m->multi;
 resource_manager_diagnostic[7]=m->clip_count;resource_manager_diagnostic[8]=m->clip_move;
 resource_manager_diagnostic[9]=m->job.state;resource_manager_diagnostic[10]=m->job.op;
 resource_manager_diagnostic[11]=(U)m->job.error;resource_manager_diagnostic[12]=m->job.files;
 resource_manager_diagnostic[13]=m->job.bytes;resource_manager_diagnostic[14]=(U)m->status;
 resource_manager_diagnostic[15]=m->scanning;resource_manager_diagnostic[20]=m->sort;resource_manager_diagnostic[21]=m->reverse;
}
static U dialog_message(const char*message,U style){U result=G4(MessageBox,m?m->window:0,message,"资源管理",style);API(0x54c,0,0,0,0);return result;}
static void error_message(I e){char s[100];text_copy(s,"操作未完成（",sizeof(s));number(s,(U)(e<0?-e:e),sizeof(s));append(s,"）",sizeof(s));
 if(e==FM_E_SAME)text_copy(s,"源与目标相同，或目标位于源目录内。",sizeof(s));
 if(e==FM_E_PATH)text_copy(s,"名称/路径无效，或选中了重复、父子项目。",sizeof(s));
 if(e==FM_E_TYPE)text_copy(s,"目标已有不同类型项目，或目录名称已存在。",sizeof(s));
 if(e==FM_E_DEPTH)text_copy(s,"目录层数超过32层，操作已停止。",sizeof(s));
 if(e==FM_E_RECOVERY)text_copy(s,"清理未完成，保留了恢复文件。请核对目标目录。",sizeof(s));
 status(s);dialog_message(s,0);
}
static int compare(const Item*a,const Item*b){U ad=a->info.attr&FM_DIR,bd=b->info.attr&FM_DIR,x,y;const B*p,*q;I r=0;
 if(!!ad!=!!bd)return ad?-1:1;
 if(m->sort==1){x=a->info.size;y=b->info.size;r=x<y?-1:x>y;}
 if(m->sort==2){x=(a->info.date<<16)|a->info.time;y=(b->info.date<<16)|b->info.time;r=x<y?-1:x>y;}
 if(!r){p=(const B*)a->path;q=(const B*)b->path;while(*p&&*q){
  U pn=charbytes((const char*)p),qn=charbytes((const char*)q);
  x=*p;y=*q;if(pn==1&&x>='A'&&x<='Z')x+=32;if(qn==1&&y>='A'&&y<='Z')y+=32;
  if(x!=y){r=x<y?-1:1;break;}if(pn==2&&qn==2&&p[1]!=q[1]){r=p[1]<q[1]?-1:1;break;}p+=pn;q+=qn;
 }if(!r)r=*p?1:*q?-1:0;}
 return m->reverse?-r:r;
}
static void swap(U a,U b){Item tmp=m->items[a];m->items[a]=m->items[b];m->items[b]=tmp;}
static void sift(U root,U n){U child;while((child=root*2+1)<n){if(child+1<n&&compare(&m->items[child],&m->items[child+1])<0)child++;
 if(compare(&m->items[root],&m->items[child])>=0)break;swap(root,child);root=child;}}
static void sort_items(void){U i;if(m->count<2)return;for(i=m->count/2;i;i--)sift(i-1,m->count);for(i=m->count;i>1;i--){swap(0,i-1);sift(0,i-1);}m->position=m->scroll=0;}
static int add_item(const char*path,const fm_info*info){Item*new_items;U cap;
 if(m->count==m->capacity){cap=m->capacity?m->capacity*2:128;
  if(cap>8192)return -1;
  new_items=(Item*)((F4)W(W(0x2000210)+12))((U)m->items,cap*sizeof(Item),0,0);
  if(!new_items)return -1;m->items=new_items;m->capacity=cap;
 }
 text_copy(m->items[m->count].path,path,FM_PATH);m->items[m->count].info=*info;m->items[m->count].selected=0;m->count++;return 0;
}
static void stop_scan(void){if(m->find_open){(void)fm_native_fs.find_close(0,&m->find);m->find_open=0;}m->scanning=0;}
static void browse(void){stop_scan();m->count=m->position=m->scroll=m->offset=m->search_mode=0;m->scanning=1;status("正在读取目录…");}
static void scan_step(void){fm_entry e;char path[FM_PATH];int r;U i;
 for(i=0;i<8&&m->scanning;i++){
  r=m->find_open?fm_native_fs.next(0,&m->find,&e):fm_native_fs.first(0,m->path,&m->find,&e);
  if(r<=0){stop_scan();sort_items();status(r<0?"目录读取失败，请检查磁盘。":"");break;}
  m->find_open=1;
  if((e.name[0]=='.'&&!e.name[1])||(e.name[0]=='.'&&e.name[1]=='.'&&!e.name[2]))continue;
  if(!fm_join(path,m->path,e.name)){status("路径过长，部分项目未显示。");continue;}
  if(add_item(path,&e.info)){stop_scan();sort_items();status("可用内存不足，目录仅显示部分项目。");}
 }
}
static U popup(const char*const*labels,U count){MenuItem items[14];Menu menu;U owner=0,i;
 if(count>14)return ~0u;zero(items,sizeof(items));zero(&menu,sizeof(menu));
 for(i=0;i<count;i++)text_copy(items[i].text,labels[i],20);
 menu.count=count;menu.items=items;menu.x=4;menu.y=48;menu.down=1;menu.style=0x98800000u;menu.extended=8;
 m->modal=1;i=((F4)0x205e672)((U)&menu,(U)&owner,0,0);API(0x54c,0,0,0,0);m->modal=0;return i;
}
static U edit_proc(U hwnd,U msg,U wp,U lp){
 if(msg==0x10&&(wp&0xffff)==1){G4(EndDialog,input_window,2,0,0);return 0;}
 return ((F4)input_edit_proc)(hwnd,msg,wp,lp);
}
static U input_proc(U hwnd,U msg,U wp,U lp){U edit=0,result,i;static const U ids[]={11,1,2};
 if(msg==0x123||msg==0x120)edit=G4(GetDlgItem,hwnd,11,0,0);
 if(msg==0x123){input_window=hwnd;for(i=0;i<3;i++)if(!native_ui_control_font(G4(GetDlgItem,hwnd,ids[i],0,0),m->font)){G4(EndDialog,hwnd,2,0,0);return 0;}
  input_edit_proc=G4(GetWindowCallbackProc,edit,0,0,0);G4(SetWindowCallbackProc,edit,edit_proc,0,0);G4(SetWindowText,edit,m->input,0,0);((F4)0x2038024)(edit,0xf0c5,FM_PATH-1,0);G4(SetFocus,edit,0,0,0);return 0;}
 if(msg==0x120&&(wp>>16)==0){if((wp&0xffff)==1){G4(GetWindowText,edit,m->input,FM_PATH,0);G4(EndDialog,hwnd,1,0,0);return 0;}
  if((wp&0xffff)==2){G4(EndDialog,hwnd,2,0,0);return 0;}}
 if(msg==0x66||(msg==0x10&&(wp&0xffff)==1)){G4(EndDialog,hwnd,2,0,0);return 0;}
 result=G4(DefaultDialogProc,hwnd,msg,wp,lp);
 if(msg==0xb1||msg==0xb2||msg==0xb3)native_ui_caption(hwnd,m->font,input_caption,len(input_caption));return result;
}
static int input_box(const char*caption,const char*initial){
 Control controls[3]={{"edit",0x48010080,6,10,140,26,11,"",0,0},
  {"button",0x48010001,6,48,66,28,1,"确定",0,0},{"button",0x48010000,80,48,66,28,2,"取消",0,0}};
 Dialog dialog={0x30c00000,0,2,48,156,102,caption,0,0,3,controls,0};U result;
 text_copy(m->input,initial,FM_PATH);m->modal=1;input_caption=caption;
 result=G4(DialogBoxIndirectParam,&dialog,m->window,input_proc,0);API(0x54c,0,0,0,0);m->modal=0;return result==1;
}
static void visible(void){if(m->position<m->scroll)m->scroll=m->position;if(m->position>=m->scroll+ROWS)m->scroll=m->position-ROWS+1;}
static U collect(void){U i,n=0;for(i=0;i<m->count;i++)if(m->items[i].selected){if(n==FM_BATCH)return ~0u;text_copy(m->sources[n++],m->items[i].path,FM_PATH);}
 if(!n&&m->count)text_copy(m->sources[n++],m->items[m->position].path,FM_PATH);return n;
}
static void run_job(U op,U count,const char*dest){int r=fm_job_start(&m->job,op,m->sources,count,dest);if(r){error_message(r);return;}m->job_active=1;m->op_kind=op;status("正在处理；退出键可取消");}
static void copy_selection(U cut){U i,n=collect();if(!n)return;if(n==~0u){dialog_message("一次最多选择256项；目录可整体复制。",0);return;}
 for(i=0;i<n;i++)text_copy(m->clipboard[i],m->sources[i],FM_PATH);m->clip_count=n;m->clip_move=cut;
 status(cut?"已剪切；进入目标目录后粘贴":"已复制；进入目标目录后粘贴");
}
static void paste(void){U i;if(!m->clip_count){dialog_message("剪贴板为空。",0);return;}
 for(i=0;i<m->clip_count;i++)text_copy(m->sources[i],m->clipboard[i],FM_PATH);
 run_job(m->clip_move?FM_MOVE:FM_COPY,m->clip_count,m->path);
}
static void make_new(void){const char*labels[]={"文件夹","空文件"};U choice=popup(labels,2);char path[FM_PATH];fm_info st;void*f;int r;
 if(choice>1||!input_box(choice?"新建空文件":"新建文件夹",""))return;
 if(!fm_join(path,m->path,m->input)){error_message(FM_E_PATH);return;}
 r=fm_native_fs.stat(0,path,&st);if(r){dialog_message(r>0?"同名项目已存在。":"无法检查目标路径。",0);return;}
 if(!choice)r=fm_native_fs.mkdir(0,path);else{f=fm_native_fs.open(0,path,"wb");r=f?fm_native_fs.close(0,f):-1;}
 if(r||fm_native_fs.sync(0))error_message(FM_E_IO);else browse();
}
static void rename_selected(void){char target[FM_PATH];if(!m->count)return;
 if(!input_box("重命名",fm_leaf(m->items[m->position].path)))return;
 text_copy(target,m->items[m->position].path,FM_PATH);fm_parent(target);
 if(!fm_join(target,target,m->input)){error_message(FM_E_PATH);return;}
 if(fm_equal(target,m->items[m->position].path))return;
 text_copy(m->sources[0],m->items[m->position].path,FM_PATH);run_job(FM_RENAME,1,target);
}
static void delete_selected(void){U n=collect();char prompt[100];if(!n)return;if(n==~0u){dialog_message("一次最多选择256项。",0);return;}
 text_copy(prompt,"删除所选 ",sizeof(prompt));number(prompt,n,sizeof(prompt));append(prompt," 项及其子目录？",sizeof(prompt));
 if(dialog_message(prompt,0x22)!=6)return;run_job(FM_DELETE,n,0);
}
static int search_found(void*unused,const char*p,const fm_info*i){(void)unused;return add_item(p,i);}
static void search(void){const char*scope[]={"当前目录","A盘","B盘","A+B盘"};U choice;int r;
 if(!input_box("搜索名称",m->query))return;text_copy(m->query,m->input,FM_PATH);
 choice=popup(scope,4);if(choice>3)return;
 if(choice==2&&!fm_native_drive(1)){dialog_message("未检测到可用SD卡。",0);return;}
 stop_scan();m->count=m->position=m->scroll=0;m->search_mode=1;m->search_next_b=choice==3;
 text_copy(m->sources[0],choice==0?m->path:choice==2?"B:\\":"A:\\",FM_PATH);
 r=fm_job_search(&m->job,m->sources,m->query,search_found,0);if(r){error_message(r);return;}
 m->job_active=1;m->op_kind=FM_SEARCH;status("正在搜索；退出键可取消");
}
static void select_all(void){U i,n=0;for(i=0;i<m->count;i++)n+=m->items[i].selected!=0;
 if(!n&&m->count>FM_BATCH){dialog_message("一次最多选择256项；可选择整个目录。",0);return;}
 for(i=0;i<m->count;i++)m->items[i].selected=!n;m->multi=1;
}
static void properties(void){char text[768];Item*i;U free_space[4],capacity;int r;
 text[0]=0;if(m->count){i=&m->items[m->position];append(text,i->path,sizeof(text));append(text,"\n",sizeof(text));
  append(text,i->info.attr&FM_DIR?"类型：文件夹\n":"类型：文件\n大小：",sizeof(text));
  if(!(i->info.attr&FM_DIR)){number(text,i->info.size,sizeof(text));append(text," 字节\n",sizeof(text));}
  if(i->info.attr&1)append(text,"只读 ",sizeof(text));if(i->info.attr&2)append(text,"隐藏 ",sizeof(text));if(i->info.attr&4)append(text,"系统 ",sizeof(text));
  if(i->info.date&&i->info.date<=65535){append(text,"\n修改：",sizeof(text));number(text,1980+(i->info.date>>9),sizeof(text));append(text,"-",sizeof(text));number(text,(i->info.date>>5)&15,sizeof(text));append(text,"-",sizeof(text));number(text,i->info.date&31,sizeof(text));}
 }
 r=fm_native_free(m->path[0]=='B',free_space);
 if(!r&&free_space[2]&&free_space[3]){capacity=free_space[2]*free_space[3];if(capacity&&free_space[1]<=~0u/capacity){append(text,"\n磁盘可用：",sizeof(text));number(text,free_space[1]*capacity/1024,sizeof(text));append(text," KiB",sizeof(text));}}
 if(!text[0])text_copy(text,"没有选中项目。",sizeof(text));dialog_message(text,0);
}
static void enter(void){if(!m->count)return;if(m->items[m->position].info.attr&FM_DIR){text_copy(m->path,m->items[m->position].path,FM_PATH);browse();}else properties();}
static void sort_menu(void){const char*labels[]={"名称升序","名称降序","大小升序","大小降序","时间升序","时间降序"};U n=popup(labels,6);if(n<6){m->sort=n/2;m->reverse=n&1;sort_items();}}
static void actions(void){const char*labels[]={"打开","新建…","复制","剪切","粘贴","更多…"};const char*more[]={"重命名","删除","全选/取消全选","清除选择","搜索…","排序…","属性"};U n,i;
 if(m->job_active||m->scanning)return;n=popup(labels,6);if(n==5){n=popup(more,7);if(n>=7)return;n+=5;}
 switch(n){case 0:enter();break;case 1:make_new();break;case 2:copy_selection(0);break;case 3:copy_selection(1);break;case 4:paste();break;case 5:rename_selected();break;case 6:delete_selected();break;case 7:select_all();break;case 8:for(i=0;i<m->count;i++)m->items[i].selected=0;break;case 9:search();break;case 10:sort_menu();break;case 11:properties();break;default:break;}
}
static void drive(U d){if(m->job_active)return;if(!fm_native_drive(d)){dialog_message("未检测到可用SD卡。",0);return;}text_copy(m->path,d?"B:\\":"A:\\",FM_PATH);browse();}
static void row_click(I y){U index;if(y<LIST_Y||y>=LIST_END)return;index=m->scroll+quotient((U)(y-LIST_Y),ROW_H);if(index>=m->count)return;m->position=index;m->offset=0;
 if(m->multi)m->items[index].selected=!m->items[index].selected;
}
static void command(U n){resource_manager_diagnostic[22]=n;resource_manager_diagnostic[23]++;if(m->job_active){if(n==7)fm_job_cancel(&m->job);return;}
 if(m->scanning){if(n==7){stop_scan();status("已停止读取目录。");}return;}
 switch(n){case 0:drive(0);break;case 1:drive(1);break;case 2:fm_parent(m->path);browse();break;case 3:actions();break;
 case 4:m->multi=!m->multi;break;case 5:select_all();break;case 6:paste();break;case 7:browse();break;}
}
static void print(U dc,I x,I y,const char*s,U maxbytes){U n=0,k;while(s[n]){k=charbytes(s+n);if(n+k>maxbytes)break;n+=k;}G5(TextOutLen,dc,x,y,s,n);}
static void fill(U dc,I x,I y,I w,I h,U color){G4(SetBrushColor,dc,color,0,0);G5(FillBox,dc,x,y,w,h);}
static void outline(U dc,I x,I y,I w,I h,U color){fill(dc,x,y,w,1,color);fill(dc,x,y+h-1,w,1,color);fill(dc,x,y,1,h,color);fill(dc,x+w-1,y,1,h,color);}
static void icon(U dc,I x,I y,U folder,U fg,U bg){if(folder){outline(dc,x,y+2,13,9,fg);fill(dc,x+1,y,6,3,fg);fill(dc,x+1,y+4,11,6,bg);}
 else{outline(dc,x+2,y,9,12,fg);fill(dc,x+7,y,4,3,bg);fill(dc,x+7,y+2,4,1,fg);fill(dc,x+7,y,1,3,fg);fill(dc,x+4,y+5,5,1,fg);fill(dc,x+4,y+8,5,1,fg);}}
static void elide(U dc,I x,I y,const char*s,U maxbytes){U n=0,k;char line[32];while(s[n]){k=charbytes(s+n);if(n+k>maxbytes)break;n+=k;}
 if(s[n]){n=0;while(s[n]){k=charbytes(s+n);if(n+k>maxbytes-3)break;n+=k;}text_copy(line,s,n+1);append(line,"...",sizeof(line));print(dc,x,y,line,maxbytes);}else print(dc,x,y,s,maxbytes);
}
static void buttons(void){U i,state=(!!m->job_active)|((!!m->scanning)<<1)|(m->multi<<2)|((!!m->clip_count)<<3)|((m->path[0]=='B')<<4);
 const char*labels[]={"A盘","B盘","上级","菜单",m->multi?"单选":"多选","全选","粘贴",m->job_active||m->scanning?"取消":"刷新"};
 if(state==m->button_state)return;m->button_state=state;
 for(i=0;i<8;i++){G4(SetWindowText,m->buttons[i],labels[i],0,0);API(0x9c,m->buttons[i],i==7||(!(state&3)&&(i!=6||m->clip_count)),0,0);}
}
static U button_proc(U hwnd,U msg,U wp,U lp){if(m&&msg==0x10)return window_proc(m->window,msg,wp,lp);
 /* The ROM sends a separate double-down message for a repeated tap.
  * Push buttons should treat it as another normal press. */
 return m?((F4)m->button_proc)(hwnd,msg==3?1:msg,wp,lp):0;}
static int create_buttons(void){U i,h;const char*labels[]={"A盘","B盘","上级","菜单","多选","全选","粘贴","刷新"};
 for(i=0;i<8;i++){h=((F11)W(0x2000324+0x1a4))((U)"button",(U)labels[i],0x48010000,0,100+i,2+(i%4)*39,i<4?2:176,37,24,m->window,0);
  if(!h||h==~0u)return 0;m->buttons[i]=h;if(!native_ui_control_font(h,m->font))return 0;
  m->button_proc=G4(GetWindowCallbackProc,h,0,0,0);G4(SetWindowCallbackProc,h,button_proc,0,0);
 }m->button_state=~0u;return 1;
}
static void paint(void){U dc=G4(BeginPaint,m->window,0,0,0),white=G4(RGB2Pixel,dc,255,255,255),black=G4(RGB2Pixel,dc,0,0,0),gray=G4(RGB2Pixel,dc,190,190,190);U row,index,i,selected=0,fg,bg,old;I y,x,thumb;char line[64];const char*name;
 old=API(0x4a8,dc,m->font,0,0);G4(SetBkMode,dc,0,0,0);API(0x334,dc,white,0,0);fill(dc,0,0,160,200,white);G4(SetTextColor,dc,black,0,0);
 name=m->path;i=len(name);if(i>25){while(i>20&&*name){name+=charbytes(name);i=len(name);}line[0]=m->path[0];line[1]=':';line[2]=0;append(line,"...",sizeof(line));append(line,name,sizeof(line));name=line;}print(dc,4,31,name,25);
 fill(dc,4,45,148,1,gray);fill(dc,4,157,148,1,gray);
 for(row=0;row<ROWS;row++){index=m->scroll+row;if(index>=m->count)break;y=LIST_Y+(I)row*ROW_H;bg=index==m->position?black:white;fg=index==m->position?white:black;
  fill(dc,3,y,147,ROW_H,bg);G4(SetTextColor,dc,fg,0,0);API(0x334,dc,bg,0,0);x=6;
  if(m->multi||m->items[index].selected){outline(dc,6,y+4,10,10,fg);if(m->items[index].selected){fill(dc,8,y+8,2,2,fg);fill(dc,10,y+10,2,2,fg);fill(dc,12,y+6,2,4,fg);}x=20;}
  icon(dc,x,y+3,m->items[index].info.attr&FM_DIR,fg,bg);
  name=m->search_mode?m->items[index].path:fm_leaf(m->items[index].path);i=0;while(i<m->offset&&name[i])i+=charbytes(name+i);elide(dc,x+18,y+3,name+i,x==6?21:18);
 }
 API(0x334,dc,white,0,0);if(!m->count){icon(dc,70,81,1,gray,white);G4(SetTextColor,dc,gray,0,0);print(dc,48,104,m->scanning?"正在读取…":"暂无项目",16);}
 if(m->count>ROWS){fill(dc,153,LIST_Y,1,ROWS*ROW_H,gray);thumb=(I)quotient(ROWS*ROWS*ROW_H,m->count);if(thumb<10)thumb=10;y=LIST_Y+(I)quotient((ROWS*ROW_H-thumb)*m->scroll,m->count-ROWS);fill(dc,152,y,3,thumb,black);}
 for(i=0;i<m->count;i++)selected+=m->items[i].selected!=0;
 line[0]=0;number(line,m->count,sizeof(line));append(line,"项",sizeof(line));
 if(m->job_active||m->scanning){append(line,"  ",sizeof(line));append(line,m->job_active?"处理中…":"读取中…",sizeof(line));}
 else if(selected){append(line,"  已选",sizeof(line));number(line,selected,sizeof(line));append(line,"项",sizeof(line));}
 else if(m->clip_count){append(line,m->clip_move?"  待剪切":"  待复制",sizeof(line));number(line,m->clip_count,sizeof(line));append(line,"项",sizeof(line));}
 else if(m->status[0]){append(line,"  ",sizeof(line));append(line,m->status,sizeof(line));}
 G4(SetTextColor,dc,black,0,0);elide(dc,4,161,line,25);API(0x4a8,dc,old,0,0);G4(EndPaint,m->window,dc,0,0);buttons();native_ui_caption(m->window,m->font,"资源管理",8);
}
static void tick(void){U state,i,n;fm_info st;const char*choices[]={"覆盖","跳过","全部覆盖","全部跳过","取消操作"};
 if(m->modal)return;
 if(m->scanning){scan_step();repaint();}
 if(m->job_active){for(i=0;i<4;i++){state=fm_job_step(&m->job);if(state!=FM_RUNNING)break;}
  if(state==FM_CONFLICT){status(fm_leaf(m->job.frames[m->job.depth].dest));n=popup(choices,5);fm_job_resolve(&m->job,n<5?n+1:FM_ABORT);}
  else if(state!=FM_RUNNING){
   if(m->op_kind==FM_SEARCH&&state==FM_DONE&&m->search_next_b&&fm_native_drive(1)){m->search_next_b=0;text_copy(m->sources[0],"B:\\",FM_PATH);fm_job_search(&m->job,m->sources,m->query,search_found,0);return;}
   m->job_active=0;m->search_next_b=0;
   if(m->op_kind==FM_SEARCH){sort_items();status(state==FM_DONE?"搜索完成":state==FM_CANCELLED?"搜索已取消":"搜索未完成，已保留找到的项目");}
   else{if(m->clip_move){n=0;for(i=0;i<m->clip_count;i++)if(fm_native_fs.stat(0,m->clipboard[i],&st)==1){if(n!=i)text_copy(m->clipboard[n],m->clipboard[i],FM_PATH);n++;}m->clip_count=n;}browse();}
   if(state==FM_FAILED)error_message(m->job.error);
  }repaint();
 }
 if(m->close_after&&!m->job_active){stop_scan();m->quit=1;}
 diag();
}
static U window_proc(U hwnd,U message,U wp,U lp){U scan=wp&0xffff;I x=(I)(short)(lp&0xffff),y=(I)(short)(lp>>16);
 resource_manager_diagnostic[16]=message;resource_manager_diagnostic[17]=wp;
 if(!m)return G4(DefaultMainWinProc,hwnd,message,wp,lp);
 if(message==0x60){m->window=hwnd;return 0;}
 if(message==0xb1){paint();return 0;}
 if(message==0xb2||message==0xb3){U result=G4(DefaultMainWinProc,hwnd,message,wp,lp);native_ui_caption(hwnd,m->font,"资源管理",8);return result;}
 if(message==0x144){tick();return 0;}
 if(message==0x66){if(m->job_active){m->close_after=1;fm_job_cancel(&m->job);}else{stop_scan();m->quit=1;}return 0;}
 if(message==1){if(y<LIST_Y||y>=LIST_END)return G4(DefaultMainWinProc,hwnd,message,wp,lp);m->pressed=1;m->dragged=0;m->pressed_y=y;m->pressed_scroll=(I)m->scroll;return 0;}
 if(message==4&&m->pressed&&m->pressed_y>=LIST_Y&&m->pressed_y<LIST_END){I diff=m->pressed_y-y,pos=m->pressed_scroll+(diff<0?-(I)quotient((U)-diff,ROW_H):(I)quotient((U)diff,ROW_H)),max=m->count>ROWS?(I)m->count-ROWS:0;if(diff>8||diff< -8)m->dragged=1;if(pos<0)pos=0;if(pos>max)pos=max;m->scroll=(U)pos;repaint();return 0;}
 if(message==2){if(!m->pressed)return G4(DefaultMainWinProc,hwnd,message,wp,lp);if(!m->dragged&&!m->job_active&&!m->scanning)row_click(y);m->pressed=0;repaint();diag();return 0;}
 if(message==3&&!m->job_active&&!m->scanning&&y>=LIST_Y&&y<LIST_END&&m->scroll+quotient((U)(y-LIST_Y),ROW_H)<m->count){row_click(y);enter();repaint();return 0;}
 if(message==3&&(y<LIST_Y||y>=LIST_END))return G4(DefaultMainWinProc,hwnd,1,wp,lp);
 if(message==0x120&&(wp>>16)==0&&(wp&0xffff)>=100&&(wp&0xffff)<108){command((wp&0xffff)-100);repaint();diag();return 0;}
 if(message==0x10){
  if(m->job_active){if(scan==1)fm_job_cancel(&m->job);return 0;}
  if(scan==1){if(m->scanning){stop_scan();status("已停止读取目录。");}else if(len(m->path)>3||m->search_mode){fm_parent(m->path);browse();}else m->quit=1;}
  else if(!m->scanning){if(scan==103&&m->position)m->position--;else if(scan==108&&m->position+1<m->count)m->position++;
   else if(scan==104)m->position=m->position>ROWS?m->position-ROWS:0;
   else if(scan==109&&m->count)m->position=m->position+ROWS<m->count?m->position+ROWS:m->count-1;
   else if(scan==105&&m->offset)m->offset--;
   else if(scan==106)m->offset++;
   else if(scan==28)enter();else if(scan==57&&m->count)m->items[m->position].selected=!m->items[m->position].selected;
   else if(scan==59)actions();else if(scan==111)delete_selected();else if(scan==63)browse();
  }visible();repaint();diag();return 0;
 }
 if(message==0x7fd){dialog_message("双击/确定进入目录；空格切换选择。菜单提供新建、复制、剪切、粘贴、改名、删除、搜索和排序。A/B按钮切换磁盘；跨盘移动先复制校验。退出键可取消进行中的操作。",0);return 0;}
 return G4(DefaultMainWinProc,hwnd,message,wp,lp);
}
extern int d88_file_pending(void);
unsigned resource_manager_busy(void){return m!=0;}
unsigned resource_manager(U a,U b,U c,U d){Create create;Message msg;U window,sort,reverse,saved[5],screen_font,result=0;char last[FM_PATH];(void)a;(void)b;(void)c;(void)d;
 if(m)return 0;if(d88_file_pending()){G4(MessageBox,0,"Debug 文件传输正在进行，请完成或取消后再打开资源管理。","资源管理",0);return ~0u;}if(!fm_native_ready())return ~0u;
 (void)runtime_settings_load();
 m=(Manager*)((F4)0x20972b4)(sizeof(*m),0,0,0);if(!m){G4(MessageBox,0,"可用内存不足。","资源管理",0);return ~0u;}
 zero(m,sizeof(*m));fm_job_init(&m->job,&fm_native_fs);text_copy(m->path,"A:\\",FM_PATH);
 saved[0]=W(0x22930e0);saved[1]=W(0x22930e4);saved[2]=W(0x23806e0);saved[3]=*(volatile B*)0x2380484;saved[4]=*(volatile B*)0x23806e4;
 API(0x54c,0,0,0,0);screen_font=W(0x2292a08+0x54);m->font=G4(SetHdcFont,0x2292a08,0,0,0);API(0x4a8,0x2292a08,screen_font,0,0);
 if(!m->font){result=~0u;goto release;}
 if(runtime_settings.flags&RS_DIRECTORY){fm_info info;const char*p=runtime_settings.directory;
  if(fm_native_drive(p[0]=='B')&&fm_native_fs.stat(0,p,&info)==1&&(info.attr&FM_DIR))text_copy(m->path,p,FM_PATH);}
 if(runtime_settings.flags&RS_SORT){m->sort=runtime_settings.sort;m->reverse=runtime_settings.reverse;}
 zero(&create,sizeof(create));
 create.style=0x38c00000;create.exstyle=2;create.caption="资源管理";create.proc=window_proc;create.r=160;create.b=220;
 window=G4(CreateMainWindow,&create,0,0,0);if(!window||window==~0u){result=~0u;goto release;}
 m->window=window;if(!native_ui_control_font(window,m->font)||!create_buttons()){m->quit=1;result=~0u;}G4(SetActiveWindow,window,0,0,0);G4(SetTimer,window,91,1,0);browse();diag();
 while(!m->quit){I result=(I)G4(GetMessage,&msg,window,0,0);resource_manager_diagnostic[18]=(U)result;if(result<=0)break;G4(TranslateMessage,&msg,0,0,0);G4(DispatchMessage,&msg,0,0,0);}
 resource_manager_diagnostic[19]=m->quit;
 G4(KillTimer,window,91,0,0);stop_scan();if(m->job_active){fm_job_cancel(&m->job);fm_job_step(&m->job);}
 G4(DestroyMainWindow,window,0,0,0);G4(MainWindowCleanup,window,0,0,0);
release:
 text_copy(last,m->path,FM_PATH);sort=m->sort;reverse=m->reverse;
 if(m->font)API(0x498,m->font,0,0,0);W(0x22930e0)=saved[0];W(0x22930e4)=saved[1];W(0x23806e0)=saved[2];*(volatile B*)0x2380484=(B)saved[3];*(volatile B*)0x23806e4=(B)saved[4];
 if(m->items)((F4)W(W(0x2000210)+4))((U)m->items,0,0,0);((F4)W(W(0x2000210)+4))((U)m,0,0,0);m=0;
 resource_manager_diagnostic[1]=0;if(!result)runtime_remember(last,sort,reverse);return result;
}
