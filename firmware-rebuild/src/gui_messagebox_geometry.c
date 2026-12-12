/* SPDX-License-Identifier: Apache-2.0 - original parent/desktop placement. */
#include "native_gui_messagebox.h"
#include "native_runtime.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static int half_toward_zero(unsigned word)
{return (int)(word+(word>>31))>>1;}

FN(native_gui_messagebox_Position)
void native_gui_messagebox_Position(int parent,unsigned style,native_gui_dialog_template *dialog)
{
    /* The native invalid-parent path reads an unwritten stack rectangle.
     * Deterministic zero is a recorded correction, never a padding mask or
     * an arbitrary-stack equivalence claim. */
    int rectangle[4]={0,0,0,0};
    if(style&0x80000)native_gui_GetWindowRect((unsigned)parent,(unsigned*)rectangle);
    else native_runtime_memcpy((unsigned)rectangle,0x2293128,16);
    switch(style&0x70000){
    case 0:
        dialog->x=(int)((unsigned)rectangle[0]+(unsigned)half_toward_zero(
          (unsigned)rectangle[2]-(unsigned)rectangle[0]-((unsigned)dialog->width-1)));
        dialog->y=(int)((unsigned)rectangle[1]+(unsigned)half_toward_zero(
          (unsigned)rectangle[3]-(unsigned)rectangle[1]-((unsigned)dialog->height-1)));
        break;
    case 0x10000:dialog->x=rectangle[0];dialog->y=rectangle[1];break;
    case 0x20000:dialog->x=rectangle[0];dialog->y=(int)((unsigned)rectangle[3]-(unsigned)dialog->height);break;
    case 0x30000:dialog->x=(int)((unsigned)rectangle[2]-(unsigned)dialog->width);dialog->y=rectangle[1];break;
    case 0x40000:
        dialog->x=(int)((unsigned)rectangle[2]-(unsigned)dialog->width);
        dialog->y=(int)((unsigned)rectangle[3]-(unsigned)dialog->height);break;
    }
}
