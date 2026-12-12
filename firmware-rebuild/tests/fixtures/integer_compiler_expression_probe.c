/* Test harness only, never a recovered firmware provider. */
#define PROBE __attribute__((used,noinline))
PROBE int probe_compiler_sdiv(int a,int b){return a/b;}
PROBE unsigned probe_compiler_udiv(unsigned a,unsigned b){return a/b;}
PROBE int probe_compiler_smod(int a,int b){return a%b;}
PROBE unsigned probe_compiler_umod(unsigned a,unsigned b){return a%b;}
