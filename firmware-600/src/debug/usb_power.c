/* SPDX-License-Identifier: GPL-3.0-only */
/* Pinned 9288S USB power policy, also used by the unified 600 path.
 * Native 02067826 reads this VBUS bit even outside USB data mode.
 * No controller, clock, user preference or manual power-key writes here.
 */
typedef unsigned U;
#define BYTE(a) (*(volatile unsigned char *)(a))
#define WORD(a) (*(volatile U *)(a))

U usb_idle_active(void)
{
    return (BYTE(0x01000022)&0x80u)!=0 || WORD(0x02308c08)!=0;
}

static U idle_event(U flag)
{
    if(!usb_idle_active())return BYTE(0x02380000+flag);
    /* A timeout can already be pending when a cable is inserted. Refresh
     * the idle timers at their consumers as well as at the native RTC gate.
     * Leave the battery-poll flag 02 and all manual/low-battery paths intact.
     */
    BYTE(0x02380003)=BYTE(0x022f8569);BYTE(0x02380004)=0;
    BYTE(0x02380005)=BYTE(0x022f856a);BYTE(0x02380006)=0;
    BYTE(0x02380007)=BYTE(0x022f8554);BYTE(0x02380008)=0;
    return 0;
}
U usb_idle_standby(void) {return idle_event(4);}
U usb_idle_sleep(void) {return idle_event(6);}
U usb_idle_backlight(void) {return idle_event(8);}
