"""Query the known learning-machine USB hub port, without resets/driver changes.

--request-descriptor additionally requests the standard device descriptor once.
It sends no vendor, storage, file, firmware-write or configuration requests.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import datetime
import json
from pathlib import Path
import struct
import time
import uuid


class GUID(C.Structure):
    _fields_ = [('raw', C.c_ubyte * 16)]


class Interface(C.Structure):
    _fields_ = [('size', W.DWORD), ('guid', GUID), ('flags', W.DWORD), ('reserved', C.c_void_p)]


class DevInfo(C.Structure):
    _fields_ = [('size', W.DWORD), ('guid', GUID), ('instance', W.DWORD), ('reserved', C.c_void_p)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hub', required=True, help='Exact known hub instance ID')
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--request-descriptor', action='store_true')
    a = p.parse_args()
    if not 1 <= a.port <= 127:
        p.error('port must be 1..127')
    s, k = C.WinDLL('setupapi', use_last_error=True), C.WinDLL('kernel32', use_last_error=True)
    s.SetupDiGetClassDevsW.argtypes = [C.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD]
    s.SetupDiGetClassDevsW.restype = W.HANDLE
    s.SetupDiEnumDeviceInterfaces.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(GUID), W.DWORD, C.POINTER(Interface)]
    s.SetupDiGetDeviceInterfaceDetailW.argtypes = [W.HANDLE, C.POINTER(Interface), C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.POINTER(DevInfo)]
    s.SetupDiGetDeviceInstanceIdW.argtypes = [W.HANDLE, C.POINTER(DevInfo), W.LPWSTR, W.DWORD, C.POINTER(W.DWORD)]
    s.SetupDiDestroyDeviceInfoList.argtypes = [W.HANDLE]
    k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    k.CreateFileW.restype = W.HANDLE
    k.DeviceIoControl.argtypes = [W.HANDLE, W.DWORD, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD, C.POINTER(W.DWORD), C.c_void_p]
    k.CloseHandle.argtypes = [W.HANDLE]
    guid = GUID()
    C.memmove(C.byref(guid), uuid.UUID('f18a0e88-c30c-11d0-8815-00a0c906bed8').bytes_le, 16)
    invalid = C.c_void_p(-1).value
    devices = s.SetupDiGetClassDevsW(C.byref(guid), None, None, 0x12)
    if devices == invalid:
        raise C.WinError(C.get_last_error())
    handle = None
    try:
        for i in range(256):
            interface = Interface(); interface.size = C.sizeof(interface)
            if not s.SetupDiEnumDeviceInterfaces(devices, None, C.byref(guid), i, C.byref(interface)):
                if C.get_last_error() == 259:
                    break
                raise C.WinError(C.get_last_error())
            size = W.DWORD()
            s.SetupDiGetDeviceInterfaceDetailW(devices, C.byref(interface), None, 0, C.byref(size), None)
            buf = C.create_string_buffer(size.value)
            C.cast(buf, C.POINTER(W.DWORD))[0] = 8 if C.sizeof(C.c_void_p) == 8 else 6
            info = DevInfo(); info.size = C.sizeof(info)
            if not s.SetupDiGetDeviceInterfaceDetailW(devices, C.byref(interface), buf, size, C.byref(size), C.byref(info)):
                raise C.WinError(C.get_last_error())
            identity = C.create_unicode_buffer(512)
            if not s.SetupDiGetDeviceInstanceIdW(devices, C.byref(info), identity, 512, None):
                raise C.WinError(C.get_last_error())
            if identity.value.upper() != a.hub.upper():
                continue
            handle = k.CreateFileW(C.wstring_at(C.addressof(buf) + 4), 0, 3, None, 3, 0, None)
            if handle == invalid:
                handle = None
                raise C.WinError(C.get_last_error())
            break
        if handle is None:
            raise RuntimeError('Exact target hub not found')
        def query(code, payload):
            buf = C.create_string_buffer(max(4096, len(payload)))
            C.memmove(buf, payload, len(payload))
            returned = W.DWORD(); start = time.monotonic()
            ok = k.DeviceIoControl(handle, code, buf, len(buf), buf, len(buf), C.byref(returned), None)
            error = 0 if ok else C.get_last_error()
            return {'success': bool(ok), 'winerror': error, 'error': C.FormatError(error).strip() if error else '',
                    'seconds': time.monotonic() - start, 'returned': returned.value,
                    'hex': buf.raw[:returned.value].hex()}
        result = {'observed_at': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
                  'hub': a.hub, 'port': a.port, 'scope': __doc__}
        connection = query(0x220448, struct.pack('<I', a.port))
        result['connection'] = connection
        raw = bytes.fromhex(connection['hex'])
        if connection['success'] and len(raw) >= 35:
            address, pipes, status = struct.unpack_from('<HII', raw, 25)
            connection.update(device_descriptor=raw[4:22].hex(), configuration=raw[22], speed=raw[23],
                              address=address, open_pipes=pipes, status=status)
        if a.request_descriptor:
            request = struct.pack('<IBBHHH', a.port, 0x80, 6, 0x0100, 0, 18)
            response = query(0x220410, request)
            data = bytes.fromhex(response['hex'])[12:]
            response['descriptor_hex'] = data.hex()
            response['valid_device_descriptor'] = response['success'] and len(data) >= 18 and data[:2] == b'\x12\x01'
            result['descriptor_request'] = response
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
        print(json.dumps(result, indent=2))
    finally:
        if handle is not None:
            k.CloseHandle(handle)
        s.SetupDiDestroyDeviceInfoList(devices)


if __name__ == '__main__':
    main()
