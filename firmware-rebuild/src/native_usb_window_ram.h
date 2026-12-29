/* SPDX-License-Identifier: Apache-2.0
 * The disk dialog publishes the handle after CreateMainWindow and clears
 * it after cleanup. Keep the original all-ones create-failure sentinel.
 */
#ifndef NATIVE_USB_WINDOW_RAM_H
#define NATIVE_USB_WINDOW_RAM_H
extern volatile unsigned native_usb_DiskWindow;
#endif
