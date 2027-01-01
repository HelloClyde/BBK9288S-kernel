/* SPDX-License-Identifier: Apache-2.0
 * Capture the 8,800-byte dictionary display from the shadow buffer.
 * Restoring the snapshot writes both the shadow and visible buffers. */
#ifndef NATIVE_DICTIONARY_SNAPSHOT_H
#define NATIVE_DICTIONARY_SNAPSHOT_H
unsigned native_dictionary_AllocateSnapshot(void);
void native_dictionary_RestoreSnapshot(unsigned snapshot);
#endif
