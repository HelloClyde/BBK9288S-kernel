/* SPDX-License-Identifier: Apache-2.0 */
#ifndef BBK_FM_CORE_H
#define BBK_FM_CORE_H
#define FM_PATH 260
#define FM_DEPTH 32
#define FM_BATCH 256
#define FM_BUFFER 4096
#define FM_DIR 0x10u
typedef unsigned fm_u;
typedef struct { fm_u size,attr,date,time; } fm_info;
typedef struct { fm_u words[136],phase; char directory[FM_PATH]; } fm_find;
typedef struct { char name[FM_PATH]; fm_info info; } fm_entry;
/* stat: 1 present, 0 absent, -1 failure. first/next: 1 item, 0 end,
 * -1 failure. first returning 0/-1 owns no find handle. I/O returns a
 * byte count or -1. All callbacks execute on the unlocked GUI task. */
typedef struct {
 void *context;
 int (*stat)(void*,const char*,fm_info*);
 int (*first)(void*,const char*,fm_find*,fm_entry*);
 int (*next)(void*,fm_find*,fm_entry*);
 int (*find_close)(void*,fm_find*);
 void *(*open)(void*,const char*,const char*);
 int (*close)(void*,void*);
 int (*read)(void*,void*,void*,fm_u);
 int (*write)(void*,void*,const void*,fm_u);
 int (*mkdir)(void*,const char*);
 int (*rmdir)(void*,const char*);
 int (*remove)(void*,const char*);
 int (*rename)(void*,const char*,const char*);
 int (*sync)(void*);
} fm_fs;
enum { FM_COPY=1,FM_MOVE,FM_DELETE,FM_SEARCH,FM_RENAME };
enum { FM_IDLE,FM_RUNNING,FM_CONFLICT,FM_DONE,FM_FAILED,FM_CANCELLED };
enum { FM_E_PATH=-1001,FM_E_IO=-1002,FM_E_DEPTH=-1003,FM_E_TYPE=-1004,
 FM_E_SAME=-1005,FM_E_CHANGED=-1006,FM_E_RECOVERY=-1007,FM_E_LIMIT=-1008 };
enum { FM_REPLACE=1,FM_SKIP,FM_REPLACE_ALL,FM_SKIP_ALL,FM_ABORT };
typedef struct {
 char source[FM_PATH],dest[FM_PATH];
 fm_info info;
 fm_find find;
 unsigned phase,find_open,retained;
} fm_frame;
typedef struct {
 const fm_fs *fs;
 const char (*sources)[FM_PATH];
 unsigned count,index,op,state,depth,has_frame,cancel,policy;
 int error;
 unsigned files,dirs,skipped,roots_done,bytes;
 char destination[FM_PATH],pattern[FM_PATH];
 fm_frame frames[FM_DEPTH];
 void *input,*output;
 char temporary[FM_PATH],backup[FM_PATH];
 unsigned nonce,temp_owned,backup_owned,committed,copy_phase,copied,checked,crc,check_crc;
 fm_info dest_before;
 unsigned dest_exists;
 unsigned char buffer[FM_BUFFER];
 int (*found)(void*,const char*,const fm_info*);
 void *found_context;
} fm_job;
int fm_name_valid(const char *name);
int fm_path_valid(const char *path);
int fm_equal(const char*,const char*);
int fm_inside(const char *child,const char *parent);
int fm_join(char *out,const char *directory,const char *name);
int fm_parent(char *path);
const char *fm_leaf(const char *path);
int fm_match(const char *name,const char *pattern);
void fm_job_init(fm_job*,const fm_fs*);
int fm_job_start(fm_job*,unsigned,const char (*)[FM_PATH],unsigned,const char*);
int fm_job_search(fm_job*,const char (*)[FM_PATH],const char*,int (*)(void*,const char*,const fm_info*),void*);
void fm_job_cancel(fm_job*);
int fm_job_resolve(fm_job*,unsigned);
/* One bounded step: at most one directory item or one 4KiB I/O chunk. */
unsigned fm_job_step(fm_job*);
#endif
