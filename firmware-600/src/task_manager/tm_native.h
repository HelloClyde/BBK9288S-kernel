/* SPDX-License-Identifier: Apache-2.0 */
#ifndef TM_NATIVE_H
#define TM_NATIVE_H
typedef unsigned tm_u;
enum {TM_APP=1,TM_AUDIO,TM_TASK};
enum {TM_OK=0,TM_E_CONTEXT=-1,TM_E_PROTECTED=-2,TM_E_STALE=-3,TM_E_IO=-4};
#define TM_MAX 96 /* 64 visited windows + eight ROS slots + ten audio handles */
typedef struct {
 tm_u kind,id,state,priority,entry,sp,top,token,queue,can_end;
 char name[48];
} tm_row;
typedef struct {tm_u count,current;tm_row rows[TM_MAX];} tm_snapshot;
int tm_context(void);
int tm_collect(tm_snapshot*,tm_u own);
int tm_end(const tm_row*,tm_u own);
const char *tm_state(const tm_row*);
unsigned task_manager(unsigned,unsigned,unsigned,unsigned);
unsigned task_tools_menu(unsigned,unsigned,unsigned,unsigned);
#endif
