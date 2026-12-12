/* Test-only real C indirect caller: every scalar helper body executes. */
typedef unsigned u32;
typedef u32 (*scalar_fn)(u32);
__attribute__((used,noinline,section(".name_batch")))
void name_batch(u32 function,u32 first,u32 count,volatile u32 *output)
{
    scalar_fn invoke=(scalar_fn)function;
    for(u32 i=0;i<count;++i)output[i]=invoke(first+i);
}
