/* SPDX-License-Identifier: GPL-3.0-only; adapted upstream fault model. */
#include <assert.h>
#include <string.h>
#include <stdint.h>
#include "../../src/debug/file_service.c"
static unsigned char verify_buffer[16384];
void *debug_file_buffer(void) {return verify_buffer;}
static unsigned manager_busy;
unsigned resource_manager_busy(void) {return manager_busy;}
void model_manager_busy(unsigned busy) {manager_busy=busy;}
#define FILES 32u
#define HANDLES 16u
#define CAPACITY 32768u
static struct {char name[241];byte data[CAPACITY];unsigned size,used,directory;} files[FILES];
static struct {unsigned live,index,offset,writable;} handles[HANDLES];
static unsigned profile_ok,in_gui,lock_depth,fs_calls,bad_calls,close_calls,rename_calls,remove_calls;
static unsigned fail_op,fail_nth,fail_mode,fail_seen,last_errno,cancel_remove,fail2_nth,fail2_mode;
static unsigned counts[16];
static unsigned max_read,refresh_calls,refresh_cancel;
static int refresh_result;
static unsigned cancel_call_op,cancel_call_nth,cancel_call_seen,cancel_call_injections;
enum { OP_OPEN=1,OP_READ,OP_WRITE,OP_CLOSE,OP_EXISTS,OP_RENAME,OP_REMOVE,OP_SEEK,OP_TELL };
static int same(const char *a,const char *b)
{
 while(*a && *b) {
  unsigned x=(byte)*a++,y=(byte)*b++;
  if(x>='a' && x<='z') x-=32u;
  if(y>='a' && y<='z') y-=32u;
  if(x!=y) return 0;
 }
 return *a==*b;
}
static int find(const char *p)
{unsigned i;for(i=0;i<FILES;i++) if(files[i].used && same(files[i].name,p)) return (int)i;return -1;}
static int empty(void) {unsigned i;for(i=0;i<FILES;i++) if(!files[i].used) return (int)i;return -1;}
static int call(unsigned op)
{
 assert(in_gui && !lock_depth);fs_calls++;counts[op]++;
 if(op==cancel_call_op && ++cancel_call_seen==cancel_call_nth) {
  /* Model the worker running while this unlocked native GUI FS call blocks.
   * It signals cancellation once, then the same FS call returns normally. */
  cancel_call_op=0;cancel_call_injections++;in_gui=0;
  d88_file_cancel();in_gui=1;assert(!lock_depth);
 }
 if(op==fail_op) {
  fail_seen++;
  if(fail_seen==fail_nth) return (int)fail_mode;
  if(fail_seen==fail2_nth) return (int)fail2_mode;
 }
 return 0;
}
static unsigned handle(void *p)
{
 uintptr_t n=(uintptr_t)p;
 if(n<1u || n>HANDLES || !handles[n-1u].live) {bad_calls++;assert(0);}
 return (unsigned)n-1u;
}
int d88_file_native_available(void) {return (int)profile_ok;}
int d88_file_native_ready(void) {return profile_ok && in_gui && !lock_depth;}
int d88_file_native_lock(void) {assert(!lock_depth);lock_depth=1;return 0;}
int d88_file_native_unlock(void) {assert(lock_depth==1u);lock_depth=0;return 0;}
void *d88_file_native_open(const char *p,const char *mode)
{
 unsigned i;int f=find(p),fail=call(OP_OPEN);
 if(fail==1) return 0;
 if(f>=0 && files[f].directory) {last_errno=0x12u;return 0;}
 if(mode[0]=='w') {
  if(f<0) f=empty();
  assert(f>=0);files[f].used=1;strcpy(files[f].name,p);files[f].size=0;
 } else if(f<0) {last_errno=0x12u;return 0;}
 if(fail==2) return 0;
 for(i=0;i<HANDLES;i++) if(!handles[i].live) {
  handles[i].live=1;handles[i].index=(unsigned)f;handles[i].offset=0;handles[i].writable=mode[0]=='w';
  return (void*)(uintptr_t)(i+1u);
 }
 assert(0);return 0;
}
int d88_file_native_close(void *p)
{unsigned h=handle(p);int fail=call(OP_CLOSE);handles[h].live=0;close_calls++;return fail?-1:0;}
unsigned d88_file_native_read(void *p,void *d,unsigned n)
{
 unsigned h=handle(p),f=handles[h].index;int fail=call(OP_READ);
 if(n>max_read) max_read=n;
 if(fail==1) return ~0u;
 if(n>files[f].size-handles[h].offset) n=files[f].size-handles[h].offset;
 assert(n<=CAPACITY && handles[h].offset+n<=CAPACITY);
 memcpy(d,files[f].data+handles[h].offset,n);handles[h].offset+=n;
 if(fail==2 && n) ((byte*)d)[0]^=1u;
 if(fail==3 && n) return n-1u;
 return n;
}
unsigned d88_file_native_write(void *p,const void *d,unsigned n)
{
 unsigned h=handle(p),f=handles[h].index;int fail=call(OP_WRITE);
 assert(handles[h].writable);
 if(fail==1) return ~0u;
 if(fail==2 && n) n--;
 assert(handles[h].offset+n<=CAPACITY);
 memcpy(files[f].data+handles[h].offset,d,n);handles[h].offset+=n;
 if(handles[h].offset>files[f].size) files[f].size=handles[h].offset;
 return n;
}
int d88_file_native_seek(void *p,unsigned o,unsigned whence)
{
 unsigned h=handle(p),f=handles[h].index;int fail=call(OP_SEEK);
 if(fail) return -1;
 if(whence==2u) o+=files[f].size;else if(whence==1u) o+=handles[h].offset;
 if(o>files[f].size) o=files[f].size;
 handles[h].offset=o;return (int)o;
}
int d88_file_native_tell(void *p) {unsigned h=handle(p);return call(OP_TELL)?-1:(int)handles[h].offset;}
int d88_file_native_error(void *p) {(void)handle(p);assert(in_gui && !lock_depth);return 0;}
int d88_file_native_exists(const char *p)
{int f;if(call(OP_EXISTS)) return -1;f=find(p);return f<0?0:(files[f].directory?-1:1);}
unsigned d88_file_native_errno(void) {return last_errno;}
int d88_file_native_remove(const char *p)
{
 int f=find(p),fail=call(OP_REMOVE);remove_calls++;
 if(cancel_remove) {cancel_remove=0;d88_file_cancel();}
 if(fail==1 || f<0) return -1;
 files[f].used=0;return fail==2?-1:0;
}
int d88_file_native_rename(const char *a,const char *b)
{
 int f=find(a),t=find(b),fail=call(OP_RENAME);rename_calls++;
 if(fail==1 || f<0 || t>=0) return -1;
 if(fail==3) {
  t=empty();assert(t>=0);files[t]=files[f];strcpy(files[t].name,b);return -1;
 }
 if(fail==4) {files[f].used=0;return -1;}
 strcpy(files[f].name,b);return fail==2?-1:0;
}
int d88_file_native_find_first(const char *p,unsigned a,d88_native_find *f)
{(void)p;(void)a;(void)f;assert(0);return -1;}
int d88_file_native_find_next(d88_native_find *f) {(void)f;assert(0);return -1;}
int d88_file_native_find_close(d88_native_find *f) {(void)f;assert(0);return -1;}
int d88_app_refresh_available(void) {return (int)profile_ok;}
int d88_app_refresh_execute(d88_app_refresh_result *out)
{
 assert(in_gui && !lock_depth);refresh_calls++;
 if(refresh_cancel) d88_file_cancel();
 if(refresh_result) return refresh_result;
 out->before_total=7u;out->after_total=8u;
 out->before_cat8=2u;out->after_cat8=3u;
 out->scanner_calls=out->post_calls=1u;out->post_result=0u;out->home=0x02501000u;return 0;
}
unsigned model_refresh_calls(void) {return refresh_calls;}
void model_refresh_outcome(int result,unsigned cancel) {refresh_result=result;refresh_cancel=cancel;}
void model_reset(void)
{
 memset(files,0,sizeof(files));memset(handles,0,sizeof(handles));memset(counts,0,sizeof(counts));
 zero(&tx,sizeof(tx));zero(&reply,sizeof(reply));zero(request,sizeof(request));
 active=cancelled=0;fatal_error=cleanup_error=0;phase=P_START;next_job=next_token=1;
 buffer=verify_buffer;profile_ok=1;in_gui=lock_depth=fs_calls=bad_calls=close_calls=rename_calls=remove_calls=0;
 fail_op=fail_nth=fail_mode=fail_seen=last_errno=cancel_remove=fail2_nth=fail2_mode=0;
 max_read=refresh_calls=refresh_cancel=manager_busy=0;refresh_result=0;
 cancel_call_op=cancel_call_nth=cancel_call_seen=cancel_call_injections=0;
}
void model_step(void) {assert(!in_gui && !lock_depth);in_gui=1;d88_file_gui_step();in_gui=0;assert(!lock_depth);}
void model_seed(const char *p,const byte *data,unsigned n)
{int f=find(p);if(f<0) f=empty();assert(f>=0 && n<=CAPACITY);files[f].used=1;strcpy(files[f].name,p);memcpy(files[f].data,data,n);files[f].size=n;}
void model_directory(const char *p) {int f=empty();assert(f>=0);files[f].used=files[f].directory=1;strcpy(files[f].name,p);}
int model_size(const char *p) {int f=find(p);return f<0?-1:(int)files[f].size;}
unsigned model_contents(const char *p,byte *out) {int f=find(p);assert(f>=0);memcpy(out,files[f].data,files[f].size);return files[f].size;}
unsigned model_files(void) {unsigned i,n=0;for(i=0;i<FILES;i++) n+=files[i].used;return n;}
const char *model_name(unsigned i) {unsigned j,n=0;for(j=0;j<FILES;j++) if(files[j].used && n++==i) return files[j].name;return "";}
unsigned model_handles(void) {unsigned i,n=0;for(i=0;i<HANDLES;i++) n+=handles[i].live;return n;}
unsigned model_fs_calls(void) {return fs_calls;}
unsigned model_max_read(void) {return max_read;}
unsigned model_calls(unsigned op) {assert(op<16u);return counts[op];}
unsigned model_bad_calls(void) {return bad_calls;}
unsigned model_phase(void) {return phase;}
unsigned model_flags(void) {return tx.backup_owned|(tx.target_owned<<1)|(tx.temp_owned<<2)|(tx.verified<<3);}
void model_fail(unsigned op,unsigned nth,unsigned mode) {fail_op=op;fail_nth=nth;fail_mode=mode;fail_seen=0;}
void model_fail_also(unsigned nth,unsigned mode) {fail2_nth=nth;fail2_mode=mode;}
void model_profile(unsigned value) {profile_ok=value;}
void model_cancel_in_remove(void) {cancel_remove=1;}
void model_cancel_in_call(unsigned op,unsigned nth)
{assert(op>=OP_OPEN && op<=OP_TELL && nth);cancel_call_op=op;cancel_call_nth=nth;cancel_call_seen=0;}
unsigned model_cancel_injections(void) {return cancel_call_injections;}
void model_report_size(const char *p,unsigned n) {int f=find(p);assert(f>=0);files[f].size=n;}
