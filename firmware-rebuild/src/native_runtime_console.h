/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_RUNTIME_CONSOLE_H
#define NATIVE_RUNTIME_CONSOLE_H
/* The factory accepts only the two console stream object identities. The
 * complete compiler FILE record is not a published BDA SDK structure. */
struct native_console_stream;
extern struct native_console_stream *volatile native_console_stdout;
extern struct native_console_stream *volatile native_console_stderr;
int native_runtime_initialize(void);
int native_runtime_printf(const char *,...);
int native_runtime_fprintf(struct native_console_stream *,const char *,...);
#endif
