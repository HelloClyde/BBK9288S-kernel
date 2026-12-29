# Generated exact original-address/type/data metadata, no executable payload.
EXPECT_FUNCTIONS=[{'name': 'native_fs_TransformEcc', 'start': '0x20802d2', 'end': '0x208038e', 'source': 'fs_ecc_parity.c', 'private_ABI': 'unsigned(unsigned)', 'original_instructions': 90, 'family': 'ECC4', 'original_bytes': 188, 'original_range_sha256': '1c2c516dae49e8275d76145406eedbf1bac1f121b237c98c516927150866ae32', 'already_in_C1649': True}, {'name': 'native_fs_CorrectEcc256', 'start': '0x208038e', 'end': '0x20803f6', 'source': 'fs_ecc_parity.c', 'private_ABI': 'int(unsigned char*,unsigned,unsigned)', 'original_instructions': 47, 'family': 'ECC4', 'original_bytes': 104, 'original_range_sha256': 'b7c157ec46e2706d9335fbde49c5e39e2c3124eeb8a1a5fa68127c1e87990718', 'already_in_C1649': True}, {'name': 'native_fs_InitializePhysicalMedia', 'start': '0x20803f6', 'end': '0x2080820', 'source': 'fs_physical_init.c', 'private_ABI': 'int(void)', 'original_instructions': 294, 'family': 'InitMap2', 'original_bytes': 1066, 'original_range_sha256': '448ae46c05071d48343f51b5a5a5287e8114d8fbd8c7a75c09684688eecc222e', 'already_in_C1649': False}, {'name': 'native_fs_CheckBlockParity', 'start': '0x2080820', 'end': '0x2080842', 'source': 'fs_ecc_parity.c', 'private_ABI': 'int(unsigned)', 'original_instructions': 16, 'family': 'ECC4', 'original_bytes': 34, 'original_range_sha256': '9a92361d3281441da84b0e945aadd40676a494b37b3a18f5f144019d040c16e1', 'already_in_C1649': True}, {'name': 'native_fs_ScanPhysicalMap', 'start': '0x2080842', 'end': '0x2080b8e', 'source': 'fs_physical_map_scan.c', 'private_ABI': 'int(void)', 'original_instructions': 283, 'family': 'InitMap2', 'original_bytes': 844, 'original_range_sha256': '21b23f7802ab5af28867c89eeecb22ccc8c9eb4e8009e5433174046d64c0dfce', 'already_in_C1649': False}, {'name': 'native_fs_EncodeBlockParity', 'start': '0x2080b8e', 'end': '0x2080bca', 'source': 'fs_ecc_parity.c', 'private_ABI': 'unsigned(unsigned)', 'original_instructions': 26, 'family': 'ECC4', 'original_bytes': 60, 'original_range_sha256': 'eb50ee18144927578cc17ecccffd3d2a4fa76ecc85f216cfb4ecea4870c76db9', 'already_in_C1649': True}, {'name': 'native_fs_FindFreePhysicalBlock', 'start': '0x2080bca', 'end': '0x2080d3a', 'source': 'fs_physical_allocator.c', 'private_ABI': 'unsigned(unsigned)', 'original_instructions': 103, 'family': 'Write3', 'original_bytes': 368, 'original_range_sha256': '065f8c1bfdb2ebb9ed7b5143190fa15ba9e17659131817c1b5669cc2998176bb', 'already_in_C1649': False}, {'name': 'native_fs_ReadPhysicalSector', 'start': '0x2080ec2', 'end': '0x2081004', 'source': 'fs_physical_sector_read.c', 'private_ABI': 'int(unsigned,unsigned)', 'original_instructions': 132, 'family': 'Read7', 'original_bytes': 322, 'original_range_sha256': 'f462c69222c7944ec315cf4646cf8d43ea34367c8cba597c910513a0c622f74c', 'already_in_C1649': False}, {'name': 'native_fs_MarkRejectedPhysicalBlock', 'start': '0x2081004', 'end': '0x208105a', 'source': 'fs_physical_allocator.c', 'private_ABI': 'int(unsigned)', 'original_instructions': 34, 'family': 'Write3', 'original_bytes': 86, 'original_range_sha256': 'c5f9800e18298d8f556e0d85c7f03b45843d96cf5d44bc504a6eacd90886aba6', 'already_in_C1649': False}, {'name': 'native_fs_WritePhysicalRange', 'start': '0x208105a', 'end': '0x2081da0', 'source': 'fs_physical_write.c', 'private_ABI': 'int(unsigned,unsigned,unsigned)', 'original_instructions': 1164, 'family': 'Write3', 'original_bytes': 3398, 'original_range_sha256': '4184c6ec126188143e87db57eafff7b8ab518729d5044da4b971256dd13d839f', 'already_in_C1649': False}, {'name': 'native_fs_Nand0WaitReady', 'start': '0x20820c0', 'end': '0x20820e4', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned)', 'original_instructions': 15, 'family': 'Read7', 'original_bytes': 36, 'original_range_sha256': 'c59b02cf7be6e45f59e04eda418583112226012305478a0f9c50e87eb0181ebe', 'already_in_C1649': False}, {'name': 'native_fs_Nand0ReadStatus', 'start': '0x20820e4', 'end': '0x2082110', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand0ReadStatus(unsigned char *);', 'original_instructions': 15, 'family': 'Protocol18', 'original_bytes': 44, 'original_range_sha256': '2a49dba4b676847f425763d55dccd0c4a89443a1f78949b018b6af5500319414', 'already_in_C1649': False}, {'name': 'native_fs_Nand0Noop0', 'start': '0x2082110', 'end': '0x2082114', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand0Noop0(void);', 'original_instructions': 2, 'family': 'Protocol18', 'original_bytes': 4, 'original_range_sha256': '084a926987cd1f29f4b0659a11fddbff7d136595373e2de9216692a6de559f17', 'already_in_C1649': False}, {'name': 'native_fs_Nand0Noop1', 'start': '0x2082114', 'end': '0x2082118', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand0Noop1(void);', 'original_instructions': 2, 'family': 'Protocol18', 'original_bytes': 4, 'original_range_sha256': '5feb92f9fc8920c323f9626943f6759b413bb0bd1772df840c47ff1b749f9b14', 'already_in_C1649': False}, {'name': 'native_fs_Nand0CheckBlank', 'start': '0x2082118', 'end': '0x2082142', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand0CheckBlank(unsigned);', 'original_instructions': 18, 'family': 'Protocol18', 'original_bytes': 42, 'original_range_sha256': '97d5067b8a76535cf2079ffeaf7e005e8e64bddc9ad25418ace67c1cd4732c33', 'already_in_C1649': False}, {'name': 'native_fs_Nand0CheckBad', 'start': '0x2082142', 'end': '0x208217a', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand0CheckBad(unsigned);', 'original_instructions': 22, 'family': 'Protocol18', 'original_bytes': 56, 'original_range_sha256': '9a4bb539eb98ec24f51a314b1f46fca8afc68d42e401c50ebc371a021b74ac23', 'already_in_C1649': False}, {'name': 'native_fs_Nand0EraseBlock', 'start': '0x208217a', 'end': '0x208224a', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand0EraseBlock(unsigned);', 'original_instructions': 74, 'family': 'Protocol18', 'original_bytes': 208, 'original_range_sha256': '64a8309e7fbfd9d5e6b871b3637864ceebd78ea80a1406bfdea8bff69594cd6b', 'already_in_C1649': False}, {'name': 'native_fs_Nand0ReadData', 'start': '0x208224a', 'end': '0x208235a', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned,unsigned char*)', 'original_instructions': 102, 'family': 'Read7', 'original_bytes': 272, 'original_range_sha256': '4c7e68c2aab93584056d73062bcc2c703279e1ba018e344de44776104760bba7', 'already_in_C1649': False}, {'name': 'native_fs_Nand0ProgramData', 'start': '0x208235a', 'end': '0x20824ee', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand0ProgramData(unsigned,const unsigned char *);', 'original_instructions': 146, 'family': 'Protocol18', 'original_bytes': 404, 'original_range_sha256': '1e1aa1bf46f4c4d85fe962622685e63c778e68737e64b96d4242e289540280d3', 'already_in_C1649': False}, {'name': 'native_fs_Nand0ReadSpare', 'start': '0x20824ee', 'end': '0x208255a', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned,unsigned char*)', 'original_instructions': 40, 'family': 'Read7', 'original_bytes': 108, 'original_range_sha256': 'e7fd5168b1eef782b9e77332131d487fe4aa57f550e9924c10a1c17adad4e3f4', 'already_in_C1649': False}, {'name': 'native_fs_Nand0ProgramSpare', 'start': '0x208255a', 'end': '0x2082638', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand0ProgramSpare(unsigned,const unsigned char *);', 'original_instructions': 79, 'family': 'Protocol18', 'original_bytes': 222, 'original_range_sha256': 'e4d363f0949944ce620685aa009c9ffed49560f54e6b36d692661e398a283b9e', 'already_in_C1649': False}, {'name': 'native_fs_Nand0CopyBack', 'start': '0x2082638', 'end': '0x2082762', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand0CopyBack(unsigned,unsigned,unsigned);', 'original_instructions': 110, 'family': 'Protocol18', 'original_bytes': 298, 'original_range_sha256': '4a4aebd9c738f66febe5ae13c984489ec0b0cb2d7d76ae9e61726c7eab2be8cf', 'already_in_C1649': False}, {'name': 'native_fs_Nand1WaitReady', 'start': '0x2082780', 'end': '0x20827a4', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned)', 'original_instructions': 15, 'family': 'Read7', 'original_bytes': 36, 'original_range_sha256': 'c59b02cf7be6e45f59e04eda418583112226012305478a0f9c50e87eb0181ebe', 'already_in_C1649': False}, {'name': 'native_fs_Nand1ReadStatus', 'start': '0x20827a4', 'end': '0x20827d0', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand1ReadStatus(unsigned char *);', 'original_instructions': 15, 'family': 'Protocol18', 'original_bytes': 44, 'original_range_sha256': '2a49dba4b676847f425763d55dccd0c4a89443a1f78949b018b6af5500319414', 'already_in_C1649': False}, {'name': 'native_fs_Nand1Noop0', 'start': '0x20827d0', 'end': '0x20827d4', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand1Noop0(void);', 'original_instructions': 2, 'family': 'Protocol18', 'original_bytes': 4, 'original_range_sha256': '084a926987cd1f29f4b0659a11fddbff7d136595373e2de9216692a6de559f17', 'already_in_C1649': False}, {'name': 'native_fs_Nand1Noop1', 'start': '0x20827d4', 'end': '0x20827d8', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand1Noop1(void);', 'original_instructions': 2, 'family': 'Protocol18', 'original_bytes': 4, 'original_range_sha256': '5feb92f9fc8920c323f9626943f6759b413bb0bd1772df840c47ff1b749f9b14', 'already_in_C1649': False}, {'name': 'native_fs_Nand1CheckBlank', 'start': '0x20827d8', 'end': '0x2082882', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand1CheckBlank(unsigned);', 'original_instructions': 64, 'family': 'Protocol18', 'original_bytes': 170, 'original_range_sha256': '15ae365ad110e8a51688e58b3086c3709c983c36fb02af2ef44d0ecf28cde7ea', 'already_in_C1649': False}, {'name': 'native_fs_Nand1CheckBad', 'start': '0x2082882', 'end': '0x2082962', 'source': 'fs_nand_checks.c', 'private_ABI': 'int native_fs_Nand1CheckBad(unsigned);', 'original_instructions': 86, 'family': 'Protocol18', 'original_bytes': 224, 'original_range_sha256': 'faa171faa17fd41928514332560e664001b291e08c7ac2e4cb4f09ba32c936eb', 'already_in_C1649': False}, {'name': 'native_fs_Nand1EraseBlock', 'start': '0x2082962', 'end': '0x2082a28', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand1EraseBlock(unsigned);', 'original_instructions': 71, 'family': 'Protocol18', 'original_bytes': 198, 'original_range_sha256': 'bd3bd842cf083484a0338b805510125d93531efa70465c0b5c82deb414c91912', 'already_in_C1649': False}, {'name': 'native_fs_Nand1ReadData', 'start': '0x2082a28', 'end': '0x2082b52', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned,unsigned char*)', 'original_instructions': 114, 'family': 'Read7', 'original_bytes': 298, 'original_range_sha256': '75e3bbb27bf3479be9115c2459000c87a00cbe87eff70367f6e4cd3cc68b9f09', 'already_in_C1649': False}, {'name': 'native_fs_Nand1ProgramData', 'start': '0x2082b52', 'end': '0x2082cf4', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand1ProgramData(unsigned,const unsigned char *);', 'original_instructions': 153, 'family': 'Protocol18', 'original_bytes': 418, 'original_range_sha256': '0e10b89a7aab415f12aeb8946495100d6944f14252e8cab8cba00fb51d76ca32', 'already_in_C1649': False}, {'name': 'native_fs_Nand1ReadSpare', 'start': '0x2082cf4', 'end': '0x2082d78', 'source': 'fs_nand_read.c', 'private_ABI': 'int(unsigned,unsigned char*)', 'original_instructions': 52, 'family': 'Read7', 'original_bytes': 132, 'original_range_sha256': '5de9a325062b900f23896939fcedddcb1020fa2102a64818933af9696fadb0ba', 'already_in_C1649': False}, {'name': 'native_fs_Nand1ProgramSpare', 'start': '0x2082d78', 'end': '0x2082e60', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand1ProgramSpare(unsigned,const unsigned char *);', 'original_instructions': 85, 'family': 'Protocol18', 'original_bytes': 232, 'original_range_sha256': '7639a69fa15f844d17e2ce443a8630213bf673a7399bf4253dcecd075aad181b', 'already_in_C1649': False}, {'name': 'native_fs_Nand1CopyBack', 'start': '0x2082e60', 'end': '0x2082f64', 'source': 'fs_nand_write.c', 'private_ABI': 'int native_fs_Nand1CopyBack(unsigned,unsigned,unsigned);', 'original_instructions': 100, 'family': 'Protocol18', 'original_bytes': 260, 'original_range_sha256': '9c3f5787c75ecb2d6cef59ca6660a1abc59835d3c6c366d8678c02853b080206', 'already_in_C1649': False}]
EXPECT_SLOTS=[{'family': 0, 'field': 'noop0', 'address': '0x2308b90', 'original_target': '0x2082110', 'original_producer': '0x20805cc', 'original_store': '0x20805d2', 'provider': 'native_fs_Nand0Noop0', 'signature': 'int(*)(void)', 'copyback_conditional': False}, {'family': 0, 'field': 'noop1', 'address': '0x2308b94', 'original_target': '0x2082114', 'original_producer': '0x20805d8', 'original_store': '0x20805de', 'provider': 'native_fs_Nand0Noop1', 'signature': 'int(*)(void)', 'copyback_conditional': False}, {'family': 0, 'field': 'check_bad', 'address': '0x2308b98', 'original_target': '0x2082142', 'original_producer': '0x20805e4', 'original_store': '0x20805ea', 'provider': 'native_fs_Nand0CheckBad', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 0, 'field': 'check_blank', 'address': '0x2308b9c', 'original_target': '0x2082118', 'original_producer': '0x208062c', 'original_store': '0x2080632', 'provider': 'native_fs_Nand0CheckBlank', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 0, 'field': 'erase_block', 'address': '0x2308ba0', 'original_target': '0x208217a', 'original_producer': '0x20805f0', 'original_store': '0x20805f6', 'provider': 'native_fs_Nand0EraseBlock', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 0, 'field': 'read_data', 'address': '0x2308ba4', 'original_target': '0x208224a', 'original_producer': '0x20805fc', 'original_store': '0x2080602', 'provider': 'native_fs_Nand0ReadData', 'signature': 'int(*)(unsigned,unsigned char*)', 'copyback_conditional': False}, {'family': 0, 'field': 'program_data', 'address': '0x2308ba8', 'original_target': '0x208235a', 'original_producer': '0x2080608', 'original_store': '0x208060e', 'provider': 'native_fs_Nand0ProgramData', 'signature': 'int(*)(unsigned,const unsigned char*)', 'copyback_conditional': False}, {'family': 0, 'field': 'read_spare', 'address': '0x2308bac', 'original_target': '0x20824ee', 'original_producer': '0x2080614', 'original_store': '0x208061a', 'provider': 'native_fs_Nand0ReadSpare', 'signature': 'int(*)(unsigned,unsigned char*)', 'copyback_conditional': False}, {'family': 0, 'field': 'program_spare', 'address': '0x2308bb0', 'original_target': '0x208255a', 'original_producer': '0x2080620', 'original_store': '0x2080626', 'provider': 'native_fs_Nand0ProgramSpare', 'signature': 'int(*)(unsigned,const unsigned char*)', 'copyback_conditional': False}, {'family': 0, 'field': 'copy_back', 'address': '0x2308bb4', 'original_target': '0x2082638', 'original_producer': '0x208063e', 'original_store': '0x2080644', 'provider': 'native_fs_Nand0CopyBack', 'signature': 'int(*)(unsigned,unsigned,unsigned)', 'copyback_conditional': True}, {'family': 1, 'field': 'noop0', 'address': '0x2308b90', 'original_target': '0x20827d0', 'original_producer': '0x2080660', 'original_store': '0x2080666', 'provider': 'native_fs_Nand1Noop0', 'signature': 'int(*)(void)', 'copyback_conditional': False}, {'family': 1, 'field': 'noop1', 'address': '0x2308b94', 'original_target': '0x20827d4', 'original_producer': '0x208066c', 'original_store': '0x2080672', 'provider': 'native_fs_Nand1Noop1', 'signature': 'int(*)(void)', 'copyback_conditional': False}, {'family': 1, 'field': 'check_bad', 'address': '0x2308b98', 'original_target': '0x2082882', 'original_producer': '0x2080678', 'original_store': '0x208067e', 'provider': 'native_fs_Nand1CheckBad', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 1, 'field': 'check_blank', 'address': '0x2308b9c', 'original_target': '0x20827d8', 'original_producer': '0x20806c0', 'original_store': '0x20806c6', 'provider': 'native_fs_Nand1CheckBlank', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 1, 'field': 'erase_block', 'address': '0x2308ba0', 'original_target': '0x2082962', 'original_producer': '0x2080684', 'original_store': '0x208068a', 'provider': 'native_fs_Nand1EraseBlock', 'signature': 'int(*)(unsigned)', 'copyback_conditional': False}, {'family': 1, 'field': 'read_data', 'address': '0x2308ba4', 'original_target': '0x2082a28', 'original_producer': '0x2080690', 'original_store': '0x2080696', 'provider': 'native_fs_Nand1ReadData', 'signature': 'int(*)(unsigned,unsigned char*)', 'copyback_conditional': False}, {'family': 1, 'field': 'program_data', 'address': '0x2308ba8', 'original_target': '0x2082b52', 'original_producer': '0x208069c', 'original_store': '0x20806a2', 'provider': 'native_fs_Nand1ProgramData', 'signature': 'int(*)(unsigned,const unsigned char*)', 'copyback_conditional': False}, {'family': 1, 'field': 'read_spare', 'address': '0x2308bac', 'original_target': '0x2082cf4', 'original_producer': '0x20806a8', 'original_store': '0x20806ae', 'provider': 'native_fs_Nand1ReadSpare', 'signature': 'int(*)(unsigned,unsigned char*)', 'copyback_conditional': False}, {'family': 1, 'field': 'program_spare', 'address': '0x2308bb0', 'original_target': '0x2082d78', 'original_producer': '0x20806b4', 'original_store': '0x20806ba', 'provider': 'native_fs_Nand1ProgramSpare', 'signature': 'int(*)(unsigned,const unsigned char*)', 'copyback_conditional': False}, {'family': 1, 'field': 'copy_back', 'address': '0x2308bb4', 'original_target': '0x2082e60', 'original_producer': '0x20806d2', 'original_store': '0x20806d8', 'provider': 'native_fs_Nand1CopyBack', 'signature': 'int(*)(unsigned,unsigned,unsigned)', 'copyback_conditional': True}]
EXPECT_ORIGINAL='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
EXPECT_GEOMETRY_SHA='b871e4da4ecff3bd5fc21786ce17872901b85748adf10142ab7b482a7f77a423'
EXPECT_GEOMETRY_ROWS=[[115, 0, 32, 5, 704, 0, 0], [117, 0, 32, 5, 1728, 0, 0], [118, 0, 32, 5, 3776, 0, 0], [121, 0, 32, 5, 7872, 1, 4099], [113, 0, 32, 5, 16064, 1, 8195], [241, 1, 256, 8, 984, 1, 0], [218, 1, 256, 8, 2008, 1, 1024], [220, 1, 256, 8, 4056, 1, 2048], [211, 1, 256, 8, 8152, 1, 6144]]
EXPECT_INIT_SOURCE_SHA='3b4e3ffe73e67dd87e9acf89dba06dbe78a4a060dd4103066e8c7e94cb404599'
EXPECT_STATE_HEADER_SHA='1762985a253f8c19610c3af12c6b43b4313004c7674ab336c73429a8c9512731'
"""Physical34 typed private operations and fixed numeric geometry contracts.

The prefixed EXPECT_* catalog is original-address/type metadata, not executable
bytes. No ROM pointer table is invented for the dynamic RAM producer.
"""
from pathlib import Path
import hashlib,json,re,struct,subprocess
SHA=lambda raw:hashlib.sha256(raw).hexdigest()
GEOMETRY=0x22346bc
GEOMETRY_END=0x2234794
FIELDS=('noop0','noop1','check_bad','check_blank','erase_block','read_data','program_data','read_spare','program_spare','copy_back')
MODULE_DATA=[dict(source='fs_physical_operations.c',symbol='native_fs_nand_operation_families',bytes=80,kind='typed_fs_nand_operations_2x10')]
FIXED_DATA=[dict(source='fs_physical_geometry.c',symbol='native_fs_nand_geometries',address=hex(GEOMETRY),end=hex(GEOMETRY_END),bytes=216,original_sha256=EXPECT_GEOMETRY_SHA,kind='typed_fs_nand_geometry_9x24')]

def physical_profile(spec):
    by={int(f['start'],16):f for f in spec['functions']}
    active=any(int(f['start'],16)in by for f in EXPECT_FUNCTIONS if not f['already_in_C1649'])
    if not active:
        if any(spec.get(k)for k in('C_readonly_data_sources','C_fixed_data_tables','RAM_fs_physical_operation_slots')):raise ValueError('physical data/slots require all thirty normal providers')
        return False
    for f in EXPECT_FUNCTIONS:
        real=by.get(int(f['start'],16));result='unsigned'if f['private_ABI'].startswith('unsigned')else'int'
        if not real or any(real.get(k)!=f[k]for k in('name','source'))or int(real['end'],16)!=int(f['end'],16)or real.get('return')!=result or real.get('cpu_boundary'):raise ValueError('Physical34 exact ordinary body missing: '+f['name'])
    if spec.get('C_readonly_data_sources')!=MODULE_DATA or spec.get('C_fixed_data_tables')!=FIXED_DATA or spec.get('RAM_fs_physical_operation_slots')!=EXPECT_SLOTS:raise ValueError('Physical data or typed RAM producer catalog differs')
    if any('native_fs_nand_geometries' in spec.get(k,{}) for k in ('bindings','imports')):raise ValueError('physical geometry must be owned by C in both links')
    if any(int(v,16)in{int(f['start'],16)for f in EXPECT_FUNCTIONS}for v in spec.get('imports',{}).values()):raise ValueError('numeric physical body import bypass')
    return True

def module_data_sources(spec):
    import iram_zero
    return ([row['source']for row in MODULE_DATA]if physical_profile(spec)else[])+iram_zero.sources(spec)

def physical_data_sources(spec):
    return ['fs_physical_geometry.c','fs_physical_operations.c']if physical_profile(spec)else[]

def all_C_data_sources(spec):
    import iram_zero
    import prefix_storage
    return (["ros_roots.c","native_callbacks.c","boot_initial_records.c","boot_callback_tables.c"] if "native_ros_semaphores" in spec.get("fixed_RAM_objects",{}) else [])+prefix_storage.sources(spec)+iram_zero.sources(spec)+(['native_runtime_table.c']if spec.get('runtime_table')else[])+(['dictionary_method_table.c']if spec.get('ROM_dictionary_method_slots')else[])+(['dictionary_count_table.c']if spec.get('ROM_dictionary_count_method_slots')else[])+(['dictionary_configure_table.c']if spec.get('ROM_dictionary_configure_method_slots')else[])+(['dictionary_classifier_table.c']if spec.get('ROM_dictionary_classify_method_slots')else[])+physical_data_sources(spec)

def validate_physical_original(body,base,spec):
    if not physical_profile(spec):return None
    if spec['source_sha256']!=EXPECT_ORIGINAL:raise ValueError('physical original source pin differs')
    for row in EXPECT_FUNCTIONS:
        first,last=int(row['start'],16),int(row['end'],16)
        if SHA(body[first-base:last-base])!=row['original_range_sha256']:raise ValueError('physical complete original range differs: '+row['name'])
    if SHA(body[GEOMETRY-base:GEOMETRY_END-base])!=EXPECT_GEOMETRY_SHA:raise ValueError('original nine geometry descriptors differ')
    return dict(result='PASS_COMPLETE_ORIGINAL_PHYSICAL34_RANGES_AND_GEOMETRY216',bodies=34,newly_selected=30,original_instructions=3573,original_RAM_slot_producer_fields=20,callback_execution_proved=False,ordinary_tail2234794_extent='OPEN_preserved_not_copied')

def _walk(n):
    yield n
    for c in n.get('inner',[]):yield from _walk(c)

def _array_AST(source,name,toolchain,source_root,out):
    p=subprocess.run([str(toolchain/'clang.exe'),'--target=s1c33-none-elf','-ffreestanding','-fno-builtin','-Werror','-Werror=incompatible-function-pointer-types','-I',str(source_root),'-Xclang','-ast-dump=json','-Xclang','-ast-dump-filter='+name,'-fsyntax-only',str(source)],capture_output=True)
    if p.returncode or not 0<len(p.stdout)<256000:raise ValueError('bounded physical array AST/type compile failed: '+p.stderr.decode(errors='replace'))
    decoder=json.JSONDecoder();text=p.stdout.decode('utf8');position=0;trees=[]
    while position<len(text):
        if not text[position:].strip():break
        position+=len(text[position:])-len(text[position:].lstrip())
        tree,position=decoder.raw_decode(text,position);trees.append(tree)
    definitions=[tree for tree in trees if tree.get('kind')=='VarDecl'and tree.get('name')==name and any(c.get('kind')=='InitListExpr'for c in tree.get('inner',[]))]
    if len(definitions)!=1 or any(tree.get('kind')!='VarDecl'or tree.get('name')!=name for tree in trees):raise ValueError('one actual physical C array definition required')
    tree=definitions[0]
    init=[c for c in tree.get('inner',[])if c.get('kind')=='InitListExpr']
    if len(init)!=1:raise ValueError('physical array initializer missing')
    return tree,init[0],dict(array=name,source_sha256=SHA(source.read_bytes()),filtered_AST_bytes=len(p.stdout),filtered_AST_sha256=SHA(p.stdout),actual_definition_count=1,all_declaration_count=len(trees),AST_cached=False)

FTL_OWNERS=(
    ('ops','native_fs_LiveOperations'),
    ('geometry','native_fs_ActiveGeometry'),
    ('device_sectors','native_fs_device_sectors'),
    ('cursor','native_fs_NextBlockCursor'),
    ('storage_busy','native_usb_storage_busy'),
    ('family0_program','native_fs_Family0ProgramFlag'),
    ('prefix_policy','native_fs_format_gate'),
)

def storage_owners(spec,slots):
    """Regenerate the exact typed projection of seven contiguous storage owners.
    The two bytes following the cursor are unowned. No common object is allocated.
    """
    base=slots['native_fs_LiveOperations'][0]
    if base!=int(EXPECT_SLOTS[0]['address'],16):raise ValueError('physical operations base')
    lines=['/* Generated from fixed_ram.SLOTS by typed_fs_physical.storage_owners. */',
           '#define FS_FTL_BASE '+hex(base)+'u']
    previous=base
    for field,name in FTL_OWNERS:
        addr,width=slots[name]
        if spec['fixed_RAM_objects'][name]!={'address':hex(addr),'bytes':width}:
            raise ValueError('physical RAM owner mismatch: '+name)
        if addr!=previous+(2 if field=='storage_busy' else 0):
            raise ValueError('physical RAM slot spacing: '+name)
        previous=addr+width
        lines.append('FS_BIND_SLOT(%s,%s,%d,%d);'%(field,name,addr-base,width))
    if previous-base!=92:raise ValueError('physical RAM extent')
    return '\n'.join(lines)

def validate_physical_C_types(spec,source_root,out,toolchain):
    if not physical_profile(spec):return None
    source_root=Path(source_root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    source=source_root/'fs_physical_operations.c';tree,init,ops_proof=_array_AST(source,'native_fs_nand_operation_families',toolchain,source_root,out)
    if tree['type']['qualType']!='const native_fs_nand_operations[2]':raise ValueError('operations must keep exact canonical40B type')
    groups=init.get('inner',[])
    if len(groups)!=2 or any(n.get('kind')!='InitListExpr'or len(n.get('inner',[]))!=10 for n in groups):raise ValueError('two exact ten-field operations families required')
    actual=[]
    for group in groups:
        for field in group['inner']:
            child=field.get('inner',[])
            if field.get('kind')!='ImplicitCastExpr'or field.get('castKind')!='FunctionToPointerDecay'or len(child)!=1 or child[0].get('kind')!='DeclRefExpr'or child[0]['referencedDecl'].get('kind')!='FunctionDecl':raise ValueError('operations forbid erased/numeric/cast callback initializers')
            actual.append(child[0]['referencedDecl']['name'])
    order=[next(r['provider']for r in EXPECT_SLOTS if r['family']==fam and r['field']==field)for fam in(0,1)for field in FIELDS]
    if actual!=order:raise ValueError('actual twenty C operations fields differ')
    source=source_root/'fs_physical_geometry.c';tree,init,geometry_proof=_array_AST(source,'native_fs_nand_geometries',toolchain,source_root,out)
    if tree['type']['qualType']!='const native_fs_nand_geometry[9]'or len(init.get('inner',[]))!=9:raise ValueError('nine exact24B geometry rows required')
    rows=[]
    for row in init['inner']:
        if row.get('kind')!='InitListExpr'or len(row.get('inner',[]))!=7:raise ValueError('geometry requires seven real scalar fields')
        values=[]
        for field in row['inner']:
            literals=[n for n in _walk(field)if n.get('kind')=='IntegerLiteral']
            if len(literals)!=1 or any(n.get('kind')=='CStyleCastExpr'for n in _walk(field)):raise ValueError('geometry scalar must retain genuine literal value')
            values.append(int(literals[0]['value']))
        rows.append(values)
    if rows!=EXPECT_GEOMETRY_ROWS:raise ValueError('C geometry initializer differs from original descriptors')
    # Exact producer source is independently sealed complete ordinary C. Its
    # typed IOPS assignments and the canonical header cannot be replaced by a
    # numeric callback store or a thin old-body wrapper without invalidation.
    if SHA((source_root/'native_boot_io.h').read_bytes())!='d05268cc075dd7fe09dcb57a17bca8f76befb5af9884464d4c7522ff91954056':raise ValueError('shared I/O layout differs')
    if SHA((source_root/'native_fs_block_maps.h').read_bytes())!='fb822931e8846cf203bac3f7b6e83c8ad3638a65fdbade7bfdb6d3478e060fff':raise ValueError('physical block maps layout changed')
    from fixed_ram import SLOTS
    projected=storage_owners(spec,SLOTS)
    if (source_root/'native_fs_physical_state.h').read_bytes().count(projected.encode('ascii'))!=1:raise ValueError('FTL owner layout out of sync')
    if SHA((source_root/'native_fs_physical_state.h').read_bytes())!=EXPECT_STATE_HEADER_SHA:raise ValueError('physical volatile storage layout changed')
    if SHA((source_root/'native_fs_bus_registers.h').read_bytes())!='6cf6706d75df78f133ece51722e0636256460464ee8518bc8ed33899a716611c':raise ValueError('storage MMIO layout differs')
    if SHA((source_root/'fs_physical_init.c').read_bytes())!=EXPECT_INIT_SOURCE_SHA:raise ValueError('complete ordinary physical initializer body changed')
    if any('native_fs_physical_read_families'in p.read_text(encoding='utf8')for p in(source_root/'fs_nand_read.c',source_root/'fs_physical_operations.c',source_root/'fs_physical_geometry.c')):raise ValueError('Read16 fixture must not be emitted in production')
    return dict(result='PASS_ACTUAL_CANONICAL_OPERATIONS20_AND_NUMERIC_GEOMETRY9_INITIALIZERS',operations=ops_proof,geometry=geometry_proof,actual_provider_order=actual,geometry_rows=rows,producer_source_sha256=EXPECT_INIT_SOURCE_SHA,physical_state_header_sha256=EXPECT_STATE_HEADER_SHA,original_producer_catalog=EXPECT_SLOTS,private_contract_not_public_SDK_slot=True,hardware_execution=False)

def split_physical_geometry_source(text,active):
    if not active:return text
    first,last=GEOMETRY-0x2000000,GEOMETRY_END-0x2000000
    lines=text.splitlines();out=[];found=0;section=None
    pattern=re.compile(r'\s*\.incbin\s+"original-body.bin",\s*(\d+),\s*(\d+)\s*$')
    for line in lines:
        if line.startswith('.section '):section=line.split()[1].split(',')[0]
        m=pattern.fullmatch(line)
        if m and int(m[1])<=first and last<=int(m[1])+int(m[2]):
            if section!='.native_rodata_tail_after_count':raise ValueError('geometry must be inside already typed Open/Count tail')
            marker='.section '+section+',"a",@progbits'
            if out[-1]!=marker:raise ValueError('geometry tail source marker differs')
            start,size=map(int,m.groups());found+=1
            out[-1]='.section .native_rodata_tail_before_fs_geometry,"a",@progbits'
            out.append(f'.incbin "original-body.bin", {start}, {first-start}')
            out.append('.section .native_rodata_tail_after_fs_geometry,"a",@progbits')
            out.append(f'.incbin "original-body.bin", {last}, {start+size-last}')
        else:out.append(line)
    if found!=1:raise ValueError('geometry216 must be removed from exactly one incbin span')
    return '\n'.join(out)+'\n'

def physical_geometry_layout(layout,active):
    if not active:return layout
    marker=' .native_rodata_tail_after_count : { *(.native_rodata_tail_after_count) }'
    if layout.count(marker)!=1:raise ValueError('geometry linker marker differs')
    return layout.replace(marker,' .native_rodata_tail_before_fs_geometry : { *(.native_rodata_tail_before_fs_geometry) }\n ASSERT(. == 0x22346bc, "geometry original start")\n .native_fs_nand_geometry : { *(.native_fs_nand_geometry) }\n ASSERT(SIZEOF(.native_fs_nand_geometry) == 216, "typed geometry216 size")\n ASSERT(. == 0x2234794, "preserved ordinary data tail")\n .native_rodata_tail_after_fs_geometry : { *(.native_rodata_tail_after_fs_geometry) }')

def _symbol_rows(text):
    return re.findall(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+\S+\s+\S+\s+\S+\s+(\S+)\s+(\w+)\s*$',text,re.M)

def initializer_data_relocations(path,toolchain):
    listing=subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--relocations','--wide',str(path)],text=True)
    section=re.search(r"Relocation section '\.rela\.c_native_fs_InitializePhysicalMedia'[^\n]*\n(.*?)(?=\nRelocation section |\Z)",listing,re.S)
    if not section:raise ValueError('actual initializer data-reference relocations missing')
    result={}
    for target,expected_addends in(('native_fs_nand_geometries',(0,0,0,16,16,16)),('native_fs_nand_operation_families',(0,0,0))):
        refs=re.findall(r'^([0-9a-fA-F]+)\s+[0-9a-fA-F]+\s+(R_S1C33_ABS_[HML])\s+([0-9a-fA-F]+)\s+'+target+r'\s+\+\s+([0-9a-fA-F]+)\s*$',section[1],re.M)
        # LLVM readelf prints these addends in hex: +10 is byte16, the exact
        # descriptor copyback_capable field. The original field is not a new
        # table base and must not be silently ignored as an unknown reference.
        if tuple(int(r[3],16)for r in refs)!=expected_addends or any(tuple(r[1]for r in refs[i:i+3])!=('R_S1C33_ABS_H','R_S1C33_ABS_M','R_S1C33_ABS_L')for i in range(0,len(refs),3)):raise ValueError('actual initializer H/M/L references or exact descriptor16 field differ: '+target)
        if any(int(refs[i+1][0],16)!=int(refs[i][0],16)+2 or int(refs[i+2][0],16)!=int(refs[i][0],16)+4 for i in range(0,len(refs),3)):raise ValueError('noncontiguous physical address constructor')
        result[target]=[dict(offset=int(a,16),type=t,symbol_value=int(v,16),addend=int(d,16))for a,t,v,d in refs]
    return result

def verify_physical_data_link(spec,out,found,rebuilt,base,toolchain):
    if not physical_profile(spec):return None
    out=Path(out);readelf=toolchain/'llvm-readelf.exe'
    obj=out/'fs_physical_geometry.o'
    # Both links own a separate low geometry object. Neither embeds a copy
    # in the high module containing the two operation families.
    from c33_assembly import symbols
    original_refs=initializer_data_relocations(out/'C/fs_physical_init.o',toolchain)
    if any(r['symbol_value']for rows in original_refs.values()for r in rows):raise ValueError('initializer object must reference the two external typed arrays')
    metadata=json.loads((out/'C/C-probe.json').read_text(encoding='utf8'))
    import geometry_probe
    fragment=geometry_probe.compare(out,rebuilt,base,metadata['nand_geometry'])
    module_first=int(metadata['address'],16);module_last=module_first+metadata['bytes']
    proof=[]
    for elf in(out/'C/C-probe.elf',out/'system-C.elf'):
        listing=subprocess.check_output([str(readelf),'--symbols','--relocations','--wide',str(elf)],text=True)
        rows=_symbol_rows(listing)
        geom=[r for r in rows if r[3]=='native_fs_nand_geometries'];ops=[r for r in rows if r[3]=='native_fs_nand_operation_families']
        if len(geom)!=1 or int(geom[0][0],16)!=GEOMETRY or len(ops)!=1 or int(ops[0][1])!=80:raise ValueError('physical data symbols missing, duplicated, wrongly sized or moved')
        if not module_first<=int(ops[0][0],16)<=module_last-80:raise ValueError('operations80 outside the actual linked module extent')
        if int(geom[0][1])!=216 or not geom[0][2].isdigit():raise ValueError('missing fixed geometry C definition')
        if any(r[3]=='native_fs_physical_read_families'for r in rows):raise ValueError('Read16 fixture leaked into production')
        refs=initializer_data_relocations(elf,toolchain)
        linked_symbols=symbols(elf,readelf);entry=linked_symbols['native_fs_InitializePhysicalMedia']
        for target,rows in refs.items():
            expected_base=GEOMETRY if target=='native_fs_nand_geometries'else int(ops[0][0],16)
            if any(r['symbol_value']!=expected_base for r in rows):raise ValueError('actual initializer data symbol resolves outside real selected data')
            if[(r['offset']-entry,r['type'],r['addend'])for r in rows]!=[(r['offset'],r['type'],r['addend'])for r in original_refs[target]]:raise ValueError('actual linked initializer no longer uses object relocation sites')
        proof.append(dict(ELF=elf.relative_to(out).as_posix(),sha256=SHA(elf.read_bytes()),geometry_symbol=geom[0],operations_symbol=ops[0],actual_initializer_data_references=refs))
    at=found['native_fs_nand_operation_families'];order=[next(r['provider']for r in EXPECT_SLOTS if r['family']==fam and r['field']==field)for fam in(0,1)for field in FIELDS]
    if struct.unpack_from('<20I',rebuilt,at-base)!=tuple(found[n]for n in order):raise ValueError('final actual typed operations80 fields do not reach selected C providers')
    if SHA(rebuilt[GEOMETRY-base:GEOMETRY_END-base])!=EXPECT_GEOMETRY_SHA:raise ValueError('final typed216 numeric geometry bytes differ')
    ops_obj=out/'C/fs_physical_operations.o';text=subprocess.check_output([str(readelf),'--relocations','--wide',str(ops_obj)],text=True)
    relocs=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',text,re.M)
    if[(int(a,16),n)for a,n in relocs]!=[(4*i,n)for i,n in enumerate(order)]:raise ValueError('operations real object must carry exact20 zero-addend typed references')
    if(out/'C/fs_physical_geometry.o').exists()or(out/'fs_physical_operations.o').exists():raise ValueError('physical data object duplicated across module/fixed products')
    geometry_text=subprocess.check_output([str(readelf),'--symbols','--relocations','--wide',str(obj)],text=True)
    gs=[r for r in _symbol_rows(geometry_text)if r[3]=='native_fs_nand_geometries']
    if len(gs)!=1 or int(gs[0][1])!=216 or'R_S1C33_'in geometry_text:raise ValueError('geometry object is not exactly216 numeric C data without relocations')
    return dict(result='PASS_ACTUAL_GEOMETRY216_FIXED_AND_OPERATIONS80_ONCE_IN_MODULE',geometry_fragment=fragment,geometry_address=hex(GEOMETRY),geometry_sha256=EXPECT_GEOMETRY_SHA,geometry_object_sha256=SHA(obj.read_bytes()),operations_address=hex(at),operations_object_sha256=SHA(ops_obj.read_bytes()),operations_providers=order,actual_ELF_references=proof,Read16_emitted=False,original_tail2234794_untouched=True,physical_execution=False)
