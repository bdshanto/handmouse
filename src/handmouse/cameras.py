"""Lists the connected cameras by name.

OpenCV's DirectShow backend numbers cameras in the order DirectShow lists them, so the names
come from the same list, read through COM with ctypes. No extra package is needed.
"""

from __future__ import annotations

import ctypes
import sys
import uuid

MAX_CAMERAS = 10  # numbers offered when the names cannot be read

_CLSID_SYSTEM_DEVICE_ENUM = "{62BE5D10-60EB-11D0-BD3B-00A0C911CE86}"
_IID_ICREATE_DEV_ENUM = "{29840822-5B84-11D0-BD3B-00A0C911CE86}"
_CLSID_VIDEO_INPUT_CATEGORY = "{860BB310-5D01-11D0-BD3B-00A0C911CE86}"
_IID_IPROPERTY_BAG = "{55272A00-42CB-11CE-8135-00AA004BB851}"
_CLSCTX_INPROC_SERVER = 1
_COINIT_APARTMENTTHREADED = 2
_RPC_E_CHANGED_MODE = -2147417850  # COM was already started on this thread in another mode
_VT_BSTR = 8
# Places of the methods in each COM interface's table of functions.
_RELEASE = 2
_CREATE_CLASS_ENUMERATOR = 3  # ICreateDevEnum
_NEXT = 3  # IEnumMoniker
_BIND_TO_STORAGE = 9  # IMoniker
_READ = 3  # IPropertyBag


class _Guid(ctypes.Structure):
    _fields_ = [("bytes", ctypes.c_ubyte * 16)]

    def __init__(self, text: str) -> None:
        super().__init__()
        ctypes.memmove(self.bytes, uuid.UUID(text).bytes_le, 16)


class _Variant(ctypes.Structure):
    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("reserved", ctypes.c_ushort * 3),
        ("value", ctypes.c_void_p),  # a BSTR when vt is VT_BSTR
        ("rest", ctypes.c_void_p),
    ]


def _method(pointer: ctypes.c_void_p, place: int, *argtypes: object) -> ctypes._CFuncPtr:
    """A method of the COM object at ``pointer``, as a callable."""
    table = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    function = prototype(table[place])
    return lambda *args: function(pointer, *args)


def _release(pointer: ctypes.c_void_p) -> None:
    if pointer:
        _method(pointer, _RELEASE)()


def _friendly_name(moniker: ctypes.c_void_p, oleaut32: ctypes.WinDLL) -> str:
    bag = ctypes.c_void_p()
    iid = _Guid(_IID_IPROPERTY_BAG)
    bind = _method(
        moniker,
        _BIND_TO_STORAGE,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(_Guid),
        ctypes.POINTER(ctypes.c_void_p),
    )
    if bind(None, None, ctypes.byref(iid), ctypes.byref(bag)) < 0:
        return ""
    try:
        value = _Variant()
        read = _method(bag, _READ, ctypes.c_wchar_p, ctypes.POINTER(_Variant), ctypes.c_void_p)
        if read("FriendlyName", ctypes.byref(value), None) < 0:
            return ""
        try:
            return ctypes.wstring_at(value.value) if value.vt == _VT_BSTR else ""
        finally:
            oleaut32.VariantClear(ctypes.byref(value))
    finally:
        _release(bag)


def camera_names() -> list[str]:
    """Names of the connected cameras, by camera number. Empty if they cannot be read."""
    if sys.platform != "win32":
        return []
    try:
        return _directshow_names()
    except OSError:
        return []


def _directshow_names() -> list[str]:
    ole32 = ctypes.WinDLL("ole32")
    oleaut32 = ctypes.WinDLL("oleaut32")
    started = ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED)
    if started < 0 and started != _RPC_E_CHANGED_MODE:
        return []
    devices, enumerator = ctypes.c_void_p(), ctypes.c_void_p()
    names: list[str] = []
    try:
        clsid, iid = _Guid(_CLSID_SYSTEM_DEVICE_ENUM), _Guid(_IID_ICREATE_DEV_ENUM)
        if (
            ole32.CoCreateInstance(
                ctypes.byref(clsid),
                None,
                _CLSCTX_INPROC_SERVER,
                ctypes.byref(iid),
                ctypes.byref(devices),
            )
            < 0
        ):
            return []
        category = _Guid(_CLSID_VIDEO_INPUT_CATEGORY)
        create = _method(
            devices,
            _CREATE_CLASS_ENUMERATOR,
            ctypes.POINTER(_Guid),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_ulong,
        )
        if create(ctypes.byref(category), ctypes.byref(enumerator), 0) != 0:
            return []  # S_FALSE: no cameras
        next_moniker = _method(
            enumerator,
            _NEXT,
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_ulong),
        )
        while len(names) < 100:
            moniker, fetched = ctypes.c_void_p(), ctypes.c_ulong()
            if next_moniker(1, ctypes.byref(moniker), ctypes.byref(fetched)) != 0:
                break
            try:
                names.append(_friendly_name(moniker, oleaut32))
            finally:
                _release(moniker)
        return names
    finally:
        _release(enumerator)
        _release(devices)
        if started >= 0:
            ole32.CoUninitialize()


def camera_choices(names: list[str], current: int) -> list[tuple[int, str]]:
    """(number, label) for each camera to offer, always including the ``current`` one."""
    if names:
        choices = [(i, f"{i}: {name or f'Camera {i}'}") for i, name in enumerate(names)]
    else:
        choices = [(i, f"Camera {i}") for i in range(MAX_CAMERAS)]
    if all(number != current for number, _ in choices):
        choices.append((current, f"{current}: not connected"))
    return choices
