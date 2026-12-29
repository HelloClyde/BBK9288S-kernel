"""Fixed-address speech overlay. Native code is copied, not entered at its LMA.
Retain every surrounding byte and require actual ELF definitions and CALLs.
"""
from pathlib import Path
import iram_speech_data as tables
import hashlib,json,re,struct
from native_flow import Image,displacement
OFFSET=0x20014f6
RESET_ROW=[
    ('ResetGain',0x1680,0x16a4,34,4,'ce99bf2fb29beeaa2c0cb60b31e4c72397265b234b59b4ceed8e730a05670c9f',()),
    ('ResetPitch',0x16e2,0x170a,34,0,'6849e9bd4238eee112a694a497ee493d2021a73345f32ab6e035a748e0c86211',()),
    ('ResetPredictor',0x176a,0x1780,20,0,'f55f00d55f1ca4a84359c51b2a739efff81986c03593a136ecce50bffd19d9c5',()),
    ('ResetLsp',0x1c58,0x1c70,20,0,'1a079f8e5ff97f1d7dd1cd677957271873320cf7bfc6a59782bd199d4fc8e52c',()),
    ('ResetHistory',0x2024,0x204c,38,4,'2a20cf73e8c8825c4447029ae28c5d7f06a55ce0b28611d610fd7e80a2873f16',()),
]
RESET_ADDRESSES={a for n,a,*_ in RESET_ROW}
MATH_ROW=[
    ('Add16',0x97e,0x98e,14,0,'b65e21e77e929f836df499833c1f40796848fc3f1ce8d3a3ea1e0d88484bb314',('int', 'int')),
    ('Sub16',0x98e,0x99e,14,0,'7867d195a71feb32c2862324917b6425170afcc128b87e326133ce45dc328ce1',('int', 'int')),
    ('Abs16',0x99e,0x9b8,26,0,'0c9ee0470d74096611ae095e210efca02539699de566cc0676479e9a71286a57',('int',)),
    ('Left16',0x9b8,0xa12,76,0,'b78b89cc1b103cde1b8cf93fc78deaa0f1f8350d5419590761970250bb59e1df',('int', 'int')),
    ('Right16',0xa12,0xa70,66,4,'ef4768810c257bb79c483103b65c5712f6d9e3cfbebdeb47752f338bc5aa09d5',('int', 'int')),
    ('ProductQ15',0xa70,0xa8e,20,0,'803071fe9bbd779aff4e5ce572ca25c89d11e8ce40e4fa5bfcd587f2a3e7c6c4',('int', 'int')),
    ('Negate16',0xa96,0xaac,18,0,'41e6e05077de63ef31a883a3f6f48aaef7408857ac414de3e071c79eb5d7587b',('int',)),
    ('Left32',0xb04,0xb70,102,0,'370bbd4a26d6d8e6ba349bb76cc7819cbe1dce61b5c8ad4a344306bf9d18c417',('int', 'int')),
    ('Right32',0xb70,0xbc8,68,4,'e1316106e9f4594e5ba40edcdf1bb06e8c2e50dd0ac7d527d2bddab0d1fc1478',('int', 'int')),
    ('RoundedRight16',0xbc8,0xbe4,22,4,'0ae4af59adb65e126d1619f34e695abd14f903bce31dfd8e04dfd7be06d0fbd6',('int', 'int')),
    ('HighWord',0xbe4,0xbec,8,0,'beb52c7bc77246f85d323c1dd3fdb7332bf9fbf495a95fe737441add18c1da19',('int',)),
    ('LowWord',0xbec,0xbf0,4,0,'740d062a12742139619e85b11f939d7eec2c9420dab05a6d4017a5f9f930b029',('int',)),
    ('RoundedRight32',0xbf0,0xc28,50,8,'ca9f5cd5d88de79a6e9a5d336c023ed13a1b70c1f91bbaabaf015fc5b094fea2',('int', 'int')),
    ('Abs32',0xc28,0xc42,26,0,'70a0d0869522038ba5b0b71b576aa6f40259a91fd93417746b1fdf080134b0ec',('int',)),
    ('Normalize16',0xc42,0xc58,20,0,'77ffc1442deed57ad762cfdef2968dd152d330ad2bb9b93dd6e771042b8db6df',('int',)),
    ('RatioQ15',0xc58,0xcce,68,0,'ad32c328ca4a1ce34579590c1ff862b15b5539368c5684e56527531f867122cc',('int', 'int')),
    ('Normalize32',0xcce,0xcf0,24,0,'b4425c0b99cdd6f5ee55da9468d0d874e3f45ba46c22e2cd7ec814fba38c678c',('int',)),
]
MATH_EXITS={
    0x9b8:0x2,0xb04:0x3,
}
MATH_RANGES=((0x97e,0xa8e),(0xa96,0xaac),(0xb04,0xcf0))
FILTER_ROW=[
    ('Reflection',0x800,0x95e,296,80,'838db94522d79e7dfdc24a3545c97c78159b1d1809ff29bc44b4813f9a491162',('const short *', 'short *')),
    ('Limit16',0x95e,0x97e,28,0,'13ae32bc3657bc8a6e746a4ffb31bcee0613c5e1ff78f14a6995aeb64f6482b7',('int',)),
    ('RoundWord',0xaac,0xabc,16,0,'c5f7a3a702dbf9f5153d0f962be204b887013b8fc1ada0727ed1838018d7bcab',('int',)),
    ('Add32',0xabc,0xae0,28,0,'519cfdb62310ad35aa004c67dab59323b1f5e98597890a61aaca8c2efd2110c2',('int', 'int')),
    ('Sub32',0xae0,0xb04,26,0,'a3083cac4f9263c52612bd9adc91ab0edd43c52c13339298d0102d422435dfef',('int', 'int')),
    ('SelectSpectral',0x1660,0x1680,28,0,'23b096ab66069f8e15f6cdb1ae37e3e28213b3ba7cd3918ec89020d9cb08dbb6',('int',)),
    ('StoreGain',0x16a4,0x16e2,44,0,'3311b623359101e946a39937f56282d4bb2f0f6d55474a5d455c6c25849ceb89',('const short *',)),
    ('StorePitch',0x170a,0x176a,66,8,'4d808cde19dba369c6a84fecf6a482932499a31a10871f295a4bfb530aec8c10',('const short *',)),
    ('PushPredictor',0x182c,0x1856,30,0,'ff7dcec4f78a4834ab5edb619efa758e2c311fd6bdec84de472527e70c5fbb4f',('int',)),
    ('InverseRoot',0x1ac0,0x1b94,140,12,'4babcbc2c84ea3e54dcd249f1e2ab44155812cee9157358d7fc79d87750436ef',('int',)),
    ('NormalizedLog',0x1b94,0x1c2c,92,16,'bc9bb783f9f1728b15acf5de37d7264632b03a3ed7ef8d15538449acb1c02a44',('int', 'int', 'short *', 'short *')),
    ('Log2',0x1c2c,0x1c58,44,16,'c1b8577ed71cbf9dbe0d31557a81bdb2a28688b6d6cf4d50b44d1e687335306f',('int', 'short *', 'short *')),
    ('SpectralCosine',0x1e8a,0x1f0a,80,20,'31cc882bd70c32287e8017513cd842c75c9ea2b9a4fb46f9339801b65b86f50a',('const short *', 'short *', 'int')),
    ('Split32',0x1fbc,0x1ff0,18,0,'9865dbb8b474784984329c94b909aedde62a54201ce216785a7cc4708eecd356',('int', 'short *', 'short *')),
    ('Exp2',0x235a,0x23de,84,12,'ef3cd43a1e8d950205f95210ae186feed08a56c2d2ccc55a6eb643fad986a07c',('int', 'int')),
    ('SeparateSpectral',0x24dc,0x2528,64,16,'e53661dfbf4e3d2c180ff52e844779f7715d123359364073c0f4495ba21f708b',('short *', 'int', 'int')),
    ('RootTable',0x274e,0x27ec,112,12,'c7a5a6d09d01f881363c65538a48332dd02fc29cfab868660bbefd92bc4fcf1e',('int', 'short *')),
    ('SynthesisFilter',0x27ec,0x28ce,204,200,'8ef2308a2b45e4b2625cc363e97e6b46aa3f112b1c1a77e604874884cef39eba',('const short *', 'const short *', 'short *', 'int', 'short *', 'int')),
]
MATH_EXITS.update({
    0xabc:0x2,0xae0:0x2,
})
FILTER_RANGES=((0x800,0x97e),(0xaac,0xb04),(0x1660,0x1680),(0x16a4,0x16e2),(0x170a,0x176a),(0x182c,0x1856),(0x1ac0,0x1c58),(0x1e8a,0x1f0a),(0x1fbc,0x1ff0),(0x235a,0x23de),(0x24dc,0x2528),(0x274e,0x28ce))
FILTER_ADDRESSES={a for n,a,*_ in FILTER_ROW}
FILTER_VOID=(0x800,0x1660,0x16a4,0x170a,0x182c,0x1b94,0x1c2c,0x1e8a,0x1fbc,0x24dc,0x27ec)
LPC_ROW=[
    ('DecodePulses',0x1048,0x1182,132,28,'08c1f77f91a4a38435163d023b7134149ac8bf87ca2285a51a91e52cbfa2592a',('int', 'int', 'int', 'short *')),
    ('DecodeGain',0x1182,0x1278,220,32,'53992a78a2d96770f5f9ad1a32fdee368ad23b356d20ea82582e93e1c93c2441',('int', 'const short *', 'int', 'short *', 'short *')),
    ('PredictGain',0x1780,0x182c,160,20,'dc315dc1beb2a36ba17f3ef92a36b486ac2e2e0d54463bb3ec54afcf9a7640fa',('const short *', 'short *', 'short *')),
    ('InterpolateLpc',0x1856,0x197e,74,44,'c60c4294d12ad87e02c0c9787f9777dcba90261f39cefe74e67784ac506b99ed',('const short *', 'const short *', 'short *')),
    ('InterpolateSpectral',0x197e,0x1ac0,206,16,'5be6cd2ebcef88dfee1447955a36574c92af69d5e58da3ae5a7885859f8299ae',('const short *', 'const short *', 'int', 'short *')),
    ('AverageLsp',0x1c70,0x1cde,72,16,'74fefcc45f4b58abd613040728f3b0d7145c559702f845a7e75595e9a80debc8',('const short *',)),
    ('LspPolynomial',0x1cde,0x1dc0,190,40,'801e27986124f08fd173da867b6633649e74d70f7a3e42dbc3e7255d171e4274',('const short *', 'int *')),
    ('LspToLpc',0x1dc0,0x1e8a,190,72,'ef2e01be028e79dd7b87ed3949f4592b1f4d51f4066b832e49463fcf7e788640',('const short *', 'short *')),
    ('SpectralArc',0x1f0a,0x1fbc,178,40,'3c12d67b7c6eeeaff73e38ab88bff6b29983c1a3b17cef3ae2dfcee5c0bf1be8',('const short *', 'short *', 'int')),
    ('MultiplySplit',0x1ff0,0x2024,44,8,'6dc3c6c1efe97fca47829282c66f5d738d151f0199d22817d98c7ba51b39f01d',('int', 'int', 'int')),
    ('PitchFilter',0x23de,0x24dc,188,36,'87cf67ad71fa8928edab46dbff1ec96eab10300ccab1ec86370c48d15b536c10',('short *', 'int', 'int')),
]
MATH_EXITS.update({
})
LPC_RANGES=((0x1048,0x1278),(0x1780,0x182c),(0x1856,0x1ac0),(0x1c70,0x1e8a),(0x1f0a,0x1fbc),(0x1ff0,0x2024),(0x23de,0x24dc))
LPC_ADDRESSES={a for n,a,*_ in LPC_ROW}
LPC_VOID=(0x1048,0x1182,0x1780,0x1856,0x197e,0x1c70,0x1cde,0x1dc0,0x1f0a,0x23de)
SPECTRAL_ROW=[
    ('SmoothGain',0xe10,0x1048,372,36,'1839be5def84839d7a02fafe869d6461929f01c2ead98fde0d21d3357338ca37',('int', 'int', 'const short *', 'const short *')),
    ('DecodePitch',0x1278,0x1472,432,24,'1528a4fa333bf77ae68e52db93a51d81c6bec45cefb729526b95274fa47a8a87',('int', 'int', 'int', 'int', 'int', 'short *', 'short *', 'int')),
    ('DecodeSpectral',0x149a,0x1660,342,64,'97f92e1c2f502118630651d013f6e76111a4e80da2a2fca79f557c1715bcca9e',('int', 'const short *', 'short *')),
    ('PhaseDispersion',0x204c,0x235a,634,212,'0cfd293f815b113611a193d4ac2eac5542511fc5f8f4092e263b7e2766bdb205',('short *', 'int', 'int', 'short *', 'int', 'int')),
    ('Residual',0x2528,0x2598,100,40,'0d5607b3c92b389a48faf916b6ccac2c1f65cf56a959c2448a6be2777517b8fe',('const short *', 'const short *', 'short *')),
    ('WeightLpc',0x28ce,0x2916,56,16,'caad70cbaaac913550910c1c8f1559f6040b4c86f2e2a9054e5e39068c16d237',('const short *', 'const short *', 'short *')),
]
MATH_EXITS.update({
})
SPECTRAL_RANGES=((0xe10,0x1048),(0x1278,0x1472),(0x149a,0x1660),(0x204c,0x235a),(0x2528,0x2598),(0x28ce,0x2916))
SPECTRAL_ADDRESSES={a for n,a,*_ in SPECTRAL_ROW}
SPECTRAL_VOID=(0x1278,0x149a,0x204c,0x2528,0x28ce)
# Two target-specific operations without compiler intrinsics. Their exact
# opcodes are verified separately from ordinary C and take no extra RAM.
CPU_ROW=[
    ('Product32',0xa8e,0xa96,8,0,'c233c4e584923a8457def4b719cf362dee343f2561c3ec57fca0b921614db6a1',('int','int')),
    ('Mac32',0xcf0,0xcfa,10,0,'362e7df67f543ae7d66ea9c1ed51776da36a36da78c462dc718b59cddc4615da',('int','int','const short *','const short *')),
]
CPU_OPERATIONS={0xa8e:('speech_product16',(0xa276,0xa424)),0xcf0:('speech_mac16',(0xa062,0xb270,0xa424))}
CPU_KINDS={'native_audio_iram_'+n:CPU_OPERATIONS[a][0]for n,a,*_ in CPU_ROW}
CPU_RANGES=tuple((a,z)for _,a,z,*_ in CPU_ROW)
def coalesce(old):
    # Adjacent slots have no native instruction between them. A single
    # assembly cut avoids treating a removed entry as the next marker.
    merged=[]
    for a,z in sorted(old+FILTER_RANGES+LPC_RANGES+SPECTRAL_RANGES+CPU_RANGES):
        if merged and a==merged[-1][1]:merged[-1]=(merged[-1][0],z)
        else:
            if merged and a<merged[-1][1]:raise ValueError('IRAM overlap')
            merged.append((a,z))
    return tuple(merged)
RANGES=coalesce(MATH_RANGES+((0xcfa,0xe10),(0x1472,0x149a))+tuple((a,z) for n,a,z,*_ in RESET_ROW)+((0x2598,0x274e),))
FIRST,LAST=RANGES[0][0],RANGES[-1][1]
def inside(at):return any(a<=at<z for a,z in RANGES)
LMA,END=FIRST+OFFSET,LAST+OFFSET
ORIG='0704d5dfade4d51415707dd5f8022ede5155cb87b6acd99199797eec8c345025'
STENCIL='82ff96a0908123c677c37a8951e10bc9ed3613fa497466da53d4055cd42d01cf'
LOW={'Limit16':0x95e,'Fill16':0xdce,'ExpandParameters':0xd46,'ResetMean':0xdee,'ResetSpectral':0x1472,'ResetPitch':0x16e2,'ResetGain':0x1680,'ResetPredictor':0x176a,'ResetLsp':0x1c58,'ResetHistory':0x2024}
HIGH={'ResetEnergy':0x209058e,'ResetDTX':0x2091362,'ResetState':0x2090b76,'DecodeCore':0x2090c64}
IMPORTS={**{'native_audio_iram_'+k:v for k,v in LOW.items()},**{'native_audio_Speech'+k:v for k,v in HIGH.items()}}
ROW=[('InitSpeech',0x2598,0x2608,110,4,'3be9c0e54d8d1ff2882851fd69a89f14ed7dde3dd63959b32d7be2bc7eff73bf',()),
     ('ResetSpeech',0x2608,0x261a,16,0,'ecffd20c420370656a7f62e2d4cf98299120e7a3687977386fd6657c61b57ff5',()),
     ('SynthesizeSpeech',0x261a,0x268e,110,144,'27f4b1fefaf58d9e88a65986605a773003e816433dbe8398752961f45ed6a833',('int','short *','int','short *')),
     ('UnpackSpeech',0x268e,0x274e,168,12,'929e210c618da3cb68756b95268045e9b53fb3688ad5361f6a7e9824eab0668f',('int','const unsigned char *','int *','short *'))]
VECTOR_ROW=[
    ('ReadBits',0xcfa,0xd46,70,0,'57cbfee69f26754fa60f3a6ffbc80e92fda3c7c7965345fb040ce7bd18342bd2',('int','const short *')),
    ('ExpandParameters',0xd46,0xdaa,82,20,'cb7e0e310f035c15afaed15392d35db9fb799130d3547c7fcca1131dc3df3c62',('int','const short *','short *')),
    ('Copy16',0xdaa,0xdce,16,0,'11c8ee9f34d6e008021a4434b6a58157968b20b6fbd47dd6447e008325c45727',('const short *','short *','int')),
    ('Fill16',0xdce,0xdee,14,0,'75423b8db3527ebe7df798246d68468d23f2b5f00276eb5ee4d7c4d32b3b8003',('int','short *','int')),
    ('ResetMean',0xdee,0xe10,34,4,'89c7f4cdc3d2e3a72164f7c4e6f2cabe8a32875bcabf88dd2c041da30d6630ef',()),
    ('ResetSpectral',0x1472,0x149a,36,0,'74079ec086631d033fdeeb346fee6eb89e7712f2f83d78bf4ce83f9c397c3fde',())]
REGIONS={'native_audio_iram_'+n:(a,z,size,stack,digest,args)for n,a,z,size,stack,digest,args in sorted(MATH_ROW+VECTOR_ROW+RESET_ROW+ROW+FILTER_ROW+LPC_ROW+SPECTRAL_ROW+CPU_ROW,key=lambda r:r[1])}
def return_type(a):return 'void'if a in SPECTRAL_VOID+LPC_VOID+FILTER_VOID+(0xd46,0xdaa,0xdce)else'int'
def source_file(a):
    if a in CPU_OPERATIONS:return 'audio_iram_accumulator.c'
    if a in SPECTRAL_ADDRESSES:return 'audio_iram_spectral.c'
    if a in LPC_ADDRESSES:return 'audio_iram_lpc.c'
    if a in FILTER_ADDRESSES:return 'audio_iram_filters.c'
    if a<0xcfa:return 'audio_iram_math.c'
    if a in RESET_ADDRESSES:return 'audio_iram_reset.c'
    return 'audio_iram_vectors.c'if a<0x2598 else'audio_iram_speech.c'
PROFILE=[dict(name=n,start=hex(a+OFFSET),end=hex(z+OFFSET),source=source_file(a),fixed_speech_entry=hex(a),
              C_entry_type=return_type(a)+' ('+(', '.join(args)or'void')+')',C_entry_return_type=return_type(a),**{'return':return_type(a)})
         for n,(a,z,size,stack,digest,args) in REGIONS.items()]
for item in PROFILE:
    if item['name'] in CPU_KINDS:item['cpu_boundary']=dict(kind=CPU_KINDS[item['name']])
def cpu_operation(f):
    # Both are complete typed definitions. No body provider, trampoline,
    # hidden CALL, or additional CPU-only kind may use this path.
    if f['name'] not in CPU_KINDS:return False
    require(f==next(x for x in PROFILE if x['name']==f['name']),'arithmetic CPU contract')
    return True
OUTGOING={0x25b6:0xdce,0x25bc:0x1472,0x25c2:0x16e2,0x25c8:0x1680,0x25ce:0x176a,0x25d4:0xdee,0x25da:0x1c58,
          0x25e0:0x209058e,0x25e6:0x2024,0x25ec:0x2091362,0x25f4:0x2090b76,0x25fa:0x2608,0x260a:0x2090b76,0x2636:0xd46,0x264a:0x2090c64}
EXTERNAL={v:k for k,v in IMPORTS.items()};EXTERNAL[0x2608]='native_audio_iram_ResetSpeech'
OUTGOING.update({0xd78:0xcfa,0xdfa:0xdce})
OUTGOING.update({0x168c:0xdce,0x16ec:0xdce,0x1774:0xdce,0x1c62:0xdaa,0x2030:0xdce})
OUTGOING.update({
    0x984:0x95e,0x994:0x95e,0x9de:0x95e,0xa4a:0x9b8,
    0xa7c:0x95e,0xbaa:0xb04,0xbcc:0xa12,0xc00:0xb70,
    0xc46:0xcce,
})
OUTGOING.update({
    0x80c:0xdaa,0x832:0x99e,0x858:0xcce,0x868:0xb04,
    0x870:0xaac,0x87c:0xc58,0x8a6:0xae0,0x8ae:0xaac,
    0x8ba:0xbf0,0x8c4:0xc28,0x8ea:0xdaa,0x900:0xdce,
    0x96e:0x90c,0xab0:0xabc,0xad0:0x90c,0xaf2:0x90c,
    0x1674:0xdaa,0x1720:0x98e,0x1aca:0xcce,0x1ad6:0xb04,
    0x1b1a:0x98e,0x1ba2:0x98e,0x1bc8:0x98e,0x1c34:0xcce,
    0x1c40:0xb04,0x1c4e:0x1b94,0x1eb4:0x98e,0x1ec2:0x97e,
    0x2386:0x98e,0x239a:0x98e,0x23a4:0xbf0,0x24f6:0x98e,
    0x250a:0x97e,0x275a:0xcce,0x2768:0xb04,0x2790:0x98e,
    0x27a8:0xae0,0x2806:0xdaa,0x285e:0xae0,0x2868:0xb04,
    0x2870:0xaac,0x288e:0xdaa,0x28ac:0xdaa,
})
OUTGOING.update({
    0x1080:0xdce,0x11be:0x1c2c,0x11c8:0x98e,0x11d4:0xbc8,
    0x11e2:0x9b8,0x11ec:0x97e,0x11fa:0x1ff0,0x1204:0xb04,
    0x120c:0xaac,0x121a:0x1780,0x1224:0x235a,0x1238:0x98e,
    0x1242:0xb70,0x1252:0x182c,0x17ae:0x1c2c,0x17bc:0x1ff0,
    0x17ca:0xabc,0x17d4:0xb04,0x1814:0x1fbc,0x1876:0x197e,
    0x1880:0x1dc0,0x1894:0x1dc0,0x1998:0x98e,0x19a8:0x98e,
    0x19b8:0x98e,0x19c8:0xdaa,0x19ec:0x97e,0x1a12:0x97e,
    0x1a3c:0x97e,0x1c8e:0xae0,0x1ca0:0xabc,0x1ca8:0xaac,
    0x1d38:0x1fbc,0x1d44:0x1ff0,0x1d4e:0xb04,0x1d5e:0xabc,
    0x1d68:0xae0,0x1d82:0xae0,0x1dcc:0x1cde,0x1dda:0x1cde,
    0x1df4:0xabc,0x1e0c:0xae0,0x1e42:0xabc,0x1e4e:0xbf0,
    0x1e60:0xae0,0x1e6a:0xbf0,0x1f5e:0x98e,0x1f7c:0x98e,
    0x1f8e:0xb04,0x1f96:0xaac,0x1fa0:0x97e,0x1ffa:0xa70,
    0x2012:0xabc,0x23ee:0xa96,0x23f8:0x9b8,0x2454:0xabc,
    0x246a:0xabc,0x2478:0xaac,
})
OUTGOING.update({
    0xe28:0xdaa,0xe4c:0x98e,0xe54:0x99e,0xe5e:0xc42,
    0xe6c:0x9b8,0xe76:0xc42,0xe82:0x9b8,0xe8c:0xc58,
    0xe9a:0xa12,0xea4:0x97e,0xec4:0x97e,0xed4:0x98e,
    0xeec:0x98e,0xf40:0xaac,0xf5e:0xb04,0xf66:0xaac,
    0xf72:0x97e,0x12a6:0x98e,0x12b0:0x98e,0x12be:0x97e,
    0x12ca:0x98e,0x12d4:0x98e,0x12e2:0x98e,0x12ee:0x98e,
    0x1306:0xa70,0x1314:0x97e,0x1328:0x98e,0x1338:0x98e,
    0x134c:0x97e,0x1358:0xa70,0x1366:0x97e,0x1374:0x98e,
    0x1380:0x97e,0x138a:0x97e,0x1394:0x98e,0x13a0:0x98e,
    0x13b0:0x97e,0x13bc:0xa70,0x13c6:0x97e,0x13d8:0x97e,
    0x13e2:0x97e,0x13ec:0x98e,0x13f8:0x97e,0x1408:0x97e,
    0x1412:0x97e,0x14b0:0x97e,0x14ba:0x97e,0x14d8:0x9b8,
    0x14f6:0x97e,0x1500:0x97e,0x1514:0x9b8,0x1560:0x98e,
    0x1586:0xa70,0x1596:0x97e,0x15a8:0x97e,0x15ca:0x24dc,
    0x15d8:0xdaa,0x15e4:0x1e8a,0x208a:0x98e,0x20a4:0x98e,
    0x20cc:0xb04,0x20d4:0xaac,0x20e0:0x98e,0x2118:0x98e,
    0x2144:0x97e,0x214e:0x98e,0x2196:0x98e,0x2234:0xa70,
    0x2246:0x97e,0x22a2:0xabc,0x22ac:0xb04,0x22b4:0xaac,
    0x2536:0xdaa,0x2568:0xb04,0x2570:0xaac,0x28f2:0xaac,
})
EXTERNAL.update({a:n for n,(a,*_)in REGIONS.items()})
INCOMING={'native_audio_SpeechOpen':{0x2598},'native_audio_SpeechReadFrame':{0x261a,0x268e},'native_audio_SpeechDecode':{0x2598,0x261a,0x268e}}
LEGACY={0x209082c:0x2598,0x2090974:0x261a,0x209091c:0x268e,0x2090a1e:0x2598,0x2090b2e:0x261a,0x2090ad0:0x268e}
LEGACY.update({
    0x2090598:0xdce,0x2090746:0xdaa,0x2090b8e:0xdce,0x2090ba2:0xdce,
    0x2090bcc:0xdaa,0x2090bf8:0xdce,0x2090c08:0xdce,0x2090c10:0xdee,
    0x2090c20:0x1472,0x2090d46:0xdaa,0x2090d84:0xdaa,0x209103c:0xdaa,
    0x2091196:0xdaa,0x20912d6:0xdaa,0x20912ee:0xdaa,0x20913a0:0xdaa,
    0x20913b0:0xdaa,0x20913d8:0xdaa,0x20913ec:0xdaa,0x2091408:0xdce,
    0x209141c:0xdce,0x20914ee:0xdaa,0x209167c:0xdaa,0x20917bc:0xdaa,
    0x209185c:0xdce,0x20918c6:0xdaa,0x2091b2a:0xdaa,0x2091bc0:0xdaa,
    0x2091c10:0xdaa,0x2091c20:0xdaa,0x2091c36:0xdaa,0x2091c4a:0xdaa,
    0x2091ee0:0xdaa,0x2091f86:0xdaa,0x209226a:0xdaa,0x20924bc:0xdce,
})
# ROM-storage PCs appear shifted by OFFSET. Never rewrite them as direct
# ROM calls into RAM. Retained branches keep their original displacement.
COPIED={
    0x2001cfe:0x20022a0,0x2001e2a:0x20022a0,0x2001e46:0x20022c4,0x2002274:0x20021f0,
    0x20022ec:0x20022c4,0x200231e:0x20022a0,0x20024ca:0x20022c4,0x200261c:0x20022c4,
    0x2002970:0x20022c4,0x2002984:0x20022a0,0x2002b3c:0x20022a0,0x2002b6c:0x20022a0,
    0x2002b7e:0x20022c4,0x2002be2:0x20022c4,0x2002c6a:0x20022c4,0x2002fa8:0x20022a0,
    0x200315a:0x20022a0,0x2003522:0x20022c4,0x2003aae:0x20022c4,0x2003ab6:0x2002968,
    0x2003ace:0x20022e4,0x2003b24:0x200223c,0x2003cf8:0x20022a0,0x2003d9e:0x20022a0,
    0x2003db6:0x20022a0,
}
COPIED.update({0x2003abc:0x2002bd8,0x2003ac2:0x2002b76,0x2003ac8:0x2002c60,0x2003ad4:0x200314e,0x2003ae0:0x200351a})
LEGACY.update({0x2090c1a:0x1c58,0x2090c26:0x16e2,0x2090c2c:0x1680,0x2090c36:0x176a,0x2090c4c:0x2024})
LEGACY.update({
    0x20905c8:0xb04,0x20905f4:0x98e,0x2090614:0x9b8,0x209063e:0x98e,
    0x2090674:0x98e,0x2090698:0x98e,0x20906ae:0x98e,0x20906be:0x98e,
    0x20906d2:0x98e,0x20906e2:0x98e,0x20906f8:0x97e,0x2090702:0x98e,
    0x2090718:0x97e,0x209072c:0x98e,0x2090760:0x98e,0x2090778:0x98e,
    0x2090798:0x98e,0x20907ae:0x98e,0x20907c8:0x98e,0x20907e4:0x97e,
    0x20907f0:0x98e,0x2090ca4:0x98e,0x2090cfa:0x98e,0x2090d22:0x98e,
    0x2090dcc:0x97e,0x2090dde:0x98e,0x2090dfe:0x98e,0x2090e0a:0x98e,
    0x2090e1c:0x97e,0x2090e2a:0x98e,0x2090e3e:0x98e,0x2090ec0:0x9b8,
    0x2090efe:0xa70,0x2090f16:0x97e,0x2090f8a:0x98e,0x2090fb0:0x98e,
    0x2090fc8:0x9b8,0x2090fda:0x98e,0x2090ffe:0xa70,0x20910e4:0xb04,
    0x2091146:0xb70,0x2091164:0xa12,0x209116e:0x97e,0x2091178:0xb70,
    0x2091182:0xb70,0x20911ac:0x98e,0x20911da:0x97e,0x2091256:0xa12,
    0x2091282:0xa12,0x20914ba:0x97e,0x20914c8:0x98e,0x20914fc:0x97e,
    0x2091508:0x98e,0x2091590:0xa12,0x209159a:0x97e,0x20915dc:0xbec,
    0x2091620:0xb70,0x2091660:0x98e,0x20916a4:0xbec,0x20916c4:0xb70,
    0x20916fc:0x98e,0x2091714:0xa70,0x2091722:0x99e,0x2091730:0x98e,
    0x2091744:0x98e,0x209174c:0xa12,0x2091758:0x97e,0x2091768:0x98e,
    0x20917f0:0x98e,0x2091804:0x98e,0x2091814:0x9b8,0x2091820:0xc58,
    0x209186e:0x9b8,0x2091880:0x98e,0x20918ac:0x98e,0x20918e0:0xa12,
    0x20918ec:0x98e,0x2091902:0x98e,0x209192e:0xa70,0x2091940:0xa70,
    0x2091958:0x9b8,0x2091964:0xa70,0x209196e:0xa12,0x2091978:0x97e,
    0x209198c:0x97e,0x2091996:0x9b8,0x20919a4:0xa70,0x20919b4:0x98e,
    0x20919c6:0x9b8,0x2091a10:0xa70,0x2091a34:0x98e,0x2091a7a:0xa70,
    0x2091a84:0x97e,0x2091a90:0x9b8,0x2091ab4:0x98e,0x2091ac2:0xa70,
    0x2091acc:0x98e,0x2091ad8:0x98e,0x2091af0:0x9b8,0x2091b68:0xa70,
    0x2091b72:0x97e,0x2091c7c:0xa70,0x2091c88:0x98e,0x2091c92:0xa70,
    0x2091cac:0xbec,0x2091cd0:0x98e,0x2091cda:0x9b8,0x2091ce8:0xa12,
    0x2091cf2:0x97e,0x2091cfc:0x98e,0x2091d06:0xa12,0x2091d18:0xa70,
    0x2091d26:0xa70,0x2091d30:0x97e,0x2091d42:0xb70,0x2091d5c:0xbec,
    0x2091d66:0xb04,0x2091d84:0xbec,0x2091d8c:0xb04,0x2091daa:0xbe4,
    0x2091dc0:0xb70,0x2091e18:0xa70,0x2091e82:0x98e,0x2091e9c:0x98e,
    0x2091eb4:0x9b8,0x2091ec0:0xc58,0x2091ef8:0x98e,0x2091f4e:0x97e,
    0x2091f60:0x98e,0x2091fae:0x9b8,0x2091fba:0xa12,0x2091fc4:0x97e,
    0x2091fd0:0x98e,0x2091fe0:0x97e,0x2091ff0:0x98e,0x2092022:0x98e,
    0x2092032:0x98e,0x2092048:0x98e,0x209205e:0x98e,0x2092070:0x98e,
    0x2092088:0x98e,0x2092098:0x98e,0x20920a8:0x98e,0x20920be:0x97e,
    0x20920ce:0x98e,0x20920e6:0x98e,0x2092108:0x98e,0x2092122:0x97e,
    0x209213a:0x98e,0x209214a:0x98e,0x209215a:0x98e,0x209216e:0x98e,
    0x209217e:0x98e,0x209219a:0x98e,0x20921b0:0x98e,0x20921ea:0x98e,
    0x20921fa:0x98e,0x2092218:0x98e,0x2092234:0x98e,0x209229c:0x98e,
    0x20922e0:0xa12,0x209234e:0xb70,0x2092374:0xcce,0x209237e:0x98e,
    0x209238a:0xb04,0x20923b0:0xcce,0x20923bc:0xb04,0x20923d0:0x98e,
    0x20923dc:0xc58,0x20923e4:0xbec,0x20923ee:0xb04,0x20923f8:0xb70,
    0x209240a:0xb04,0x2092430:0xb04,0x2092474:0x9b8,0x2092486:0xb70,
    0x20924dc:0xa12,0x20924e6:0x97e,
})
COPIED.update({
    0x2001d14:0x2001e94,0x2001d1e:0x2001e84,0x2001d30:0x2001eae,0x2001d5a:0x20021c4,
    0x2001d66:0x2001e84,0x2001d74:0x2001ffa,0x2001d88:0x200214e,0x2001da8:0x20020da,
    0x2001dec:0x20020e6,0x2001df6:0x200211e,0x2001ec0:0x2001f08,0x2001f1e:0x2001eae,
    0x200200a:0x2002066,0x2002078:0x2001ffa,0x20020c4:0x2001f08,0x20020f6:0x2002066,
    0x200217a:0x20020e2,0x2002184:0x20020e2,0x20021a8:0x2001e74,0x2002200:0x2001eae,
    0x200220e:0x2001e84,0x2002220:0x2001e74,0x2002356:0x2001e84,0x200235c:0x2001e94,
    0x2002366:0x2002138,0x2002370:0x2001e84,0x200237e:0x2001eae,0x2002388:0x2002138,
    0x2002394:0x2001eae,0x200239e:0x200214e,0x20023b0:0x2001e74,0x20023ba:0x2001e84,
    0x20023ca:0x2001f08,0x20023d4:0x2001f8c,0x20023de:0x2001eae,0x2002406:0x2001e74,
    0x2002420:0x2001e84,0x2002436:0x2001e74,0x200244a:0x2001e84,0x2002468:0x2001e84,
    0x200247e:0x2001e84,0x200248e:0x2001eae,0x20024a2:0x2001e84,0x20024b2:0x2001e84,
    0x2002510:0x2001ffa,0x2002528:0x2001e74,0x2002554:0x2001f08,0x2002564:0x2001eae,
    0x200256e:0x2001e74,0x200257a:0x2001eae,0x2002586:0x2001eae,0x2002590:0x2001e74,
    0x20025a6:0x2001e74,0x20025b2:0x2001f08,0x20025c0:0x2001eae,0x20025ca:0x2001e74,
    0x20025d6:0x2001eae,0x20025e2:0x2001eae,0x20025ec:0x2001e74,0x20025f6:0x2001e74,
    0x200260c:0x2001e74,0x200262c:0x2001f08,0x2002684:0x2001eae,0x2002690:0x2001e84,
    0x200269a:0x2001eae,0x20026a4:0x2001e74,0x20026bc:0x20020e2,0x20026d6:0x2001e84,
    0x20026e2:0x20020be,0x20026ee:0x2001eae,0x20026f8:0x2001e74,0x2002710:0x2001ffa,
    0x2002746:0x2001e84,0x2002750:0x2002066,0x2002788:0x2001e84,0x2002798:0x2001e74,
    0x20027a4:0x2001f66,0x20027ae:0x2001e74,0x20027bc:0x2001e74,0x20027ca:0x2001e74,
    0x20027d2:0x2001e84,0x20027de:0x2001e74,0x20027ee:0x2001e84,0x200280a:0x2001e74,
    0x2002816:0x2001f66,0x2002820:0x2001e84,0x200282c:0x2001e74,0x200283a:0x2001e74,
    0x2002844:0x2001e74,0x2002850:0x2001e84,0x200285a:0x2001e84,0x2002864:0x2001e84,
    0x200286e:0x2001e84,0x200287e:0x2001e74,0x200288a:0x2001e84,0x2002894:0x2001e84,
    0x20028a6:0x2001e84,0x20028b2:0x2001e84,0x20028c4:0x2001e84,0x20028d2:0x2001e84,
    0x20028e2:0x2001e84,0x20028ee:0x2001f66,0x20028f8:0x2001e84,0x2002904:0x2001e74,
    0x2002912:0x2001e74,0x200291c:0x2001e74,0x2002928:0x2001e84,0x2002932:0x2001e84,
    0x200293c:0x2001e84,0x2002946:0x2001e74,0x2002952:0x2001e74,0x200299c:0x2001e84,
    0x20029ce:0x2001e74,0x20029d8:0x2001e74,0x20029fa:0x2001e84,0x2002a0a:0x2001eae,
    0x2002a16:0x2001e74,0x2002a20:0x2001e74,0x2002a42:0x2001eae,0x2002a64:0x2001e84,
    0x2002aa2:0x2001f66,0x2002aaa:0x2001e74,0x2002ab8:0x2001e74,0x2002afc:0x2001e74,
    0x2002b08:0x2001e74,0x2002c18:0x2001e84,0x2002c92:0x20021c4,0x2002c9e:0x2001ffa,
    0x2002cd4:0x2001ffa,0x2002d08:0x2002066,0x2002d64:0x2001f08,0x2002d78:0x2001f08,
    0x2002d82:0x2001e84,0x2002d8c:0x2001e74,0x2002dc4:0x2001f08,0x2002dd6:0x2001f08,
    0x2002de0:0x2001e74,0x2002e18:0x2001f08,0x2002e2c:0x2001f08,0x2002e36:0x2001e84,
    0x2002e40:0x2001e74,0x2002e94:0x2001f08,0x2002e9e:0x2001e84,0x2002eb0:0x2001f08,
    0x2002eba:0x2001e74,0x2002eda:0x2001e84,0x2002ef6:0x2001f08,0x2002f08:0x2001f08,
    0x2002f12:0x2001e74,0x2002f32:0x2001e84,0x2002f4e:0x2001f08,0x2002f62:0x2001f08,
    0x2002f6c:0x2001e84,0x2002f76:0x2001e74,0x2002f96:0x2001e84,0x2002fc8:0x20021c4,
    0x2002fd4:0x2001ffa,0x2002fe0:0x2001e84,0x2002ff2:0x2002066,0x2002ffe:0x2001f08,
    0x2003008:0x2001e74,0x2003014:0x2002066,0x2003020:0x2002066,0x2003034:0x2001e84,
    0x200304c:0x20020da,0x200305e:0x2001e84,0x200307c:0x2002066,0x20030a0:0x2001e84,
    0x20030ac:0x2002066,0x20030b8:0x2002066,0x20030ce:0x2001e84,0x20030e6:0x20020da,
    0x20030f8:0x2001e84,0x2003128:0x20021c4,0x2003134:0x2001ffa,0x200317e:0x20020da,
    0x200324e:0x2001ffa,0x200333a:0x20020e6,0x2003358:0x20020e6,0x200339e:0x2001f08,
    0x20033c0:0x2001e84,0x20033d4:0x2002066,0x20033de:0x2001e74,0x2003444:0x2001e84,
    0x2003454:0x2001e84,0x2003472:0x2001ffa,0x200348e:0x2001eae,0x2003498:0x2001e74,
    0x20034c0:0x2002066,0x20034fa:0x2001f66,0x200358c:0x2001e84,0x20035a0:0x2001e84,
    0x20035c4:0x2001ffa,0x20035d6:0x2001e84,0x20035f2:0x2001e84,0x2003618:0x2001e84,
    0x2003628:0x2001e74,0x2003640:0x2001e84,0x2003656:0x2001e74,0x2003660:0x2001e84,
    0x200367a:0x2001e84,0x2003686:0x2001e84,0x20036a0:0x2001e74,0x20036ac:0x2001e84,
    0x20036cc:0x2001e84,0x2003704:0x2001e74,0x2003780:0x2001f66,0x2003790:0x2001e74,
    0x20037c8:0x2001f66,0x20037d8:0x2001e74,0x200382a:0x2001ffa,0x200386e:0x2002066,
    0x200388a:0x20020da,0x200389c:0x2001e84,0x20038bc:0x2001e84,0x20038c6:0x20020e6,
    0x20038e4:0x2001f8c,0x20038ee:0x2001eae,0x20038fe:0x2001e74,0x2003930:0x2001e84,
    0x20039f0:0x2001e84,0x2003a04:0x2001e74,0x2003a66:0x2001ffa,0x2003c50:0x20021c4,
    0x2003c5e:0x2001ffa,0x2003c6a:0x2002066,0x2003c7a:0x2002066,0x2003c8c:0x2001e84,
    0x2003ca4:0x20020da,0x2003cb6:0x2001e84,0x2003d74:0x2001ffa,
})
LEGACY.update({
    0x2090ce8:0x1e8a,0x2090f6a:0x170a,0x2090f76:0x16a4,0x2091014:0xaac,
    0x20910da:0xabc,0x20910ec:0xaac,0x2091156:0x274e,0x2091232:0x27ec,
    0x20912be:0x27ec,0x20915e4:0xabc,0x209164c:0x1e8a,0x20916ac:0xabc,
    0x209183a:0x1660,0x2091a50:0xabc,0x2091b9c:0x24dc,0x2091bb0:0x24dc,
    0x2091bce:0x1e8a,0x2091be2:0x1e8a,0x2091c5a:0x800,0x2091cc4:0x1c2c,
    0x2091d50:0xabc,0x2091d72:0xae0,0x2091d98:0xabc,0x2091db6:0xae0,
    0x2091dca:0x235a,0x2091e5c:0x27ec,0x2091fa4:0x1c2c,0x2092326:0xae0,
    0x2092392:0xaac,0x20923c4:0xaac,0x2092400:0x1ac0,0x2092412:0xaac,
})
COPIED.update({
    0x2001d50:0x2001fd6,0x2001d7c:0x2001fa2,0x2001dd0:0x2001fd6,0x2001dd8:0x2001fa2,
    0x2001e02:0x2001fd6,0x2001e78:0x2001e54,0x2001e88:0x2001e54,0x2001f7a:0x2001e54,
    0x2001fa6:0x2001fb2,0x200219c:0x2001fd6,0x20024e0:0x2001fa2,0x2002518:0x2001fa2,
    0x20026cc:0x2003122,0x2002718:0x2001fa2,0x2002730:0x2003850,0x2002760:0x2002d22,
    0x2002b2c:0x20039d2,0x2002b48:0x2003380,0x2002cae:0x200308a,0x2002cca:0x2001fb2,
    0x2002d14:0x20034b2,0x2003072:0x2001fd6,0x200310c:0x2001fd6,0x2003142:0x200308a,
    0x2003194:0x2001fd6,0x20031b0:0x2001fb2,0x20031b8:0x2001fa2,0x20031fe:0x2001fd6,
    0x2003236:0x20034b2,0x2003260:0x2001fb2,0x200326a:0x2001fd6,0x2003296:0x2001fd6,
    0x20032ee:0x2001fb2,0x2003308:0x2001fd6,0x2003332:0x2001fb2,0x2003350:0x2001fd6,
    0x200347a:0x2001fa2,0x20034d8:0x2001fd6,0x200350e:0x2001fb2,0x20035cc:0x2001fa2,
    0x2003820:0x2001fb2,0x2003832:0x2001fa2,0x20038b0:0x2001fd6,0x2003972:0x2001fb2,
    0x2003990:0x2001fb2,0x20039ae:0x2001fa2,0x2003a6e:0x2001fa2,0x2003cca:0x2001fd6,
    0x2003d6a:0x2001fd6,0x2003d7c:0x2001fa2,0x2003df0:0x2001fa2,
})
LEGACY.update({
    0x2090d76:0x1856,0x2090e8e:0x23de,0x2090eb2:0x1048,0x2090f62:0x1182,
    0x2091062:0x197e,0x209134a:0x1c70,0x2091b18:0x1f0a,0x2091bf2:0x1dc0,
    0x2091c00:0x1dc0,
})
COPIED.update({
    0x2002708:0x20034e6,0x2002726:0x2002c76,0x2002cbe:0x20034e6,0x2002daa:0x20032b6,
    0x2002dfe:0x20032b6,0x2002e5c:0x20032b6,0x2002e66:0x20032b6,0x2003246:0x20034e6,
    0x20032be:0x20031d4,0x20032ce:0x20031d4,
})
LEGACY.update({
    0x2090d58:0x149a,0x2090e72:0x1278,0x2091078:0xe10,0x209112c:0x204c,
    0x209184c:0x149a,
})
# Internal calls in replaced ROM bodies. Verify both the original LMA and its IRAM target.
COPIED.update({
    0x2001d42:0x2001f84,
    0x2001dc8:0x2001f84,
    0x2001de2:0x2001f84,
    0x20024d8:0x20021e6,
    0x2002506:0x20021e6,
    0x200273a:0x2001f84,
    0x2002c88:0x20021e6,
    0x2002cec:0x20021e6,
    0x2002d00:0x2001f84,
    0x2003068:0x2001f84,
    0x2003102:0x2001f84,
    0x200318a:0x2001f84,
    0x20031a8:0x2001f84,
    0x20031e4:0x2001f84,
    0x20031f6:0x2001f84,
    0x200328c:0x2001f84,
    0x20033ca:0x2001f84,
    0x2003468:0x2001f84,
    0x20034ce:0x2001f84,
    0x20034ee:0x2001f84,
    0x2003504:0x2001f84,
    0x20035bc:0x2001f84,
    0x2003808:0x2001f84,
    0x2003816:0x2001f84,
    0x200385e:0x2001f84,
    0x20038a6:0x2001f84,
    0x2003968:0x2001f84,
    0x2003988:0x2001f84,
    0x2003a5c:0x20021e6,
    0x2003cc0:0x2001f84,
    0x2003d4a:0x2001f84,
    0x2003d60:0x20021e6,
    0x2003de8:0x2001f84,
})
def verify_intra_overlay(ins,destinations):
    target=COPIED[ins.address]
    require(ins.relative and ins.base=='call'and ins.target==target and
        destinations.get(target)==target-OFFSET,'bad copied vector edge')
def sha(blob):return hashlib.sha256(blob).hexdigest()
def require(test,message):
    if not test:raise ValueError('speech overlay: '+message)
def active(spec):
    rows=[f for f in spec['functions']if f['name']in REGIONS or 'fixed_speech_entry'in f]
    if not rows:return False
    require(rows==PROFILE,'incorrect profile')
    import iram_idle
    require(iram_idle.active(spec),'requires qualified bootstrap')
    providers={f['name']:int(f['start'],16)for f in spec['functions']}
    require(set(INCOMING)|{'native_audio_InstallSpeechDecoder'}<=providers.keys(),'decoder loader or high callers absent')
    for n,a in IMPORTS.items():
        require(int(spec['imports'].get(n,'0'),16)==a or providers.get(n)==a or providers.get(n)==a+OFFSET,'missing qualified dependency '+n)
    for table in ('imports','bindings'):
        for n,v in spec[table].items():
            require(n not in REGIONS,'provider must be defined in the ELF')
            if v.startswith('0x'):
                a=int(v,16)
                require(not(inside(a)or inside(a-OFFSET)),'unexpected numeric binding')
    return True

def cut_assembly(text):
    marker=lambda at:list(re.finditer(r'^ [^\n]+ ; '+format(at,'08x')+r' ',text,re.M))
    for i,(a,z)in reversed(list(enumerate(RANGES))):
        left,=marker(a+OFFSET);right,=marker(z+OFFSET)
        first,last=left.start(),right.start()
        gap=text[first:last]
        require('.section'not in gap and len(gap.splitlines())==(z-a)//2,'unexpected original instruction count')
        require(gap.splitlines()[-1].endswith('ret'),'cut does not end at RET')
        text=text[:first]+f'.section .native_after_speech_{i},"ax",@progbits\n'+text[last:]
    return tables.cut(text)

def layout(text,whole):
    if whole:
        anchor=' .native_after_idle : { *(.native_after_idle) }'
        require(text.count(anchor)==1,'missing owner')
        insert=''
        for i,(a,z)in enumerate(RANGES):
            insert+=f'\n ASSERT(. == {a+OFFSET:#x}, "speech range start")\n . = {z+OFFSET:#x};\n'
            insert+=f' .native_after_speech_{i} : {{ *(.native_after_speech_{i}) }}'
        text=text.replace(anchor,anchor+insert)
    marker=' /DISCARD/ :'
    require(text.count(marker)==1,'linker anchor')
    for n,(a,z,size,*_) in REGIONS.items():
        sec='.c_'+n
        require(sec not in text and n+' ='not in text,'duplicate linker symbol')
        rule=f''' {sec} {a:#x} : AT({a+OFFSET:#x}) {{ KEEP(*({sec})) }}
 ASSERT(LOADADDR({sec}) == {a+OFFSET:#x}, "speech load address")
 ASSERT(SIZEOF({sec}) == {size}, "speech extent")
 ASSERT({n} == {a:#x}, "speech entry")
'''
        if a<0x2144 and z>0x1414:
            # The same IRAM is repopulated by the launcher during power-off.
            # Distinct OVERLAY clauses allow independent LMAs without relaxing
            # the linker's global address checks.
            rule=f' OVERLAY {a:#x} : AT({a+OFFSET:#x}) {{ {sec} {{ KEEP(*({sec})) }} }}\n'+rule.split('\n',1)[1]
        text=text.replace(marker,rule+marker)
    return tables.layout(text,whole)
def call(blob,p,pc):
    a,b,w=struct.unpack_from('<HHH',blob,p)
    require(a&0xe000==b&0xe000==0xc000 and w&0xfe00==0x1c00,'non-CALL transfer')
    return (pc+4+displacement(w,(a&8191,b&8191)))&0xffffffff

def check_block(body,targets,*,isolated=False):
    require(len(body)==LAST-FIRST,'wrong overlay block extent')
    for n,(a,z,size,stack,digest,args) in REGIONS.items():
        code=bytearray(body[a-FIRST:a-FIRST+size])
        for pc,orig in OUTGOING.items():
            if a<=pc<z:
                target=0x90c if orig==0x90c else targets[EXTERNAL[orig]]
                require(call(code,pc-a,pc)==target,'bad outgoing CALL')
                # Mask relocation bytes only after checking all surviving
                # linker fields. The low EXT bits preserve displacement bits 22..24,
                # and a delayed CALL would change the return/slot semantics.
                spare=((target-pc-4)>>22)&7 if isolated else (7 if target<pc+4 else 0)
                require(code[pc-a]&7==spare and
                        code[pc-a+5]==0x1c,'noncanonical speech CALL')
                code[pc-a:pc-a+6]=bytes(6)
        require(sha(code)==digest and not any(body[a-FIRST+size:z-FIRST]),'instructions or padding changed: '+n)
def check_payload(body,targets):
    masked=bytearray(body[0x1cf6:0x468a])
    for a,z in RANGES:masked[a-0x800:z-0x800]=bytes(z-a)
    require(sha(masked)==STENCIL,'unexpected changes outside qualified speech slots')
    check_block(body[LMA-0x2000000:END-0x2000000],targets)
def inspect(elf,relocations=None,*,isolated=False):
    path=Path(elf);data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF32 required')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def readname(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    block=bytearray(LAST-FIRST);indices={};targets={};funcs={};entries=[]
    for n,(a,z,size,*_) in REGIONS.items():
        (index,sec),=[(i,s)for i,s in enumerate(secs)if readname(st,s[0])=='.c_'+n]
        require(sec[1:4]==(1,6,a)and sec[5]==size,'section, flags, VMA or extent')
        slot=sec[4]
        load,=[r for r in segs if r[0]==1 and r[1]<=slot and slot+size<=r[1]+r[4]]
        require(load[2]+slot-load[1]==a and load[3]+slot-load[1]==a+OFFSET and load[6]==5,'load mapping')
        indices[n]=index
        code=data[slot:slot+size]
        block[a-FIRST:a-FIRST+size]=code
        entries.append(dict(name=n,section='.c_'+n,VMA=hex(a),LMA=hex(a+OFFSET),bytes=size,sha256=sha(code)))
    import iram_power as power
    local_overflow=[]
    for tab in secs:
        if tab[1]in (4,9)and tab[7]in indices.values():
            sec=secs[tab[7]];a=sec[3]
            require(tab[1]==4 and tab[5]==36*sum(a<=pc<a+sec[5]for pc in OUTGOING),'unexpected relocation')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=readname(tab[6],k)
            if n in REGIONS:
                length_expected=0x10c if REGIONS[n][0]==0x800 else REGIONS[n][2]
                require((at,length,info,idx)==(REGIONS[n][0],length_expected,18,indices[n]),'entry not section-defined')
            if n=='speech_overflow':local_overflow.append((at,length,info,idx))
            elif info==2 and inside(at):
                import iram_power as power
                require((n,at,at+length) in {row[:3]for row in power.REGIONS[1:]}
                        and idx<sn and readname(st,secs[idx][0])==power.SECTION,
                        'unexpected local alias of a speech slot')
            if n in IMPORTS or n in REGIONS:
                require(n not in targets,'duplicate symbol')
                if n in IMPORTS and at!=IMPORTS[n]:
                    lower,upper=(0x2700000,0x27e0000) if isolated else (0x2000000,0x2400000)
                    require(info==18 and 0<idx<sn and lower<=at<upper,'invalid helper replacement')
                targets[n]=at
            if info==18 and idx<sn and idx:
                sy=secs[idx];funcs[n]=(at,length,sy[4]+at-sy[3])
                if n==power.NAME:
                    require(at==power.VMA and length==power.REGIONS[0][2]-power.VMA and
                            readname(st,secs[idx][0])==power.SECTION,'invalid power entry')
                elif n in power.wake.REGIONS:
                    require((at,length)==(power.wake.REGIONS[n][0],power.wake.REGIONS[n][2])
                            and readname(st,secs[idx][0])=='.c_'+n,'invalid wake entry')
                elif n not in REGIONS:require(not(inside(at)or inside(at-OFFSET)),'unclassified alias')
    require(local_overflow==[(0x90c,28,2,indices['native_audio_iram_Reflection'])],'shared saturation exit')
    require(REGIONS.keys()<=funcs.keys(),'missing C entries')
    check_block(block,targets,isolated=isolated)
    if relocations is None:relocations=json.loads(path.with_suffix('.relocations.json').read_bytes())['records']
    incoming=[];outgoing={};helpers=[]
    for r in relocations:
        pc=int(r['address'],16);n=r['symbol'];target=int(r['corrected_target'],16)
        if pc==0x1592 and n==power.AUDIO:
            require(target==funcs[n][0] and pc not in OUTGOING,'power CALL collision')
            continue
        if inside(pc):
            if OUTGOING[pc]==0x90c:
                require(n==''and target==int(r['symbol_target'],16)==0x90c,'shared local saturation CALL')
            else:require(n==EXTERNAL[OUTGOING[pc]] and target==targets[n],'bad internal CALL')
            outgoing[pc]=n
        elif n in REGIONS:
            if not 0x2598<=target<0x274e:
                caller,=[k for k in funcs if funcs[k][0]<=pc<sum(funcs[k][:2])]
                a,length,p=funcs[caller]
                require(target==call(data,p+pc-a,pc)==targets[n],'wrong vector caller')
                helpers.append(dict(caller=caller,site=hex(pc),callee=n,target=hex(target)))
                continue
            caller,=[k for k in INCOMING if funcs[k][0]<=pc<sum(funcs[k][:2])]
            a,length,p=funcs[caller]
            require(target==call(data,p+pc-a,pc)==targets[n] and target in INCOMING[caller],'unqualified caller')
            incoming.append(dict(caller=caller,site=hex(pc),callee=n,target=hex(target)))
    require(len(incoming)==6 and {k:{int(r['target'],16)for r in incoming if r['caller']==k}for k in INCOMING}==INCOMING,'caller set')
    require(set(outgoing)==set(OUTGOING),'missing relocation')
    return bytes(block),dict(data=tables.inspect(elf)[1],entries=entries,sha256=sha(block),incoming=incoming,helpers=helpers,targets={n:hex(v)for n,v in targets.items()})
def extract_probe(binary,code):
    # After optional power extraction the probe starts with the idle leaf.
    # Preserve both previous gap checks. Remove only verified speech bytes.
    off=LMA-0x2001b9c
    full=bytearray(binary.read_bytes())
    require(full[off:off+len(code)]==code,'prelink speech bytes differ')
    full[off:off+len(code)]=bytes(len(code))
    tables.extract(binary,full)
    binary.write_bytes(full)
def verify_image(elf,probe,stock,rebuilt,expected,opcodes,relocations):
    code,proof=inspect(elf,relocations)
    require(code==inspect(probe)[0],'prelink vs image mismatch')
    require(sha(stock[0x1cf6:0x468a])==ORIG and expected[0x1cf6:0x468a]==stock[0x1cf6:0x468a],'original staging bytes or unclassified edits')
    require(all(stock.find(struct.pack('<I',a+OFFSET))<0 for a,*_ in REGIONS.values()),'unclassified ROM pointer')
    for a,z in RANGES:
        expected[OFFSET+a-0x2000000:OFFSET+z-0x2000000]=code[a-FIRST:z-FIRST]
    check_payload(rebuilt,{n:int(v,16)for n,v in proof['targets'].items()})
    overlay=Image(rebuilt[0x1cf6:0x468a],0x800,0x800,0x3194,opcodes)
    for site,original in COPIED.items():
        pc=site-OFFSET
        if inside(pc):continue
        x=overlay.decode(pc)
        require(x.relative and x.base=='call'and x.target==original-OFFSET,'retained copied CALL changed')
    proof['copied_internal_CALL_sites']=len(COPIED)
    require(rebuilt[0x1cf6:0x468a]==expected[0x1cf6:0x468a],'staging mismatch')
    main=Image(rebuilt,0x2000000,0x2000000,0x2000000+len(rebuilt),opcodes)
    for at,target in LEGACY.items():
        x=main.decode(at)
        require(x.relative and x.base=='call'and x.target==target and stock[at-0x2000000:x.end-0x2000000]==rebuilt[at-0x2000000:x.end-0x2000000],'legacy caller changed')
    proof['data']=tables.verify(elf,probe,stock,rebuilt)
    proof['staged_sha256']=sha(rebuilt[0x1cf6:0x468a])
    return proof
def _linked_pair(built,pair):
    # Cache only within a single stack audit. Recheck both input digests on
    # every use. No reuse between profiles, layouts or invocations.
    paths=(built/'system-C.elf',built/'C/C-probe.elf')
    pins=tuple(sha(path.read_bytes()) for path in paths)
    if pair and pair.get('inputs')==pins:
        return pair['result']
    code,proof=inspect(paths[0])
    require(code==inspect(paths[1])[0],'stack linked/probe mismatch')
    require(pins==tuple(sha(path.read_bytes()) for path in paths),'ELF changed while inspecting')
    if pair is not None:
        pair.update(inputs=pins,result=(code,proof))
    return code,proof

def audit_stack(name,spec,root,folder,built,body,opcodes,targets,pair=None):
    from c_type_introspection import parse_one
    from audit_c_stack import own_frame
    a,z,size,frame,digest,args=REGIONS[name]
    require(active(spec)and targets[name]==a,'wrong target')
    folder.mkdir(parents=True,exist_ok=True)
    decl=parse_one(root/source_file(a),folder,False)
    row,=[r for r in decl['declarations']if r['name']==name and r['definition']]
    require(row['signature']=={'return':return_type(a),'parameters':list(args),'variadic':False,'unspecified_parameters':False}
          and 'NakedAttr'not in row['attributes']and not row['noreturn'],'ABI')
    check_payload(body,targets)
    code,proof=_linked_pair(built,pair)
    require(all(code[p-FIRST:q-FIRST]==body[OFFSET+p-0x2000000:OFFSET+q-0x2000000]for p,q in RANGES),'stack ELF/image mismatch')
    image=Image(code,FIRST,FIRST,LAST,opcodes)
    info=own_frame(image,a,0x90c if a==0x800 else a+size)
    if a==0x800:
        helper=own_frame(image,0x90c,0x928)
        require(helper['machine_own_frame_max_bytes']==0 and helper['balanced_exit_paths']==1,'saturation helper stack')
        info['speech_overflow']=helper
    require(info['machine_own_frame_max_bytes']==frame and info['balanced_exit_paths']==MATH_EXITS.get(a,1),'incorrect stack frame')
    if a in (0x1472,0x2608,0x261a):
        require(not row['contains_inline_assembly'],'unexpected assembly in pure C speech entry')
    if a==0x2608:
        require(sha((root/'native_speech_overlay.h').read_bytes().replace(b'\r\n',b'\n'))==
                '04233755f0fe29ca85eca54afcaca8533d49e2ac2557580253d3c9e42dbfc826','speech overlay member layout changed')
        # Its zero result is consumed directly by the low reset routine.
        require(sha((root/'native_speech_kernel.h').read_bytes().replace(b'\r\n',b'\n'))==
                '58cc0b4ac3bcef28b15e5171fa2987a40c9bc0738c71644d961947cef4a2ec08','speech kernel prototypes changed')
        require(sha((root/'speech_reset.c').read_bytes().replace(b'\r\n',b'\n'))==
                '255c3639d6738a9aedb510527cbafc854d2ea5c8d0e466e06d80811a05bef788','speech reset return contract changed')
    if name in CPU_KINDS:
        kind,ops=CPU_OPERATIONS[a]
        require(row['contains_inline_assembly'] and not decl['function_references'] and
                not decl['compiler_implicit_intrinsics'] and
                {r['name']for r in decl['declarations']if r['definition']}==set(CPU_KINDS),'arithmetic CPU definitions')
        require(sha((root/source_file(a)).read_bytes().replace(b'\r\n',b'\n'))==
                '51ae88bca5ef7f5d604db36de7d074fa1ec4449b69e4a23a8fdd9f59592be26c','arithmetic source pin')
        require(struct.unpack_from('<'+'H'*(len(ops)+2),code,a-FIRST)==ops+(0x8c14,0x0640)
                and size==2*(len(ops)+2) and z-a==size and not frame,'arithmetic instruction template')
        info.update(kind=kind,CPU_assembly_bytes=2*len(ops),exact_CPU_instruction_template_verified=True,
                    CPU_assembly_only_no_C_body=False,typed_C_return_shift=True)
    info['fixed_IRAM_speech']=next(r for r in proof['entries']if r['name']==name)
    return info
