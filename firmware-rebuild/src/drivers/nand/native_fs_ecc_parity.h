/* Private original ECC/parity contracts. No public SDK slot is invented. */
#ifndef NATIVE_FS_ECC_PARITY_DRAFT_H
#define NATIVE_FS_ECC_PARITY_DRAFT_H
unsigned native_fs_TransformEcc(unsigned);
int native_fs_CorrectEcc256(unsigned char *,unsigned,unsigned);
int native_fs_CheckBlockParity(unsigned);
unsigned native_fs_EncodeBlockParity(unsigned);
#endif
