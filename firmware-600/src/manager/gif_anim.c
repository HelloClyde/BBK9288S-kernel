/* SPDX-License-Identifier: Apache-2.0 */
#include "gif_anim.h"
typedef unsigned U;typedef unsigned char B;
static U u16(const B*p){return p[0]|((U)p[1]<<8);}
static void fill(B*p,U n,B c){U i;for(i=0;i<n;i++)p[i]=c;}
static void copy(B*p,const B*q,U n){U i;for(i=0;i<n;i++)p[i]=q[i];}
static int take(gif_anim*g,U n){return n<=g->size-g->pos;}
static int colors(gif_anim*g,B*out,U n){U i,rgb;if(!take(g,n*3))return 0;
 for(i=0;i<n;i++){const B*p=g->data+g->pos;rgb=(p[0]*77+p[1]*150+p[2]*29)>>8;out[i]=(B)((rgb*3+127)>>8);g->pos+=3;}return 1;}
static int blocks(gif_anim*g){U n;while(take(g,1)){n=g->data[g->pos++];if(!n)return 1;if(!take(g,n))return 0;g->pos+=n;}return 0;}
int gif_anim_init(gif_anim*g,const void*data,U size){const B*p=data;U i,n;if(size<14||size>1048576)return 0;
 if(p[0]!='G'||p[1]!='I'||p[2]!='F'||p[3]!='8'||(p[4]!='7'&&p[4]!='9')||p[5]!='a')return 0;
 g->data=p;g->size=size;g->pos=13;g->width=u16(p+6);g->height=u16(p+8);
 if(!g->width||g->width>160||!g->height||g->height>240)return 0;
 g->frames=g->previous=g->disposal=g->transparent=g->global_count=0;g->delay=100;g->bg=3;g->bg_index=p[11];
 if(p[10]&128){n=2u<<(p[10]&7);if(!colors(g,g->global,n))return 0;g->global_count=n;if(p[11]<n)g->bg=g->global[p[11]];}
 for(i=0;i<g->width*g->height;i++)g->canvas[i]=(B)g->bg;return 1;
}
typedef struct{gif_anim*g;U pos,end,left,bits,acc;}Bits;
static int code(Bits*s,U width){U n,b;while(s->bits<width){
 if(!s->left){if(s->pos>=s->end)return -1;n=s->g->data[s->pos++];if(!n||n>s->end-s->pos)return -1;s->left=n;}
 b=s->g->data[s->pos++];s->left--;s->acc|=b<<s->bits;s->bits+=8;
 }n=s->acc&((1u<<width)-1);s->acc>>=width;s->bits-=width;return (int)n;}
static int pixels(gif_anim*g,U begin,U end,U minimum,U x,U y,U w,U h,U interlace){Bits s={g,begin,end,0,0,0};U clear=1u<<minimum,stop=clear+1,next=stop+1,width=minimum+1,old=0,first=0,have=0,count=0,pass=0,row=0,col=0,n,c,in,k,budget=0;int value;
 while(++budget<1048576){value=code(&s,width);if(value<0)return 0;c=(U)value;
  if(c==clear){next=stop+1;width=minimum+1;have=0;continue;}
  if(c==stop)return count==w*h;if(c>next||c>=4096)return 0;
  in=c;n=0;if(!have){if(c>=clear)return 0;first=c;g->stack[n++]=(B)c;}
  else{if(c==next){g->stack[n++]=(B)first;c=old;}
   k=0;while(c>=clear){if(c>=next||n>=4096||++k>4096)return 0;g->stack[n++]=g->suffix[c];c=g->prefix[c];}
   first=c;if(n>=4096)return 0;g->stack[n++]=(B)c;
   if(next<4096){g->prefix[next]=(unsigned short)old;g->suffix[next]=(B)first;next++;if(next==(1u<<width)&&width<12)width++;}
  }
  while(n){c=g->stack[--n];if(count>=w*h||row>=h||c>=g->local_count)return 0;
   if(!g->transparent||c!=g->trans_index)g->canvas[(y+row)*g->width+x+col]=g->palette[c];
   count++;col++;if(col==w){col=0;if(!interlace)row++;else{
    const U starts[4]={0,4,2,1},steps[4]={8,8,4,2};row+=steps[pass];while(row>=h&&pass<3){pass++;row=starts[pass];}
   }}
  }old=in;have=1;
 }return 0;
}
int gif_anim_next(gif_anim*g){U kind,label,n,x,y,w,h,flags,minimum,begin,end,j,new_disposal,new_index,delay;
 g->delay=100;g->disposal=g->transparent=0;
 if(g->frames>=256)return -1;
 while(take(g,1)){kind=g->data[g->pos++];if(kind==0x3b)return 0;
  if(kind==0x21){if(!take(g,1))return -1;label=g->data[g->pos++];
   if(label==0xf9){if(!take(g,6)||g->data[g->pos]!=4||g->data[g->pos+5])return -1;
    flags=g->data[g->pos+1];g->disposal=(flags>>2)&7;if(g->disposal>3)return -1;
    g->transparent=flags&1;g->trans_index=g->data[g->pos+4];g->delay=u16(g->data+g->pos+2)*10;if(g->delay<40)g->delay=40;g->pos+=6;
   }else if(!blocks(g))return -1;continue;
  }
  if(kind!=0x2c||!take(g,9))return -1;x=u16(g->data+g->pos);y=u16(g->data+g->pos+2);w=u16(g->data+g->pos+4);h=u16(g->data+g->pos+6);flags=g->data[g->pos+8];g->pos+=9;
  if(!w||!h||x>=g->width||y>=g->height||w>g->width-x||h>g->height-y)return -1;
  if(flags&128){n=2u<<(flags&7);if(!colors(g,g->palette,n))return -1;g->local_count=n;}
  else{if(!g->global_count)return -1;copy(g->palette,g->global,g->global_count);g->local_count=g->global_count;}
  if(!take(g,1))return -1;minimum=g->data[g->pos++];if(minimum<2||minimum>8)return -1;begin=g->pos;
  if(!blocks(g))return -1;end=g->pos;new_disposal=g->disposal;new_index=g->trans_index;delay=g->delay;
  if(!g->previous&&g->transparent&&g->trans_index==g->bg_index){g->bg=3;fill(g->canvas,g->width*g->height,3);}
  if(g->previous){if(g->previous_disposal==3)copy(g->canvas,g->saved,g->width*g->height);
   else if(g->previous_disposal==2)for(j=0;j<g->h;j++)fill(g->canvas+(g->y+j)*g->width+g->x,g->w,(B)g->bg);}
  if(new_disposal==3)copy(g->saved,g->canvas,g->width*g->height);
  if(!pixels(g,begin,end,minimum,x,y,w,h,flags&64))return -1;
  g->x=x;g->y=y;g->w=w;g->h=h;g->previous=1;g->previous_disposal=new_disposal;g->frames++;
  g->disposal=g->transparent=0;g->delay=delay;g->trans_index=new_index;return 1;
 }return -1;
}
