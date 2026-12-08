/* SPDX-License-Identifier: Apache-2.0; portable two-slot preferences store. */
#include "runtime_settings.h"
typedef unsigned U;typedef unsigned char B;
typedef struct {U magic,version,generation;rs_config config;U crc;} Record;
_Static_assert(sizeof(rs_config)==1060,"preferences ABI");
_Static_assert(sizeof(Record)==1076,"record ABI");
volatile unsigned rs_store_diagnostic[6];
static const char paths[2][16]={"A:\\9288CFG0.DAT","A:\\9288CFG1.DAT"};
static void clear(void*p,U n){B*b=p;while(n--)*b++=0;}
static void copy(void*d,const void*s,U n){B*a=d;const B*b=s;while(n--)*a++=*b++;}
static int equal(const void*a,const void*b,U n){const B*x=a,*y=b;U i;for(i=0;i<n;i++)if(x[i]!=y[i])return 0;return 1;}
static U crc(const void*p,U n){const B*b=p;U c=~0u,i;while(n--){c^=*b++;for(i=0;i<8;i++)c=(c>>1)^(0xedb88320u&(0u-(c&1)));}return ~c;}
static int path(const char*p,int empty){U i;for(i=0;i<FM_PATH&&p[i];i++){}return i<FM_PATH&&((empty&&!i)||fm_path_valid(p));}
void rs_defaults(rs_config*c){clear(c,sizeof(*c));c->flags=7;c->seconds=3;c->music_seconds=3;c->directory[0]='A';c->directory[1]=':';c->directory[2]='\\';}
int rs_valid(const rs_config*c){return !(c->flags&~63u)&&c->sort<=2&&c->reverse<=1&&c->seconds>=1&&c->seconds<=10&&c->music_seconds>=1&&c->music_seconds<=10&&
 path(c->directory,0)&&path(c->picture,1)&&path(c->music,1)&&path(c->animation,1)&&
 (!c->picture[0]||c->picture[0]=='A')&&(!c->music[0]||c->music[0]=='A')&&(!c->animation[0]||c->animation[0]=='A')&&
 (!(c->flags&RS_PICTURE)||((c->flags&RS_ANIMATION)?c->animation[0]:c->picture[0]))&&(!(c->flags&RS_MUSIC)||c->music[0]);}
static int read_slot(const fm_fs*f,U i,Record*r){fm_info info;void*h;int a,b,e,s=f->stat(f->context,paths[i],&info);B extra;
 if(s<0)return -1;if(!s)return 0;if((info.attr&FM_DIR)||(info.size!=812&&info.size!=sizeof(*r)))return 0;
 clear(r,sizeof(*r));h=f->open(f->context,paths[i],"rb");if(!h)return -1;
 a=f->read(f->context,h,r,info.size);b=f->read(f->context,h,&extra,1);e=f->close(f->context,h);
 if(a<0||b<0||e)return -1;if(a!=(int)info.size||b||r->magic!=0x35474643u||!r->generation)return 0;
 if(info.size==812){
  if(r->version!=1)return 0;
  /* v1 payload is the unchanged first 796 bytes. Its old CRC occupies the
   * new music_seconds field: verify before migrating, never rewrite on load. */
  if((r->config.flags&~31u)||r->config.music_seconds!=crc(r,808))return 0;
  r->config.music_seconds=r->config.seconds;clear(r->config.animation,FM_PATH);r->version=2;r->crc=crc(r,sizeof(*r)-4);
 }
 return r->version==2&&r->crc==crc(r,sizeof(*r)-4)&&rs_valid(&r->config);
}
static U latest(const Record*r,int a,int b){return b&&(!a||(int)(r[1].generation-r[0].generation)>0);}
int rs_load(const fm_fs*f,rs_config*c){Record r[2];int a=read_slot(f,0,r),b=read_slot(f,1,r+1);
 if(a!=1&&b!=1)return a<0||b<0?-1:0;
 copy(c,&r[latest(r,a==1,b==1)].config,sizeof(*c));return 1;
}
int rs_save(const fm_fs*f,const rs_config*c){Record r[2],out,check;int a,b,n,e,sync,readback;U last,slot;void*h;
 if(!rs_valid(c))return 0;a=read_slot(f,0,r);b=read_slot(f,1,r+1);if(a<0||b<0)return -1;
 last=latest(r,a,b);if((a||b)&&equal(c,&r[last].config,sizeof(*c)))return 1;
 clear(&out,sizeof(out));out.magic=0x35474643u;out.version=2;out.generation=a||b?r[last].generation+1:1;if(!out.generation)out.generation=1;
 copy(&out.config,c,sizeof(*c));out.crc=crc(&out,sizeof(out)-4);slot=a||b?last^1:0;
 h=f->open(f->context,paths[slot],"wb");if(!h)return -1;
 n=f->write(f->context,h,&out,sizeof(out));e=f->close(f->context,h);
 sync=f->sync(f->context);clear(&check,sizeof(check));readback=read_slot(f,slot,&check);
 rs_store_diagnostic[0]=n;rs_store_diagnostic[1]=e;rs_store_diagnostic[2]=sync;rs_store_diagnostic[3]=readback;
 rs_store_diagnostic[4]=equal(&out,&check,sizeof(out));rs_store_diagnostic[5]=slot;
 if(n!=sizeof(out)||e||sync||readback!=1||!rs_store_diagnostic[4])return -1;
 return 1;
}
