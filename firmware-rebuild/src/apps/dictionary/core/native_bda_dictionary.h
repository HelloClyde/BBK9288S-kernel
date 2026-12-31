/* SPDX-License-Identifier: Apache-2.0 */
/* Dictionary API as recovered from the 9288S entry points.
 * The original SDK specifies the address of this table only.
 * OpenDictSelection additionally preserves incoming R1 for the C body. */
#ifndef NATIVE_BDA_DICTIONARY_H
#define NATIVE_BDA_DICTIONARY_H
#include <stddef.h>

struct native_dictionary_lookup_view;
struct native_dictionary_result_view;
struct native_dictionary_source_record;

void native_dictionary_ResetViewState(void);
unsigned int native_dictionary_LoadConfiguration(const char *, struct native_dictionary_source_record *, unsigned int);
int native_dictionary_ReleaseBuffers(void);
int native_dictionary_ActivateSource(const struct native_dictionary_source_record *);
void native_dictionary_ReleaseView(void);
int native_dictionary_SearchWord(const char *);
int native_dictionary_ReadText(int, unsigned char *, int, int);
int native_dictionary_ActivateBufferedSource(const struct native_dictionary_source_record *, unsigned int);
int native_dictionary_SearchBufferedWord(const char *);
int native_dictionary_SearchSource(unsigned int, const char *);
int native_dictionary_ReadSourceDetail(unsigned int, int, unsigned char *);
int native_dictionary_ReadSourceHeading(unsigned int, int, unsigned char *);
unsigned int native_dictionary_LookupExactText(const char *, const char *, unsigned char *);
int native_dictionary_PlayBankEntry(unsigned int, unsigned int);
int native_dictionary_HasPronunciation(unsigned int, unsigned int);
int native_dictionary_PlayPronunciation(unsigned int, unsigned int);
void native_dictionary_ReadConfig(int);
void native_dictionary_CloseConfig(void);
unsigned int native_gui_boot_RegisterDictView(void);
unsigned int native_dictionary_UnregisterDictView(void);
int native_dictionary_RunTextModal(int, volatile void *);
int native_dictionary_RunLookupView(struct native_dictionary_lookup_view *);
unsigned int dictionary_query_SelectResult(int, struct native_dictionary_result_view *);
int native_dictionary_OpenDownloaded(const char *, unsigned int);
int native_dictionary_PlayCompressedWord(const unsigned char *, unsigned int);
int native_dictionary_OpenDictSelection(int, const char *, unsigned int);
int native_dictionary_CreatePreview(int);
void native_dictionary_LookupPreview(int, int, int, const char *);

struct dictionary_api {
    void (*ResetViewState)(void);
    unsigned int (*LoadConfiguration)(const char *, struct native_dictionary_source_record *, unsigned int);
    int (*ReleaseBuffers)(void);
    int (*ActivateSource)(const struct native_dictionary_source_record *);
    void (*ReleaseView)(void);
    int (*SearchWord)(const char *);
    int (*ReadText)(int, unsigned char *, int, int);
    int (*ActivateBufferedSource)(const struct native_dictionary_source_record *, unsigned int);
    int (*SearchBufferedWord)(const char *);
    int (*SearchSource)(unsigned int, const char *);
    int (*ReadSourceDetail)(unsigned int, int, unsigned char *);
    int (*ReadSourceHeading)(unsigned int, int, unsigned char *);
    unsigned int (*LookupExactText)(const char *, const char *, unsigned char *);
    int (*PlayBankEntry)(unsigned int, unsigned int);
    int (*HasPronunciation)(unsigned int, unsigned int);
    int (*PlayPronunciation)(unsigned int, unsigned int);
    void (*ReadConfig)(int);
    void (*CloseConfig)(void);
    unsigned int (*gui_boot_RegisterDictView)(void);
    unsigned int (*UnregisterDictView)(void);
    int (*RunTextModal)(int, volatile void *);
    int (*RunLookupView)(struct native_dictionary_lookup_view *);
    unsigned int (*query_SelectResult)(int, struct native_dictionary_result_view *);
    int (*OpenDownloaded)(const char *, unsigned int);
    int (*PlayCompressedWord)(const unsigned char *, unsigned int);
    int (*OpenDictSelection)(int, const char *, unsigned int);
    int (*CreatePreview)(int);
    void (*LookupPreview)(int, int, int, const char *);
};
_Static_assert(sizeof(struct dictionary_api) == 112, "dictionary table ABI");
_Static_assert(offsetof(struct dictionary_api, ResetViewState) == 0, "dictionary slot 0");
_Static_assert(offsetof(struct dictionary_api, LoadConfiguration) == 4, "dictionary slot 1");
_Static_assert(offsetof(struct dictionary_api, ReleaseBuffers) == 8, "dictionary slot 2");
_Static_assert(offsetof(struct dictionary_api, ActivateSource) == 12, "dictionary slot 3");
_Static_assert(offsetof(struct dictionary_api, ReleaseView) == 16, "dictionary slot 4");
_Static_assert(offsetof(struct dictionary_api, SearchWord) == 20, "dictionary slot 5");
_Static_assert(offsetof(struct dictionary_api, ReadText) == 24, "dictionary slot 6");
_Static_assert(offsetof(struct dictionary_api, ActivateBufferedSource) == 28, "dictionary slot 7");
_Static_assert(offsetof(struct dictionary_api, SearchBufferedWord) == 32, "dictionary slot 8");
_Static_assert(offsetof(struct dictionary_api, SearchSource) == 36, "dictionary slot 9");
_Static_assert(offsetof(struct dictionary_api, ReadSourceDetail) == 40, "dictionary slot 10");
_Static_assert(offsetof(struct dictionary_api, ReadSourceHeading) == 44, "dictionary slot 11");
_Static_assert(offsetof(struct dictionary_api, LookupExactText) == 48, "dictionary slot 12");
_Static_assert(offsetof(struct dictionary_api, PlayBankEntry) == 52, "dictionary slot 13");
_Static_assert(offsetof(struct dictionary_api, HasPronunciation) == 56, "dictionary slot 14");
_Static_assert(offsetof(struct dictionary_api, PlayPronunciation) == 60, "dictionary slot 15");
_Static_assert(offsetof(struct dictionary_api, ReadConfig) == 64, "dictionary slot 16");
_Static_assert(offsetof(struct dictionary_api, CloseConfig) == 68, "dictionary slot 17");
_Static_assert(offsetof(struct dictionary_api, gui_boot_RegisterDictView) == 72, "dictionary slot 18");
_Static_assert(offsetof(struct dictionary_api, UnregisterDictView) == 76, "dictionary slot 19");
_Static_assert(offsetof(struct dictionary_api, RunTextModal) == 80, "dictionary slot 20");
_Static_assert(offsetof(struct dictionary_api, RunLookupView) == 84, "dictionary slot 21");
_Static_assert(offsetof(struct dictionary_api, query_SelectResult) == 88, "dictionary slot 22");
_Static_assert(offsetof(struct dictionary_api, OpenDownloaded) == 92, "dictionary slot 23");
_Static_assert(offsetof(struct dictionary_api, PlayCompressedWord) == 96, "dictionary slot 24");
_Static_assert(offsetof(struct dictionary_api, OpenDictSelection) == 100, "dictionary slot 25");
_Static_assert(offsetof(struct dictionary_api, CreatePreview) == 104, "dictionary slot 26");
_Static_assert(offsetof(struct dictionary_api, LookupPreview) == 108, "dictionary slot 27");

extern const struct dictionary_api native_prefix_dictionary_words;
extern const struct dictionary_api native_dictionary_mirror;

#endif
