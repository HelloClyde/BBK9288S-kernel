/* SPDX-License-Identifier: Apache-2.0
 * Zero-initialized ROM templates. The launcher and startup copy these
 * bytes into mutable internal RAM. No writes go to these ROM objects.
 */
#include "native_iram_stages.h"
#include <stddef.h>
#define INITIAL_DATA(section_name,alignment) \
    __attribute__((used,section(section_name),aligned(alignment)))

_Static_assert(sizeof(unsigned)==4,"idle counter width");

INITIAL_DATA(".wake_initial",4)
const struct WakeState native_wake_initial={0};

INITIAL_DATA(".idle_initial",4)
const unsigned native_idle_initial=0;

/* The bootstrap length is 334, so only the first 16 bytes following
 * the 218-byte display provider are copied to IRAM 0x14e..0x15e. */
INITIAL_DATA(".boot_reserved",2)
const unsigned char native_boot_reserved[16]={0};

/* The next 16 bytes remain solely in ROM before the speech loader. */
INITIAL_DATA(".speech_alignment",2)
const unsigned char native_speech_alignment[16]={0};
