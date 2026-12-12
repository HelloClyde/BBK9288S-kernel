/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FS_DMA_COPY_H
#define NATIVE_FS_DMA_COPY_H
/* Private three-word C33 interface, not a documented BDA relocation slot.
 * The result depends on the original alignment/size path; it is not the
 * standard memcpy result. Existing filesystem callers discard it. */
unsigned native_fs_dma_copy(unsigned destination,unsigned source,unsigned size);
#endif
