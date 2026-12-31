/* SPDX-License-Identifier: Apache-2.0
 * Fixed PEN state. Acquisition stores up to 1024 byte-coordinate pairs.
 * The count is a separate word, twenty bytes beyond the point array.
 */
#ifndef NATIVE_PEN_CAPTURE_RAM_H
#define NATIVE_PEN_CAPTURE_RAM_H
#include "native_pen_model.h"
enum { BBK_PEN_REGIONS=4, BBK_PEN_SAMPLES=1024, BBK_PEN_CANDIDATES=10 };
struct BbkPenRegion { int left,top,right,bottom; };
struct BbkPenState {
    unsigned loaded;
    struct BbkPenRegion regions[BBK_PEN_REGIONS];
    unsigned region_count,full_screen,release_delay,recognition_mask;
    native_pen_context context;
    unsigned char *model_data;
};
struct BbkPenSample { unsigned char x,y; };
extern volatile struct BbkPenState native_pen_state;
extern volatile struct BbkPenSample native_pen_points[BBK_PEN_SAMPLES];
extern volatile unsigned native_pen_point_count;
extern volatile unsigned short native_pen_candidates[BBK_PEN_CANDIDATES+1];

#define PEN_STATE_ADDR(m) (0x2305f70u+offsetof(struct BbkPenState,m))
#define PEN_SAMPLE_ADDR(i,m) (0x23067c8u+(i)*sizeof(struct BbkPenSample)+offsetof(struct BbkPenSample,m))
#define PEN_POINT_COUNT_ADDR 0x2306fdcu
#define PEN_CANDIDATES_ADDR 0x2306fe0u
#define PEN_CANDIDATE_ADDR(i) (PEN_CANDIDATES_ADDR+(i)*sizeof(native_pen_candidates[0]))
#define PEN_REGION_ADDR(i) (PEN_STATE_ADDR(regions)+(i)*sizeof(struct BbkPenRegion))
_Static_assert(PEN_STATE_ADDR(loaded)==0x2305f70u && PEN_REGION_ADDR(0)==0x2305f74u,"PEN regions");
_Static_assert(PEN_STATE_ADDR(region_count)==0x2305fb4u && PEN_STATE_ADDR(full_screen)==0x2305fb8u,"PEN mode");
_Static_assert(PEN_STATE_ADDR(release_delay)==0x2305fbcu && PEN_STATE_ADDR(recognition_mask)==0x2305fc0u,"PEN timing and mask");
_Static_assert(PEN_STATE_ADDR(context)==0x2305fc4u && PEN_STATE_ADDR(model_data)==0x23067c4u,"PEN model");
_Static_assert(offsetof(native_pen_context,model.field112)==1648,"PEN live mask");
_Static_assert(PEN_SAMPLE_ADDR(0,x)==0x23067c8u && PEN_SAMPLE_ADDR(0,y)==0x23067c9u,"sample XY");
_Static_assert(PEN_SAMPLE_ADDR(BBK_PEN_SAMPLES,x)+20==PEN_POINT_COUNT_ADDR,"preserve 20 unclaimed bytes");
_Static_assert(PEN_CANDIDATE_ADDR(BBK_PEN_CANDIDATES)==0x2306ff4u,"candidate terminator");
#endif
