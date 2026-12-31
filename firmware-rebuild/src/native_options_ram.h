/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_OPTIONS_RAM_H
#define NATIVE_OPTIONS_RAM_H
struct tagSliderCtrl;
struct Options {
    unsigned bitmap[11],help[11];
    unsigned reserved,active;
    unsigned char stage,pad[3];
    unsigned calibration_accepted,calibration_active;
    unsigned char current[2],pad2[2];
    struct tagSliderCtrl *slider[2];
    unsigned keydown,mousedown,edit;
    unsigned char old[2],pad3[2];
    unsigned mode,connection;
    unsigned char connected,pad4[3];
};
extern volatile struct Options native_boot_ram_options;
#define BBK_OPTIONS_RAM (*(volatile struct Options *)0x238f0dcu)
_Static_assert(sizeof(struct Options)==148,"option RAM span");
_Static_assert(__builtin_offsetof(struct Options,bitmap)==0,"bitmap offset");
_Static_assert(__builtin_offsetof(struct Options,help)==44,"help offset");
_Static_assert(__builtin_offsetof(struct Options,active)==92,"active offset");
_Static_assert(__builtin_offsetof(struct Options,stage)==96,"stage offset");
_Static_assert(__builtin_offsetof(struct Options,calibration_accepted)==100,"calibration_accepted offset");
_Static_assert(__builtin_offsetof(struct Options,calibration_active)==104,"calibration_active offset");
_Static_assert(__builtin_offsetof(struct Options,current)==108,"current offset");
_Static_assert(sizeof(((struct Options *)0)->slider)==8 &&
               __builtin_offsetof(struct Options,slider)==112,"slider offset");
_Static_assert(__builtin_offsetof(struct Options,keydown)==120,"keydown offset");
_Static_assert(__builtin_offsetof(struct Options,mousedown)==124,"mousedown offset");
_Static_assert(__builtin_offsetof(struct Options,edit)==128,"edit offset");
_Static_assert(__builtin_offsetof(struct Options,old)==132,"old offset");
_Static_assert(__builtin_offsetof(struct Options,mode)==136,"mode offset");
_Static_assert(__builtin_offsetof(struct Options,connection)==140,"connection offset");
_Static_assert(__builtin_offsetof(struct Options,connected)==144,"connected offset");
#endif
