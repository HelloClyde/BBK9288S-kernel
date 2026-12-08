/* SPDX-License-Identifier: Apache-2.0;
 * Text for the original System Settings -> Version Information dictview.
 * Prepared before the native heap can overwrite the captured loader signature.
 */
#include "system_info_config.h"

const char system_info_tag[] = FIRMWARE_RELEASE_TAG;
const char system_info_model_9288s[] = "BBK 9288S";
const char system_info_model_v600[] = "BBK V600";
char system_info_text[SYSTEM_INFO_TEXT_BYTES];

static char *append(char *out, const char *text) {
    while (*text) *out++ = *text++;
    return out;
}

void system_info_prepare(unsigned kind) {
    char *out = system_info_text;
    /* GBK labels: model, system version. Each value stays in the scrollable
     * body, never in the original 32-byte title formatting stack buffer. */
    out = append(out, "\xbb\xfa\xd0\xcd\xa3\xba");
    out = append(out, kind == 2 ? system_info_model_v600 : system_info_model_9288s);
    out = append(out, "\r\n\xcf\xb5\xcd\xb3\xb0\xe6\xb1\xbe\xa3\xba\r\n");
    out = append(out, system_info_tag);
    out = append(out, "\r\n\r\n");
    out = append(out, (const char *)SYSTEM_INFO_NATIVE_TEXT);
    *out = 0;
}
