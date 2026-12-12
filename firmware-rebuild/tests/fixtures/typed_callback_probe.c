/* Test-only typed indirect calls through real initialized/ROM callback cells. */
#include "raster_pixel.h"
#define PROBE __attribute__((used,section(".probe")))
PROBE unsigned probe_initialized_GAL_callback(void)
{
    typedef void (*Disable)(volatile GC*);
    volatile GC *gc=(volatile GC*)0x027d0000;
    Disable volatile *slot=(Disable volatile*)0x02380100;
    (*slot)(gc);
    return (unsigned)gc->clipping;
}
PROBE unsigned probe_ROM_USB_callback(void)
{
    typedef void (*State)(void);
    State volatile *slot=(State volatile*)0x0224e9d0;
    (*slot)();
    return *(volatile unsigned char*)0x02308c35;
}
