/* Private native PEN helper contracts, observed at real callers. */
#ifndef NATIVE_PEN_FEATURES_H
#define NATIVE_PEN_FEATURES_H
#include "native_pen_model.h"
short native_pen_AngleFromRatio(short,short,const unsigned short*);
void native_pen_ExtractDirectionFeatures(unsigned char*,unsigned,native_pen_context*);
#endif
