/* SPDX-License-Identifier: Apache-2.0
 * Six read-only records, emitted by rom_tail.py from the fixed local input.
 * Keep the fixed byte addresses for SDK calls and cross-record lookups.
 * The degree table is contiguous across two records. Values 49 through 90
 * are read from the start of the following GUI data bank.
 */
#ifndef NATIVE_ROM_TAIL_VIEWS_H
#define NATIVE_ROM_TAIL_VIEWS_H
#include "native_rom_tail.h"
#define BBK_ROM_INPUT(field) (0x2099100u + __builtin_offsetof(struct RomInputResources,field))
#define BBK_ROM_EDIT(field) (0x20994e0u + __builtin_offsetof(struct RomEditResources,field))
#define BBK_ROM_MULTIEDIT(field) (0x209983cu + __builtin_offsetof(struct RomMultiEditNames,field))
#define BBK_ROM_PROGRESS(field) (0x2099a2cu + __builtin_offsetof(struct RomProgressNames,field))
#define BBK_ROM_TREE(field) (0x2099aa8u + __builtin_offsetof(struct RomTreeNames,field))
#define BBK_ROM_DRAW(field) (0x2099c28u + __builtin_offsetof(struct RomDrawingResources,field))

_Static_assert(sizeof(struct RomTouchPoint)==4 &&
               __builtin_offsetof(struct RomTouchPoint,y)==2 &&
               sizeof(struct RomBitmapMessages)==296,
               "Touch and drawing layouts");
_Static_assert(BBK_ROM_DRAW(sine_0_through_48)+49u*sizeof(double)==0x209a000u,
               "Quarter-wave table boundary");
#endif
