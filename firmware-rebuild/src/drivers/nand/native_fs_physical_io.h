/* SPDX-License-Identifier: Apache-2.0
 * Logical block dispatcher to translation layer. The range endpoint is
 * inclusive. These addresses remain C33 words in the original call ABI.
 */
#ifndef NATIVE_FS_PHYSICAL_IO_H
#define NATIVE_FS_PHYSICAL_IO_H
/* Both mount and the controller include this entry declaration. */
int native_fs_InitializePhysicalMedia(void);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_fs_InitializePhysicalMedia),
               int (*)(void)), "physical media startup ABI");
typedef unsigned native_fs_buffer_address;
_Static_assert(sizeof(native_fs_buffer_address)==4 && sizeof(void *)==4,
               "C33 block transfer address");
int native_fs_ReadPhysicalSector(unsigned logical_sector,
                                 native_fs_buffer_address output_address);
int native_fs_WritePhysicalRange(unsigned first, unsigned inclusive_last,
                                 native_fs_buffer_address input_address);
#endif
