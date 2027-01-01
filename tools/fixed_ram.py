"""Pinned RAM owned by native C declarations, with no ROM initialization payload."""
from pathlib import Path
import struct
from bisect import bisect_right
from functools import lru_cache

SLOTS={
    'native_rtc_counter_shadow':(0x2268085,4),
    'native_rtc_alarm_shadow':(0x226808e,3),
    'native_gui_fb_front_pixels':(0x2268098,4),
    'native_gui_fb_shadow_pixels':(0x226809c,4),
    'native_gui_text_glyph_buffer':(0x22680a0,72),
    'native_gui_text_variant_buffer':(0x22680f4,48),
    'native_gui_fb2_driver_pointer':(0x2268148,4),
    'native_gui_input_driver_pointer':(0x226814c,4),
    'native_gui_live_input':(0x2268150,156),
    'native_key_scan_code':(0x22681ec,1),
    'native_key_scan_started':(0x22681f4,1),
    'native_key_scan_sample':(0x22681f5,1),
    'native_key_scan_stable':(0x22681f6,1),
    'native_key_hold':(0x22681f8,4),
    'native_key_tone_ticks':(0x22681fc,4),
    'native_usb_storage_state':(0x2268200,72),
    'native_console_records':(0x2268248,24),
    'native_console_stdin':(0x2268268,4),
    'native_console_stdout':(0x226826c,4),
    'native_console_stderr':(0x2268270,4),
    'native_runtime_initialized':(0x2268274,4),
    'native_runtime_errno':(0x2268278,4),
    'native_runtime_console_state':(0x226827c,4),
    'native_console_cursor':(0x2292280,4),
    'native_console_output':(0x2292284,65),
    'native_console_input':(0x22922c8,66),
    'native_input_TouchPacket':(0x229230c,10),
    'native_input_CalibrationScaleX':(0x2292318,4),
    'native_input_CalibrationScaleY':(0x229231c,4),
    'native_input_CalibrationPoints':(0x2292328,12),
    'native_gui_BatteryState':(0x2292360,4),
    'native_input_AxisFilter':(0x2292364,10),
    'native_input_AxisSum':(0x2292374,4),
    'native_input_AxisReset':(0x2292378,2),
    'native_input_SamplesX':(0x2292380,32),
    'native_input_SamplesY':(0x2292448,32),
    'native_input_FilteredPoint':(0x2292514,4),
    'native_gui_saved_combo_background':(0x229251c,4),
    'native_gui_class_buckets':(0x2292520,104),
    'native_gui_multiedit_erase':(0x2292588,8),
    'native_gui_static_saved_color':(0x2292590,4),
    'native_gui_static_transparent':(0x2292594,1),
    'native_gui_static_capture_first':(0x2292595,1),
    'native_gui_static_saved_background':(0x2292598,4),
    'native_gui_tree_count_work':(0x229259c,4),
    'native_gui_tree_depth_work':(0x22925a0,4),
    'native_gui_tree_max_width_work':(0x22925a4,4),
    'native_gui_tree_ordinal_work':(0x22925a8,4),
    'native_gui_tree_paint_depth_work':(0x22925ac,4),
    'native_gui_tree_paint_ordinal_work':(0x22925b0,4),
    'native_gui_tree_find_ordinal_work':(0x22925b4,4),
    'native_gui_tree_item_ordinal_work':(0x22925b8,4),
    'native_gui_gal_output':(0x22925bc,4),
    'native_gui_physical_gc':(0x22925c0,4),
    'native_gui_glyph_scratch':(0x22925c4,1024),
    'native_gui_system_pixels':(0x22929c4,68),
    'native_gui_screen_dc':(0x2292a08,212),
    'native_gui_cached_dc':(0x2292adc,1060),
    'native_gui_clip_node_heap':(0x2292f00,16),
    'native_gui_messagebox_timer_result':(0x2292f10,4),
    'native_gui_messagebox_hook':(0x2292f14,4),
    'native_gui_menu_bar_pool':(0x2292f18,16),
    'native_gui_menu_item_pool':(0x2292f28,16),
    'native_gui_menu_tracking_pool':(0x2292f38,16),
    'native_gui_scroll_drag_state':(0x2292f48,32),
    'native_gui_element_colors':(0x2292f68,148),
    'native_gui_font_system_logfont':(0x22930a0,72),
    'native_gui_font_count':(0x22930e8,4),
    'native_gui_locale_active':(0x22930ec,4),
    'native_gui_vbf_device':(0x22930f0,4),
    'native_gui_desk_bitmap_payload':(0x22930f4,24),
    'native_gui_desktop_outer':(0x2293118,16),
    'native_gui_visible_desktop':(0x2293128,16),
    'native_gui_desktop_queue':(0x2293138,164),
    'native_gui_desk_active':(0x22931dc,4),
    'native_gui_desk_capture':(0x22931e0,4),
    'native_gui_desk_host_root':(0x22931e4,4),
    'native_gui_desk_pinned':(0x22931e8,4),
    'native_gui_desk_menu':(0x22931ec,4),
    'native_gui_window_clip_heap':(0x22931f0,16),
    'native_gui_visible_clip_heap':(0x2293200,16),
    'native_gui_z_normal':(0x2293210,12),
    'native_gui_z_topmost':(0x229321c,12),
    'native_gui_screen_clip_state':(0x2293228,32),
    'native_gui_desk_help_window':(0x2293248,4),
    'native_gui_desk_help_timeout':(0x229324c,4),
    'native_gui_stock_bitmaps':(0x2293250,120),
    'native_gui_stock_icons':(0x22932c8,28),
    'native_gui_desk_preprocessor':(0x22932e4,4),
    'native_gui_idle_proc':(0x22932e8,4),
    'native_gui_fb_shadow_enabled':(0x22932ec,4),
    'native_gui_desk_filters':(0x22932f0,40),
    'native_gui_desk_input_filters':(0x2293318,40),
    'native_gui_saved_screens':(0x2293340,40),
    'native_gui_input_position':(0x2293368,12),
    'native_gui_input_previous_keys':(0x2293374,9),
    'native_gui_input_repeat':(0x2293380,16),
    'native_gui_caption_bitmaps':(0x229339c,31),
    'native_gui_caption_bitmap_offsets':(0x22933bc,20),
    'native_gui_caption_pool_bases':(0x22933d0,24),
    'native_gui_paint_stack':(0x22933e8,400),
    'native_gui_poll_paint_stack':(0x2293578,400),
    'native_gui_notify_heap':(0x2293708,16),
    'native_gui_desk_tick_now':(0x2293718,4),
    'native_gui_desk_timers':(0x229371c,64),
    'native_gui_help_child':(0x229375c,4),
    'native_gui_help_text':(0x2293760,4),
    'native_launcher_skin_descriptor':(0x2293764,4),
    'native_gui_row_state':(0x229376c,140),
    'native_gui_gif_subblock':(0x22937f8,256),
    'native_gui_gif_decoder':(0x22938f8,66124),
    'native_gui_gif_memory_screen':(0x22a3e60,796),
    'native_gui_gif_memory_gce':(0x22a418c,16),
    'native_ime_selector':(0x22a419c,76),
    'native_ime_capture':(0x22a4208,1),
    'native_ime_recognition':(0x22a420c,44),
    'native_ime_candidates':(0x22a4238,22),
    'native_ime_strokes':(0x22a4250,12),
    'native_ime_code':(0x22a425c,7),
    'native_ime_mode':(0x22a4264,16),
    'native_ime_paint':(0x22a4274,2),
    'native_ime_window':(0x22a427c,16),
    'native_launcher_list_handle':(0x22a42a4,4),
    'native_launcher_preview_tab':(0x22a42ac,4),
    'native_status_clock_sample':(0x22a42b4,8),
    'native_status_clock_previous':(0x22a42bc,2),
    'native_status_clock_date':(0x22a42c4,6),
    'native_start_geometry':(0x22a42d0,32),
    'native_launcher_request_category':(0x22a431c,4),
    'native_launcher_tip_page':(0x22a4320,1),
    'native_usb_panel_text':(0x22a4324,64),
    'native_usb_panel_return_window':(0x22a4364,4),
    'native_launcher_filtered_apps':(0x22a4368,10320),
    'native_launcher_close_window':(0x22a6c1c,4),
    'native_launcher_request_index':(0x22a6c28,1),
    'native_start_create_clear_word':(0x22a6c2c,4),
    'native_launcher_pending_app':(0x22a6c30,344),
    'native_launcher_settings_window':(0x22a6d88,4),
    'native_status_mode_icon':(0x22a6d8c,4),
    'native_launcher_category':(0x22a6dd4,4),
    'native_status_clock_hour':(0x22a6ddc,4),
    'native_status_clock_minute':(0x22a6de0,4),
    'native_launcher_request_path':(0x22a6de4,4),
    'native_launcher_download_rows':(0x22a6de8,246000),
    'native_launcher_download_counts':(0x22e2ed8,40),
    'native_launcher_file_header':(0x22e2f00,256),
    'native_dictionary_search_session':(0x22e3034,152),
    'native_dictionary_headers':(0x22e30cc,256),
    'native_dictionary_range_ram':(0x22e31d0,20),
    'native_dictionary_history':(0x22e31ec,1391),
    'native_dictionary_symbol_ram':(0x22e37c8,2),
    'native_dictionary_input_ram':(0x22e37d0,8),
    'native_dictionary_packed_index':(0x22e37d8,2268),
    'native_dictionary_lookup_ram':(0x22e4390,148),
    'native_dictionary_branches_ram':(0x22e4428,8),
    'native_dictionary_reader_state':(0x22e4430,44),
    'native_dictionary_text_block':(0x22e445c,20480),
    'native_dictionary_query_address':(0x22e945c,4),
    'native_dictionary_menu_hits':(0x22e9460,112),
    'native_dictionary_delete_hit':(0x22e94e0,16),
    'native_dictionary_source_control':(0x22e94f0,20),
    'native_dictionary_collection_control':(0x22e9504,20),
    'native_dictionary_view_sources':(0x22e951c,8),
    'native_dictionary_page':(0x22e9524,50640),
    'native_dictionary_current_result':(0x22f5af4,128),
    'native_dictionary_related_list':(0x22f5bb8,44),
    'native_dictionary_active_record':(0x22f5be4,40),
    'native_dictionary_current_event':(0x22f5c0c,28),
    'native_dictionary_viewer_mode':(0x22f5c28,2),
    'native_dictionary_voice_index':(0x22f5c2c,64),
    'native_dictionary_help_text':(0x22f5c78,4),
    'native_dictionary_active_subsource':(0x22f5c7c,1),
    'native_dictionary_external_scratch':(0x22f5c80,4116),
    'native_dictionary_list_session':(0x22f6c94,124),
    'native_dictionary_view_handles':(0x22f6d10,12),
    'native_dictionary_control_selection':(0x22f6d1c,56),
    'native_dictionary_text_selection':(0x22f6d54,52),
    'native_dictionary_modal_result':(0x22f6d8c,12),
    'native_download_controls':(0x22f6da4,8),
    'native_download_selection':(0x22f6e10,532),
    'native_download_locked':(0x22f722c,1),
    'native_download_menu_font':(0x22f724c,4),
    'native_download_records':(0x22f7250,400),
    'native_download_window':(0x22f73e0,4),
    'native_uart_demo_PreviousFont':(0x22f7408,4),
    'native_diagnostic_FullMode':(0x22f740c,4),
    'native_uart_demo_ReceivedMessage':(0x22f7418,128),
    'native_uart_demo_Controls':(0x22f7618,12),
    'native_filedlg_Controls':(0x22f7630,12),
    'native_filedlg_EditBuffer':(0x22f763c,1024),
    'native_filedlg_ResetAfterBuffer':(0x22f7a3c,1),
    'native_filedlg_Action':(0x22f7a40,16),
    'native_filedlg_PointerDown':(0x22f7a50,1),
    'native_filedlg_ReturnDown':(0x22f7a51,1),
    'native_filedlg_AllowNotification':(0x22f7a52,1),
    'native_filedlg_NameDialog':(0x22f7a70,20),
    'native_filedlg_Extensions':(0x22f7aac,400),
    'native_filedlg_OriginalName':(0x22f7c3c,1024),
    'native_mp3_ram_popup_list':(0x22f8040,4),
    'native_mp3_ram_popup_font':(0x22f8044,4),
    'native_filedlg_Info':(0x22f8048,32),
    'native_filedlg_Request':(0x22f8068,4),
    'native_filedlg_Paths':(0x22f806c,12),
    'native_filedlg_Counts':(0x22f8078,8),
    'native_filedlg_FilterOffsets':(0x22f8080,100),
    'native_filedlg_MultiSelect':(0x22f80e4,4),
    'native_filedlg_ResetAfterMode':(0x22f80e8,4),
    'native_filedlg_Directory':(0x22f80ec,4),
    'native_filedlg_DirectoryBytes':(0x22f80f0,4),
    'native_filedlg_ResetAfterBytes':(0x22f80f4,4),
    'native_filedlg_SelectedFiles':(0x22f80f8,4),
    'native_filedlg_AwaitSecondClick':(0x22f80fc,1),
    'native_filedlg_LastDirectory':(0x22f8100,1024),
    'native_filedlg_FolderSuffix':(0x22f8500,4),
    'native_filedlg_ListEnabled':(0x22f8504,4),
    'native_gui_TickCount':(0x22f8508,4),
    'native_heap_RecordCounts':(0x22f8510,8),
    'native_dictionary_speech':(0x22f851c,52),
    'native_system_HaltPollCount':(0x22f8550,4),
    'native_settings_Record':(0x22f8554,28),
    'native_settings_menu':(0x22f8574,8),
    'native_calibration_cursor':(0x22f857c,8),
    'native_option_label':(0x22f8590,52),
    'native_option_release_word':(0x22f85e4,4),
    'native_option_state':(0x22f85f0,8),
    'native_option_geometry':(0x22f85fc,64),
    'native_settings_BrightnessCalibration':(0x22f863c,3),
    'native_calibration_points':(0x22f8640,24),
    'native_mp3_ram_controls':(0x22f8658,28),
    'native_mp3_ram_context':(0x22f8674,1100),
    'native_alarm_Dispatch':(0x22f8be4,12),
    'native_gui_BatteryLimits':(0x22f8bf0,16),
    'native_gui_BootResetWord':(0x22f8c04,4),
    'native_gui_PowerGraphic':(0x22f8c0c,4),
    'native_gui_BatteryReading':(0x22f8c10,4),
    'native_format_ProgressBar':(0x22f8c14,4),
    'native_uart_Config':(0x22f8c18,16),
    'native_uart_Transmit':(0x22f8c28,260),
    'native_uart_TransmitIndices':(0x22f8d2c,2),
    'native_uart_Receive':(0x22f8d30,260),
    'native_uart_ReceiveIndices':(0x22f8e34,2),
    'native_uart_Owner':(0x22f8e38,4),
    'native_trace_Snapshots':(0x22f8e3c,256),
    'native_trace_Lengths':(0x22f8f3c,16),
    'native_trace_Request':(0x22f8f4c,32),
    'native_trace_Records':(0x22f8f6c,49152),
    'native_trace_Display':(0x2304f6c,4100),
    'native_pen_state':(0x2305f70,2136),
    'native_pen_points':(0x23067c8,2048),
    'native_pen_point_count':(0x2306fdc,4),
    'native_pen_candidates':(0x2306fe0,22),
    'native_time_FormatList':(0x2306ff8,4),
    'native_time_Edit':(0x2306ffc,36),
    'native_resource_DeleteSkipSelection':(0x2307020,4),
    'native_resource_ListSetup':(0x2307024,24),
    'native_resource_Toolbar':(0x2307044,12),
    'native_resource_NavigationName':(0x2307050,600),
    'native_resource_Activation':(0x23072a8,8),
    'native_resource_ToolbarPressed':(0x23072b8,1),
    'native_resource_RenameEdit':(0x23072bc,4),
    'native_resource_CurrentPath':(0x23072dc,600),
    'native_resource_SelectedIndex':(0x2307534,2),
    'native_resource_SelectedName':(0x2307538,600),
    'native_resource_ListHandle':(0x2307790,4),
    'native_resource_ClipboardName':(0x2307794,600),
    'native_resource_ClipboardPath':(0x23079ec,600),
    'native_resource_EntryCount':(0x2307c44,8),
    'native_resource_AtRoot':(0x2307c50,4),
    'native_resource_SelectionHistory':(0x2307c54,240),
    'native_resource_Depth':(0x2307d44,4),
    'native_resource_RenameText':(0x2307d48,600),
    'native_resource_RenameAccepted':(0x2307fa0,1),
    'native_resource_RescanOnClose':(0x2307fa1,1),
    'native_resource_PathEdit':(0x2307fa4,4),
    'native_resource_PropertiesEdit':(0x2307fa8,4),
    'native_resource_VolumeCount':(0x2307fac,8),
    'native_mp3_ram_reset_before_point':(0x2307fb4,1),
    'native_mp3_ram_down':(0x2307fb8,8),
    'native_mp3_ram_reset_after_point':(0x2307fc0,1),
    'native_mp3_ram_pressed':(0x2307fc4,4),
    'native_mp3_ram_drag':(0x2307fc8,1),
    'native_mp3_ram_selection':(0x2307fcc,16),
    'native_mp3_ram_setup':(0x2307fe0,12),
    'native_mp3_ram_setup_painted':(0x2307fec,1),
    'native_mp3_ram_setup_down':(0x2307ff0,8),
    'native_mp3_ram_edit_title':(0x2307ff8,1024),
    'native_mp3_ram_edit_list':(0x23083f8,4),
    'native_mp3_ram_edit_kind':(0x23083fc,1),
    'native_mp3_ram_edit':(0x2308400,20),
    'native_mp3_ram_display':(0x2308414,6),
    'native_mp3_ram_config_changed':(0x230841a,1),
    'native_mp3_ram_edit_path':(0x230841c,1024),
    'native_mp3_ram_skin':(0x230881c,16),
    'native_mp3_ram_font':(0x230882c,4),
    'native_mp3_ram_reset_after_font':(0x2308830,1),
    'native_mp3_ram_ui':(0x2308834,4),
    'native_mp3_ram_media':(0x2308838,4),
    'native_mp3_ram_secondary':(0x230883c,4),
    'native_fs_current_drive':(0x2308840,4),
    'native_fs_sector_cache':(0x2308844,160),
    'native_fs_file_table':(0x23088e4,400),
    'native_fs_drive_count':(0x2308a74,1),
    'native_fs_sectors_per_cluster':(0x2308a76,2),
    'native_fs_sectors_per_fat':(0x2308a78,2),
    'native_fs_fat_copies':(0x2308a7a,2),
    'native_fs_cluster_bytes':(0x2308a7c,2),
    'native_fs_volume_start':(0x2308a80,4),
    'native_fs_first_fat':(0x2308a84,4),
    'native_fs_second_fat':(0x2308a88,4),
    'native_fs_first_root_sector':(0x2308a8c,4),
    'native_fs_first_data_sector':(0x2308a90,4),
    'native_fs_volume_sectors':(0x2308a94,4),
    'native_fs_cluster_count':(0x2308a98,2),
    'native_fs_root_sectors':(0x2308a9a,2),
    'native_fs_fat_kind':(0x2308a9c,1),
    'native_fs_fat_errno':(0x2308aa0,4),
    'native_fs_path_errno':(0x2308aa4,4),
    'native_fs_next_free_hint':(0x2308aa8,2),
    'native_fs_end_cluster':(0x2308aac,2),
    'native_fs_cluster_cache':(0x2308ab0,64),
    'native_fs_fat_cache':(0x2308af0,160),
    'native_fs_LiveOperations':(0x2308b90,40),
    'native_fs_ActiveGeometry':(0x2308bb8,32),
    'native_fs_device_sectors':(0x2308bd8,4),
    'native_fs_NextBlockCursor':(0x2308bdc,2),
    'native_usb_storage_busy':(0x2308be0,4),
    'native_fs_Family0ProgramFlag':(0x2308be4,4),
    'native_fs_format_gate':(0x2308be8,4),
    'native_usb_storage_device':(0x2308bf8,4),
    'native_usb_media_sector_size':(0x2308bfc,4),
    'native_usb_device_ram':(0x2308c00,65996),
    'native_usb_bot':(0x2318dcc,2100),
    'native_usb_register_errors':(0x2319600,4),
    'native_usb_fifo_errors':(0x2319604,4),
    'native_usb_irq_sample_bytes':(0x2319608,33),
    'native_audio_ram_streams':(0x231962c,640),
    'native_audio_ram_task_state':(0x23198ac,60),
    'native_audio_ram_factories':(0x23198e8,32),
    'native_audio_ram_closers':(0x2319908,32),
    'native_audio_ram_seekers':(0x2319928,32),
    'native_audio_ram_readers':(0x2319948,32),
    'native_audio_ram_blocks':(0x2319968,32),
    'native_audio_ram_operation5':(0x2319988,32),
    'native_audio_ram_writers':(0x23199a8,32),
    'native_audio_ram_statuses':(0x23199c8,32),
    'native_audio_ram_lyric':(0x23199e8,76),
    'native_audio_ram_driver':(0x2319a34,28),
    'native_audio_ram_registers':(0x2319a50,136),
    'native_audio_ram_mp3_contexts':(0x2319ad8,40),
    'native_audio_ram_progress':(0x2319b00,8),
    'native_audio_ram_favorites':(0x2319b08,12),
    'native_audio_ram_pcm_contexts':(0x2319b14,40),
    'native_audio_ram_asf_contexts':(0x2319b3c,40),
    'native_audio_ram_mid_contexts':(0x2319b64,40),
    'native_audio_ram_midi':(0x2319b8c,20),
    'native_audio_ram_wav_contexts':(0x2319ba0,40),
    'native_audio_ram_adp_contexts':(0x2319bc8,40),
    'native_audio_ram_blm_contexts':(0x2319bf0,40),
    'native_audio_ram_mix_contexts':(0x2319c1c,40),
    'native_audio_ram_mixer':(0x2319c44,12),
    'native_audio_ram_channels':(0x2319c50,1),
    'native_audio_ram_nodes':(0x2319c54,384),
    'native_audio_ram_cache':(0x2319dd4,4),
    'native_audio_ram_lists':(0x2319dd8,32),
    'native_ros_current_task':(0x2319df8,4),
    'native_ros_current_callback':(0x2319dfc,4),
    'native_cpu_lock_depth':(0x2319e00,1),
    'native_ros_status':(0x2319e01,1),
    'native_ros_pending':(0x2319e02,1),
    'native_ros_tick_epoch':(0x2319e04,2),
    'native_ros_tick':(0x2319e08,4),
    'native_ros_irq_stack':(0x2319e0c,4),
    'native_ros_timer_queue':(0x2319e10,8),
    'native_ros_ready_queues':(0x2319e18,64),
    'native_ros_ready_sentinel':(0x2319e58,4),
    'native_ros_callback_queue':(0x2319e60,8),
    'native_ros_pending_callbacks':(0x2319e68,8),
    'native_ros_init_records12':(0x2319e70,96),
    'native_ros_semaphores':(0x2319ed0,96),
    'native_ros_init_records20':(0x2319f30,160),
    'native_ros_init_records40':(0x2319fd0,320),
    'native_ros_init_pool_a':(0x231a110,256),
    'native_ros_init_pool_b':(0x231a210,256),
    'native_ros_first_task':(0x231a310,576),
    'native_ros_init_cyclic':(0x231a550,288),
    'native_ros_init_alarm':(0x231a670,288),
    'native_heap_start':(0x231a790,4),
    'native_heap_table_high':(0x231a794,4),
    'native_heap_data_end':(0x231a798,4),
    'native_heap_table_low':(0x231a79c,4),
    'native_heap_count':(0x231a7a0,4),
    'native_gui_fb2_driver':(0x2380010,88),
    'native_input_activity':(0x2380068,8),
    'native_input_pointer_state':(0x23800a8,24),
    'native_gui_output_template':(0x23800c0,220),
    'native_gui_physical_gc_template':(0x238019c,168),
    'native_gui_messagebox_auto_close':(0x2380244,1),
    'native_gui_messagebox_deferred':(0x2380245,1),
    'native_gui_messagebox_busy':(0x2380246,1),
    'native_gui_default_forwarded':(0x2380248,16),
    'native_gui_default_input_state':(0x2380264,36),
    'native_gui_window_metric_palette':(0x2380288,268),
    'native_gui_font_charsets':(0x2380424,8),
    'native_gui_font_sbc_head':(0x238042c,4),
    'native_gui_font_mbc_head':(0x2380430,4),
    'native_gui_font_sbc_count':(0x2380434,4),
    'native_gui_font_mbc_count':(0x2380438,4),
    'native_gui_font_raw_ops':(0x238043c,68),
    'native_gui_font_raw_records':(0x2380480,4),
    'native_gui_font_dev_records':(0x2380484,4),
    'native_gui_text_font_file':(0x2380488,4),
    'native_gui_font_bitmaps':(0x238048c,60),
    'native_gui_font_names':(0x23804c8,60),
    'native_gui_locale_original':(0x2380504,84),
    'native_gui_locale_gb':(0x2380558,84),
    'native_gui_vbf_methods':(0x23805ac,68),
    'native_gui_vbf_definition':(0x23805f0,4),
    'native_gui_stock_icon_records':(0x23805f4,112),
    'native_gui_desk_input_selected':(0x2380664,1),
    'native_gui_desk_excluded':(0x2380668,12),
    'native_gui_desk_timer_gate':(0x2380678,1),
    'native_gui_desk_timer_enabled':(0x2380679,1),
    'native_gui_desk_tick_previous':(0x238067c,4),
    'native_gui_desk_input_context':(0x2380688,12),
    'native_gui_desk_private_dc':(0x2380694,4),
    'native_gui_desk_tick_accum':(0x2380698,4),
    'native_gui_desk_tick_last':(0x238069c,4),
    'native_gui_screen_depth':(0x23806a0,1),
    'native_gui_input_history':(0x23806a4,40),
    'native_gui_paint_active':(0x23806cc,1),
    'native_gui_paint_index':(0x23806cd,1),
    'native_gui_poll_paint_active':(0x23806ce,1),
    'native_gui_poll_paint_index':(0x23806cf,1),
    'native_gui_display_backend_active':(0x23806d0,4),
    'native_gui_screen_width':(0x23806d4,4),
    'native_gui_screen_height':(0x23806d8,4),
    'native_gui_builtin_aux':(0x23806dc,4),
    'native_gui_font_last_hdc_font':(0x23806e0,4),
    'native_gui_font_last_type':(0x23806e4,1),
    'native_gui_gif_zero_block':(0x23806e8,4),
    'native_gui_gif_fresh':(0x23806ec,4),
    'native_ime_startup':(0x23806f0,84),
    'native_launcher_stop_audio_pending':(0x2380744,4),
    'native_launcher_return_home':(0x2380748,4),
    'native_launcher_shell_flag':(0x238074c,4),
    'native_launcher_home_flag':(0x2380750,4),
    'native_launcher_saved_rows':(0x2380754,10),
    'native_status_lighting':(0x2380760,12),
    'native_status_power_display':(0x2380774,20),
    'native_status_usb_panel_open':(0x238078a,2),
    'native_status_alt_display':(0x238078c,2),
    'native_launcher_program_active':(0x2380790,4),
    'native_launcher_course_slots':(0x2380794,16),
    'native_usb_DiskWindow':(0x23807a4,4),
    'native_launcher_app_ready':(0x23807a8,4),
    'native_launcher_wait_for_app':(0x23807ac,4),
    'native_launcher_image_source':(0x23807b0,4),
    'native_launcher_tip_images':(0x23807b4,68),
    'native_launcher_initial_scan':(0x23807f8,4),
    'native_launcher_tabs':(0x23807fc,12),
    'native_status_input':(0x2380808,8),
    'native_status_indicators':(0x2380814,8),
    'native_status_hit':(0x2380820,12),
    'native_start_input':(0x2380834,24),
    'native_launcher_file_entry':(0x238084c,4),
    'native_status_clock_armed':(0x2380850,4),
    'native_launcher_tip_input':(0x2380858,16),
    'native_usb_panel_timer_id':(0x2380868,4),
    'native_usb_panel_connected':(0x238086c,1),
    'native_usb_panel_restore_input':(0x2380870,4),
    'native_launcher_word_0874':(0x2380874,4),
    'native_launcher_word_0878':(0x2380878,4),
    'native_launcher_programs':(0x23808ac,80),
    'native_dictionary_cache_5':(0x23808fc,4088),
    'native_dictionary_popup_ram':(0x23818f4,20484),
    'native_dictionary_search_options':(0x23868f8,76),
    'native_dictionary_configuration_ram':(0x2386944,532),
    'native_dictionary_source_ram':(0x2386b58,540),
    'native_dictionary_view_ram':(0x2386d74,1580),
    'native_dictionary_line_ram':(0x2387418,120),
    'native_dictionary_rows_ram':(0x2387494,28),
    'native_dictionary_saved_records':(0x23874b0,1096),
    'native_dictionary_saved_level':(0x2387b1c,1),
    'native_dictionary_windows':(0x2387b20,12),
    'native_dictionary_search_enabled':(0x2387b34,4),
    'native_dictionary_field_7b38':(0x2387b38,1),
    'native_dictionary_catalog':(0x2387b3c,92),
    'native_dictionary_menu':(0x2387b98,80),
    'native_dictionary_header_names':(0x2387be8,48),
    'native_dictionary_names_ram':(0x2387c18,568),
    'native_dictionary_dialog_ram':(0x2387e50,12),
    'native_dictionary_results_ram':(0x2387e5c,20),
    'native_dictionary_pronunciation_ram':(0x2387e70,16),
    'native_dictionary_text_window_ram':(0x2387e80,48),
    'native_download_display':(0x2387eb0,68),
    'native_dictionary_cache_6':(0x2387ef4,4088),
    'native_dictionary_cache_8':(0x2388eec,4088),
    'native_dictionary_cache_0':(0x2389ee4,4088),
    'native_dictionary_history_handle':(0x238aedc,8),
    'native_dictionary_cache_2':(0x238aee4,4088),
    'native_dictionary_cache_7':(0x238bedc,4088),
    'native_dictionary_cache_4':(0x238ced4,4088),
    'native_dictionary_cache_3':(0x238decc,4088),
    'native_filedlg_windows':(0x238eec4,536),
    'native_boot_ram_options':(0x238f0dc,148),
    'native_power_wait_flags':(0x238f404,2),
    'native_dictionary_cache_1':(0x238f888,4088),
    'native_dictionary_cache_9':(0x2390880,4088),
    'native_boot_ram_storage':(0x2391878,128),
}
LEGACY=('native_gui_desktop_rect','native_gui_desktop_client','combo_edit_stderr',
        'combo_edit_saved_background','combo_edit_desktop_bottom')
LEGACY+=('native_gui_default_dc', 'native_gui_default_font_target', 'native_gui_menu_chain', 'native_gui_instant_paint', 'native_gui_queue_init_global', 'native_gui_desktop_queue_bytes', 'native_gui_notify_heap_bytes')
USB_VIEWS={'native_usb_ep_in_state': ('native_usb_device_ram', 50), 'native_usb_ep_out_state': ('native_usb_device_ram', 51), 'native_usb_bot_state': ('native_usb_device_ram', 54), 'native_usb_command_flags': ('native_usb_device_ram', 56), 'native_usb_configuration': ('native_usb_device_ram', 84), 'native_usb_interface': ('native_usb_device_ram', 105), 'native_usb_control_pointer': ('native_usb_device_ram', 108), 'native_usb_control_remaining': ('native_usb_device_ram', 114), 'native_usb_control_count': ('native_usb_device_ram', 116), 'native_usb_control_reply': ('native_usb_device_ram', 124), 'native_usb_cbw_bytes': ('native_usb_device_ram', 396), 'native_usb_cdb_bytes': ('native_usb_device_ram', 444), 'native_usb_host_transfer_bytes': ('native_usb_bot', 16), 'native_usb_direction_state': ('native_usb_bot', 32)}
LEGACY+=('native_gui_fb_read_width', 'native_gui_desk_input_device')
LEGACY+=('native_gui_text_front_pixels',)
LEGACY+=('native_gui_default_font', 'native_gui_font_default_sbc', 'native_gui_font_default_mbc', 'native_gui_paint_roots_a', 'native_gui_paint_roots_b')
LEGACY+=('native_gui_desk_bitmap_enabled',)
LEGACY+=('native_fs_cwd_slots', 'native_fs_initialized', 'native_fs_end_thresholds', 'native_usb_attach_timeout', 'native_usb_string_pointers', 'native_usb_volume_seen')

LEGACY+=('native_gui_desk_bitmap', 'native_gui_desk_first_bitmap', 'native_gui_desk_default_bitmap', 'native_gui_desk_bitmap_name')
def require(ok,why):
    if not ok:raise ValueError('fixed RAM: '+why)

def profile():
    return {name:dict(address=hex(a),bytes=n)for name,(a,n)in SLOTS.items()}

def _slot_bounds():
    # The prefix maximum also handles nested intervals or equal starts.
    starts,ends=[],[]
    for address,size in sorted(SLOTS.values()):
        starts.append(address)
        ends.append(max(address+size,ends[-1] if ends else 0))
    return starts,ends

def active(spec):
    if 'fixed_RAM_objects'not in spec:return False
    require(spec['fixed_RAM_objects']==profile(),'profile mismatch')
    starts,ends=_slot_bounds()
    for storage in ('bindings','imports'):
        for name,address in spec[storage].items():
            require(name not in LEGACY and name not in SLOTS,'duplicate assignment '+name)
            if address.startswith('0x'):
                value=int(address,16)
                pos=bisect_right(starts,value)
                require(not pos or ends[pos-1]<=value,'unnamed overlap '+name)
    return True

def alignment(name,size):
    # Byte transfers only. In particular, the first save begins at an odd
    # address and the two day bytes are not a halfword register.
    if name=='native_rtc_counter_shadow':
        require(size==4 and SLOTS[name]==(0x2268085,4),'RTC counter extent')
        return 1
    if name=='native_rtc_alarm_shadow':
        require(size==3 and SLOTS[name]==(0x226808e,3),'RTC alarm extent')
        return 1
    # This three-byte calibration array starts on a four-byte boundary.
    # Its fourth byte at 0x22f863f is not part of the object.
    if name=='native_settings_BrightnessCalibration':
        require(size==3,'brightness extent')
        return 4
    return min(size,4)

def layout(spec):
    if not active(spec):return ''
    rows=[]
    # LLD ends the RAM PT_LOAD at the last output section in script order.
    for k,(a,n) in sorted(SLOTS.items(),key=lambda pair:pair[1]):
        slot='.bss.'+k
        rows.append(f' {slot} {a:#x} (NOLOAD) : SUBALIGN({alignment(k,n)}) {{ KEEP(*({slot})) }}')
        rows.append(f' ASSERT(ADDR({slot}) == {a:#x} && SIZEOF({slot}) == {n} && {k} == {a:#x}, "wrong RAM slot {k}")')
    for key,(base,delta) in USB_VIEWS.items():
        rows.append(f' {key} = {base} + {delta:#x};')
        rows.append(f' ASSERT({key} == {SLOTS[base][0]+delta:#x}, "USB field address {key}")')
    return '\n'.join(rows)+'\n'

def _ram_segments(b):
    # ELF32 little endian. Check both ends of each object's interval.
    phoff,=struct.unpack_from('<I',b,28)
    entsize,count=struct.unpack_from('<HH',b,42)
    require(entsize==32 and 0<count<65535 and phoff>=52 and phoff+entsize*count<=len(b),'program headers')
    loads=[]
    for i in range(count):
        kind,offset,vma,lma,filesz,memsz,flags,alignment=struct.unpack_from('<8I',b,phoff+i*entsize)
        if kind!=1:continue
        require(filesz<=memsz and vma+memsz<=1<<32,'PT_LOAD extent')
        if memsz:loads.append((vma,vma+memsz,lma,filesz,flags))
    return loads

def _ram_coverage(loads,symbol,a,n):
    hits=[row for row in loads if row[0]<a+n and a<row[1]]
    require(len(hits)==1,'PT_LOAD coverage '+symbol)
    start,end,physical,file_bytes,flags=hits[0]
    require(start<=a and a+n<=end,'PT_LOAD truncation '+symbol)
    require(physical==start and file_bytes==0 and flags==6,'PT_LOAD zero-file RW RAM '+symbol)

@lru_cache(maxsize=4)
def _headers(raw):
    rows=tuple(struct.iter_unpack('<10I',raw))
    # For each allocated nonempty interval, a collision must be with
    # the largest prior end or with the first subsequent start. Sorting
    # by section index as a final tie break keeps duplicate ranges visible.
    occupied=sorted((r[3],r[3]+r[5],j) for j,r in enumerate(rows) if r[2]&2 and r[5])
    collisions=set()
    prior_end=0
    for pos,(lo,hi,j) in enumerate(occupied):
        if lo<prior_end or (pos+1<len(occupied) and occupied[pos+1][0]<hi):
            collisions.add(j)
        prior_end=max(prior_end,hi)
    return rows,frozenset(collisions)

@lru_cache(maxsize=256)
def _named_objects(raw,strings,watched):
    # Cache only decoded fields, never audit outcomes. The key includes the
    # exact symbol bytes, full string table and the names under review.
    result=[]
    for key,a,n,info,other,idx in struct.iter_unpack('<IIIBBH',raw):
        symbol=strings[key:strings.index(0,key)].decode()
        if symbol in watched:result.append((symbol,a,n,info,idx))
    return tuple(result)

def _objects(b,row,rows,watched):
    names=rows[row[6]]
    start,size=names[4:6]
    require(start+size<=len(b),'string table extent')
    strings=bytes(b[start:start+size])
    start,size=row[4:6]
    stop=start+size
    require(size%16==0 and stop<=len(b),'symbol table extent')
    for at in range(start,stop,4096):
        raw=bytes(b[at:min(at+4096,stop)])
        yield from _named_objects(raw,strings,watched)

def audit(spec,elf):
    if not active(spec):return {}
    b=Path(elf).read_bytes()
    require(b[:6]==b'\x7fELF\x01\x01','ELF32 required')
    loads=_ram_segments(b)
    off,=struct.unpack_from('<I',b,32)
    size,count,strings=struct.unpack_from('<HHH',b,46)
    require(size==40 and strings<count and off+count*size<=len(b),'section headers')
    rows,collisions=_headers(bytes(b[off:off+size*count]))
    def name(table,start):
        base=rows[table][4]
        return b[base+start:b.index(0,base+start,base+rows[table][5])].decode()
    records={}
    exposed=set()
    watched=frozenset(SLOTS).union(USB_VIEWS,LEGACY)
    for i,row in enumerate(rows):
        if row[1]!=2:continue
        require(row[9]==16,'symbol width')
        for symbol,a,n,info,idx in _objects(b,row,rows,watched):
            require(symbol not in LEGACY,'stale imported variable '+symbol)
            if symbol in USB_VIEWS:
                base,delta=USB_VIEWS[symbol]
                require(symbol not in exposed and a==SLOTS[base][0]+delta and n==0 and info==0x10,'USB field '+symbol)
                require(idx<count and name(strings,rows[idx][0])=='.bss.'+base,'USB field owner '+symbol)
                exposed.add(symbol)
            if symbol not in SLOTS:continue
            require(symbol not in records and info==0x11 and idx<count,'expected global object '+symbol)
            require((a,n)==SLOTS[symbol],'wrong object bounds '+symbol)
            owner=rows[idx]
            require(name(strings,owner[0])=='.bss.'+symbol,'section name')
            require(owner[1]==8 and owner[2]&7==3 and owner[3]==a and owner[5]==n,'non-writable, loaded or executable RAM')
            align=alignment(symbol,n)
            require(a%align==0 and owner[8]>=align and not (owner[8] & (owner[8]-1)) and a%owner[8]==0,'RAM alignment')
            require(idx not in collisions,'overlapping allocated section '+symbol)
            _ram_coverage(loads,symbol,a,n)
            records[symbol]=dict(address=hex(a),bytes=n)
    require(exposed==set(USB_VIEWS),'incomplete USB views')
    require(records==profile(),'incomplete fixed RAM symbols')
    return dict(objects=records,total_bytes=sum(n for a,n in SLOTS.values()),payload_bytes=0,
                scope='Fixed RAM only. Never clear these slots implicitly. Startup, desktop setup and focus events own their writes.')

def subsystem_aliases(layout):
    for name,address,target in [('native_cpu_lock_depth',0x2319e00,''),('native_ros_status',0x2319e01,''),
                                ('native_active_hwnd',0x22931dc,'native_gui_desk_active'),
                                ('native_hosted_root',0x22931e4,'native_gui_desk_host_root'),
                                ('native_fs_error',0x2308aa0,'native_fs_fat_errno'),
                                ('native_desktop_queue',0x2293138,'native_gui_desktop_queue'),
                                ('native_usb_busy',0x2308c08,'native_usb_device_ram + 0x8'),
                                ('native_usb_cbw_buffer',0x2308d8c,'native_usb_cbw_bytes'),
                                ('native_fs_ready',0x2391888,'native_boot_ram_storage + 0x10'),
                                ('native_status_hwnd',0x2380668,'native_gui_desk_excluded'),
                                ('native_home_hwnd',0x238066c,'native_gui_desk_excluded + 0x4'),
                                ('native_usb_connected',0x238086c,'native_usb_panel_connected'),
                                ('native_application_list',0x22a42a4,'native_launcher_list_handle'),
                                ('native_category',0x22a6dd4,'native_launcher_category'),
                                ('native_settings_list',0x22f8574,'native_settings_menu'),
                                ('native_application_count',0x23808f8,'native_launcher_programs + 0x4c'),
                                ('native_usb_ui',0x238f168,'native_boot_ram_options + 0x8c'),
                                ('native_current_tcb',0x2319df8,'native_ros_current_task'),
                                ('native_system_tick',0x2319e08,'native_ros_tick')]:
        label=f'{name} = {address:#x};'
        require(layout.count(label)==1,'legacy binding '+name)
        layout=layout.replace(label,(f'{name} = {target};' if target else ''))
    return layout
