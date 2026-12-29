/* SPDX-License-Identifier: Apache-2.0
 * Original 0208a1c6. First tag at or after the requested signed time.
 * On exhaustion the firmware reloads its count and chooses the last tag.
 */
#include "native_boot_io.h"
#include "native_audio_ram.h"
#include "native_audio_lyric_cursor.h"
#define WORD(a) (*(volatile unsigned *)(a))
#define TAG_BASE WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS)
#define TAG_COUNT WORD(NATIVE_AUDIO_RAM_LYRIC_COUNT)
#define CURRENT WORD(NATIVE_AUDIO_RAM_LYRIC_CURRENT)
_Static_assert(sizeof(native_audio_lyric_tag)==20 && offsetof(native_audio_lyric_tag,Time)==0,"LYRICTAG20");
__attribute__((used,noinline,section(".c_native_audio_GetLyricCursor")))
const native_audio_lyric_tag *native_audio_GetLyricCursor(long time)
{
    if (!WORD(BBK_IO_STORAGE_LYRIC_LOADED)) return 0;
    unsigned count=TAG_COUNT;
    if ((int)count>0) {
        unsigned base=TAG_BASE;
        for (unsigned i=0;i<count;i++) {
            unsigned at=base+i*sizeof(native_audio_lyric_tag);
            if ((int)WORD(at)>=time) {
                CURRENT=i;
                return (const native_audio_lyric_tag *)at;
            }
        }
    }
    unsigned index=TAG_COUNT-1u;
    CURRENT=index;
    return (const native_audio_lyric_tag *)(TAG_BASE+index*sizeof(native_audio_lyric_tag));
}
