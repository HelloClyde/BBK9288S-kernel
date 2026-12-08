/* SPDX-License-Identifier: Apache-2.0; bounded GIF87a/89a decoder. */
#ifndef GIF_ANIM_H
#define GIF_ANIM_H
#define GA_PIXELS (160*240)
typedef struct {
 const unsigned char*data;unsigned size,pos,width,height,delay,frames;
 unsigned global_count,local_count,bg,bg_index,disposal,transparent,trans_index;
 unsigned previous,x,y,w,h,previous_disposal;
 unsigned short prefix[4096];unsigned char suffix[4096],stack[4096];
 unsigned char global[256],palette[256],canvas[GA_PIXELS],saved[GA_PIXELS];
} gif_anim;
int gif_anim_init(gif_anim*,const void*,unsigned);
/* 1 decoded frame, 0 trailer, -1 malformed. delay is milliseconds. */
int gif_anim_next(gif_anim*);
#endif
