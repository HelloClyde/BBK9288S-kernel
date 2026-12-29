"""Closed storage and USB ranges from the pinned stock image.
Bounds and incoming references are fixed, independent of the chosen link layout.
"""
SEGMENTS=(
    (414, 416),
    (417, 421),
    (423, 424),
    (439, 446),
)
REGIONS=(
    (0x2082762, 0x2082f9c, 14, 10, 'b09f10ffa95becb68c4bc5de0db7900015689ae230c508443bc3727a13c48b52', ('native_fs_Nand1WaitReady', 'native_fs_Nand1ReadStatus', 'native_fs_Nand1Noop0', 'native_fs_Nand1Noop1', 'native_fs_Nand1CheckBlank', 'native_fs_Nand1CheckBad', 'native_fs_Nand1EraseBlock', 'native_fs_Nand1ReadData', 'native_fs_Nand1ProgramData', 'native_fs_Nand1ReadSpare', 'native_fs_Nand1ProgramSpare', 'native_fs_Nand1CopyBack', 'native_fs_uppercase_oem')),
    (0x2083086, 0x20832bc, 4, 8, '785ffc131884f81235b6715ca1f64b13ca007967601c6546962bf48e00dd1dd0', ('native_fs_name_ascii_equal', 'native_fs_read_clock_record', 'native_fs_TransformEcc', 'native_fs_CorrectEcc256', 'native_fs_CheckBlockParity')),
    (0x2083518, 0x2083956, 8, 7, '35134ab70642a1ce012ad067c38e1911ee47b978c19176237d74477a97ce2f1d', ('native_usb_attach_line', 'native_usb_disconnect_line', 'native_usb_bus_events', 'native_usb_decode_irq_flags', 'native_usb_init', 'native_usb_soc_init', 'native_usb_soc_hook')),
    (0x20857ec, 0x2085c5a, 7, 8, 'b01fdc7c4e76c772fc507ec41715210dcf9b1ac26f25e224a3a1560f7f57ba99', ('native_usb_decode_cbw', 'native_usb_prepare_csw', 'native_usb_bot_init', 'native_usb_setup_dma', 'native_usb_stop_dma')),
)
ENTRIES=(
    (0x2082762, 'native_fs_Nand1CountZeroBits'),
    (0x2082780, 'native_fs_Nand1WaitReady'),
    (0x20827a4, 'native_fs_Nand1ReadStatus'),
    (0x20827d0, 'native_fs_Nand1Noop0'),
    (0x20827d4, 'native_fs_Nand1Noop1'),
    (0x20827d8, 'native_fs_Nand1CheckBlank'),
    (0x2082882, 'native_fs_Nand1CheckBad'),
    (0x2082962, 'native_fs_Nand1EraseBlock'),
    (0x2082a28, 'native_fs_Nand1ReadData'),
    (0x2082b52, 'native_fs_Nand1ProgramData'),
    (0x2082cf4, 'native_fs_Nand1ReadSpare'),
    (0x2082d78, 'native_fs_Nand1ProgramSpare'),
    (0x2082e60, 'native_fs_Nand1CopyBack'),
    (0x2082f64, 'native_fs_uppercase_oem'),
    (0x2083086, 'native_fs_name_ascii_equal'),
    (0x20830b4, 'native_fs_dma_copy'),
    (0x2083264, 'native_fs_read_clock_record'),
    (0x20832b4, 'native_usb_ReadVolumeSeen'),
    (0x2083518, 'native_usb_attach_line'),
    (0x208359c, 'native_usb_disconnect_line'),
    (0x20835fa, 'native_usb_bus_events'),
    (0x2083622, 'native_usb_decode_irq_flags'),
    (0x2083774, 'native_usb_decode_endpoint_flags'),
    (0x20838be, 'native_usb_init'),
    (0x20838e6, 'native_usb_soc_init'),
    (0x2083954, 'native_usb_soc_hook'),
    (0x20857ec, 'native_usb_decode_cbw'),
    (0x20858d0, 'native_usb_prepare_csw'),
    (0x2085992, 'native_usb_bot_init'),
    (0x2085a68, 'native_usb_setup_dma'),
    (0x2085be0, 'native_usb_stop_dma'),
    (0x2085bee, 'native_usb_commit_write'),
    (0x2085c30, 'native_usb_cbi_step'),
)
ORIGINAL_INCOMING=(
    (0x20085a0, 0x20838be, 'relative_transfer', 6),
    (0x2042946, 0x20838be, 'relative_transfer', 6),
    (0x2080660, 0x20827d0, 'code_address_constructor', 6),
    (0x208066c, 0x20827d4, 'code_address_constructor', 6),
    (0x2080678, 0x2082882, 'code_address_constructor', 6),
    (0x2080684, 0x2082962, 'code_address_constructor', 6),
    (0x2080690, 0x2082a28, 'code_address_constructor', 6),
    (0x208069c, 0x2082b52, 'code_address_constructor', 6),
    (0x20806a8, 0x2082cf4, 'code_address_constructor', 6),
    (0x20806b4, 0x2082d78, 'code_address_constructor', 6),
    (0x20806c0, 0x20827d8, 'code_address_constructor', 6),
    (0x20806d2, 0x2082e60, 'code_address_constructor', 6),
    (0x2083350, 0x2083518, 'relative_transfer', 6),
    (0x20833b0, 0x20835fa, 'relative_transfer', 6),
    (0x20833c2, 0x2083622, 'relative_transfer', 6),
    (0x20833ec, 0x208359c, 'relative_transfer', 6),
    (0x208395e, 0x2085bee, 'relative_transfer', 6),
    (0x2083f82, 0x2085992, 'relative_transfer', 6),
    (0x208429a, 0x2085992, 'relative_transfer', 6),
    (0x20843ee, 0x208359c, 'relative_transfer', 6),
    (0x20844c0, 0x2085c30, 'relative_transfer', 6),
    (0x2084aea, 0x2085bee, 'relative_transfer', 6),
    (0x2085574, 0x20857ec, 'relative_transfer', 6),
    (0x208567a, 0x2085a68, 'relative_transfer', 6),
    (0x208579c, 0x20858d0, 'relative_transfer', 6),
    (0x2086ba8, 0x2085992, 'relative_transfer', 6),
    (0x2086bc0, 0x2085be0, 'relative_transfer', 6),
    (0x208783e, 0x2085992, 'relative_transfer', 6),
    (0x2087856, 0x2085be0, 'relative_transfer', 6),
    (0x208c8fc, 0x20830b4, 'relative_transfer', 6),
    (0x208ca98, 0x20830b4, 'relative_transfer', 6),
    (0x208cace, 0x20830b4, 'relative_transfer', 6),
    (0x208cb3c, 0x20830b4, 'relative_transfer', 6),
    (0x208cc12, 0x20830b4, 'relative_transfer', 6),
    (0x208cd54, 0x20830b4, 'relative_transfer', 6),
    (0x208cdc6, 0x20830b4, 'relative_transfer', 6),
    (0x208ce70, 0x20830b4, 'relative_transfer', 6),
)
OPCODE_PAIRS=(
    (0x2068f64, 0x2082ef4),
    (0x2068f8c, 0x2082ef4),
    (0x2068fb4, 0x2082ef4),
)
PREVIOUS_PLAN='81935e85c8a56da11222b99cf81a4990a91788f79f80d7750d064a4d9c8cb82c'
REDUCED_PLAN='ded948e0653bf2259303db196a1e3d301eafb058041a292b6e9c41dad3d62b57'

# Two additional calls originate in the previously replaced FS cache region.
CACHE_CALLS=(
    (0x207d9b0,0x2083264,'native_fs_stat_file','native_fs_read_clock_record'),
    (0x207dd90,0x20830b4,'native_fs_abs_read','native_fs_dma_copy'),
)

# Four sites are now part of two C request handlers. Check both original
# transfers and the code emitted for the shared C helper in usb_request_placement.
REQUEST_CALLS=tuple(row for row in ORIGINAL_INCOMING if 0x2085c5a<=row[0]<0x2087ba6)
INCOMING=tuple(row for row in ORIGINAL_INCOMING if row not in REQUEST_CALLS)
assert len(ORIGINAL_INCOMING)==37 and len(INCOMING)==33
assert REQUEST_CALLS==tuple((p,t,'relative_transfer',6)for p,t in (
    (0x2086ba8,0x2085992),(0x2086bc0,0x2085be0),(0x208783e,0x2085992),(0x2087856,0x2085be0)))
