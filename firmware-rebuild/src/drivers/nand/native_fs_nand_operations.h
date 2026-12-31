/* One private, fully typed RAM2308B90 NAND operations object. */
#ifndef NATIVE_FS_NAND_OPERATIONS_H
#define NATIVE_FS_NAND_OPERATIONS_H
typedef int (*native_fs_nand_noop_proc)(void);
typedef int (*native_fs_nand_block_proc)(unsigned);
typedef int (*native_fs_nand_read_proc)(unsigned,unsigned char *);
typedef int (*native_fs_nand_program_proc)(unsigned,const unsigned char *);
typedef int (*native_fs_nand_copyback_proc)(unsigned,unsigned,unsigned);
typedef int (*native_fs_nand_status_proc)(unsigned char *);
typedef struct {
 native_fs_nand_noop_proc noop0,noop1;
 native_fs_nand_block_proc check_bad,check_blank,erase_block;
 native_fs_nand_read_proc read_data;
 native_fs_nand_program_proc program_data;
 native_fs_nand_read_proc read_spare;
 native_fs_nand_program_proc program_spare;
 native_fs_nand_copyback_proc copy_back;
} native_fs_nand_operations;
_Static_assert(sizeof(unsigned)==4&&sizeof(void*)==4,"C33 words");
_Static_assert(sizeof(native_fs_nand_operations)==40,"one full ten-slot object");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,noop0)==0,"actual noop0 slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,noop1)==4,"actual noop1 slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,check_bad)==8,"actual check_bad slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,check_blank)==12,"actual check_blank slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,erase_block)==16,"actual erase_block slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,read_data)==20,"actual read_data slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,program_data)==24,"actual program_data slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,read_spare)==28,"actual read_spare slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,program_spare)==32,"actual program_spare slot");
_Static_assert(__builtin_offsetof(native_fs_nand_operations,copy_back)==36,"actual copy_back slot");
extern native_fs_nand_operations const native_fs_nand_operation_families[2];
#endif
