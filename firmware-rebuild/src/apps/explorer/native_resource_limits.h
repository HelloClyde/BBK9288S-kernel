/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RESOURCE_LIMITS_H
#define NATIVE_RESOURCE_LIMITS_H

/* The resource manager counts bytes in its OEM/DBCS buffers. The list
 * accepts a combined path + name up to 590 bytes. The navigation check
 * runs on the bracketed name and has its own cutoff. */
enum ResourceLimits {
    RM_PATH_BYTES = 600,
    RM_JOIN_LIMIT = 590,
    RM_NAVIGATION_LIMIT = RM_JOIN_LIMIT - 1,
    RM_RENAME_LIMIT = 91,
    RM_HISTORY_SLOTS = 60,
    RM_WALK_SLOTS = 60,

    /* Preserve the original distinct bounds. The cleanup loop frees
     * slots 0..58. Recursive removal only descends from levels 0..57. */
    RM_WALK_LAST_PARENT = RM_WALK_SLOTS - 2,
    RM_REMOVE_LAST_PARENT = RM_WALK_SLOTS - 3,
    RM_WALK_PATH_POOL_BYTES = RM_WALK_SLOTS * RM_PATH_BYTES,
    RM_WALK_INDEX_BYTES = RM_WALK_SLOTS * sizeof(unsigned)
};

/* Keep the three distinct original FindFirst argument words. */
enum ResourceSearch {
    RM_FIND_FILES = 7,
    RM_FIND_DIRECTORIES = 22,
    RM_FIND_PROPERTIES = 47
};
_Static_assert(RM_WALK_INDEX_BYTES == 240 && RM_WALK_PATH_POOL_BYTES == 36000,
               "resource walk allocation sizes");
#endif
