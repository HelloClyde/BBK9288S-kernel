/* SPDX-License-Identifier: Apache-2.0; pinned 9288S FS ABI, GUI task only. */
#include "fm_native.h"
typedef unsigned U;typedef unsigned char B;
#define W(a) (*(volatile U*)(a))
#define B8(a) (*(volatile B*)(a))
#define E(n) extern U fs_##n(U,U,U,U)
E(0);E(1);E(2);E(3);E(7);E(9);E(10);E(12);E(13);E(15);E(16);E(17);E(18);E(21);E(22);E(29);
extern U manager_storage_busy(void),manager_sd_present(void);
extern U manager_fs_error(U);
static U initialized;
static U psr(void){U x;__asm__ volatile("ld.w %0, %%psr":"=r"(x)::"memory");return x;}
int fm_native_context(void){
 U base=W(0x22523f8);
 return base>=0x2000000&&base<=0x27ffd78&&!(base&3)&&W(0x2319df8)==base+72&&
  (psr()&0x710)==0x10&&!B8(0x2319e00)&&!(B8(0x2319e01)&7)&&
  W(0x2000208)==0x20002ac&&!manager_storage_busy();
}
int fm_native_ready(void){if(!fm_native_context())return 0;if(!initialized){initialized=1;if(!W(0x2391888))(void)fs_22(0,0,0,0);}return 1;}
int fm_native_drive(U drive){if(!drive)return 1;return drive==1&&manager_sd_present();}
int fm_native_free(U drive,U*out){return fm_native_context()&&fm_native_drive(drive)?(int)fs_18(drive,(U)out,0,0):-1;}
static int extract(fm_find*,fm_entry*);
static int native_stat(void*c,const char*p,fm_info*out){U raw[6]={0};int r;fm_find f;fm_entry entry;(void)c;
 if(!fm_native_ready())return -1;
 r=(int)fs_21((U)p,(U)raw,0,0);
 if(r)return manager_fs_error(p[0]=='B'||p[0]=='b')==0x12?0:-1;
 out->size=raw[2];out->attr=(raw[0]&0x40000000u)?FM_DIR:0x20u;out->date=raw[4]>>16;out->time=raw[4]&65535u;
 if(p[3]){f.words[0]=0;r=(int)fs_15((U)p,(out->attr&FM_DIR)?0x17:7,(U)&f,0);
  if(!r&&extract(&f,&entry)>0)*out=entry.info;
  if(f.words[0])(void)fs_17((U)&f,0,0,0);
 }
 return 1;
}
static int extract(fm_find*f,fm_entry*e){B*p=(B*)f;unsigned i;
 for(i=0;i<FM_PATH&&p[18+i];i++)e->name[i]=(char)p[18+i];
 if(i==FM_PATH)return -1;e->name[i]=0;
 e->info.size=f->words[1];e->info.attr=f->words[2];e->info.time=p[12]|((U)p[13]<<8);e->info.date=p[14]|((U)p[15]<<8);return 1;
}
static int close_find(fm_find*f){int r=0;if(f->words[0]){r=(int)fs_17((U)f,0,0,0);if(!r)f->words[0]=0;}return r;}
static int first_phase(fm_find*f,fm_entry*e){char pattern[FM_PATH];unsigned i=0,error;int r;
 while(f->directory[i]&&i<FM_PATH-3){pattern[i]=f->directory[i];i++;}if(f->directory[i])return -1;
 if(i>3)pattern[i++]='\\';pattern[i++]='*';pattern[i]=0;
 f->words[0]=0;r=(int)fs_15((U)pattern,f->phase==1?0x17:7,(U)f,0);
 if(!r)return extract(f,e);
 error=manager_fs_error(f->directory[0]=='B'||f->directory[0]=='b');
 if(close_find(f))return -1;
 return !error||error==0x12?0:-1;
}
static int native_first(void*c,const char*p,fm_find*f,fm_entry*e){unsigned i;int r;(void)c;
 if(!fm_native_ready())return -1;
 for(i=0;i<FM_PATH&&p[i];i++)f->directory[i]=p[i];if(i==FM_PATH)return -1;f->directory[i]=0;f->phase=1;
 r=first_phase(f,e);if(r)return r;f->phase=2;return first_phase(f,e);
}
static int native_next(void*c,fm_find*f,fm_entry*e){int r;unsigned error;(void)c;if(!fm_native_ready())return -1;
 r=(int)fs_16((U)f,0,0,0);if(!r)return extract(f,e);
 error=manager_fs_error(f->directory[0]=='B'||f->directory[0]=='b');if(error&&error!=0x12)return -1;
 if(f->phase==1){if(close_find(f))return -1;f->phase=2;return first_phase(f,e);}return 0;
}
static int native_find_close(void*c,fm_find*f){(void)c;return fm_native_ready()?close_find(f):-1;}
static void *native_open(void*c,const char*p,const char*m){(void)c;return fm_native_ready()?(void*)fs_0((U)p,(U)m,0,0):0;}
static int native_close(void*c,void*p){(void)c;return fm_native_ready()?(int)fs_1((U)p,0,0,0):-1;}
static int native_read(void*c,void*h,void*p,U n){U r;(void)c;if(!fm_native_ready())return -1;r=fs_2((U)p,1,n,(U)h);return r>n||(r<n&&fs_7((U)h,0,0,0))?-1:(int)r;}
static int native_write(void*c,void*h,const void*p,U n){U r;(void)c;if(!fm_native_ready())return -1;r=fs_3((U)p,1,n,(U)h);return r>n?-1:(int)r;}
static int native_mkdir(void*c,const char*p){(void)c;return fm_native_ready()?(int)fs_12((U)p,0,0,0):-1;}
static int native_rmdir(void*c,const char*p){(void)c;return fm_native_ready()?(int)fs_13((U)p,0,0,0):-1;}
static int native_remove(void*c,const char*p){(void)c;return fm_native_ready()?(int)fs_9((U)p,0,0,0):-1;}
static int native_rename(void*c,const char*a,const char*b){(void)c;return fm_native_ready()?(int)fs_10((U)a,(U)b,0,0):-1;}
static int native_sync(void*c){(void)c;return fm_native_ready()?(int)fs_29(0,0,0,0):-1;}
const fm_fs fm_native_fs={0,native_stat,native_first,native_next,native_find_close,native_open,native_close,native_read,native_write,native_mkdir,native_rmdir,native_remove,native_rename,native_sync};
