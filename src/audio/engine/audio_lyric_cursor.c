/* SPDX-License-Identifier: Apache-2.0
 * Original 0208a1c6. First tag at or after the requested signed time.
 * On exhaustion the firmware reloads its count and chooses the last tag.
 */
#include "native_boot_io.h"
#include "native_audio_lyric_records.h"
#include "native_audio_lyric_cursor.h"
#define WORD(a) (*(volatile unsigned *)(a))
__attribute__((used,noinline,section(".c_native_audio_GetLyricCursor")))
const native_audio_lyric_tag *native_audio_GetLyricCursor(long time)
{
    if (!WORD(BBK_IO_STORAGE_LYRIC_LOADED)) return 0;
    unsigned count=AUDIO_LRC.count;
    if ((int)count>0) {
        unsigned base=AUDIO_LRC.tags;
        for (unsigned i=0;i<count;i++) {
            unsigned at=native_lyric_record_address(base,i);
            if (((const volatile native_audio_lyric_tag *)at)->Time>=time) {
                AUDIO_LRC.current=i;
                return (const native_audio_lyric_tag *)at;
            }
        }
    }
    unsigned index=AUDIO_LRC.count-1u;
    AUDIO_LRC.current=index;
    return (const native_audio_lyric_tag *)native_lyric_record_address(AUDIO_LRC.tags,index);
}
