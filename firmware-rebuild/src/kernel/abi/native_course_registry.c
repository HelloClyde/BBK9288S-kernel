/* SPDX-License-Identifier: Apache-2.0
 * AppEntry titles use the device GBK encoding. Empty filenames and ABI padding are zero-filled.
 * Icon addresses are fixed resource references. No icon data is stored here.
 * For nonzero attr the launcher uses a course file instead of calling PFUN.
 * The shared diagnostic entry is still required by the original table ABI.
 */
#include "native_app_entries.h"

__attribute__((used, aligned(4), section(".native_course_apps")))
const native_app_record native_course_apps[17] = {
    [0] = { .attr = 2, .entry = native_diagnostic_Run,  /* 作文概述 */
             .title = "\xd7\xf7\xce\xc4\xb8\xc5\xca\xf6", .icon = 0x021d0600 },
    [1] = { .attr = 2, .entry = native_diagnostic_Run,  /* 写作步骤 */
             .title = "\xd0\xb4\xd7\xf7\xb2\xbd\xd6\xe8", .icon = 0x021d01e0 },
    [2] = { .attr = 2, .entry = native_diagnostic_Run,  /* 命题形式 */
             .title = "\xc3\xfc\xcc\xe2\xd0\xce\xca\xbd", .icon = 0x021cfdc0 },
    [3] = { .attr = 2, .entry = native_diagnostic_Run,  /* 写作元素 */
             .title = "\xd0\xb4\xd7\xf7\xd4\xaa\xcb\xd8", .icon = 0x021d03f0 },
    [4] = { .attr = 2, .entry = native_diagnostic_Run,  /* 万用模板 */
             .title = "\xcd\xf2\xd3\xc3\xc4\xa3\xb0\xe5", .icon = 0x021cffd0 },
    [5] = { .attr = 2, .entry = native_diagnostic_Run,  /* 精选范文 */
             .title = "\xbe\xab\xd1\xa1\xb7\xb6\xce\xc4", .icon = 0x021cfbb0 },
    [6] = { .attr = 2, .entry = native_diagnostic_Run,  /* 常用词汇 */
             .title = "\xb3\xa3\xd3\xc3\xb4\xca\xbb\xe3", .icon = 0x021cf790 },
    [7] = { .attr = 2, .entry = native_diagnostic_Run,  /* 常用句型 */
             .title = "\xb3\xa3\xd3\xc3\xbe\xe4\xd0\xcd", .icon = 0x021cf9a0 },
    [8] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈语文 */
             .title = "\xbb\xc6\xb8\xd4\xd3\xef\xce\xc4", .icon = 0x021d0810 },
    [9] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈数学 */
             .title = "\xbb\xc6\xb8\xd4\xca\xfd\xd1\xa7", .icon = 0x021d0a20 },
    [10] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈英语 */
             .title = "\xbb\xc6\xb8\xd4\xd3\xa2\xd3\xef", .icon = 0x021d0c30 },
    [11] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈物理 */
             .title = "\xbb\xc6\xb8\xd4\xce\xef\xc0\xed", .icon = 0x021d0e40 },
    [12] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈化学 */
             .title = "\xbb\xc6\xb8\xd4\xbb\xaf\xd1\xa7", .icon = 0x021d1050 },
    [13] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈生物 */
             .title = "\xbb\xc6\xb8\xd4\xc9\xfa\xce\xef", .icon = 0x021d1890 },
    [14] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈政治 */
             .title = "\xbb\xc6\xb8\xd4\xd5\xfe\xd6\xce", .icon = 0x021d1cb0 },
    [15] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈历史 */
             .title = "\xbb\xc6\xb8\xd4\xc0\xfa\xca\xb7", .icon = 0x021d1ec0 },
    [16] = { .attr = 3, .entry = native_diagnostic_Run,  /* 黄冈地理 */
             .title = "\xbb\xc6\xb8\xd4\xb5\xd8\xc0\xed", .icon = 0x021d1aa0 },
};
