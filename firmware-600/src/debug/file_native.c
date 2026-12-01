/* SPDX-License-Identifier: GPL-3.0-only; pinned 9288S native file ABI. */
#include "file_native.h"
#include "gui_jobs.h"
typedef unsigned U;
typedef U (*F)(U,U,U,U);
#define W(a) (*(volatile U *)(a))
#define B(a) (*(volatile unsigned char *)(a))
#define FN(a) ((F)(a))
extern U fs_0(U,U,U,U);
extern U fs_1(U,U,U,U);
extern U fs_2(U,U,U,U);
extern U fs_3(U,U,U,U);
extern U fs_4(U,U,U,U);
extern U fs_5(U,U,U,U);
extern U fs_6(U,U,U,U);
extern U fs_7(U,U,U,U);
extern U fs_8(U,U,U,U);
extern U fs_9(U,U,U,U);
extern U fs_10(U,U,U,U);
extern U fs_11(U,U,U,U);
extern U fs_12(U,U,U,U);
extern U fs_13(U,U,U,U);
extern U fs_14(U,U,U,U);
extern U fs_15(U,U,U,U);
extern U fs_16(U,U,U,U);
extern U fs_17(U,U,U,U);
extern U fs_18(U,U,U,U);
extern U fs_19(U,U,U,U);
extern U fs_20(U,U,U,U);
extern U fs_21(U,U,U,U);
extern U fs_22(U,U,U,U);
extern U fs_23(U,U,U,U);
extern U fs_24(U,U,U,U);
extern U fs_25(U,U,U,U);
extern U fs_26(U,U,U,U);
extern U fs_27(U,U,U,U);
extern U fs_28(U,U,U,U);
extern U fs_29(U,U,U,U);
static const F entries[30]={fs_0,fs_1,fs_2,fs_3,fs_4,fs_5,fs_6,fs_7,fs_8,fs_9,fs_10,fs_11,fs_12,fs_13,fs_14,fs_15,fs_16,fs_17,fs_18,fs_19,fs_20,fs_21,fs_22,fs_23,fs_24,fs_25,fs_26,fs_27,fs_28,fs_29};
static U psr(void) {U n;__asm__ volatile("ld.w %0, %%psr":"=r"(n)::"memory");return n;}
int d88_file_native_available(void) {
 U i,base=W(0x022523f8);
 if(W(0x02000208)!=0x020002ac || W(0x02000200)!=0x02000a7c ||
    base<0x02000000 || base>0x02800000-9*72 || (base&3) || W(0x0225243c)!=base) return 0;
 for(i=0;i<30;i++)if(W(0x020002ac+i*4)!=(U)entries[i])return 0;
 return 1;
}
int d88_file_native_ready(void) {
 if(!d88_file_native_available()||!d88_gui_jobs_context())return 0;
 /* Initialize A only on the GUI task, as native applications do. */
 if(!W(0x02391888)) {if((int)fs_22(0,0,0,0)<0||!W(0x02391888))return 0;}
 return 1;
}
int d88_file_native_lock(void) {
 U base=W(0x022523f8),t=W(0x02319df8);
 if((psr()&0x710)!=0x10 || B(0x02319e00)||(B(0x02319e01)&7)||
    !d88_file_native_available()||(t!=base+72&&t!=base+8*72))return -1;
 return (int)FN(0x020927de)(0,0,0,0);
}
int d88_file_native_unlock(void) {return (int)FN(0x02092808)(0,0,0,0);}
void *d88_file_native_open(const char*p,const char*m) {return d88_file_native_ready()?(void*)fs_0((U)p,(U)m,0,0):0;}
int d88_file_native_close(void*p) {return d88_file_native_ready()?(int)fs_1((U)p,0,0,0):-1;}
U d88_file_native_read(void*s,void*p,U n) {return d88_file_native_ready()?fs_2((U)p,1,n,(U)s):~0u;}
U d88_file_native_write(void*s,const void*p,U n) {return d88_file_native_ready()?fs_3((U)p,1,n,(U)s):~0u;}
int d88_file_native_seek(void*s,U o,U w) {return d88_file_native_ready()?(int)fs_4((U)s,o,w,0):-1;}
int d88_file_native_tell(void*s) {return d88_file_native_ready()?(int)fs_5((U)s,0,0,0):-1;}
int d88_file_native_error(void*s) {return d88_file_native_ready()?(int)fs_7((U)s,0,0,0):-1;}
int d88_file_native_remove(const char*p) {return d88_file_native_ready()?(int)fs_9((U)p,0,0,0):-1;}
int d88_file_native_rename(const char*a,const char*b) {return d88_file_native_ready()?(int)fs_10((U)a,(U)b,0,0):-1;}
U d88_file_native_errno(void) {return W(0x02308aa0);}
int d88_file_native_exists(const char*p) {
 U info[8]={0};int result;
 if(!d88_file_native_ready())return -1;
 result=(int)fs_21((U)p,(U)info,0,0);
 if(result==0)return info[0]&0x40000000u?-1:1;
 return W(0x02308aa4)==0x12?0:-1;
}
int d88_file_native_find_first(const char*p,U a,d88_native_find*f) {return d88_file_native_ready()?(int)fs_15((U)p,a,(U)f,0):-1;}
int d88_file_native_find_next(d88_native_find*f) {return d88_file_native_ready()?(int)fs_16((U)f,0,0,0):-1;}
int d88_file_native_find_close(d88_native_find*f) {return d88_file_native_ready()?(int)fs_17((U)f,0,0,0):-1;}
