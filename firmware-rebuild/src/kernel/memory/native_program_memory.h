/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_PROGRAM_MEMORY_H
#define NATIVE_PROGRAM_MEMORY_H
/* The runtime rounds both inputs up to the next 4-byte boundary.
 * The application window follows the descriptor stack. It is shared by
 * the executable loader and file-relative skin resource references. */
#define BBK_HEAP_FIRST_ARG 0x023fffffu
#define BBK_HEAP_LAST_ARG  0x026fffffu
#define BBK_HEAP_ALIGN(n)  (((n)+3u)&~3u)
#define BBK_HEAP_BEGIN     BBK_HEAP_ALIGN(BBK_HEAP_FIRST_ARG)
#define BBK_HEAP_END       BBK_HEAP_ALIGN(BBK_HEAP_LAST_ARG)
#define BBK_APP_BASE       0x02700000u
#define BBK_APP_CAPACITY   0x00100000u
_Static_assert(BBK_HEAP_BEGIN==0x02400000u && BBK_HEAP_END==BBK_APP_BASE &&
               BBK_APP_BASE+BBK_APP_CAPACITY==0x02800000u,
               "heap and application window");
#endif
