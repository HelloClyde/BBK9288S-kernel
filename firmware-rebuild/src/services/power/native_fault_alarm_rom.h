/* SPDX-License-Identifier: Apache-2.0
 * Two adjacent records in .app_rom_user_fault_alarm. The earlier settings
 * and account data are separate and keep their original declarations.
 * Include the fixed input only through the local ROM data compiler.
 */
#ifndef NATIVE_FAULT_ALARM_ROM_H
#define NATIVE_FAULT_ALARM_ROM_H

struct BbkFaultScreen {
    unsigned char glyphs[256][8];
    unsigned char nibbles[16];
    unsigned colours[4];
    unsigned char reason[5][16];
    char halted[16], reset[16], psr[8], pc[8], sp[8];
};

struct BbkAlarmScreen {
    char empty[4], unset[12];
    char root[8], config_dir[16], alarm_file[24];
    char write_binary[4], read_binary[4], review_file[36], blank[4];
    char review_today[16], review_group[16], month_day[16];
    char daily[12], repeat[8], hour_minute[12], due[12];
    unsigned char panel[80][30];
};

/* Keep physical address arithmetic for colour, reason and glyph indexing.
 * The exception handler preserves the raw incoming selectors. */
#define BBK_FAULT_FIELD(m) (0x221d4f4u + __builtin_offsetof(struct BbkFaultScreen,m))
#define BBK_ALARM_FIELD(m) (0x221dd9cu + __builtin_offsetof(struct BbkAlarmScreen,m))
_Static_assert(sizeof(struct BbkFaultScreen)==2216 &&
               BBK_FAULT_FIELD(nibbles)==0x221dcf4u &&
               BBK_FAULT_FIELD(colours)==0x221dd04u &&
               BBK_FAULT_FIELD(reason)==0x221dd14u &&
               BBK_FAULT_FIELD(halted)==0x221dd64u &&
               BBK_FAULT_FIELD(sp)+8u==BBK_ALARM_FIELD(empty),"fault screen layout");
_Static_assert(BBK_ALARM_FIELD(alarm_file)==0x221ddc4u &&
               BBK_ALARM_FIELD(review_file)==0x221dde4u &&
               BBK_ALARM_FIELD(review_today)==0x221de0cu &&
               BBK_ALARM_FIELD(panel)==0x221de68u &&
               BBK_ALARM_FIELD(panel)+80u*30u==0x221e7c8u &&
               sizeof(struct BbkAlarmScreen)==2604,"alarm screen layout");
#endif
