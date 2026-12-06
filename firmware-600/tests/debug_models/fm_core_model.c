/* SPDX-License-Identifier: Apache-2.0; opaque-state inspection for tests. */
#include "../../src/manager/fm_core.c"
unsigned fm_test_size(void){return sizeof(fm_job);}
unsigned fm_test_read(fm_job*j,unsigned field){
 switch(field){case 0:return j->state;case 1:return (unsigned)j->error;
 case 2:return j->files;case 3:return j->dirs;case 4:return j->skipped;
 case 5:return j->bytes;case 6:return j->copy_phase;case 7:return j->roots_done;default:return 0;}}
const char *fm_test_path(fm_job*j,unsigned field){return field==0?j->frames[j->depth].source:field==1?j->frames[j->depth].dest:field==2?j->temporary:j->backup;}
