/* SPDX-License-Identifier: Apache-2.0; extend the original System Settings.
 * The native icon list and dialog/button/static classes draw every control. */
#include "fm_native.h"
#include "runtime_settings.h"
#include "fm_gui_offsets.h"
typedef unsigned U;typedef int I;typedef unsigned char B;typedef U(*F4)(U,U,U,U);typedef U(*F5)(U,U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define G4(n,a,b,c,d) ((F4)W(0x2000324+FM_G_##n))((U)(a),(U)(b),(U)(c),(U)(d))
#define API(off,a,b,c,d) ((F4)W(0x2000324+(off)))((U)(a),(U)(b),(U)(c),(U)(d))
#define SEND(h,m,w,l) ((F4)0x2038024)((U)(h),(m),(U)(w),(U)(l))
typedef struct{const char*cls;U style;I x,y,w,h,id;const char*caption;U data,exstyle;}Control;
typedef struct{U style,exstyle;I x,y,w,h;const char*caption;U icon,menu;I count;Control*controls;U data;}Dialog;
typedef struct{U window,page,modal,speaker_proc,art_proc,mode_proc,time_proc,font;rs_config config;char labels[3][24],duration_text[8];}Settings;
static Settings*ui;
/* version, dialog, staged config, page, save result, native list count */
volatile U settings_ui_diagnostic[16]={2};
static const U durations[4]={1,3,5,10};
static void zero(void*p,U n){B*b=p;while(n--)*b++=0;}
static void text(char*d,const char*s,U cap){U i=0;while(s[i]&&i+1<cap){d[i]=s[i];i++;}d[i]=0;}
static U item(U id){return G4(GetDlgItem,ui->window,id,0,0);}
static void check(U id,U value){U h=item(id);if(h&&h!=~0u)SEND(h,0xf0f1,value,0);}
static U checked(U id){return SEND(item(id),0xf0f0,0,0)==1;}
static void body_font(void);
static void notice(const char*s){ui->modal=1;G4(MessageBox,ui->window,s,"系统设置",0);body_font();ui->modal=0;}
/* Native MSG_SETFONT is a no-op in this ROM. Use its native 12-dot system
 * body font only while our modal page is alive, then restore the exact font. */
static void body_font(void){API(0x54c,0,0,0,0);}
static const char*title(void){return ui->page==0?"电源管理":ui->page==1?"资源记忆":ui->page==2?"开机显示":"开机音乐";}
/* The ROM caption painter places 12-dot text too low in its 16-pixel bar.
 * Keep its frame/close button and repaint only the title's text rectangle. */
static void caption(U hwnd){U dc=0x2292a08,font,brush,mode,color,background,bar;
 /* GetDC/GetClientDC are clipped to client paint in this ROM. Only touch
  * our active, fixed-position title strip through the native screen DC. */
 if(API(0x144,0,0,0,0)!=hwnd)return;font=W(dc+0x54);
 bar=API(0x370,dc,100,5,0);API(0x4a8,dc,ui->font,0,0);brush=G4(SetBrushColor,dc,API(0x370,dc,100,20,0),0,0);
 /* Clear the old caption's two overhanging rows above the client area. */
 ((F5)W(0x2000324+FM_G_FillBox))(dc,2,18,136,2);
 G4(SetBrushColor,dc,bar,0,0);
 ((F5)W(0x2000324+FM_G_FillBox))(dc,2,2,136,16);
 background=API(0x334,dc,bar,0,0);mode=G4(SetBkMode,dc,0,0,0);color=G4(SetTextColor,dc,G4(RGB2Pixel,dc,255,255,255),0,0);
 ((F5)W(0x2000324+FM_G_TextOutLen))(dc,4,4,(U)title(),8);
 G4(SetTextColor,dc,color,0,0);API(0x334,dc,background,0,0);G4(SetBkMode,dc,mode,0,0);G4(SetBrushColor,dc,brush,0,0);
 API(0x4a8,dc,font,0,0);
}
static int control_fonts(void){static const U ids[]={1,2,11,12,13,25,31,32,40,50,80,81,90,91};U i,h,dc;
 /* Private client DCs retain the selected font through native BeginPaint.
  * The ROM's per-window font messages are no-ops. All controls borrow one
  * owned 12-dot LOGFONT; native controls own and free their private DCs. */
 for(i=0;i<sizeof(ids)/sizeof(ids[0]);i++){h=item(ids[i]);if(h&&h!=~0u){dc=API(0x320,h,0,0,0);
  if(!dc){dc=API(0x31c,h,0,0,0);if(!dc)return 0;W(h+0x3c)=dc;}
  API(0x4a8,dc,ui->font,0,0);}}return 1;
}
/* Native push-button interaction and frame, with a small monochrome speaker.
 * No Unicode glyph dependency; keyboard and touch still use BN_CLICKED. */
static U speaker(U hwnd,U msg,U wp,U lp){U result,dc,brush,y,x,first;static const unsigned short sound[16]={0x0,0x1000,0x2000,0x4480,0x48c0,0x90e0,0x90fc,0x90fc,0x90fc,0x90fc,0x90e0,0x48c0,0x4480,0x2000,0x1000,0x0};
 static const unsigned short picture[16]={0,0x7ffe,0x4002,0x4002,0x4062,0x40e2,0x41e2,0x43e2,0x41e2,0x40e2,0x4062,0x4002,0x7ffe,0x0180,0x07e0,0};const unsigned short*rows=ui&&ui->page==2?picture:sound;
 if(!ui||!ui->speaker_proc)return 0;result=((F4)ui->speaker_proc)(hwnd,msg,wp,lp);
 if(msg==0xb1){dc=API(0x308,hwnd,0,0,0);if(!dc)return result;brush=G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);
  for(y=0;y<16;y++){x=0;while(x<16){while(x<16&&!(rows[y]&(1u<<x)))x++;first=x;while(x<16&&(rows[y]&(1u<<x)))x++;if(x>first)((F5)W(0x2000324+FM_G_FillBox))(dc,6+first,6+y,x-first,1);}}
  G4(SetBrushColor,dc,brush,0,0);API(0x30c,dc,0,0,0);
 }return result;
}
static void art_box(U dc,I x,I y,I w,I h){((F5)W(0x2000324+FM_G_FillBox))(dc,(U)x,(U)y,(U)w,(U)h);}
static void art_ellipse(U dc,I x,I y,I w,I h){I row,col,first,dx,dy,ww=w*w,hh=h*h;
 for(row=0;row<h;row++){dy=2*row+1-h;first=-1;
  for(col=0;col<w;col++){dx=2*col+1-w;if(dx*dx*hh+dy*dy*ww<=ww*hh){if(first<0)first=col;}else if(first>=0)break;}
  if(first>=0)art_box(dc,x+first,y+row,col-first,1);
 }
}
static U option_button(U hwnd,U msg,U wp,U lp){U result,dc,brush,is_mode,old,row,col;static const B clock[8]={0x3c,0x42,0x89,0x89,0x99,0x81,0x42,0x3c};
 if(!ui)return 0;is_mode=hwnd==item(25);old=is_mode?ui->mode_proc:ui->time_proc;if(!old)return 0;result=((F4)old)(hwnd,msg,wp,lp);
 if(msg==0xb1){dc=API(0x308,hwnd,0,0,0);if(!dc)return result;brush=G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);
  if(is_mode){for(row=0;row<4;row++)art_box(dc,75+(I)row,12+(I)row,7-2*(I)row,1);}
  else for(row=0;row<8;row++)for(col=0;col<8;col++)if(clock[row]&(1u<<col))art_box(dc,3+(I)col,9+(I)row,1,1);
  G4(SetBrushColor,dc,brush,0,0);API(0x30c,dc,0,0,0);
 }return result;
}
/* A small, frameless music illustration in the LCD's native gray palette.
 * It is decoration: the static control has no focus or command action. */
static U music_art(U hwnd,U msg,U wp,U lp){U result,dc,brush;I x;
 if(!ui||!ui->art_proc)return 0;result=((F4)ui->art_proc)(hwnd,msg,wp,lp);
 if(msg==0xb1){dc=API(0x308,hwnd,0,0,0);if(!dc)return result;
  brush=G4(SetBrushColor,dc,G4(RGB2Pixel,dc,235,235,235),0,0);art_ellipse(dc,46,1,52,52);
  G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);
  if(ui->page==2){
   art_box(dc,46,11,48,33);G4(SetBrushColor,dc,G4(RGB2Pixel,dc,235,235,235),0,0);art_box(dc,48,13,44,29);
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);art_ellipse(dc,78,17,7,7);
   for(x=0;x<13;x++)art_box(dc,51+x,37-x/2,1,3+x/2);
   for(x=0;x<23;x++)art_box(dc,63+x,38-(11-(x>11?x-11:11-x)),1,2+(11-(x>11?x-11:11-x)));
   art_ellipse(dc,81,32,22,22);G4(SetBrushColor,dc,G4(RGB2Pixel,dc,255,255,255),0,0);
   for(x=0;x<9;x++)art_box(dc,89+x,37+x/2,1,11-x);
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);art_box(dc,18,18,17,24);
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,235,235,235),0,0);art_box(dc,22,20,9,20);
   for(x=20;x<40;x+=5){art_box(dc,19,x,2,2);art_box(dc,32,x,2,2);}
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);art_box(dc,118,17,14,18);
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,235,235,235),0,0);art_box(dc,120,19,10,14);
   G4(SetBrushColor,dc,G4(RGB2Pixel,dc,0,0,0),0,0);art_box(dc,108,7,1,5);art_box(dc,106,9,5,1);
  }else{
  art_ellipse(dc,52,34,14,9);art_ellipse(dc,76,29,14,9);
  art_box(dc,63,12,3,26);art_box(dc,87,7,3,27);
  for(x=63;x<90;x++)art_box(dc,x,12-(x-63)*5/26,1,5);
  art_ellipse(dc,21,30,9,6);art_box(dc,28,16,2,18);
  art_box(dc,30,16,6,2);art_box(dc,34,18,4,2);art_box(dc,36,20,2,5);
  art_ellipse(dc,115,32,9,6);art_box(dc,122,18,2,18);
  art_box(dc,124,18,5,2);art_box(dc,128,20,3,2);art_box(dc,130,22,2,5);
  art_box(dc,107,7,1,5);art_box(dc,105,9,5,1);art_box(dc,40,43,2,2);
  }
  G4(SetBrushColor,dc,brush,0,0);API(0x30c,dc,0,0,0);
 }return result;
}
static const char*file_label(U music){const char*p=music==2?ui->config.animation:music?ui->config.music:ui->config.picture;char*d=ui->labels[music];U n=0,k;
 if(!p[0])return music==2?"未选择GIF":music?"未选择音乐":"未选择图片";p=fm_leaf(p);
 while(p[n]){B a=(B)p[n];k=a>=0x81&&a<=0xfe&&p[n+1]?2:1;if(n+k>14)break;d[n]=p[n];if(k==2)d[n+1]=p[n+1];n+=k;}
 if(p[n]){d[n++]='.';d[n++]='.';d[n++]='.';}d[n]=0;return d;
}
static void refresh(void){U seconds;check(11,!!(ui->config.flags&RS_USB_LIGHT));check(12,!!(ui->config.flags&RS_DIRECTORY));check(13,!!(ui->config.flags&RS_SORT));
 if(ui->page==2){G4(SetWindowText,item(25),!(ui->config.flags&RS_PICTURE)?"原机默认":(ui->config.flags&RS_ANIMATION)?"GIF动画":"静态图片",0,0);
  G4(SetWindowText,item(90),(ui->config.flags&RS_PICTURE)?file_label((ui->config.flags&RS_ANIMATION)?2:0):"沿用原机显示",0,0);
  G4(SetWindowText,item(31),(ui->config.flags&RS_ANIMATION)?"选择GIF":"选择图片",0,0);
 }else if(ui->page==3){check(22,!!(ui->config.flags&RS_MUSIC));G4(SetWindowText,item(91),file_label(1),0,0);}
 if(ui->page==2){seconds=ui->config.seconds;
  ui->duration_text[0]=seconds>=10?'1':(char)('0'+seconds);ui->duration_text[1]=seconds>=10?'0':0;ui->duration_text[seconds>=10?2:1]=0;text(ui->duration_text+(seconds>=10?2:1),"秒",seconds>=10?6:7);
  /* Native GBK is generated from string literals, not UTF-8 char literals. */
  G4(SetWindowText,item(50),seconds==1?"1秒":seconds==3?"3秒":seconds==5?"5秒":seconds==10?"10秒":ui->duration_text,0,0);
 }
}
static void collect(void){U flags=ui->config.flags;
 if(ui->page==0)flags=(flags&~1u)|(checked(11)?RS_USB_LIGHT:0);
 else if(ui->page==1)flags=(flags&~6u)|(checked(12)?RS_DIRECTORY:0)|(checked(13)?RS_SORT:0);
 else if(ui->page==3){flags=(flags&~RS_MUSIC)|(checked(22)?RS_MUSIC:0);ui->config.music_seconds=BOOT_MUSIC_SECONDS;}ui->config.flags=flags;
}
static void duration(void){struct{char text[20];}items[4];struct{U count;void*items;U x,y,down,style,extended,selected,rectangle,liststyle;}menu;const char*labels[]={"1秒","3秒","5秒","10秒"};U i,owner=0;
 zero(items,sizeof(items));zero(&menu,sizeof(menu));for(i=0;i<4;i++)text(items[i].text,labels[i],20);
 menu.count=4;menu.items=items;menu.x=104;menu.y=108;menu.down=1;menu.style=0x98800000;menu.extended=8;ui->modal=1;
 i=((F4)0x205e672)((U)&menu,(U)&owner,0,0);body_font();ui->modal=0;if(i<4){if(ui->page==3)ui->config.music_seconds=durations[i];else ui->config.seconds=durations[i];}refresh();
}
static int choose(U music){char path[FM_PATH]={0};U info[8]={1,1,0,255,0,0,0,0},head,n,w,h;int valid;
 info[4]=(U)"A:\\";info[5]=(U)(music==2?"*.gif||":music?"*.mp3|*.wav||":"*.bmp||");ui->modal=1;
 n=API(0x5c0,ui->window,info,0,0);body_font();ui->modal=0;
 head=n==1?API(0x5e8,0,0,0,0):0;valid=0;
 if(n==1&&head){n=API(0x5c8,head,0,0,0);if(n>0&&n<FM_PATH){API(0x5cc,path,head,0,0);path[FM_PATH-1]=0;valid=1;}}
 if(head)API(0x5c4,head,0,0,0);if(!valid)return 0;
 if(path[0]!='A'){notice("请把开机文件放在A盘。");return 0;}
 valid=music==2?boot_animation_check(&fm_native_fs,path):music?boot_music_check(&fm_native_fs,path)>=0:boot_picture_check(&fm_native_fs,path,&w,&h);
 if(!valid){notice(music==2?"请选择160×240以内、至少两帧的GIF动画（最大1MiB）。":music?"请选择MP3或标准PCM WAV文件（最大8MB）。":"请选择24位未压缩BMP，尺寸不超过160×240。");return 0;}
 text(music==2?ui->config.animation:music?ui->config.music:ui->config.picture,path,FM_PATH);
 if(music==1)ui->config.flags|=RS_MUSIC;else{ui->config.flags|=RS_PICTURE;if(music==2)ui->config.flags|=RS_ANIMATION;else ui->config.flags&=~RS_ANIMATION;}return 1;
}
static void display_mode(void){struct{char text[20];}items[3];struct{U count;void*items;U x,y,down,style,extended,selected,rectangle,liststyle;}menu;const char*labels[]={"原机默认","静态图片","GIF动画"};U i,owner=0;
 zero(items,sizeof(items));zero(&menu,sizeof(menu));for(i=0;i<3;i++)text(items[i].text,labels[i],20);
 menu.count=3;menu.items=items;menu.x=8;menu.y=108;menu.down=1;menu.style=0x98800000;menu.extended=8;ui->modal=1;
 i=((F4)0x205e672)((U)&menu,(U)&owner,0,0);body_font();ui->modal=0;
 if(i<3){ui->config.flags&=~(RS_PICTURE|RS_ANIMATION);if(i){ui->config.flags|=RS_PICTURE;if(i==2)ui->config.flags|=RS_ANIMATION;
  if(!(i==2?ui->config.animation[0]:ui->config.picture[0])&&!choose(i==2?2:0))ui->config.flags&=~(RS_PICTURE|RS_ANIMATION);}}
 refresh();
}
static void save(void){collect();settings_ui_diagnostic[4]=runtime_settings_save(&ui->config);
 if(settings_ui_diagnostic[4])G4(EndDialog,ui->window,1,0,0);
 else notice("保存失败。请结束USB磁盘连接或文件传输后重试。");
}
static U proc(U hwnd,U msg,U wp,U lp){U id=wp&65535,i;
 if(!ui)return G4(DefaultDialogProc,hwnd,msg,wp,lp);
 if(msg==0x123){ui->window=hwnd;settings_ui_diagnostic[1]=hwnd;settings_ui_diagnostic[2]=(U)&ui->config;settings_ui_diagnostic[3]=ui->page;
  if(!control_fonts()){G4(EndDialog,hwnd,2,0,0);return 1;}if(ui->page>=2){U h=item(40);ui->speaker_proc=G4(GetWindowCallbackProc,h,0,0,0);G4(SetWindowCallbackProc,h,speaker,0,0);
   h=item(82);ui->art_proc=G4(GetWindowCallbackProc,h,0,0,0);G4(SetWindowCallbackProc,h,music_art,0,0);
   if(ui->page==2){h=item(25);ui->mode_proc=G4(GetWindowCallbackProc,h,0,0,0);G4(SetWindowCallbackProc,h,option_button,0,0);
    h=item(50);ui->time_proc=G4(GetWindowCallbackProc,h,0,0,0);G4(SetWindowCallbackProc,h,option_button,0,0);}}refresh();return 1;}
 if(msg==0xb1||msg==0xb2||msg==0xb3){U result=G4(DefaultDialogProc,hwnd,msg,wp,lp);caption(hwnd);return result;}
 if(msg==0x66||(msg==0x10&&id==1)){G4(EndDialog,hwnd,2,0,0);return 0;}
 if(msg==0x120&&!ui->modal&&(wp>>16)==0){
  if(id==1){save();return 0;}if(id==2){G4(EndDialog,hwnd,2,0,0);return 0;}
  if(id==11||id==12||id==13){collect();return 0;}
  if(id==25&&ui->page==2){display_mode();return 0;}
  if(id==22){collect();if(checked(22)&&!ui->config.music[0]&&!choose(1))ui->config.flags&=~RS_MUSIC;refresh();return 0;}
  if(id==31||id==32){collect();choose(id==32?1:(ui->config.flags&RS_ANIMATION)?2:0);refresh();return 0;}
  if(id==50&&ui->page==2){duration();return 0;}
  if(id==40){rs_config preview;collect();preview=ui->config;
   if(ui->page==3){preview.flags&=~(RS_PICTURE|RS_ANIMATION);preview.flags|=RS_MUSIC;}else preview.flags&=~RS_MUSIC;
   if(ui->page==2&&!(preview.flags&RS_PICTURE)){notice("原机默认沿用原来的启动显示，无自定义内容可预览。");return 0;}
   ui->modal=1;i=boot_media_preview(&preview);body_font();ui->modal=0;if(!i)notice(ui->page==3?"音乐不可用，请重新选择。":"显示文件不可用，请重新选择。");return 0;}

 }
 return G4(DefaultDialogProc,hwnd,msg,wp,lp);
}
unsigned runtime_settings_ui(U page,U parent,U c,U d){Settings local;Dialog dialog;Control controls[16];U n=0,result,load_result,saved_font,saved_sbc_font,saved_font_spec,saved_hdc_font,saved_hdc_pointer,screen_font;(void)c;(void)d;
 settings_ui_diagnostic[10]=page;settings_ui_diagnostic[11]=parent;settings_ui_diagnostic[13]=(U)ui;
 if(ui||page>3)return 0;load_result=runtime_settings_load();settings_ui_diagnostic[14]=load_result;if(!load_result){G4(MessageBox,parent,"A盘尚未就绪，或文件传输正在进行。","系统设置",0);return ~0u;}
 zero(&local,sizeof(local));zero(&dialog,sizeof(dialog));zero(controls,sizeof(controls));local.page=page;local.config=runtime_settings;ui=&local;
#define ADD(cls,style,x,y,w,h,id,label) do{Control v={(cls),(style),(x),(y),(w),(h),(id),(label),0,0};controls[n++]=v;}while(0)
 if(page==0){
  ADD("static",0x48000000,6,8,146,40,80,"USB供电时\n不自动待机或休眠");
  ADD("button",0x48010003,6,61,146,24,11,"USB供电背光常亮");
  ADD("static",0x48000000,6,103,146,52,81,"关闭常亮后，按原\n背光设置自动熄灭。");
 }else if(page==1){
  ADD("button",0x48010003,6,14,146,24,12,"记住上次目录");
  ADD("button",0x48010003,6,51,146,24,13,"记住排序方式");
  ADD("static",0x48000000,6,97,146,64,80,"退出资源管理时保存。\n目录或磁盘不可用时，\n返回A盘根目录。");
 }else if(page==2){
  ADD("static",0x48000000,8,4,144,56,82,"");
  ADD("button",0x48010000,8,64,88,28,25,"");
  ADD("button",0x48010000,104,64,44,28,50,"");
  ADD("button",0x48010000,8,96,140,28,31,"");
  ADD("static",0x4800000c,8,140,108,20,90,"");
  ADD("button",0x48010000,122,136,28,28,40,"");
 }else{
  ADD("static",0x48000000,8,4,144,56,82,"");
  ADD("button",0x48010003,8,64,140,24,22,"开机音乐");
  ADD("button",0x48010000,8,96,140,28,32,"选择音乐");
  ADD("static",0x4800000c,8,140,108,20,91,"");
  ADD("button",0x48010000,122,136,28,28,40,"");
 }
 ADD("button",0x48010001,6,168,66,28,1,"确定");ADD("button",0x48010000,84,168,66,28,2,"取消");
#undef ADD
 dialog.style=0x30c00000;dialog.x=0;dialog.y=0;dialog.w=160;dialog.h=220;dialog.caption=page==0?"电源管理":page==1?"资源记忆":page==2?"开机显示":"开机音乐";dialog.count=(I)n;dialog.controls=controls;
 saved_font=W(0x22930e4);saved_sbc_font=W(0x22930e0);saved_font_spec=*(volatile B*)0x2380484;saved_hdc_font=*(volatile B*)0x23806e4;saved_hdc_pointer=W(0x23806e0);body_font();
 screen_font=W(0x2292a08+0x54);local.font=G4(SetHdcFont,0x2292a08,0,0,0);API(0x4a8,0x2292a08,screen_font,0,0);
 settings_ui_diagnostic[15]=n;result=local.font?G4(DialogBoxIndirectParam,&dialog,parent,proc,0):~0u;
 /* DialogBox has destroyed its controls before the borrowed font is freed. */
 if(local.font)API(0x498,local.font,0,0,0);
 W(0x22930e4)=saved_font;W(0x22930e0)=saved_sbc_font;W(0x23806e0)=saved_hdc_pointer;*(volatile B*)0x2380484=(B)saved_font_spec;*(volatile B*)0x23806e4=(B)saved_hdc_font;
 if(parent&&parent!=~0u)G4(InvalidateRect,parent,0,1,0);
 settings_ui_diagnostic[12]=result;ui=0;settings_ui_diagnostic[1]=0;return result;
}
/* The original callback creates all eleven original icon items first.
 * Append using the same native listbox item ABI and original icon assets. */
U system_settings_proc(U hwnd,U msg,U wp,U lp){U result=((F4)0x205f73a)(hwnd,msg,wp,lp),list,count,i;struct{I position;const char*text;U flag,icon;}item;
 if(msg==0x60&&fm_native_context()){
  list=W(0x22f8574);if(list&&SEND(list,0xf18b,0,0)==11){
   const char*labels[]={"电源管理","资源记忆","开机显示","开机音乐"};const U icons[]={0x2211cc0,0x2210e50,0x2211270,0x22118a0};
   for(i=0;i<4;i++){item.position=-1;item.text=labels[i];item.flag=1;item.icon=icons[i];SEND(list,0xf180,0,&item);}
  }
  count=list?SEND(list,0xf18b,0,0):0;settings_ui_diagnostic[5]=count;
 }
 return result;
}
U system_settings_dispatch(U parent,U selection,U c,U d){U index;
 settings_ui_diagnostic[6]++;settings_ui_diagnostic[7]=selection;settings_ui_diagnostic[9]=fm_native_context();
 if(selection>=0x2000000&&selection<=0x27ffffc&&!(selection&3)){
  index=W(selection);settings_ui_diagnostic[8]=index;if(index>=11){if(index<=14&&fm_native_context())return runtime_settings_ui(index-11,parent,0,0);return 0;}
 }
 return ((F4)0x2061b6c)(parent,selection,c,d);
}
