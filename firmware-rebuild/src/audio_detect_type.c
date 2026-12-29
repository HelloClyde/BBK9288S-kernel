/* SPDX-License-Identifier: Apache-2.0
 * Complete owned 02087ba6..02087cd8 (105 logical instructions).
 * This is a header detector with an original rewrite side effect, not an
 * extension lookup. Existing native FS C suppliers use private nominal
 * declarations; genuine Down_Include has no public FSystem header.
 */
#include "native_audio_ram.h"
#include "native_audio_adp_context.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_open_suppliers.h"

typedef struct {
    unsigned magic;
    native_audio_adp_header recording;
} native_audio_detect_work64;
_Static_assert(sizeof(native_audio_detect_work64)==64 &&
               offsetof(native_audio_detect_work64,recording)==4,"header detector workspace");
static const char detect_read_mode[]="rbf"; /* fixed data 0224eba0 */
static const char detect_rewrite_mode[]="rw"; /* fixed data 0224eba4 */

__attribute__((used,noinline,section(".c_native_audio_DetectType")))
int native_audio_DetectType(char *filename)
{
    native_audio_detect_work64 work;
    struct u_FAT_FILE *file=native_fs_fopen(filename,detect_read_mode);
    if (!file) {
        *(volatile unsigned *)NATIVE_AUDIO_RAM_TASK_STATE_ERROR=7;
        return -1;
    }
    /* Original ignores this return. A short absolute read can leave magic
     * bytes indeterminate; no deterministic zero-fill is introduced. */
    (void)native_fs_abs_read(&work.magic,0,sizeof(work.magic),file);
    (void)native_fs_fclose(file);
    unsigned magic=work.magic;
    if (magic==0x42424545u) return STREAM_BLM;
    if (magic==0x46464952u) return STREAM_WAV;
    if (magic==0x6468544du) return STREAM_MID;
    if (magic==0x75b22630u) return STREAM_ASF;
    if (magic!=0x52494646u) return STREAM_MP3;

    file=native_fs_fopen(filename,detect_rewrite_mode);
    if (!file) return -1; /* unlike initial open, no global error write */
    /* Offset32 is the selected FS provider's directory-entry file-size
     * word (entry offset4 + size offset28), not an invented SDK FILE type.
     * SUB immediate 0x3c is unsigned60; AND EXT7936 sign-extends to FFFFC000. */
    unsigned aligned=(ADP_FILE_FIELD(file,length)-sizeof(work.recording)) &
                     ~(sizeof(((native_audio_adp_context *)0)->payload)-1u);
    if (native_fs_fread(work.recording.bytes,1,sizeof(work.recording),file)!=sizeof(work.recording)) {
        (void)native_fs_fclose(file);
        return -1;
    }
    work.recording.bytes[0]=0x52;
    work.recording.bytes[1]=0x49;
    work.recording.bytes[2]=0x46;
    work.recording.bytes[3]=0x46;
    work.recording.fields.riff_bytes=aligned+sizeof(work.recording)-8u;
    /* Original: add255 only when negative, arithmetic shift8, then
     * ((q<<6)-q)*8+q. Signed division truncates toward zero; multiply is
     * explicitly unsigned so overflow is the original modulo32 behavior. */
    unsigned quotient=(unsigned)((int)aligned/ADP_BLOCK_BYTES);
    work.recording.fields.sample_count=quotient*ADP_SAMPLES_PER_BLOCK;
    work.recording.fields.data_bytes=aligned;
    (void)native_fs_fseek(file,0,0);
    if (native_fs_fwrite(work.recording.bytes,1,sizeof(work.recording),file)!=sizeof(work.recording)) {
        (void)native_fs_fclose(file);
        return -1;
    }
    (void)native_fs_fclose(file);
    return STREAM_WAV;
}
