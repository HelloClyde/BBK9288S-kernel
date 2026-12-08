/* SPDX-License-Identifier: Apache-2.0 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static unsigned char memory[0x800000];
static int context,depth,post_count,audio_count,stop_count,debug_count,fail_lock,mutate_lock,fail_audio;
static unsigned base=0x231a2c8;
unsigned tm_test_read(unsigned a,unsigned n){unsigned v=0;CHECK(a>=0x2000000&&a+n<=0x2800000);memcpy(&v,memory+a-0x2000000,n);return v;}
static void put(unsigned a,unsigned v){memcpy(memory+a-0x2000000,&v,4);}
int tm_test_context(void){return context&&!depth;}
int tm_test_lock(void){if(fail_lock)return -1;CHECK(!depth);depth=1;if(mutate_lock)put(0x225243c,0);return 0;}
int tm_test_unlock(void){CHECK(depth==1);depth=0;return 0;}
int tm_test_post(unsigned h){CHECK(depth==1&&h==0x2451000);post_count++;return 0;}
int tm_test_audio(unsigned h,unsigned*p){CHECK(depth==0&&h==1);audio_count++;p[0]=1u|(2u<<16);return 1;}
int tm_test_stop_audio(unsigned h){CHECK(depth==0&&h==1);stop_count++;return !fail_audio;}
int tm_test_stop_debug(void){CHECK(!depth);debug_count++;return 0;}
#define TM_TEST 1
#include "../../src/task_manager/tm_native.c"
volatile unsigned debug_state,debug_task_created,debug_generation;
static tm_snapshot snapshot;
static void reset(void){
 memset(memory,0,sizeof(memory));context=1;depth=post_count=audio_count=stop_count=debug_count=fail_lock=mutate_lock=fail_audio=0;debug_state=debug_task_created=debug_generation=0;
 put(0x22523f8,base);put(0x225243c,base);put(0x2252440,base);put(base+72+24,0x203863e);put(0x2319df8,base+72);
 put(0x2000200,0x2000a7c);put(0x2000204,0x2000324);put(0x2000360,0x2037f76);put(0x2000ad8,0x20927de);put(0x2000adc,0x2092808);
 put(0x200020c,0x2000234);put(0x2000260,0x208897e);put(0x2000254,0x20888b6);memset(memory+0x31962c,0xff,640);
}
static void app(void){put(0x22931e4,0x2451000);put(0x2451000,0x110001);put(0x2451074,0x206aaaa);put(0x2451078,0x2451800);put(0x24510dc,0x2293138);memcpy(memory+0x451800,"Example",8);}
static tm_row *find(unsigned kind,unsigned id){unsigned i;for(i=0;i<snapshot.count;i++)if(snapshot.rows[i].kind==kind&&snapshot.rows[i].id==id)return &snapshot.rows[i];return 0;}
int main(void){tm_row row;unsigned i;
 reset();CHECK(tm_collect(&snapshot,0x2454000)==0);CHECK(snapshot.count==8);for(i=0;i<8;i++)CHECK(!snapshot.rows[i].can_end);
 for(i=1;i<=8;i++){row=snapshot.rows[i-1];row.can_end=1;CHECK(tm_end(&row,0x2454000)==TM_E_PROTECTED);}CHECK(!post_count&&!stop_count&&!debug_count&&!depth);
 reset();app();CHECK(tm_collect(&snapshot,0x2454000)==0);CHECK(snapshot.count==9);row=*find(TM_APP,0x2451000);CHECK(row.can_end);CHECK(tm_end(&row,0x2454000)==0);CHECK(post_count==1);
 CHECK(tm_collect(&snapshot,0x2454000)==0);CHECK(find(TM_APP,0x2451000)!=0); /* an ignored close is not reported as a kill */
 memcpy(memory+0x451800,"Example2",9);CHECK(tm_end(&row,0x2454000)==TM_E_STALE);CHECK(post_count==1);
 reset();app();CHECK(tm_collect(&snapshot,0x2454000)==0);row=*find(TM_APP,0x2451000);put(0x2451074,0x206bbbb);CHECK(tm_end(&row,0x2454000)==TM_E_STALE);
 reset();app();put(0x24510d8,0x2451000);CHECK(tm_collect(&snapshot,0x2454000)==0);CHECK(snapshot.count==9); /* cycle is bounded */
 CHECK(tm_collect(&snapshot,0x2451000)==0);CHECK(snapshot.count==8);
 reset();app();put(0x238066c,0x2451000);CHECK(tm_collect(&snapshot,0)==0);CHECK(snapshot.count==8);
 reset();app();put(0x2451074,0x2040aaa);CHECK(tm_collect(&snapshot,0)==0);CHECK(snapshot.count==8);
 reset();app();put(0x24510dc,0x2500000);CHECK(tm_collect(&snapshot,0)==0);CHECK(snapshot.count==8);
 reset();context=0;CHECK(tm_collect(&snapshot,0)==TM_E_CONTEXT);CHECK(!depth);
 reset();fail_lock=1;CHECK(tm_collect(&snapshot,0)==TM_E_CONTEXT);CHECK(!depth);
 reset();mutate_lock=1;CHECK(tm_collect(&snapshot,0)==TM_E_CONTEXT);CHECK(!depth);
 reset();put(0x22523f8,0x1234);CHECK(tm_collect(&snapshot,0)==TM_E_CONTEXT);CHECK(!depth);
 reset();put(0x2319630,0);put(0x231962c,0x2458000);CHECK(tm_collect(&snapshot,0)==0);row=*find(TM_AUDIO,1);CHECK(row.can_end&&row.state==2);CHECK(audio_count==1);
 CHECK(tm_end(&row,0)==0);CHECK(stop_count==1);put(0x231962c,0x2459000);CHECK(tm_end(&row,0)==TM_E_STALE);CHECK(stop_count==1);
 put(0x231962c,row.entry);fail_audio=1;CHECK(tm_end(&row,0)==TM_E_IO);row.id=11;CHECK(tm_end(&row,0)==TM_E_PROTECTED);
 reset();debug_task_created=1;debug_state=2;put(base+8*72+24,0x2419000);CHECK(tm_collect(&snapshot,0)==0);row=*find(TM_TASK,8);CHECK(row.can_end);CHECK(tm_end(&row,0)==0);CHECK(debug_count==1);
 debug_state=4;CHECK(tm_end(&row,0)==TM_E_STALE);CHECK(debug_count==1);
 debug_state=2;debug_generation++;CHECK(tm_end(&row,0)==TM_E_STALE);CHECK(debug_count==1);
 reset();CHECK(!post_count&&!debug_count&&!stop_count);printf("PASS task manager model (%u bounded read/action assertions)\n",checks);return 0;
}
