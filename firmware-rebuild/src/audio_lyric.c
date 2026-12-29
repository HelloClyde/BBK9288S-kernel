/* SPDX-License-Identifier: Apache-2.0 */
#include "native_boot_io.h"
#include "native_audio_ram.h"
#include "native_audio_lyric.h"

#define LYRIC_FN(n) __attribute__((used,noinline,section(".c_" #n)))

/* Keep the two original entries separate. The public SDK method calls
 * the driver's query even when the optional count pointer is NULL. */
LYRIC_FN(native_audio_GetLyric)
const native_audio_lyric_tag *native_audio_GetLyric(unsigned long *tag_count)
{
    return native_audio_QueryLyric(tag_count);
}

LYRIC_FN(native_audio_QueryLyric)
const native_audio_lyric_tag *native_audio_QueryLyric(unsigned long *tag_count)
{
    if (!*(const volatile unsigned *)BBK_IO_STORAGE_LYRIC_LOADED) {
        if (tag_count) *tag_count = 0;
        return 0;
    }
    if (tag_count) *tag_count = *(const volatile unsigned long *)NATIVE_AUDIO_RAM_LYRIC_COUNT;
    return *(const native_audio_lyric_tag *volatile *)NATIVE_AUDIO_RAM_LYRIC_TAGS;
}
