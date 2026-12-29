/* SPDX-License-Identifier: Apache-2.0 */
/* C33 callback records. Every declaration is checked against its provider by the build. */
#include <stddef.h>

#include "native_bda_dictionary.h"
#include "native_bda_audio.h"
void native_usb_bulk_in_start(void);
void native_usb_bulk_in_wait(void);
void native_usb_bulk_out_start(void);
void native_usb_bulk_out_wait(void);
void native_usb_ep0_setup(void);
void native_usb_ep0_in_start(void);
void native_usb_ep0_in_wait(void);
void native_usb_ep0_out_wait(void);
void native_usb_ep0_out_read(void);
void native_usb_ep0_commit_out(void);
void native_usb_ep0_status_start(void);
void native_usb_ep0_status_wait(void);
void native_usb_bot_wait_cbw(void);
void native_usb_bot_dispatch(void);
void native_usb_bot_wait_data(void);
void native_usb_bot_wait_csw(void);
void native_usb_cbi_status_start(void);
void native_usb_cbi_status_wait(void);
unsigned int native_usb_get_status(void);
unsigned int native_usb_clear_feature(void);
unsigned int native_usb_reject_request(void);
unsigned int native_usb_set_feature(void);
unsigned int native_usb_set_address(void);
unsigned int native_usb_get_descriptor(void);
unsigned int native_usb_get_configuration(void);
unsigned int native_usb_set_configuration(void);
unsigned int native_usb_get_interface(void);
unsigned int native_usb_set_interface(void);

struct transport_api {
    void (*bulk_in_start)(void);
    void (*bulk_in_wait)(void);
    void (*bulk_out_start)(void);
    void (*bulk_out_wait)(void);
    void (*ep0_setup)(void);
    void (*ep0_in_start)(void);
    void (*ep0_in_wait)(void);
    void (*ep0_out_wait)(void);
    void (*ep0_out_read)(void);
    void (*ep0_commit_out)(void);
    void (*ep0_status_start)(void);
    void (*ep0_status_wait)(void);
    void (*bot_wait_cbw)(void);
    void (*bot_dispatch)(void);
    void (*bot_wait_data)(void);
    void (*bot_wait_csw)(void);
};
_Static_assert(sizeof(struct transport_api) == 64, "transport table ABI");
_Static_assert(offsetof(struct transport_api, bulk_in_start) == 0, "transport slot 0");
_Static_assert(offsetof(struct transport_api, bulk_in_wait) == 4, "transport slot 1");
_Static_assert(offsetof(struct transport_api, bulk_out_start) == 8, "transport slot 2");
_Static_assert(offsetof(struct transport_api, bulk_out_wait) == 12, "transport slot 3");
_Static_assert(offsetof(struct transport_api, ep0_setup) == 16, "transport slot 4");
_Static_assert(offsetof(struct transport_api, ep0_in_start) == 20, "transport slot 5");
_Static_assert(offsetof(struct transport_api, ep0_in_wait) == 24, "transport slot 6");
_Static_assert(offsetof(struct transport_api, ep0_out_wait) == 28, "transport slot 7");
_Static_assert(offsetof(struct transport_api, ep0_out_read) == 32, "transport slot 8");
_Static_assert(offsetof(struct transport_api, ep0_commit_out) == 36, "transport slot 9");
_Static_assert(offsetof(struct transport_api, ep0_status_start) == 40, "transport slot 10");
_Static_assert(offsetof(struct transport_api, ep0_status_wait) == 44, "transport slot 11");
_Static_assert(offsetof(struct transport_api, bot_wait_cbw) == 48, "transport slot 12");
_Static_assert(offsetof(struct transport_api, bot_dispatch) == 52, "transport slot 13");
_Static_assert(offsetof(struct transport_api, bot_wait_data) == 56, "transport slot 14");
_Static_assert(offsetof(struct transport_api, bot_wait_csw) == 60, "transport slot 15");

struct requests_api {
    void (*cbi_status_start)(void);
    void (*cbi_status_wait)(void);
    unsigned int (*get_status)(void);
    unsigned int (*clear_feature)(void);
    unsigned int (*reject_request2)(void);
    unsigned int (*set_feature)(void);
    unsigned int (*reject_request4)(void);
    unsigned int (*set_address)(void);
    unsigned int (*get_descriptor)(void);
    unsigned int (*reject_request7)(void);
    unsigned int (*get_configuration)(void);
    unsigned int (*set_configuration)(void);
    unsigned int (*get_interface)(void);
    unsigned int (*set_interface)(void);
    unsigned int (*reject_request12)(void);
};
_Static_assert(sizeof(struct requests_api) == 60, "requests table ABI");
_Static_assert(offsetof(struct requests_api, cbi_status_start) == 0, "requests slot 0");
_Static_assert(offsetof(struct requests_api, cbi_status_wait) == 4, "requests slot 1");
_Static_assert(offsetof(struct requests_api, get_status) == 8, "requests slot 2");
_Static_assert(offsetof(struct requests_api, clear_feature) == 12, "requests slot 3");
_Static_assert(offsetof(struct requests_api, reject_request2) == 16, "requests slot 4");
_Static_assert(offsetof(struct requests_api, set_feature) == 20, "requests slot 5");
_Static_assert(offsetof(struct requests_api, reject_request4) == 24, "requests slot 6");
_Static_assert(offsetof(struct requests_api, set_address) == 28, "requests slot 7");
_Static_assert(offsetof(struct requests_api, get_descriptor) == 32, "requests slot 8");
_Static_assert(offsetof(struct requests_api, reject_request7) == 36, "requests slot 9");
_Static_assert(offsetof(struct requests_api, get_configuration) == 40, "requests slot 10");
_Static_assert(offsetof(struct requests_api, set_configuration) == 44, "requests slot 11");
_Static_assert(offsetof(struct requests_api, get_interface) == 48, "requests slot 12");
_Static_assert(offsetof(struct requests_api, set_interface) == 52, "requests slot 13");
_Static_assert(offsetof(struct requests_api, reject_request12) == 56, "requests slot 14");

__attribute__((used,aligned(4),section(".native_prefix_runtime_tail")))
const struct audio_api native_prefix_audio_words = {
    .Open = native_audio_Open,
    .Close = native_audio_Close,
    .CloseAll = native_audio_CloseAll,
    .Seek = native_audio_Seek,
    .Play = native_audio_Play,
    .Record = native_audio_Record,
    .Pause = native_audio_Pause,
    .Resume = native_audio_Resume,
    .Stop = native_audio_Stop,
    .Read = native_audio_Read,
    .Write = native_audio_Write,
    .GetStatus = native_audio_GetStatus,
    .GetMediaInfo = native_audio_GetMediaInfo,
    .SetCallBack = native_audio_SetCallBack,
    .GetLyric = native_audio_GetLyric,
    .Mute = native_audio_DriverMute,
    .SetVolume = native_audio_DriverSetVolume,
    .GetVolume = native_audio_DriverGetVolume,
    .SetEQ = native_audio_DriverSetEQ,
    .GetEQ = native_audio_DriverGetEQ,
    .MSourceOpen = native_audio_MSourceOpen,
    .MSourceClose = native_audio_MSourceClose,
    .MOpen = native_audio_MOpen,
    .MSetChannel = native_audio_MSetChannel,
    .MStart = native_audio_MStart,
    .MStop = native_audio_MStop,
    .MClose = native_audio_MClose,
    .GetFavParam = native_audio_GetFavParam,
    .SetChannel = native_audio_DriverSetChannel,
    .GetChannel = native_audio_DriverGetChannel,
};

__attribute__((used,aligned(4),section(".native_prefix_tail")))
const struct dictionary_api native_prefix_dictionary_words = {
    .ResetViewState = native_dictionary_ResetViewState,
    .LoadConfiguration = native_dictionary_LoadConfiguration,
    .ReleaseBuffers = native_dictionary_ReleaseBuffers,
    .ActivateSource = native_dictionary_ActivateSource,
    .ReleaseView = native_dictionary_ReleaseView,
    .SearchWord = native_dictionary_SearchWord,
    .ReadText = native_dictionary_ReadText,
    .ActivateBufferedSource = native_dictionary_ActivateBufferedSource,
    .SearchBufferedWord = native_dictionary_SearchBufferedWord,
    .SearchSource = native_dictionary_SearchSource,
    .ReadSourceDetail = native_dictionary_ReadSourceDetail,
    .ReadSourceHeading = native_dictionary_ReadSourceHeading,
    .LookupExactText = native_dictionary_LookupExactText,
    .PlayBankEntry = native_dictionary_PlayBankEntry,
    .HasPronunciation = native_dictionary_HasPronunciation,
    .PlayPronunciation = native_dictionary_PlayPronunciation,
    .ReadConfig = native_dictionary_ReadConfig,
    .CloseConfig = native_dictionary_CloseConfig,
    .gui_boot_RegisterDictView = native_gui_boot_RegisterDictView,
    .UnregisterDictView = native_dictionary_UnregisterDictView,
    .RunTextModal = native_dictionary_RunTextModal,
    .RunLookupView = native_dictionary_RunLookupView,
    .query_SelectResult = dictionary_query_SelectResult,
    .OpenDownloaded = native_dictionary_OpenDownloaded,
    .PlayCompressedWord = native_dictionary_PlayCompressedWord,
    .OpenDictSelection = native_dictionary_OpenDictSelection,
    .CreatePreview = native_dictionary_CreatePreview,
    .LookupPreview = native_dictionary_LookupPreview,
};

__attribute__((used,aligned(4),section(".native_rodata_tail_before_fs_geometry")))
const struct dictionary_api native_dictionary_mirror = {
    .ResetViewState = native_dictionary_ResetViewState,
    .LoadConfiguration = native_dictionary_LoadConfiguration,
    .ReleaseBuffers = native_dictionary_ReleaseBuffers,
    .ActivateSource = native_dictionary_ActivateSource,
    .ReleaseView = native_dictionary_ReleaseView,
    .SearchWord = native_dictionary_SearchWord,
    .ReadText = native_dictionary_ReadText,
    .ActivateBufferedSource = native_dictionary_ActivateBufferedSource,
    .SearchBufferedWord = native_dictionary_SearchBufferedWord,
    .SearchSource = native_dictionary_SearchSource,
    .ReadSourceDetail = native_dictionary_ReadSourceDetail,
    .ReadSourceHeading = native_dictionary_ReadSourceHeading,
    .LookupExactText = native_dictionary_LookupExactText,
    .PlayBankEntry = native_dictionary_PlayBankEntry,
    .HasPronunciation = native_dictionary_HasPronunciation,
    .PlayPronunciation = native_dictionary_PlayPronunciation,
    .ReadConfig = native_dictionary_ReadConfig,
    .CloseConfig = native_dictionary_CloseConfig,
    .gui_boot_RegisterDictView = native_gui_boot_RegisterDictView,
    .UnregisterDictView = native_dictionary_UnregisterDictView,
    .RunTextModal = native_dictionary_RunTextModal,
    .RunLookupView = native_dictionary_RunLookupView,
    .query_SelectResult = dictionary_query_SelectResult,
    .OpenDownloaded = native_dictionary_OpenDownloaded,
    .PlayCompressedWord = native_dictionary_PlayCompressedWord,
    .OpenDictSelection = native_dictionary_OpenDictSelection,
    .CreatePreview = native_dictionary_CreatePreview,
    .LookupPreview = native_dictionary_LookupPreview,
};

__attribute__((used,aligned(4),section(".rom_usb_transport_callbacks")))
const struct transport_api native_usb_transport_callbacks = {
    .bulk_in_start = native_usb_bulk_in_start,
    .bulk_in_wait = native_usb_bulk_in_wait,
    .bulk_out_start = native_usb_bulk_out_start,
    .bulk_out_wait = native_usb_bulk_out_wait,
    .ep0_setup = native_usb_ep0_setup,
    .ep0_in_start = native_usb_ep0_in_start,
    .ep0_in_wait = native_usb_ep0_in_wait,
    .ep0_out_wait = native_usb_ep0_out_wait,
    .ep0_out_read = native_usb_ep0_out_read,
    .ep0_commit_out = native_usb_ep0_commit_out,
    .ep0_status_start = native_usb_ep0_status_start,
    .ep0_status_wait = native_usb_ep0_status_wait,
    .bot_wait_cbw = native_usb_bot_wait_cbw,
    .bot_dispatch = native_usb_bot_dispatch,
    .bot_wait_data = native_usb_bot_wait_data,
    .bot_wait_csw = native_usb_bot_wait_csw,
};

__attribute__((used,aligned(4),section(".native_rodata_tail_after_fs_geometry")))
const struct requests_api native_usb_request_callbacks = {
    .cbi_status_start = native_usb_cbi_status_start,
    .cbi_status_wait = native_usb_cbi_status_wait,
    .get_status = native_usb_get_status,
    .clear_feature = native_usb_clear_feature,
    .reject_request2 = native_usb_reject_request,
    .set_feature = native_usb_set_feature,
    .reject_request4 = native_usb_reject_request,
    .set_address = native_usb_set_address,
    .get_descriptor = native_usb_get_descriptor,
    .reject_request7 = native_usb_reject_request,
    .get_configuration = native_usb_get_configuration,
    .set_configuration = native_usb_set_configuration,
    .get_interface = native_usb_get_interface,
    .set_interface = native_usb_set_interface,
    .reject_request12 = native_usb_reject_request,
};
