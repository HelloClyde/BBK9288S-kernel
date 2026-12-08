/* SPDX-License-Identifier: Apache-2.0; bound inputs before native decoders. */
#include "runtime_settings.h"
typedef unsigned U;typedef unsigned char B;
static U le16(const B*p){return p[0]|((U)p[1]<<8);}
static U le32(const B*p){return le16(p)|(le16(p+2)<<16);}
static int same(const B*p,const char*s,U n){U i;for(i=0;i<n;i++)if(p[i]!=(B)s[i])return 0;return 1;}
static int header(const fm_fs*f,const char*p,B*b,U n,U limit,U*size){fm_info st;void*h;int r,e;
 if(!fm_path_valid(p)||p[0]!='A'||f->stat(f->context,p,&st)!=1||(st.attr&FM_DIR)||st.size<n||st.size>limit)return 0;
 h=f->open(f->context,p,"rb");if(!h)return 0;r=f->read(f->context,h,b,n);e=f->close(f->context,h);*size=st.size;return r==(int)n&&!e;
}
int boot_picture_check(const fm_fs*f,const char*p,U*w,U*h){B b[54];U size,offset,stride,n;
 if(!header(f,p,b,54,131072,&size)||!same(b,"BM",2)||le32(b+14)!=40||le16(b+26)!=1||le16(b+28)!=24||le32(b+30))return 0;
 *w=le32(b+18);*h=le32(b+22);if(!*w||*w>160||!*h||*h>240)return 0;
 offset=le32(b+10);stride=(*w*3+3)&~3u;n=stride**h;
 return offset>=54&&offset<=size&&n<=size-offset&&le32(b+2)==size;
}
int boot_music_check(const fm_fs*f,const char*p){B b[44];U size;
 if(!header(f,p,b,sizeof(b),8388608,&size))return -1;
 /* Native playback types: MP3=0, WAV=2. PCM WAV only; chunk sizes and
  * sample geometry are checked before handing the stream to AudioOpen. */
 if(same(b,"RIFF",4)&&same(b+8,"WAVEfmt ",8)){
  U channels=le16(b+22),rate=le32(b+24),bits=le16(b+34),align;
  if(le32(b+4)!=size-8||le32(b+16)!=16||le16(b+20)!=1||channels<1||channels>2||rate<8000||rate>48000||
   (bits!=8&&bits!=16)||!same(b+36,"data",4)||le32(b+40)>size-44)return -1;
  align=channels*bits/8;if(le16(b+32)!=align||le32(b+28)!=rate*align||(le32(b+40)&(align-1)))return -1;
  return le32(b+40)?2:-1;
 }
 /* Reject impossible ID3 lengths. Decoder validates remaining MP3 frames. */
 if(same(b,"ID3",3)){
  U n;if(b[3]<2||b[3]>4||b[4]==255||(b[6]|b[7]|b[8]|b[9])&128)return -1;
  n=((U)b[6]<<21)|((U)b[7]<<14)|((U)b[8]<<7)|b[9];return n<=size-14?0:-1;
 }
 return b[0]==255&&(b[1]&0xe0)==0xe0&&(b[1]&0x18)!=8&&(b[1]&6)&&
  (b[2]&0xf0)&&((b[2]&0xf0)!=0xf0)&&((b[2]&12)!=12)?0:-1;
}
