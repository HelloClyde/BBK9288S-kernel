/* Audio-only data shapes. The build reads the exact pinned local input.
 * These types contain no sample material, decoder coefficients or ROM bytes. */
#ifndef NATIVE_AUDIO_ROM_H
#define NATIVE_AUDIO_ROM_H
#include <stddef.h>
struct AudioMetadata {
    unsigned char build[36], buffered_mode[4], edit_mode[4], lyric_ext[4];
};
struct OldAudioOpen {
    unsigned branch[8];  /* historical switch PC values, no function pointers */
};
struct LyricMetadata {
    unsigned char mode[4], artist[4], title[4], album[4], author[4], offset[8];
};
struct AudioMixer {
    unsigned short volume[64];
    unsigned short equalizer[6];
};
struct MpegHeaderTables {
    unsigned version[4], layer[4];
    unsigned bitrate[3][3][16];
    unsigned sample_rate[3][4];
    unsigned frame_samples[3][3];
};
struct PcmHeader {
    unsigned char riff[4];
    unsigned container_bytes;
    unsigned char wave[4], fmt[4];
    unsigned fmt_bytes;
    unsigned short format, channels;
    unsigned frequency, bytes_per_second;
    unsigned short block_align, bits;
    unsigned char data[4];
    unsigned payload_bytes;
};
struct WavMetadata {
    unsigned char buffered_mode[4];
    struct PcmHeader pcm;
};
struct AsfIdentifiers {
    unsigned char guid[62][16];
};
struct AudioFileMetadata {
    unsigned char buffered_mode[4], vbr_attribute[8];
    unsigned fields[8];
    unsigned char read_mode[4], source_mode[4], write_mode[4], stream_mode[4];
    struct PcmHeader pcm;
};
struct SpeechBooks {
    short predictors[8][10];
    short mean[10], coefficients[10];
    short first[256][3], middle[512][3];
    short third_wide[512][4], third_narrow[128][4];
    short gain[256][2][2];
    short root[49], root_pad;
    short cosine[65], cosine_pad;
    short slope[64];
};
struct SpeechLengths {
    short packet_bytes[3], pad;
};
#define AUDIO_SIZE(T,N) _Static_assert(sizeof(struct T)==(N),#T)
#define AUDIO_AT(T,F,N) _Static_assert(offsetof(struct T,F)==(N),#T "." #F)
AUDIO_SIZE(AudioMetadata,48);
AUDIO_SIZE(OldAudioOpen,32);
AUDIO_SIZE(LyricMetadata,28);
AUDIO_SIZE(AudioMixer,140);
AUDIO_AT(AudioMixer,equalizer,128);
AUDIO_SIZE(MpegHeaderTables,692);
AUDIO_AT(MpegHeaderTables,layer,16);
AUDIO_AT(MpegHeaderTables,bitrate,32);
AUDIO_AT(MpegHeaderTables,sample_rate,608);
AUDIO_AT(MpegHeaderTables,frame_samples,656);
AUDIO_SIZE(PcmHeader,44);
AUDIO_AT(PcmHeader,frequency,24);
AUDIO_AT(PcmHeader,payload_bytes,40);
AUDIO_SIZE(WavMetadata,48);
AUDIO_SIZE(AsfIdentifiers,992);
AUDIO_SIZE(AudioFileMetadata,104);
AUDIO_AT(AudioFileMetadata,pcm,60);
AUDIO_SIZE(SpeechBooks,12336);
#define BOOK_AT(F,A) AUDIO_AT(SpeechBooks,F,(A)-0x224f3a0)
BOOK_AT(mean,0x224f440);
BOOK_AT(coefficients,0x224f454);
BOOK_AT(first,0x224f468);
BOOK_AT(middle,0x224fa68);
BOOK_AT(third_wide,0x2250668);
BOOK_AT(third_narrow,0x2251668);
BOOK_AT(gain,0x2251a68);
BOOK_AT(root,0x2252268);
BOOK_AT(cosine,0x22522cc);
BOOK_AT(slope,0x2252350);
AUDIO_SIZE(SpeechLengths,8);
#undef AUDIO_SIZE
#undef AUDIO_AT
#undef BOOK_AT

/* Fixed ROM addresses use the same types as the validated initializers.
 * Retain original access widths and arithmetic at the call sites. */
#define BBK_ROM_AUDIO_MIXER_BASE 0x224ebe8u
#define BBK_ROM_AUDIO_MIXER_VOLUME (BBK_ROM_AUDIO_MIXER_BASE+(unsigned)offsetof(struct AudioMixer,volume))
_Static_assert(BBK_ROM_AUDIO_MIXER_VOLUME==0x224ebe8u,"AudioMixer.volume");
#define BBK_ROM_AUDIO_MIXER_EQUALIZER (BBK_ROM_AUDIO_MIXER_BASE+(unsigned)offsetof(struct AudioMixer,equalizer))
_Static_assert(BBK_ROM_AUDIO_MIXER_EQUALIZER==0x224ec68u,"AudioMixer.equalizer");
#define BBK_ROM_MPEG_HEADER_TABLES_BASE 0x224ec74u
#define BBK_ROM_MPEG_HEADER_TABLES_VERSION (BBK_ROM_MPEG_HEADER_TABLES_BASE+(unsigned)offsetof(struct MpegHeaderTables,version))
_Static_assert(BBK_ROM_MPEG_HEADER_TABLES_VERSION==0x224ec74u,"MpegHeaderTables.version");
#define BBK_ROM_MPEG_HEADER_TABLES_LAYER (BBK_ROM_MPEG_HEADER_TABLES_BASE+(unsigned)offsetof(struct MpegHeaderTables,layer))
_Static_assert(BBK_ROM_MPEG_HEADER_TABLES_LAYER==0x224ec84u,"MpegHeaderTables.layer");
#define BBK_ROM_MPEG_HEADER_TABLES_BITRATE (BBK_ROM_MPEG_HEADER_TABLES_BASE+(unsigned)offsetof(struct MpegHeaderTables,bitrate))
_Static_assert(BBK_ROM_MPEG_HEADER_TABLES_BITRATE==0x224ec94u,"MpegHeaderTables.bitrate");
#define BBK_ROM_MPEG_HEADER_TABLES_SAMPLE_RATE (BBK_ROM_MPEG_HEADER_TABLES_BASE+(unsigned)offsetof(struct MpegHeaderTables,sample_rate))
_Static_assert(BBK_ROM_MPEG_HEADER_TABLES_SAMPLE_RATE==0x224eed4u,"MpegHeaderTables.sample_rate");
#define BBK_ROM_MPEG_HEADER_TABLES_FRAME_SAMPLES (BBK_ROM_MPEG_HEADER_TABLES_BASE+(unsigned)offsetof(struct MpegHeaderTables,frame_samples))
_Static_assert(BBK_ROM_MPEG_HEADER_TABLES_FRAME_SAMPLES==0x224ef04u,"MpegHeaderTables.frame_samples");
#define BBK_ROM_ASF_IDENTIFIERS_BASE 0x224ef58u
#define BBK_ROM_ASF_IDENTIFIERS_GUID (BBK_ROM_ASF_IDENTIFIERS_BASE+(unsigned)offsetof(struct AsfIdentifiers,guid))
_Static_assert(BBK_ROM_ASF_IDENTIFIERS_GUID==0x224ef58u,"AsfIdentifiers.guid");
#define BBK_ROM_SPEECH_BOOKS_BASE 0x224f3a0u
#define BBK_ROM_SPEECH_BOOKS_PREDICTORS (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,predictors))
_Static_assert(BBK_ROM_SPEECH_BOOKS_PREDICTORS==0x224f3a0u,"SpeechBooks.predictors");
#define BBK_ROM_SPEECH_BOOKS_MEAN (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,mean))
_Static_assert(BBK_ROM_SPEECH_BOOKS_MEAN==0x224f440u,"SpeechBooks.mean");
#define BBK_ROM_SPEECH_BOOKS_COEFFICIENTS (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,coefficients))
_Static_assert(BBK_ROM_SPEECH_BOOKS_COEFFICIENTS==0x224f454u,"SpeechBooks.coefficients");
#define BBK_ROM_SPEECH_BOOKS_FIRST (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,first))
_Static_assert(BBK_ROM_SPEECH_BOOKS_FIRST==0x224f468u,"SpeechBooks.first");
#define BBK_ROM_SPEECH_BOOKS_MIDDLE (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,middle))
_Static_assert(BBK_ROM_SPEECH_BOOKS_MIDDLE==0x224fa68u,"SpeechBooks.middle");
#define BBK_ROM_SPEECH_BOOKS_THIRD_WIDE (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,third_wide))
_Static_assert(BBK_ROM_SPEECH_BOOKS_THIRD_WIDE==0x2250668u,"SpeechBooks.third_wide");
#define BBK_ROM_SPEECH_BOOKS_THIRD_NARROW (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,third_narrow))
_Static_assert(BBK_ROM_SPEECH_BOOKS_THIRD_NARROW==0x2251668u,"SpeechBooks.third_narrow");
#define BBK_ROM_SPEECH_BOOKS_GAIN (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,gain))
_Static_assert(BBK_ROM_SPEECH_BOOKS_GAIN==0x2251a68u,"SpeechBooks.gain");
#define BBK_ROM_SPEECH_BOOKS_ROOT (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,root))
_Static_assert(BBK_ROM_SPEECH_BOOKS_ROOT==0x2252268u,"SpeechBooks.root");
#define BBK_ROM_SPEECH_BOOKS_COSINE (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,cosine))
_Static_assert(BBK_ROM_SPEECH_BOOKS_COSINE==0x22522ccu,"SpeechBooks.cosine");
#define BBK_ROM_SPEECH_BOOKS_SLOPE (BBK_ROM_SPEECH_BOOKS_BASE+(unsigned)offsetof(struct SpeechBooks,slope))
_Static_assert(BBK_ROM_SPEECH_BOOKS_SLOPE==0x2252350u,"SpeechBooks.slope");
#define BBK_ROM_SPEECH_LENGTHS_BASE 0x22523d0u
#define BBK_ROM_SPEECH_LENGTHS_PACKET_BYTES (BBK_ROM_SPEECH_LENGTHS_BASE+(unsigned)offsetof(struct SpeechLengths,packet_bytes))
_Static_assert(BBK_ROM_SPEECH_LENGTHS_PACKET_BYTES==0x22523d0u,"SpeechLengths.packet_bytes");
#endif
