/* SPDX-License-Identifier: Apache-2.0
 * Built-in ROS slots are one-based. Creation and start order differ.
 * The same USB task is suspended at boot and resumed by the USB panel.
 */
#ifndef NATIVE_BOOT_TASKS_H
#define NATIVE_BOOT_TASKS_H
enum {
    BOOT_GUI_TASK = 1,
    BOOT_USB_TASK = 3,
    BOOT_AUDIO_TASK = 5,
    BOOT_IDLE_TASK = 6
};
#endif
