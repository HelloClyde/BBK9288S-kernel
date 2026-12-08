/* SPDX-License-Identifier: Apache-2.0; GUI1 visual playback and independent audio. */
#include "fm_native.h"
#include "runtime_settings.h"
#include "fm_gui_offsets.h"
#include "gif_anim.h"
typedef unsigned U;typedef int I;typedef unsigned char B;
typedef U(*F4)(U,U,U,U);typedef U(*F5)(U,U,U,U,U);typedef U(*F6)(U,U,U,U,U,U);
#define W(a) (*(volatile U*)(a))
#define G(off,a,b,c,d) ((F4)W(0x2000324+(off)))((U)(a),(U)(b),(U)(c),(U)(d))
typedef struct{U hwnd;I message;U wp,lp,time;I x,y;}Message;
typedef struct{U style,exstyle;const char*caption;U menu,icon,hosting;U(*proc)(U,U,U,U);I x,y,r,b;I background;U data;}Create;
typedef struct{I type,width,height,stride;B planes,depth,pad[2];void*bits;U transparent;}Bitmap;
typedef struct{U window,quit,start,seconds,ticks,bitmap_loaded,music_preview;Bitmap bitmap;gif_anim*gif;void*data;U size,next_tick,rate,boundary_tick,boundary_sec,seen;}Splash;
typedef struct{U window,audio,token,start,seconds,ticks;}Music;
static Splash*splash;static Music music;static U started;
/* v1 prefix: attempts, paints, plays, result, visible window; then GIF
 * frames, hidden music window, owned audio handle, completed music jobs. */
volatile U boot_media_diagnostic[10]={2};
static void zero(void*p,U n){B*b=p;while(n--)*b++=0;}
static void*alloc(U n){return (void*)((F4)0x20972b4)(n,0,0,0);}
static void release(void*p){if(p)((F4)W(W(0x2000210)+4))((U)p,0,0,0);}
static U now(void){U time[2]={0},date[2]={0};B*p=(B*)time;G(0x57c,time,date,0,0);return p[0]<24&&p[1]<60&&p[2]<60?p[0]*3600+p[1]*60+p[2]:~0u;}
static U ticks(void){return G(0x1bc,0,0,0,0);}
static void*file_data(const char*path,U limit,U*size){fm_info st;void*h,*p;I n,e;
 if(!fm_native_ready()||!W(0x2391888)||!fm_path_valid(path)||path[0]!='A'||fm_native_fs.stat(0,path,&st)!=1||(st.attr&FM_DIR)||!st.size||st.size>limit)return 0;
 p=alloc(st.size);if(!p)return 0;h=fm_native_fs.open(0,path,"rb");if(!h){release(p);return 0;}
 n=fm_native_fs.read(0,h,p,st.size);e=fm_native_fs.close(0,h);if(n!=(I)st.size||e){release(p);return 0;}*size=st.size;return p;
}
int boot_animation_check(const fm_fs*f,const char*path){void*p;gif_anim*g;U n;I valid;(void)f;
 p=file_data(path,1048576,&n);if(!p)return 0;g=alloc(sizeof(*g));if(!g){release(p);return 0;}
 valid=gif_anim_init(g,p,n)&&gif_anim_next(g)==1&&gif_anim_next(g)==1;release(g);release(p);return valid;
}
static U audio_token(U h){return W(0x231962c+(h-1)*64);}
void boot_music_stop(void){U h=music.audio,window=music.window,token=music.token;music.audio=music.window=0;
 boot_media_diagnostic[7]=boot_media_diagnostic[8]=0;
 if(h&&audio_token(h)==token){((F4)0x20888b6)(h,0,0,0);((F4)0x208815e)(h,0,0,0);}
 if(window){G(FM_G_KillTimer,window,94,0,0);G(FM_G_DestroyMainWindow,window,0,0,0);G(FM_G_MainWindowCleanup,window,0,0,0);}
 if(h)boot_media_diagnostic[9]++;
}
static U music_proc(U h,U msg,U wp,U lp){U n,status[16]={0};
 if(msg==0x144&&music.audio){n=now();
  if(audio_token(music.audio)!=music.token){music.audio=0;boot_music_stop();return 0;}
  if(n==~0u||(n+86400-music.start)%86400>=music.seconds||++music.ticks>=400||
   !((F4)0x208897e)(music.audio,(U)status,0,0)||((status[0]>>16)&65535)==1){boot_music_stop();return 0;}
 }
 return G(FM_G_DefaultMainWinProc,h,msg,wp,lp);
}
int boot_music_start(const rs_config*c){Create create;U open[8]={0},play[3]={0,0,1},h,window,start;I type;
 if(!rs_valid(c)||!(c->flags&RS_MUSIC)||!fm_native_ready()||!W(0x2391888))return 0;
 if(W(0x200020c)!=0x2000234||W(0x2000234)!=0x2087cd8||W(0x2000238)!=0x208815e||W(0x2000244)!=0x20884dc)return 0;
 type=boot_music_check(&fm_native_fs,c->music);if(type<0)return 0;start=now();if(start==~0u)return 0;boot_music_stop();
 open[0]=(U)type;open[1]=1;open[2]=(U)c->music;h=((F4)0x2087cd8)((U)open,0,0,0);if(h<1||h>10)return 0;
 zero(&create,sizeof(create));create.caption="";create.proc=music_proc;create.r=1;create.b=1;
 window=G(FM_G_CreateMainWindow,&create,0,0,0);if(!window||window==~0u){((F4)0x208815e)(h,0,0,0);return 0;}
 music.window=window;music.audio=h;music.token=audio_token(h);music.start=start;music.seconds=BOOT_MUSIC_SECONDS;music.ticks=0;
 boot_media_diagnostic[7]=window;boot_media_diagnostic[8]=h;
 if(!G(FM_G_SetTimer,window,94,1,0)||!((F4)0x20884dc)(h,(U)play,0,0)){boot_music_stop();return 0;}
 boot_media_diagnostic[3]++;return 1;
}
static void gif_tick(Splash*s,U second){U t=ticks(),rate;I next;
 /* Native GUI count is independent of RTC seconds. Calibrate full second
  * intervals so GIF pacing follows the current timer clock, not CPU speed. */
 if(second!=s->boundary_sec){if(s->seen){rate=t-s->boundary_tick;if(rate>=100&&rate<=4000)s->rate=rate;}s->seen=1;s->boundary_sec=second;s->boundary_tick=t;}
 if((I)(t-s->next_tick)<0)return;next=gif_anim_next(s->gif);
 if(!next){if(!gif_anim_init(s->gif,s->data,s->size)){s->quit=1;return;}next=gif_anim_next(s->gif);}
 if(next<1){s->quit=1;return;}s->next_tick=t+(s->gif->delay*s->rate+999)/1000;boot_media_diagnostic[6]++;G(FM_G_InvalidateRect,s->window,0,1,0);
}
static U boot_splash_proc(U h,U message,U wp,U lp){U dc,white,n;(void)wp;(void)lp;
 if(!splash)return G(FM_G_DefaultMainWinProc,h,message,wp,lp);
 if(message==0xb1){dc=G(FM_G_BeginPaint,h,0,0,0);white=G(FM_G_RGB2Pixel,dc,255,255,255);G(FM_G_SetBrushColor,dc,white,0,0);
  ((F5)W(0x2000324+FM_G_FillBox))(dc,0,0,160,240);
  if(splash->bitmap_loaded){Bitmap*b=&splash->bitmap;((F6)W(0x2000324+0x410))(dc,(160-b->width)/2,(240-b->height)/2,b->width,b->height,(U)b);boot_media_diagnostic[2]++;}
  else{G(FM_G_SetHdcFont,dc,0,0,0);G(FM_G_SetBkMode,dc,1,0,0);G(FM_G_SetTextColor,dc,G(FM_G_RGB2Pixel,dc,0,0,0),0,0);
   ((F5)W(0x2000324+FM_G_TextOutLen))(dc,42,100,(U)"正在试听",8);((F5)W(0x2000324+FM_G_TextOutLen))(dc,24,122,(U)"按键或触摸结束",14);}
  G(FM_G_EndPaint,h,dc,0,0);return 0;}
 if(message==0x144){n=now();if(n==~0u||(n+86400-splash->start)%86400>=splash->seconds||++splash->ticks>=400||(splash->music_preview&&!music.audio))splash->quit=1;
  else if(splash->gif)gif_tick(splash,n);return 0;}
 if(message==0x66||message==0x10||message==1||message==2||message==3){splash->quit=1;return 0;}
 return G(FM_G_DefaultMainWinProc,h,message,wp,lp);
}
int boot_media_preview(const rs_config*c){Splash local;Create create;Message msg;U w=0,h=0,window=0,dc,t;I result=0;
 if(splash||!rs_valid(c)||!fm_native_ready()||!W(0x2391888))return 0;
 if(W(0x2000324+0x500)!=0x2028238||W(0x2000324+0x50c)!=0x2026a80||W(0x2000324+0x410)!=0x201d4dc||W(0x2000324+0x57c)!=0x2004f34)return 0;
 zero(&local,sizeof(local));zero(&create,sizeof(create));
 if(c->flags&RS_PICTURE){
  if(c->flags&RS_ANIMATION){local.data=file_data(c->animation,1048576,&local.size);if(!local.data)return 0;local.gif=alloc(sizeof(*local.gif));
   if(!local.gif||!gif_anim_init(local.gif,local.data,local.size)||gif_anim_next(local.gif)!=1)goto cleanup;
   local.bitmap.width=(I)local.gif->width;local.bitmap.height=(I)local.gif->height;local.bitmap.bits=local.gif->canvas;local.bitmap.transparent=~0u;local.bitmap_loaded=1;
   local.rate=400;local.boundary_tick=ticks();local.boundary_sec=now();local.next_tick=local.boundary_tick+(local.gif->delay*local.rate+999)/1000;boot_media_diagnostic[6]++;
  }else if(boot_picture_check(&fm_native_fs,c->picture,&w,&h)){
   U size;void*data=file_data(c->picture,131072,&size);if(data){dc=0;t=G(0x500,dc,&local.bitmap,data,0);release(data);
    if((I)t==0&&local.bitmap.bits&&local.bitmap.width==(I)w&&local.bitmap.height==(I)h)local.bitmap_loaded=1;else if(local.bitmap.bits)G(0x50c,&local.bitmap,0,0,0);}
  }
  if(!local.bitmap_loaded)goto cleanup;
 }else if(c->flags&RS_MUSIC){if(!boot_music_start(c))goto cleanup;local.music_preview=1;}
 else goto cleanup;
 local.seconds=local.music_preview?BOOT_MUSIC_SECONDS:c->seconds;local.start=now();if(local.start==~0u)goto cleanup;
 splash=&local;create.style=0x08000000;create.exstyle=8;create.caption="";create.proc=boot_splash_proc;create.r=160;create.b=240;
 window=G(FM_G_CreateMainWindow,&create,0,0,0);if(!window||window==~0u){window=0;goto cleanup;}
 local.window=window;boot_media_diagnostic[5]=window;G(FM_G_SetActiveWindow,window,0,0,0);if(!G(FM_G_SetTimer,window,93,1,0))goto cleanup;
 G(FM_G_InvalidateRect,window,0,1,0);result=1;
 while(!local.quit){I e=(I)G(FM_G_GetMessage,&msg,window,0,0);if(e<=0)break;G(FM_G_TranslateMessage,&msg,0,0,0);G(FM_G_DispatchMessage,&msg,0,0,0);}
cleanup:
 if(local.music_preview)boot_music_stop();
 if(window){G(FM_G_KillTimer,window,93,0,0);G(FM_G_DestroyMainWindow,window,0,0,0);G(FM_G_MainWindowCleanup,window,0,0,0);}
 if(local.bitmap_loaded&&!local.gif)G(0x50c,&local.bitmap,0,0,0);release(local.gif);release(local.data);
 splash=0;boot_media_diagnostic[4]=result;boot_media_diagnostic[5]=0;return result;
}
void boot_media_start(void){rs_config visual;if(started)return;started=1;boot_media_diagnostic[1]++;
 if(runtime_settings.flags&RS_MUSIC)(void)boot_music_start(&runtime_settings);
 if(runtime_settings.flags&RS_PICTURE){visual=runtime_settings;visual.flags&=~RS_MUSIC;(void)boot_media_preview(&visual);}
}
