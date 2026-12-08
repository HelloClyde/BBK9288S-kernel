/* SPDX-License-Identifier: Apache-2.0 */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define clear fm_clear
#define copy fm_copy
#define crc fm_crc
#include "../../src/manager/fm_core.c"
#undef clear
#undef copy
#undef crc
#include "../../src/manager/settings_store.c"
#include "../../src/manager/media_formats.c"
static unsigned char storage[3][131072];
static unsigned sizes[3],offsets[3],exists[3],writes;
static int fail_read=-1,fail_write=-1;
static unsigned identify(const char*p){return strstr(p,"CFG1")?1:strstr(p,"CFG0")?0:2;}
static int st(void*c,const char*p,fm_info*s){unsigned i=identify(p);(void)c;if((int)i==fail_read)return -1;memset(s,0,sizeof(*s));s->size=sizes[i];return exists[i]!=0;}
static void*op(void*c,const char*p,const char*m){unsigned i=identify(p);(void)c;if((int)i==fail_read)return 0;if(*m=='w'){exists[i]=1;sizes[i]=0;writes++;}else if(!exists[i])return 0;offsets[i]=0;return (void*)(size_t)(i+1);}
static int cl(void*c,void*h){(void)c;(void)h;return 0;}
static int rd(void*c,void*h,void*p,unsigned n){unsigned i=(unsigned)(size_t)h-1;(void)c;if((int)i==fail_read)return -1;if(n>sizes[i]-offsets[i])n=sizes[i]-offsets[i];memcpy(p,storage[i]+offsets[i],n);offsets[i]+=n;return (int)n;}
static int wr(void*c,void*h,const void*p,unsigned n){unsigned i=(unsigned)(size_t)h-1;(void)c;if((int)i==fail_write)n/=2;assert(n<=sizeof(storage[i]));memcpy(storage[i],p,n);sizes[i]=n;return (int)n;}
static int sy(void*c){(void)c;return 0;}
static fm_fs fs={0,st,0,0,0,op,cl,rd,wr,0,0,0,0,sy};
static void w16(unsigned a,unsigned n){storage[2][a]=(unsigned char)n;storage[2][a+1]=(unsigned char)(n>>8);}
static void w32(unsigned a,unsigned n){w16(a,n);w16(a+2,n>>16);}
int main(void){rs_config a,b,c;unsigned count,i,w,h;unsigned char old[1076],newer[1076];
 rs_defaults(&a);assert(rs_valid(&a)&&rs_load(&fs,&b)==0);assert(rs_save(&fs,&a)==1);count=writes;
 assert(rs_save(&fs,&a)==1&&writes==count);assert(rs_load(&fs,&b)==1&&!memcmp(&a,&b,sizeof(a)));memcpy(old,storage[0],1076);
 b.flags&=~RS_USB_LIGHT;b.sort=2;b.reverse=1;strcpy(b.directory,"B:\\folder");assert(rs_save(&fs,&b)==1);memcpy(newer,storage[1],1076);
 assert(rs_load(&fs,&c)==1&&!memcmp(&b,&c,sizeof(b)));
 /* Every interrupted prefix of the new record falls back to the old slot. */
 for(i=0;i<1076;i++){sizes[1]=i;assert(rs_load(&fs,&c)==1&&!memcmp(&a,&c,sizeof(a)));}sizes[1]=1076;
 storage[1][70]^=1;assert(rs_load(&fs,&c)==1&&!memcmp(&a,&c,sizeof(a)));memcpy(storage[1],newer,1076);
 count=writes;fail_read=0;assert(rs_save(&fs,&a)==-1&&writes==count);assert(!memcmp(storage[0],old,1076));fail_read=-1;
 b.seconds=5;fail_write=0;assert(rs_save(&fs,&b)==-1);fail_write=-1;
 assert(rs_load(&fs,&c)==1&&c.seconds==3&&!(c.flags&RS_USB_LIGHT));
 c.flags|=RS_PICTURE;assert(!rs_valid(&c)&&!rs_save(&fs,&c));c=b;c.seconds=11;assert(!rs_valid(&c));
 c=b;memset(c.music,'x',FM_PATH);assert(!rs_valid(&c));c=b;strcpy(c.picture,"B:\\boot.bmp");assert(!rs_valid(&c));
 c=b;strcpy(c.directory,"A:\\..\\bad");assert(!rs_valid(&c));
 /* Wrap-around ordering, with CRC re-created on an otherwise valid record. */
 memcpy(storage[0],old,1076);((Record*)storage[0])->generation=~0u;((Record*)storage[0])->crc=crc(storage[0],1072);sizes[0]=1076;
 memcpy(storage[1],newer,1076);((Record*)storage[1])->generation=1;((Record*)storage[1])->crc=crc(storage[1],1072);
 assert(rs_load(&fs,&c)==1&&!(c.flags&RS_USB_LIGHT));
 /* Version-one settings retain image/music and independent timing on load. */
 memset(storage,0,sizeof(storage));memset(sizes,0,sizeof(sizes));memset(exists,0,sizeof(exists));
 rs_defaults(&a);a.seconds=5;a.flags=RS_DIRECTORY|RS_SORT;memcpy(storage[0],&((unsigned[]){0x35474643u,1,9}),12);memcpy(storage[0]+12,&a,796);
 {unsigned checksum=crc(storage[0],808);memcpy(storage[0]+808,&checksum,4);}exists[0]=1;sizes[0]=812;count=writes;
 assert(rs_load(&fs,&b)==1&&b.seconds==5&&b.music_seconds==5&&!b.animation[0]);assert(rs_save(&fs,&b)==1&&writes==count);
 b.music_seconds=1;assert(rs_save(&fs,&b)==1&&sizes[0]==812&&sizes[1]==1076&&((Record*)storage[1])->version==2);
 assert(rs_load(&fs,&c)==1&&c.seconds==5&&c.music_seconds==1);
 memset(storage[2],0,sizeof(storage[2]));exists[2]=1;sizes[2]=54+160*240*3;
 memcpy(storage[2],"BM",2);w32(2,sizes[2]);w32(10,54);w32(14,40);w32(18,160);w32(22,240);w16(26,1);w16(28,24);
 assert(boot_picture_check(&fs,"A:\\boot.bmp",&w,&h)&&w==160&&h==240);
 w32(18,161);assert(!boot_picture_check(&fs,"A:\\boot.bmp",&w,&h));w32(18,160);
 w32(30,1);assert(!boot_picture_check(&fs,"A:\\boot.bmp",&w,&h));w32(30,0);
 sizes[2]--;assert(!boot_picture_check(&fs,"A:\\boot.bmp",&w,&h));assert(!boot_picture_check(&fs,"B:\\boot.bmp",&w,&h));
 memset(storage[2],0,100);sizes[2]=60;memcpy(storage[2],"RIFF",4);w32(4,52);memcpy(storage[2]+8,"WAVEfmt ",8);w32(16,16);w16(20,1);w16(22,1);w32(24,8000);w32(28,16000);w16(32,2);w16(34,16);memcpy(storage[2]+36,"data",4);w32(40,16);
 assert(boot_music_check(&fs,"A:\\boot.wav")==2);w16(32,3);assert(boot_music_check(&fs,"A:\\boot.wav")==-1);w16(32,2);w32(40,17);assert(boot_music_check(&fs,"A:\\boot.wav")==-1);
 memset(storage[2],0,100);memcpy(storage[2],"ID3\4",4);assert(boot_music_check(&fs,"A:\\boot.mp3")==0);storage[2][6]=127;assert(boot_music_check(&fs,"A:\\boot.mp3")==-1);
 memset(storage[2],0,100);storage[2][0]=255;storage[2][1]=251;storage[2][2]=144;assert(boot_music_check(&fs,"A:\\boot.mp3")==0);storage[2][2]=255;assert(boot_music_check(&fs,"A:\\boot.mp3")==-1);
 puts("PASS settings: interrupted writes, fallback, wear avoidance, I/O guard, paths, wrap, BMP/WAV/MP3 bounds");return 0;
}
