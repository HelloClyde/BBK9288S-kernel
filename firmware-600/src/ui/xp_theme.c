/* SPDX-License-Identifier: Apache-2.0; Luna-inspired, four-gray native skin.
 * Paint only: the ROM retains hit testing, focus, commands and volume logic. */
#include "theme_config.h"
#include "theme_icons.h"
typedef unsigned U;typedef int I;typedef unsigned char B;
typedef U(*F4)(U,U,U,U);typedef U(*F5)(U,U,U,U,U);
typedef U(*F6)(U,U,U,U,U,U);typedef U(*F7)(U,U,U,U,U,U,U);typedef U(*F8)(U,U,U,U,U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define BYTE(a) (*(volatile B*)(a))
#define API(o,a,b,c,d) ((F4)W(0x2000324+(o)))((U)(a),(U)(b),(U)(c),(U)(d))
#define SCREEN 0x2292a08u
static U ready,font,in_start,button_proc,clock_painted;
static I pressed=-1;
/* ready, persistent font, frames, captions, start paints, last caption. */
volatile U theme_diagnostic[12]={0};
U theme_button_proc(U,U,U,U);
static void box(U dc,I x,I y,I w,I h,U c){if(w<=0||h<=0)return;API(0x35c,dc,c,0,0);((F5)W(0x2000324+0x40c))(dc,x,y,w,h);}
static U pixel(U dc,U v){return API(0x378,dc,v,v,v);}
static void edge(U dc,I x,I y,I w,I h,U c){box(dc,x+2,y,w-4,1,c);box(dc,x+2,y+h-1,w-4,1,c);box(dc,x,y+2,1,h-4,c);box(dc,x+w-1,y+2,1,h-4,c);
 box(dc,x+1,y+1,1,1,c);box(dc,x+w-2,y+1,1,1,c);box(dc,x+1,y+h-2,1,1,c);box(dc,x+w-2,y+h-2,1,1,c);}
static void frame(U dc,I l,I t,I r,I b,U fill,U down,U thin){I w=r-l+1,h=b-t+1;U brush,dark,light,shade;
 if(w<3||h<3||w>240||h>240)return;brush=API(0x35c,dc,0,0,0);dark=pixel(dc,80);light=pixel(dc,255);shade=pixel(dc,190);
 if((I)fill>=0)box(dc,l+1,t+1,w-2,h-2,fill);
 if(w>=20&&h>=16&&h<=40&&!in_start){
  if((I)fill>=0){box(dc,l+2,t+2,w-4,3,down?shade:light);box(dc,l+2,b-3,w-4,2,down?fill:shade);}
  edge(dc,l,t,w,h,dark);box(dc,l+2,t+1,w-4,1,down?shade:light);
 }else{box(dc,l,t,w,1,dark);box(dc,l,b,w,1,dark);box(dc,l,t,1,h,dark);box(dc,r,t,1,h,dark);
  if(!thin){box(dc,l+1,t+1,w-2,1,light);box(dc,l+1,t+1,1,h-2,light);}}
 API(0x35c,dc,brush,0,0);theme_diagnostic[2]++;
}
static U skin_rect(U l,U t,U r,U b){return r>=l&&b>=t&&r-l<240&&b-t<240;}
#define FRAME(name,old,down,thin) U name(U dc,U l,U t,U r,U b,U c){if(!ready||!skin_rect(l,t,r,b))return ((F6)(old))(dc,l,t,r,b,c);frame(dc,l,t,r,b,c,down,thin);return 0;}
FRAME(theme_up,THEME_UP,0,0) FRAME(theme_down,THEME_DOWN,1,0)
FRAME(theme_thin_up,THEME_THIN_UP,0,1) FRAME(theme_thin_down,THEME_THIN_DOWN,1,1)
U theme_border(U dc,U l,U t,U r,U b){if(!ready||!skin_rect(l,t,r,b))return ((F5)THEME_BORDER)(dc,l,t,r,b);frame(dc,l,t,r,b,~0u,0,1);return 0;}
U theme_control(U dc,U l,U t,U r,U b,U c,U down){if(!ready||!skin_rect(l,t,r,b))return ((F7)THEME_CONTROL)(dc,l,t,r,b,c,down);frame(dc,l,t,r,b,c,down,0);return 0;}
U theme_flat(U dc,U l,U t,U r,U b,U c,U corner,U down){if(!ready||!skin_rect(l,t,r,b))return ((F8)THEME_FLAT)(dc,l,t,r,b,c,corner,down);frame(dc,l,t,r,b,c,down,1);return 0;}
U theme_color(U n,U b,U c,U d){if(ready){
 if(n==9||n==14)return pixel(SCREEN,255);
 if(n==11||n==16)return pixel(SCREEN,190);
 if(n==10||n==12||n==15||n==17)return pixel(SCREEN,0);
 }return ((F4)THEME_COLOR)(n,b,c,d);}
/* One font per GUI lifetime, never a new LOGFONT on every paint. The ROM's
 * glyph-spec globals and screen DC are restored before returning to init. */
U theme_init(U a,U b,U c,U d){U result=((F4)THEME_INIT)(a,b,c,d),saved[5],old;struct{const char*name;U mask,style,background,proc,data;}cls;
 theme_diagnostic[6]++;theme_diagnostic[7]=result;
 /* This pinned InitGUI returns zero on success. */
 if(result||ready||!W(SCREEN+0x54))return result;saved[0]=W(0x22930e0);saved[1]=W(0x22930e4);saved[2]=W(0x23806e0);saved[3]=BYTE(0x2380484);saved[4]=BYTE(0x23806e4);
 API(0x54c,0,0,0,0);old=W(SCREEN+0x54);font=API(0x544,SCREEN,0,0,0);API(0x4a8,SCREEN,old,0,0);
 W(0x22930e0)=saved[0];W(0x22930e4)=saved[1];W(0x23806e0)=saved[2];BYTE(0x2380484)=saved[3];BYTE(0x23806e4)=saved[4];
 if(font){ready=1;cls.name="button";cls.mask=9;cls.style=cls.background=cls.proc=cls.data=0;API(0x19c,&cls,0,0,0);
  if(cls.proc>=0x2000000&&cls.proc<0x20c0000){button_proc=cls.proc;cls.mask=9;cls.style|=0x20;cls.proc=(U)theme_button_proc;API(0x1a0,&cls,0,0,0);}}
 theme_diagnostic[0]=ready;theme_diagnostic[1]=font;theme_diagnostic[8]=button_proc;return result;
}
static U bounded(const char*s,U cap,U width){U n=0,k;while(n<cap&&s[n]){k=1;if((B)s[n]>=0x81){if(!s[n+1])break;k=2;}if(n+k>cap||width<k*6)break;n+=k;width-=k*6;}return n;}
/* Same metrics and close hit box as the ROM. Our extended pages reserve
 * two top client rows; clear their former inactive-caption overhang there. */
void native_ui_caption(U hwnd,U owned,const char*label,U bytes){I rect[4],x,y,w,h;U dc=SCREEN,old,brush,mode,color,bg,dark,light,mid,n;
 if(!ready||!owned||API(0x144,0,0,0,0)!=hwnd||!(API(0xb0,hwnd,0,0,0)&0x20000000))return;
 API(0x118,hwnd,rect,0,0);x=rect[0];y=rect[1];w=rect[2]-x;h=rect[3]-y;if(w<30||w>160||h<20||x<0||y<0||x+w>160||y+h>240)return;
 old=API(0x4a8,dc,owned,0,0);brush=API(0x35c,dc,0,0,0);dark=pixel(dc,0);mid=pixel(dc,80);light=pixel(dc,255);
 if(owned!=font){n=API(0xb4,hwnd,0,0,0)&2?light:API(0xa8,hwnd,0,0,0);if(n>3)n=pixel(dc,190);box(dc,x+2,y+18,w-24,2,n);}
 box(dc,x+2,y+1,w-4,17,dark);box(dc,x+2+w/2,y+2,w/2-4,15,mid);box(dc,x+3,y+1,w-6,1,light);edge(dc,x,y,w,h,mid);
 bg=API(0x334,dc,dark,0,0);mode=API(0x338,dc,1,0,0);color=API(0x33c,dc,light,0,0);n=bounded(label,bytes,w-28);
 ((F5)W(0x2000324+0x4f0))(dc,x+4,y+4,(U)label,n);
 box(dc,x+w-18,y+3,14,12,mid);edge(dc,x+w-18,y+3,14,12,light);
 for(n=0;n<6;n++){box(dc,x+w-14+n,y+6+n,1,1,light);box(dc,x+w-9-n,y+6+n,1,1,light);}
 API(0x33c,dc,color,0,0);API(0x334,dc,bg,0,0);API(0x338,dc,mode,0,0);API(0x35c,dc,brush,0,0);API(0x4a8,dc,old,0,0);theme_diagnostic[3]++;theme_diagnostic[5]=(U)label;
}
U theme_caption_text(U dc,U x,U y,U text,U bytes){U hwnd=API(0x144,0,0,0,0);
 if(ready&&hwnd&&W(hwnd+0x78)==text&&(API(0xb0,hwnd,0,0,0)&0x20000000)){native_ui_caption(hwnd,font,(const char*)text,bytes);return bounded((const char*)text,bytes,132)*6;}
 return ((F5)THEME_TEXT)(dc,x,y,text,bytes);
}
/* Native class owns a private DC for every button and releases it normally.
 * Keep native input/state/notifications; repaint only its visual surface. */
static U plain_button(U style){U type=style&15,align=style&0xf00;
 if((type>6&&type!=9)||(style&0x20f0))return 0;
 return type>1||(!(align&0x300)||(align&0x300)==0x300)&&(!(align&0xc00)||(align&0xc00)==0xc00);
}
__attribute__((noinline,section(".theme_extra"))) static void button_paint(U hwnd){I rc[4],w,h,x,y,row,col;U dc,style,state,brush,bg,mode,fg,c,white,black,gray,n,enabled,border;char text[64];
 style=API(0xb0,hwnd,0,0,0);if(!plain_button(style))return;
 /* GetClientDC returns a fresh 16-dot shared context on this ROM. Borrow
  * the button's true 12-dot private DC to keep the glyph baseline centered. */
 dc=API(0x320,hwnd,0,0,0);if(!dc)return;API(0xa4,hwnd,rc,0,0);w=rc[2]-rc[0]+1;h=rc[3]-rc[1]+1;if(w<8||h<12)return;
 state=((F4)button_proc)(hwnd,0xf0f2,0,0);white=pixel(dc,255);black=pixel(dc,0);gray=pixel(dc,190);brush=API(0x35c,dc,0,0,0);
 if((style&0xf)<=1){c=API(0xa8,hwnd,0,0,0);if(c>3)c=theme_color(33,0,0,0);enabled=API(0xa0,hwnd,0,0,0);
  box(dc,0,0,w,h,c);box(dc,1,1,w-2,h-2,state&4?gray:white);
  if(!(state&4)){row=h-3;for(col=3;col<w-3;col+=2)box(dc,col,row,1,1,gray);box(dc,3,h-2,w-6,1,gray);}
  border=enabled?pixel(dc,80):gray;if(enabled&&((state&8)||(style&0xf)==1)){border=black;edge(dc,1,1,w-2,h-2,gray);}
  edge(dc,0,0,w,h,border);if(!(state&4))box(dc,3,1,w-6,1,white);
  API(0x12c,hwnd,text,sizeof(text),0);n=bounded(text,63,w-6);x=(w-(I)n*6)/2;y=(h-12)/2;
  bg=API(0x334,dc,c,0,0);mode=API(0x338,dc,1,0,0);fg=API(0x33c,dc,enabled?black:pixel(dc,80),0,0);
  ((F5)W(0x2000324+0x4f0))(dc,x,y,(U)text,n);
  API(0x33c,dc,fg,0,0);API(0x334,dc,bg,0,0);API(0x338,dc,mode,0,0);
 }else if((style&0xf)==2||(style&0xf)==3||(style&0xf)==5||(style&0xf)==6){
  x=style&0x20?w-14:0;y=(h-12)/2;box(dc,x+1,y+1,10,10,white);frame(dc,x,y,x+11,y+11,~0u,0,1);
  if((state&3)==2)box(dc,x+3,y+5,6,2,gray);
  else if(state&1){box(dc,x+2,y+5,2,2,black);box(dc,x+4,y+7,2,2,black);box(dc,x+6,y+5,2,2,black);box(dc,x+8,y+3,2,2,black);}
 }
 API(0x35c,dc,brush,0,0);theme_diagnostic[9]++;
}
U theme_button_proc(U hwnd,U msg,U wp,U lp){U result,dc;
 if(msg==0xb1&&plain_button(API(0xb0,hwnd,0,0,0))){dc=API(0x320,hwnd,0,0,0);if(dc)API(0x4a8,dc,font,0,0);}
 result=((F4)button_proc)(hwnd,msg,wp,lp);
 if(msg==0x60&&plain_button(API(0xb0,hwnd,0,0,0))){dc=API(0x320,hwnd,0,0,0);if(dc)API(0x4a8,dc,font,0,0);}
 if(msg==0xb1)button_paint(hwnd);
 else if((msg==1||msg==2||msg==3||msg==4||msg==0x10||msg==0x11||msg==0x30||msg==0x31)&&API(0x10c,hwnd,0,0,0)&&API(0x114,hwnd,0,0,0))API(0xe0,hwnd,0,1,0);
 return result;
}
static U icon_pixel(U which,U row,U col){return ((menu_icons[which][row][0]>>col)&1)|(((menu_icons[which][row][1]>>col)&1)<<1)|(((menu_icons[which][row][2]>>col)&1)<<2);}
static void glyph(U dc,I x,I y,U which){U row,col,start,c,palette[5];palette[0]=0;palette[1]=pixel(dc,0);palette[2]=pixel(dc,80);palette[3]=pixel(dc,190);palette[4]=pixel(dc,255);
 for(row=0;row<16;row++){col=0;while(col<16){c=icon_pixel(which,row,col);start=col++;while(col<16&&icon_pixel(which,row,col)==c)col++;if(c)box(dc,x+(I)start,y+(I)row,col-start,1,palette[c]);}}
}
static void start_paint(U hwnd){I rc[4],w,h,y;U dc,old,brush,bg,mode,fg,white,gray,black,i,c;const char*labels[]={"目录","帮助","MP3","","USB","待机","关机"};
 dc=API(0x308,hwnd,0,0,0);if(!dc)return;
 API(0xa4,hwnd,rc,0,0);w=rc[2]-rc[0];h=rc[3]-rc[1];if(w<60||w>100||h<180||h>220){API(0x30c,dc,0,0,0);return;}
 old=API(0x4a8,dc,font,0,0);brush=API(0x35c,dc,0,0,0);white=pixel(dc,255);gray=pixel(dc,190);black=pixel(dc,0);
 bg=API(0x334,dc,black,0,0);mode=API(0x338,dc,0,0,0);fg=API(0x33c,dc,white,0,0);
 box(dc,0,0,w,24,black);box(dc,w/2,0,w-w/2,24,pixel(dc,80));box(dc,1,1,w-2,1,white);
 glyph(dc,8,4,7);
 ((F5)W(0x2000324+0x4f0))(dc,31,7,(U)"BBK",3);
 for(i=0;i<7;i++){y=24+(I)i*24;c=pressed==(I)i&&i!=3?gray:white;
  if(i!=3)box(dc,0,y,w,24,c);box(dc,0,y,23,24,gray);glyph(dc,4,y+4,i);
  if(i==5)box(dc,1,y,w-2,1,gray);
  API(0x334,dc,c,0,0);API(0x33c,dc,black,0,0);if(i!=3)((F5)W(0x2000324+0x4f0))(dc,29,y+6,(U)labels[i],i==2?3:i==4?3:4);
 }
 API(0x33c,dc,fg,0,0);API(0x334,dc,bg,0,0);API(0x338,dc,mode,0,0);API(0x35c,dc,brush,0,0);API(0x4a8,dc,old,0,0);API(0x30c,dc,0,0,0);theme_diagnostic[4]++;
}
U theme_start_proc(U hwnd,U msg,U wp,U lp){U result;I y=(I)(short)(lp>>16);
 if(msg==0x60)pressed=-1;if(msg==1&&y>=24)pressed=0;/* highlight resolved below without runtime division */
 if(msg==1&&y>=24){I n=y-24;while(n>=24){n-=24;pressed++;}if(pressed>6)pressed=-1;}
 if(msg==2)pressed=-1;in_start++;result=((F4)THEME_START)(hwnd,msg,wp,lp);in_start--;
 if(ready&&msg!=0x60&&msg!=0x64&&API(0x144,0,0,0,0)==hwnd&&API(0x114,hwnd,0,0,0))start_paint(hwnd);return result;
}
/* Only the six native status-clock TextOutLen sites use this adapter. Keep
 * their font, RTC formatting, 12-hour AM/PM alternation and update cadence;
 * remove the old white inset and render black text on the taskbar gray. */
U theme_clock_text(U dc,U x,U y,U text,U bytes){U brush,bg,fg,mode,base,result;
 if(!ready)return ((F5)THEME_TEXT)(dc,x,y,text,bytes);
 /* The pinned RGB lookup collapses intermediate grays to index 1.
  * Use native four-gray index 2 for the lighter, legible status surface. */
 base=2;brush=API(0x35c,dc,base,0,0);
 if(!clock_painted){box(dc,90,0,35,20,base);clock_painted=1;}
 bg=API(0x334,dc,base,0,0);fg=API(0x33c,dc,pixel(dc,0),0,0);mode=API(0x338,dc,0,0,0);
 result=((F5)THEME_TEXT)(dc,x,y,text,bytes);
 API(0x338,dc,mode,0,0);API(0x33c,dc,fg,0,0);API(0x334,dc,bg,0,0);API(0x35c,dc,brush,0,0);return result;
}
extern U light_level(U,U,U,U);
/* Native hit regions and time text remain unchanged. Status sprites are
 * hard-edged black/white pixels at 1:1 scale on a single gray surface. */
__attribute__((noinline,section(".theme_footer"))) static void status_paint(U hwnd){U dc,old,brush,mode,bg,fg,base,white,dark,level,volume;I rc[4];
 dc=API(0x308,hwnd,0,0,0);if(!dc)return;API(0xa4,hwnd,rc,0,0);if(rc[2]-rc[0]<150||rc[3]-rc[1]>22){API(0x30c,dc,0,0,0);return;}
 old=API(0x4a8,dc,font,0,0);brush=API(0x35c,dc,0,0,0);base=2;white=pixel(dc,255);dark=pixel(dc,190);
 box(dc,0,0,90,20,base);box(dc,125,0,35,20,base);
 box(dc,90,0,35,3,base);box(dc,90,17,35,3,base);box(dc,90,1,2,18,base);box(dc,123,1,2,18,base);
 box(dc,30,0,130,1,white);box(dc,30,19,130,1,dark);
 box(dc,1,1,28,18,dark);edge(dc,0,0,30,20,dark);box(dc,3,1,24,1,base);
 bg=API(0x334,dc,dark,0,0);mode=API(0x338,dc,1,0,0);fg=API(0x33c,dc,white,0,0);
 ((F5)W(0x2000324+0x4f0))(dc,3,4,(U)"开始",4);
 glyph(dc,32,2,8);glyph(dc,72,2,9);
 volume=((F4)THEME_VOLUME)(0,0,0,0);glyph(dc,52,2,volume?13:14);
 level=light_level(0,0,0,0);if(level>2)level=0;glyph(dc,134,2,10+level);theme_diagnostic[11]=level;
 API(0x33c,dc,fg,0,0);API(0x334,dc,bg,0,0);API(0x338,dc,mode,0,0);API(0x35c,dc,brush,0,0);API(0x4a8,dc,old,0,0);API(0x30c,dc,0,0,0);
 /* The ROM disables instant paint before returning from partial updates.
  * Commit the clipped software surface to LCD VRAM once, not per pixel. */
 API(0x118,hwnd,rc,0,0);if(rc[0]==0&&rc[1]==220&&rc[2]==160&&rc[3]==240)API(0x70,0,220,159,239);theme_diagnostic[10]++;
}
__attribute__((section(".theme_footer"))) U theme_status_proc(U hwnd,U msg,U wp,U lp){U result,active;clock_painted=0;result=((F4)THEME_STATUS)(hwnd,msg,wp,lp);
 if(ready&&msg!=0x60&&msg!=0x64&&API(0x10c,hwnd,0,0,0)&&API(0x114,hwnd,0,0,0))status_paint(hwnd);
 active=API(0x144,0,0,0,0);if(ready&&active&&W(active+0x74)==(U)theme_start_proc&&API(0x114,active,0,0,0))start_paint(active);return result;
}
