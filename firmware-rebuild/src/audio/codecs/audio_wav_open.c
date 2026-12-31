/* SPDX-License-Identifier: Apache-2.0
 * Full owned original0208e64e..0208eaf0,426 logical instructions.
 */
#include "native_audio_codec_contexts.h"
#include "native_audio_file_context.h"
#include "native_audio_wav_open.h"
#define WAV_W(a) (*(volatile unsigned *)(a))
#define WAV_H(a) (*(volatile unsigned short *)(a))
#define WAV_B(a) (*(volatile unsigned char *)(a))

/* The original56-byte frame area is shared across all parser calls.
 * chunk_bytes at12 is also the ADPCM cbSize destination: the two-byte
 * read replaces only its low half, keeping the original upper half. */
typedef struct {
    unsigned riff,wave,chunk_id,chunk_bytes;
    unsigned short format,channels;
    unsigned sample_rate,bit_rate,unit_bytes;
    unsigned short bits_per_sample,unused34;
    unsigned block_milliseconds,duration,index,file_length,units;
} native_audio_wav_work56;
_Static_assert(sizeof(native_audio_wav_work56)==56 && offsetof(native_audio_wav_work56,format)==16 &&
               offsetof(native_audio_wav_work56,sample_rate)==20 && offsetof(native_audio_wav_work56,unit_bytes)==28 &&
               offsetof(native_audio_wav_work56,bits_per_sample)==32 && offsetof(native_audio_wav_work56,duration)==40 &&
               offsetof(native_audio_wav_work56,file_length)==48 && offsetof(native_audio_wav_work56,units)==52,"actual WAV parser frame fields");
static const char wav_read_mode[]="rb"; /* actual0224f368 */

__attribute__((used,noinline,section(".c_native_audio_codec_OpenWAV")))
int native_audio_codec_OpenWAV(native_audio_wav_open_param *parameters)
{
    native_audio_wav_work56 work;
    volatile native_audio_wav_open_param *live=parameters;
    unsigned prefix_bytes,data_length_word_offset,skip,error,context,value,allocated,header;
    if((unsigned)live->Mode&8u) {WAV_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=5;return -1;}
    struct u_FAT_FILE *file=native_fs_fopen(live->Filename,wav_read_mode);
    if(!file) {WAV_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=7;return -1;}
    (void)native_fs_fseek(file,0,2);
    work.file_length=(unsigned)native_fs_ftell(file);
    (void)native_fs_fseek(file,0,0);
    /* Original ignores these initial and individual-format read results.
     * Short reads/data-before-fmt can retain indeterminate parser bytes;
     * no whole-workspace initialization or new malformed-file guard. */
    (void)native_fs_fread(&work.riff,1,4,file);
    if(work.riff!=0x46464952u) {error=2;goto fail;}
    (void)native_fs_fseek(file,4,1);
    (void)native_fs_fread(&work.wave,1,4,file);
    if(work.wave!=0x45564157u) {error=2;goto fail;}
    work.duration=0;
    work.sample_rate=1;
    for(;;) {
        if(!native_fs_fread(&work.chunk_id,4,1,file)) {error=5;goto fail;}
        if(!native_fs_fread(&work.chunk_bytes,4,1,file)) {error=5;goto fail;}
        if(work.chunk_id==0x20746d66u) { /* fmt */
            (void)native_fs_fread(&work.format,1,2,file);
            if(work.format!=1u && work.format!=17u) {error=5;goto fail;}
            (void)native_fs_fread(&work.channels,1,2,file);
            (void)native_fs_fread(&work.sample_rate,1,4,file);
            (void)native_fs_fread(&work.bit_rate,1,4,file);
            work.bit_rate<<=3;
            work.unit_bytes=0;
            (void)native_fs_fread(&work.unit_bytes,1,2,file);
            (void)native_fs_fread(&work.bits_per_sample,1,2,file);
            work.block_milliseconds=0;
            if(work.format==17u) {
                (void)native_fs_fread(&work.chunk_bytes,1,2,file);
                (void)native_fs_fread(&work.block_milliseconds,1,2,file);
                work.block_milliseconds=native_runtime_signed_divide(work.block_milliseconds*1000u,work.sample_rate);
                if(work.chunk_bytes>2u) (void)native_fs_fseek(file,(long)(work.chunk_bytes-2u),1);
            }
            if(work.block_milliseconds) continue;
            work.block_milliseconds=1;
            unsigned quotient=native_runtime_signed_divide(work.sample_rate,1000u);
            work.unit_bytes=(quotient*(unsigned)work.bits_per_sample)>>3;
            if(work.chunk_bytes>16u) {skip=work.chunk_bytes-16u;goto skip_chunk;}
            continue;
        }
        if(work.chunk_id==0x74636166u) { /* fact */
            (void)native_fs_fread(&work.duration,1,4,file);
            if(work.duration<=0x003fffffu) work.duration=native_runtime_signed_divide(work.duration*1000u,work.sample_rate);
            else work.duration=native_runtime_signed_divide(work.duration,work.sample_rate)*1000u;
            if(work.chunk_bytes>4u) {skip=work.chunk_bytes-4u;goto skip_chunk;}
            continue;
        }
        if(work.chunk_id==0x61746164u) { /* data */
            data_length_word_offset=(unsigned)native_fs_ftell(file)-4u;
            if(!work.duration) {
                if(work.chunk_bytes<=0x007fffffu) {
                    unsigned samples=native_runtime_signed_divide(work.chunk_bytes<<3,(unsigned)work.bits_per_sample);
                    work.duration=native_runtime_signed_divide(samples*1000u,work.sample_rate);
                } else {
                    unsigned samples=native_runtime_signed_divide(work.chunk_bytes<<3,(unsigned)work.bits_per_sample);
                    work.duration=native_runtime_signed_divide(samples,work.sample_rate)*1000u;
                }
            }
            /* R3 caches the SECOND ftell result before division; it is not
             * that divide's result. units at52 is a distinct value. */
            prefix_bytes=(unsigned)native_fs_ftell(file);
            work.units=native_runtime_signed_divide(work.chunk_bytes,work.unit_bytes);
            break;
        }
        skip=work.chunk_bytes;
skip_chunk:
        /* Original seeks the exact size; no even-byte RIFF padding added. */
        (void)native_fs_fseek(file,(long)skip,1);
    }
    if(!prefix_bytes) {error=2;goto fail;}
    if(prefix_bytes>512u || work.bit_rate>800000u) {error=5;goto fail;}
    for(work.index=0;work.index<NATIVE_AUDIO_CONTEXT_COUNT;++work.index) if(!native_audio_ram_wav_contexts[work.index]) break;
    if(work.index==NATIVE_AUDIO_CONTEXT_COUNT) {error=6;goto fail;}
    allocated=native_runtime_malloc(sizeof(native_audio_wav_context));
    native_audio_ram_wav_contexts[work.index]=allocated;
    if(!allocated) {error=3;goto fail;}
    /* Original R1 caches the slot ADDRESS across the following calls;
     * its pointer value is still freshly loaded for every field access. */
    volatile native_audio_address32 *slot=&native_audio_ram_wav_contexts[work.index];
    context=*slot;
    (void)native_runtime_memset(context,0,sizeof(native_audio_wav_context));
    context=*slot;WAV_W(context+WAV_OFFSET(file))=(unsigned)file;
    allocated=native_runtime_malloc(prefix_bytes);
    context=*slot;WAV_W(context+WAV_OFFSET(header))=allocated;
    context=*slot;header=WAV_W(context+WAV_OFFSET(header));
    if(!header) {
        /* Original frees the fresh slot but does NOT clear that slot.
         * Preserve the old dangling-pointer failure path, explicitly OPEN. */
        native_runtime_free(*slot);error=3;goto fail;
    }
    (void)native_fs_fseek(file,0,0);
    context=*slot;header=WAV_W(context+WAV_OFFSET(header));
    (void)native_fs_fread((void*)header,1,prefix_bytes,file);
    unsigned quotient=native_runtime_signed_divide(work.file_length-prefix_bytes,work.unit_bytes);
    unsigned aligned=quotient*work.unit_bytes;
    work.file_length=aligned;
    context=*slot;WAV_W(context+WAV_OFFSET(initial_riff_length))=aligned-8u;
    context=*slot;value=work.file_length-prefix_bytes;WAV_W(context+WAV_OFFSET(initial_data_length))=value;
    context=*slot;WAV_W(context+WAV_OFFSET(length_word))=data_length_word_offset;
    context=*slot;WAV_W(context+WAV_OFFSET(header_bytes))=prefix_bytes;
    context=*slot;value=work.file_length;WAV_W(context+WAV_OFFSET(info.dwFileLength))=value;
    context=*slot;value=work.duration;WAV_W(context+WAV_OFFSET(info.dwDuration))=value;
    context=*slot;
    quotient=native_runtime_signed_divide(work.bit_rate,1000u);
    WAV_W(context+WAV_OFFSET(info.dwBitRate))=quotient;
    context=*slot;value=work.sample_rate;WAV_W(context+WAV_OFFSET(info.dwSampleRate))=value;
    context=*slot;value=(unsigned char)work.bits_per_sample;WAV_B(context+WAV_OFFSET(info.bSampleSize))=(unsigned char)value;
    context=*slot;value=(unsigned char)work.channels;WAV_B(context+WAV_OFFSET(info.bChannels))=(unsigned char)value;
    context=*slot;WAV_B(context+WAV_OFFSET(info.bIsVBR))=0;
    context=*slot;WAV_B(context+WAV_OFFSET(info.bIsProtected))=0;
    context=*slot;value=work.units;WAV_W(context+WAV_OFFSET(info.dwNumOfFrames))=value;
    context=*slot;value=work.unit_bytes;WAV_W(context+WAV_OFFSET(info.dwFrameSize))=value;
    context=*slot;value=work.block_milliseconds;WAV_W(context+WAV_OFFSET(info.dwFrameDuration))=value;
    context=*slot;WAV_W(context+WAV_OFFSET(info.dwFrameOffset))=prefix_bytes;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szArtist))=0;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szAlbumTitle))=0;
    context=*slot;WAV_H(context+WAV_OFFSET(info.wYear))=0;
    context=*slot;WAV_H(context+WAV_OFFSET(info.wTrackNumber))=1;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szGenre))=0;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szLyrics))=0;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szTitle))=0;
    context=*slot;WAV_W(context+WAV_OFFSET(info.szComments))=0;
    WAV_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=0;
    return(int)work.index;
fail:
    WAV_W(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=error;
    (void)native_fs_fclose(file);
    return -1;
}
