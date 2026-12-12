"""Complete integer, soft arithmetic and FS-path oracle integration.

The caller owns the actual candidate image, relocated module and three guests.
Native-caller PC-transfer diagnostics and augmented compiler probes are not
ordinary full-image case batches and are deliberately excluded here.
"""
from pathlib import Path
from contextlib import nullcontext
from runtime_family_guest_scope import hardware_family_disposal_required
import collections,gzip,importlib,json

def record_envelope(row,family,exercise,index):
    """Keep raw component evidence; add a stable identifier when unnamed."""
    if 'function'not in row:raise ValueError('runtime record lacks its actual C subject')
    result={**row,'runtime_family':family,'exercise':exercise}
    if 'label'not in result:result['label']=family+':'+exercise+':'+str(index)
    return result

def exercise_families(guests,lookup,out,spec,only=None,preflight_only=False,family_guest_scope=None):
    functions={f['name']:f for f in spec['functions']}
    sources={Path(f['source']).name for f in spec['functions']}
    soft={'runtime_soft_arithmetic.c','runtime_soft_conversions.c','runtime_soft_comparisons.c',
          'runtime_soft_double_mul.c','runtime_soft_normalizer.c'}
    registry=[('GUI_frames',{'gui_frames.c','gui_gdi_outlines.c'},'test_runtime_gui_frames',None),
        ('CPU_architectural_leaves',{'usb_cpu_boundaries.c'},'test_runtime_usb_cpu',None),
        ('runtime_integer',{'runtime_integer.c'},'test_runtime_integer',None),
        ('runtime_soft_float',soft,'test_runtime_soft_float',None),
        ('runtime_soft_edges',soft,'test_runtime_soft_edges','test_runtime_soft_float'),
        ('FS_paths',{'fs_paths.c','fs_paths_init.c','runtime_memset.c'},'test_runtime_fs_paths',None),
        ('FS_names',{'fs_name_codec.c','fs_name_match.c'},'test_runtime_fs_names',None),
        ('FS_traversal',{'fs_directory_entries.c','fs_directory_cache.c','fs_directory_iteration.c','fs_fat_next.c'},'test_runtime_fs_traversal',None),
        ('FS_first',{'fs_component_names.c','fs_find_directory.c','fs_find_first.c','fs_match_component.c'},'test_runtime_fs_first',None),
        ('FS_attributes',{'fs_attributes.c'},'test_runtime_fs_attributes',None),
        ('FS_writeback',{'fs_cache_writeback.c'},'test_runtime_fs_writeback',None),
        ('FS_streams',{'fs_directory_create.c','fs_directory_lfn.c','fs_fat_mutation.c','fs_lfn_writer.c',
            'fs_stream_openclose.c','fs_stream_read.c','fs_stream_write.c'},'test_runtime_fs_streams',None),
        ('FS_directory_mutation',{'fs_directory_delete.c','fs_directory_mutation.c','fs_directory_mutation_api.c',
            'fs_directory_rename.c'},'test_runtime_fs_mutation',None),
        ('FS_read_queries',{'fs_position_read.c','fs_volume_queries.c'},'test_runtime_fs_read_queries',None),
        ('FS_volume',{'fs_volume_format.c','fs_volume_mount.c'},'test_runtime_fs_volume',None),
        ('USB_transport',{'usb_bot_transport.c','usb_bulk_endpoints.c','usb_class_requests.c',
            'usb_scsi_commands.c','usb_scsi_modes.c','usb_scsi_status.c'},'test_runtime_usb_transport',None),
        ('USB_control',{'usb_controller_lifecycle.c','usb_endpoint_configuration.c','usb_ep0.c','usb_standard_requests.c'},'test_runtime_usb_control',None),
        ('USB_task',{'usb_irq_frontend.c','usb_system_notifications.c','usb_task_lifecycle.c'},'test_runtime_usb_task',None),
        ('USB_CBI',{'usb_cbi_sense.c','usb_cbi_status.c'},'test_runtime_usb_cbi_cpu3',None),
        ('USB_GPIO',{'usb_gpio_status.c'},'test_runtime_usb_gpio_status',None),
        ('launcher_home',{'launcher_policy.c','launcher_downloads.c','launcher_home.c'},'test_runtime_launcher_home',None),
        ('system_settings',{'settings_config.c','settings_enabled_flags.c','settings_option_helpers.c','settings_options.c',
            'settings_persistence.c','settings_slider_control.c','settings_slider_object.c','system_settings_main.c'},
            'test_runtime_system_settings',None),
        ('resource_manager', {'resource_lists.c', 'resource_main.c', 'resource_selection.c', 'resource_windows.c', 'resource_directory_walk.c', 'resource_shared_state.c', 'resource_properties.c', 'resource_filecopy.c', 'resource_rename_window.c', 'resource_paste.c'}, 'test_runtime_resource_manager', None),
        ('launcher_flow', {'launcher_usb_panel.c', 'launcher_program_loader.c', 'launcher_flow_geometry.c', 'launcher_daily_tip.c'}, 'test_runtime_launcher_flow', None),
        ('time_settings', {'time_application.c', 'time_input.c', 'time_paint.c', 'time_windows.c', 'time_calendar.c', 'time_state.c'}, 'test_runtime_time_settings', None),
        ('RTC_driver',{'rtc_calendar.c','rtc_counters.c','rtc_datetime.c'},'test_runtime_rtc_driver',None),
        ('FileDialog',{'file_dialog_main.c','file_dialog_paths.c','file_dialog_pointer.c','file_dialog_scan.c','file_dialog_selection.c','file_dialog_windows.c'},'test_runtime_file_dialog',None),
        ('Alarm_service',{'alarm_calendar.c','alarm_file_service.c','alarm_select.c'},'test_runtime_alarm_service',None),
        ('runtime_format',{'runtime_format.c','runtime_format_float.c'},'test_runtime_format',None),
        ('runtime_console',{'runtime_console.c'},'test_runtime_console',None),
        ('runtime_console_startup',{'runtime_console_startup.c'},'test_runtime_console_bootstrap',None),
        ('runtime_initialized_data',{'runtime_initialized_data.c'},'test_runtime_initialized_data',None),
        ('Font_lifecycle26',{'gui_font_objects.c', 'gui_font_match.c', 'gui_font_numbers.c', 'gui_font_parse.c', 'gui_font_registry.c'},'test_runtime_font_lifecycle',None),
        ('DrawTextEx',{'gui_text_draw.c','gui_text_word_charset.c'},'test_runtime_draw_text',None),
        ('text_rendering',{'gui_text_core.c','gui_text_charset.c','gui_text_raw_font.c'},'test_runtime_text_rendering',None),
        ('Font_cached_DC',{'gui_text_core.c'},'test_runtime_font_cache_dc',None),
        ('GAL_transfers19',{'gui_fb2_remaining.c','gui_gal_transfer.c'},'test_runtime_gal_remaining',None)]
    registry.append(('system_font_metrics2',{'gui_system_font_metrics.c'},'test_runtime_system_font_metrics',None))
    registry.append(('GUI_lifecycle58',{'gui_lifecycle.c','gui_lifecycle_registries.c','gui_lifecycle_colors.c','gui_lifecycle_desktop.c','gui_lifecycle_input.c','gui_lifecycle_vbf.c','gui_lifecycle_classes.c'},'test_runtime_gui_lifecycle',None))
    registry.append(('GUI_event28',{'gui_event_queue.c','gui_event_input.c','gui_event_hardware.c'},'test_runtime_gui_event',None))
    registry.append(('GUI_progressbar4',{'gui_progressbar.c','runtime_quotrem_pair.c'},'test_runtime_gui_progressbar',None))
    registry.append(('Time_stock_GC',{'time_application.c','time_input.c','time_paint.c','time_windows.c','time_calendar.c','time_state.c'},'test_runtime_time_stock_gc',None))
    registry.append(('Bitmap_expansion8',{'gui_bitmap_expand.c','gui_bitmap_compile.c'},'test_runtime_bitmap_expand',None))
    registry.append(('GUI_widgets53',{'gui_icon_draw.c', 'gui_focus_rect.c', 'gui_toolbar_proc.c', 'gui_treeview_paint.c', 'gui_treeview_proc.c', 'gui_treeview_ordinals.c', 'gui_treeview_items.c', 'gui_bitmap_part.c', 'gui_toolbar_items.c', 'gui_control_text_helpers.c', 'gui_gal_properties.c', 'gui_toolbar_paint.c', 'gui_bitmap_memory.c'},'test_runtime_gui_widgets',None))
    registry.append(('GUI_caret_gdi10',{'gui_caret_lifecycle.c','gui_caret_visual.c','gui_saved_box.c','gui_screen_save.c'},'test_runtime_gui_caret_gdi',None))
    registry.append(('GIF_control8',{'gui_gif_stream.c','gui_gif_lzw.c','gui_gif_image.c','gui_gif_paint.c','gui_gif_control.c'},'test_runtime_gif_control',None))
    registry.append(('Menu_support4',{'gui_system_tabbed_text.c','gui_screen_restore.c'},'test_runtime_menu_support4',None))
    registry.append(('GUI_public_images2',{'gui_image_area.c'},'test_runtime_public_images',None))
    registry.append(("FS_DMA_copy",{"fs_dma_copy.c"},"test_runtime_fs_dma_copy",None))
    registry.append(("GUI_system_actions6",{"gui_system_screen_stack.c","gui_message_poll.c"},"test_runtime_gui_system_actions",None))
    registry.append(("GUI_connection18",{"gui_connection.c","launcher_resource_access.c"},"test_runtime_gui_connection",None))
    registry.append(("GUI_RawEvent1",{"gui_raw_event.c"},"test_runtime_gui_raw_event",None))
    registry.append(('Input_calibration_math2',{'input_calibration_math.c','runtime_double_absolute.c'},'test_runtime_calibration_math',None))
    registry.append(('Input_calibration_pixels5',{'input_calibration_pixels.c'},'test_runtime_calibration_pixels',None))
    groups={};prepared=[]
    for label,required,module_name,selector_name in registry:
        trigger=required-{'runtime_memset.c'}if label=='FS_paths'else required
        if not sources&trigger:continue
        if not required<=sources:raise ValueError('partially integrated runtime family: '+label)
        module=importlib.import_module(module_name)
        subjects=set(importlib.import_module(selector_name).FAMILY_FUNCTIONS if selector_name else module.FAMILY_FUNCTIONS)
        if not subjects<=functions.keys():raise ValueError('missing runtime C providers: '+label)
        if not set(getattr(module,'REQUIRED_C_PROVIDERS',()))<=functions.keys():raise ValueError('missing runtime C dependency providers: '+label)
        if only and not subjects&only:continue
        helper_names=set(getattr(module,'REQUIRED_ORDINARY_C_HELPERS',()))
        if helper_names:
            from typed_C_support import ordinary_C_support
            if not helper_names<=ordinary_C_support(spec).keys():raise ValueError('missing real ordinary C helper for runtime family: '+label)
        for name in module.VOID_CONTRACTS:
            if functions[name].get('return')!='void':raise ValueError('runtime void contract differs from profile: '+name)
        for entry in ('exercise',*module.EXTRA_EXERCISES):
            if not callable(getattr(module,entry,None))or entry not in module.EXPECTED_COUNTS:
                raise ValueError('missing runtime exercise/count contract: '+label+':'+entry)
        if getattr(module,'REQUIRED_FRESH_HARDWARE_GUESTS',False)and not hardware_family_disposal_required(module):
            raise ValueError('fresh hardware family must require disposal: '+label)
        prepared.append((label,module_name,module,subjects))
    if preflight_only:
        return {label:{'module':module_name,'subjects':sorted(subjects),'void_contracts':list(module.VOID_CONTRACTS)}
            for label,module_name,module,subjects in prepared}
    for label,module_name,module,subjects in prepared:
        counts=collections.Counter();cases=[];differences=[];details={}
        fresh=getattr(module,'REQUIRED_FRESH_HARDWARE_GUESTS',False)
        if fresh and family_guest_scope is None:raise ValueError('caller must provide dedicated hardware guest scope: '+label)
        scope=family_guest_scope(label,module)if fresh else nullcontext(guests)
        with scope as active_guests:
            for entry in ('exercise',*module.EXTRA_EXERCISES):
                folder=Path(out)/module_name/entry;folder.mkdir(parents=True,exist_ok=True)
                result=getattr(module,entry)(active_guests,lookup,folder);expected=module.EXPECTED_COUNTS[entry]
                assert result['case_count']==len(result['cases'])==expected['cases'],(label,entry,'records')
                assert result['function_calls']==sum(result['per_function'].values())==expected['function_calls'],(label,entry,'calls')
                intentional=result.get('intentional_differences',[])
                assert len(intentional)==expected.get('intentional_differences',0),(label,entry,'corrections')
                assert result.get('result')in(None,'PASS'),(label,entry,result.get('result'))
                counts.update(result['per_function']);cases.extend(record_envelope(row,label,entry,index)for index,row in enumerate(result['cases']))
                differences.extend(intentional)
                with gzip.open(folder/'cases.json.gz','wt',encoding='utf-8')as stream:json.dump(result['cases'],stream)
                detail={k:v for k,v in result.items()if k not in('cases','per_function')}
                (folder/'exercise-validation.json').write_text(json.dumps(detail,indent=2)+'\n',encoding='utf-8')
                details[entry]={k:v for k,v in detail.items()if k!='intentional_differences'}
                print(f'{label} {entry}: {len(result["cases"])} records / {result["function_calls"]} subject calls passed',flush=True)
        assert set(counts)<=functions.keys(),(label,'non-provider test target counted')
        required_subjects=set(getattr(module,'REQUIRED_SUBJECT_COVERAGE',()))
        assert required_subjects<=subjects,(label,'required subject outside the declared family')
        missing=sorted(required_subjects-{name for name,count in counts.items()if count>0})
        if missing:
            failure={'result':'FAIL_INCOMPLETE_FAMILY_SUBJECT_COVERAGE','family':label,'missing_positive_subjects':missing,
                'per_function':dict(counts),'case_records':len(cases),'full_validation_passed':False}
            (Path(out)/module_name/'incomplete-subject-coverage-validation.json').write_text(json.dumps(failure,indent=2)+'\n',encoding='utf-8')
            raise AssertionError(label+' lacks direct subject coverage: '+repr(missing))
        groups[label]={'per_function':dict(counts),'cases':cases,'case_count':len(cases),
            'function_calls':sum(counts.values()),'intentional_differences':differences,
            'scope':{'exercises':details,'complete_family_selection':True,'physical_device':False,'NAND_opened':False,
                'native_PC_transfer_diagnostics_and_augmented_modules_excluded':True}}
    return groups
