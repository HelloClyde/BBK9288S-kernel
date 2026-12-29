/* SPDX-License-Identifier: Apache-2.0 - original parent/desktop placement. */
#include "native_gui_rectangles.h"
#include "native_gui_messagebox.h"
#include "native_messagebox_protocol.h"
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
    if(style&MBOX_MB_BASEDONPARENT)native_gui_GetWindowRect((unsigned)parent,(unsigned*)rectangle);
    else native_runtime_memcpy((unsigned)rectangle,(unsigned)&native_gui_visible_desktop,sizeof(native_gui_visible_desktop));
    switch(style&MBOX_MB_ALIGNMASK){
    case MBOX_MB_ALIGNCENTER:
        dialog->x=(int)((unsigned)rectangle[0]+(unsigned)half_toward_zero(
          (unsigned)rectangle[2]-(unsigned)rectangle[0]-((unsigned)dialog->width-1)));
        dialog->y=(int)((unsigned)rectangle[1]+(unsigned)half_toward_zero(
          (unsigned)rectangle[3]-(unsigned)rectangle[1]-((unsigned)dialog->height-1)));
        break;
    case MBOX_MB_ALIGNTOPLEFT:dialog->x=rectangle[0];dialog->y=rectangle[1];break;
    case MBOX_MB_ALIGNBTMLEFT:dialog->x=rectangle[0];dialog->y=(int)((unsigned)rectangle[3]-(unsigned)dialog->height);break;
    case MBOX_MB_ALIGNTOPRIGHT:dialog->x=(int)((unsigned)rectangle[2]-(unsigned)dialog->width);dialog->y=rectangle[1];break;
    case MBOX_MB_ALIGNBTMRIGHT:
        dialog->x=(int)((unsigned)rectangle[2]-(unsigned)dialog->width);
        dialog->y=(int)((unsigned)rectangle[3]-(unsigned)dialog->height);break;
    }
}
