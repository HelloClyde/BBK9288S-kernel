/* Match the observed TSW600 loader before heap allocation reuses its RAM.
 * This is a version-specific loader allowlist, not a GPIO/silicon ID.
 * No hardware register is read or written by the matcher.
 */
#include "board_signature.h"
U board_signature_matches(U a,U b,U c,U d) {
    U i,j;
    (void)a;(void)b;(void)c;(void)d;
    for(i=0;i<64;i++)if(WORD(0x02600000u+4*i)!=known_loader_vectors[i])return 0;
    for(i=0;i<4;i++)for(j=0;j<64;j++)
        if(BYTE(known_loader_code[i].address+j)!=known_loader_code[i].bytes[j])return 0;
    return 1;
}
U board_kind(U a,U b,U c,U d) {
    if(!S->board)S->board=board_signature_matches(a,b,c,d)?2:1;
    return S->board; /* 2 known 600 loader; 1 unrecognized/native fallback */
}
static int is_tsw600(void) {return board_kind(0,0,0,0)==2;}
U early_startup(U a,U b,U c,U d) {
    board_kind(0,0,0,0);
    return FN(0x02004768)(a,b,c,d); /* original initial IRAM data copy */
}
