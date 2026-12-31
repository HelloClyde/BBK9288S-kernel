/* SPDX-License-Identifier: Apache-2.0 */
/* Ordinary numeric geometry, recovered field-by-field from22346BC..2234794.
 * No code bytes, executable payload or encoded instruction interpreter. */
#include "native_fs_physical_init.h"
__attribute__((used,section(".native_fs_nand_geometry")))
native_fs_nand_geometry const native_fs_nand_geometries[9]={
 {0x73,0,32,5,704,0,0},
 {0x75,0,32,5,1728,0,0},
 {0x76,0,32,5,3776,0,0},
 {0x79,0,32,5,7872,1,4099},
 {0x71,0,32,5,16064,1,8195},
 {0xf1,1,256,8,984,1,0},
 {0xda,1,256,8,2008,1,1024},
 {0xdc,1,256,8,4056,1,2048},
 {0xd3,1,256,8,8152,1,6144}};
