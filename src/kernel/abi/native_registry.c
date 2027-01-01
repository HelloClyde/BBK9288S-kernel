/* SPDX-License-Identifier: Apache-2.0
 * AppEntry titles use the device GBK encoding. Empty filenames and ABI padding are zero-filled.
 * Icon addresses are fixed resource references. No icon data is stored here.
 */
#include "native_app_entries.h"

__attribute__((used, aligned(4), section(".native_apps")))
const native_app_record native_builtin_apps[19] = {
    [0] = { .attr = 0, .entry = native_longman_contemporary,  /* 朗文当代 */
             .title = "\xc0\xca\xce\xc4\xb5\xb1\xb4\xfa", .icon = 0x021e5b10 },
    [1] = { .attr = 0, .entry = native_longman_bilingual,  /* 朗文双解 */
             .title = "\xc0\xca\xce\xc4\xcb\xab\xbd\xe2", .icon = 0x021e5d20 },
    [2] = { .attr = 0, .entry = native_longman_100k,  /* 朗文十万 */
             .title = "\xc0\xca\xce\xc4\xca\xae\xcd\xf2", .icon = 0x021e5f30 },
    [3] = { .attr = 0, .entry = native_new_english_chinese,  /* 新 英 汉 */
             .title = "\xd0\xc2\x20\xd3\xa2\x20\xba\xba", .icon = 0x021e6560 },
    [4] = { .attr = 0, .entry = native_modern_chinese,  /* 现代汉语 */
             .title = "\xcf\xd6\xb4\xfa\xba\xba\xd3\xef", .icon = 0x021e6350 },
    [5] = { .attr = 0, .entry = native_idiom_dictionary,  /* 成语词典 */
             .title = "\xb3\xc9\xd3\xef\xb4\xca\xb5\xe4", .icon = 0x021e6770 },
    [6] = { .attr = 0, .entry = native_phrase_dictionary,  /* 短语词典 */
             .title = "\xb6\xcc\xd3\xef\xb4\xca\xb5\xe4", .icon = 0x021e6b90 },
    [7] = { .attr = 0, .entry = native_new_words,  /* 新词新义 */
             .title = "\xd0\xc2\xb4\xca\xd0\xc2\xd2\xe5", .icon = 0x021e6140 },
    [8] = { .attr = 0, .entry = native_modern_chinese_english,  /* 现代汉英 */
             .title = "\xcf\xd6\xb4\xfa\xba\xba\xd3\xa2", .icon = 0x021e6980 },
    [9] = { .attr = 0, .entry = native_classical_chinese,  /* 古汉语 */
             .title = "\xb9\xc5\xba\xba\xd3\xef", .icon = 0x021e6da0 },
    [10] = { .attr = 0, .entry = native_search_engine,  /* 搜索引擎 */
             .title = "\xcb\xd1\xcb\xf7\xd2\xfd\xc7\xe6", .icon = 0x021e6fb0 },
    [11] = { .attr = 0, .entry = native_download_dictionary,  /* 下载词典 */
             .title = "\xcf\xc2\xd4\xd8\xb4\xca\xb5\xe4", .icon = 0x021e71c0 },
    [12] = { .attr = 0, .entry = native_mp3,  /* MP3 */
             .title = "MP3", .icon = 0x02233c18 },
    [13] = { .attr = 0, .entry = native_settings_RunMain,  /* 系统设置 */
             .title = "\xcf\xb5\xcd\xb3\xc9\xe8\xd6\xc3", .icon = 0x0221e7c8 },
    [14] = { .attr = 0, .entry = native_user_manager,  /* 用户管理 */
             .title = "\xd3\xc3\xbb\xa7\xb9\xdc\xc0\xed", .icon = 0x021d1470 },
    [15] = { .attr = 0, .entry = native_resource_manager,  /* 资源管理 */
             .title = "\xd7\xca\xd4\xb4\xb9\xdc\xc0\xed", .icon = 0x02231520 },
    [16] = { .attr = 0, .entry = native_time_settings,  /* 时间设置 */
             .title = "\xca\xb1\xbc\xe4\xc9\xe8\xd6\xc3", .icon = 0x022300d4 },
    [17] = { .attr = 0, .entry = native_usb_disk,  /* USB */
             .title = "USB", .icon = 0x021d1680 },
    [18] = { .attr = 0, .entry = native_format,  /* 格式化 */
             .title = "\xb8\xf1\xca\xbd\xbb\xaf", .icon = 0x021e73d0 },
};
