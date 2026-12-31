/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_NUMBER_ERRORS_H
#define NATIVE_GUI_NUMBER_ERRORS_H
/* Only a range failure writes this shared word. Successful parses
 * and no-digit cases preserve any previous console error. */
extern volatile unsigned native_runtime_errno;
enum { GUI_NUMBER_ERANGE=34 };
_Static_assert(sizeof(native_runtime_errno)==4,"runtime errno width");
#endif
