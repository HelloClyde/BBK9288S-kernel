/* SPDX-License-Identifier: Apache-2.0 */
#include "../../src/manager/gif_anim.c"
static gif_anim g;
int model_init(const void*p,unsigned n){return gif_anim_init(&g,p,n);}
int model_next(void){return gif_anim_next(&g);}
unsigned model_width(void){return g.width;}
unsigned model_height(void){return g.height;}
unsigned model_delay(void){return g.delay;}
const unsigned char*model_canvas(void){return g.canvas;}
