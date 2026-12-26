"""Appels aux bibliothèques de Windows, avec leurs types.

Sans les types, une adresse de 64 bits serait coupée en deux.
"""

import ctypes
from typing import Any

HANDLE = ctypes.c_void_p
NUMBER = ctypes.c_uint32
TEXT = ctypes.c_wchar_p
_KEPT: dict[str, Any] = {}
_KERNEL = {
    "GetSystemDirectoryW": (NUMBER, [TEXT, NUMBER]),
    "CreateJobObjectW": (HANDLE, [HANDLE, TEXT]),
    "AssignProcessToJobObject": (NUMBER, [HANDLE, HANDLE]),
    "TerminateJobObject": (NUMBER, [HANDLE, NUMBER]),
    "CloseHandle": (NUMBER, [HANDLE]),
    "LocalFree": (HANDLE, [HANDLE]),
    "GetCurrentProcess": (HANDLE, []),
    "GetCurrentThreadId": (NUMBER, []),
    "OpenProcess": (HANDLE, [NUMBER, NUMBER, NUMBER]),
    "TerminateProcess": (NUMBER, [HANDLE, NUMBER]),
    "WaitForSingleObject": (NUMBER, [HANDLE, NUMBER]),
    "GetProcessTimes": (NUMBER, [HANDLE, *[HANDLE] * 4]),
    "K32GetProcessMemoryInfo": (NUMBER, [HANDLE, HANDLE, NUMBER]),
    "QueryFullProcessImageNameW": (NUMBER, [HANDLE, NUMBER, TEXT, HANDLE]),
    "CreateToolhelp32Snapshot": (HANDLE, [NUMBER, NUMBER]),
    "Process32FirstW": (NUMBER, [HANDLE, HANDLE]),
    "Process32NextW": (NUMBER, [HANDLE, HANDLE]),
    "CreateFileW": (HANDLE, [TEXT, NUMBER, NUMBER, HANDLE, NUMBER, NUMBER, HANDLE]),
    "GetModuleHandleW": (HANDLE, [TEXT]),
    "GlobalLock": (HANDLE, [HANDLE]),
    "GlobalUnlock": (NUMBER, [HANDLE]),
    "GlobalSize": (ctypes.c_size_t, [HANDLE]),
    "GetFileType": (NUMBER, [HANDLE]),
    "GetFinalPathNameByHandleW": (NUMBER, [HANDLE, TEXT, NUMBER, NUMBER]),
}
_LIBRARIES = {
    "kernel32": _KERNEL,
    "ntdll": {
        "NtQueryInformationProcess": (
            ctypes.c_int32,
            [HANDLE, NUMBER, HANDLE, NUMBER, HANDLE],
        ),
    },
    "shell32": {
        "CommandLineToArgvW": (HANDLE, [TEXT, HANDLE]),
        "Shell_NotifyIconW": (NUMBER, [NUMBER, HANDLE]),
    },
    "ole32": {
        "CoInitializeEx": (ctypes.c_int32, [HANDLE, NUMBER]),
        "CoUninitialize": (None, []),
        "CoCreateInstance": (
            ctypes.c_int32,
            [HANDLE, HANDLE, NUMBER, HANDLE, HANDLE],
        ),
    },
    "iphlpapi": {
        "GetExtendedTcpTable": (
            NUMBER,
            [HANDLE, HANDLE, NUMBER, NUMBER, NUMBER, NUMBER],
        ),
    },
    "advapi32": {
        "OpenProcessToken": (NUMBER, [HANDLE, NUMBER, HANDLE]),
        "GetTokenInformation": (NUMBER, [HANDLE, NUMBER, HANDLE, NUMBER, HANDLE]),
        "GetLengthSid": (NUMBER, [HANDLE]),
        "LookupAccountSidW": (NUMBER, [TEXT, HANDLE, *[HANDLE] * 5]),
        "CredReadW": (NUMBER, [TEXT, NUMBER, NUMBER, HANDLE]),
        "CredWriteW": (NUMBER, [HANDLE, NUMBER]),
        "CredDeleteW": (NUMBER, [TEXT, NUMBER, NUMBER]),
        "CredFree": (None, [HANDLE]),
    },
    "winmm": {
        "PlaySoundW": (NUMBER, [ctypes.c_char_p, HANDLE, NUMBER]),
        "waveInGetNumDevs": (NUMBER, []),
        "waveInOpen": (NUMBER, [HANDLE, NUMBER, HANDLE, HANDLE, HANDLE, NUMBER]),
        "waveInPrepareHeader": (NUMBER, [HANDLE, HANDLE, NUMBER]),
        "waveInAddBuffer": (NUMBER, [HANDLE, HANDLE, NUMBER]),
        "waveInStart": (NUMBER, [HANDLE]),
        "waveInStop": (NUMBER, [HANDLE]),
        "waveInReset": (NUMBER, [HANDLE]),
        "waveInUnprepareHeader": (NUMBER, [HANDLE, HANDLE, NUMBER]),
        "waveInClose": (NUMBER, [HANDLE]),
    },
    "user32": {
        "RegisterHotKey": (NUMBER, [HANDLE, ctypes.c_int, NUMBER, NUMBER]),
        "UnregisterHotKey": (NUMBER, [HANDLE, ctypes.c_int]),
        "GetMessageW": (ctypes.c_int, [HANDLE, HANDLE, NUMBER, NUMBER]),
        "OpenClipboard": (NUMBER, [HANDLE]),
        "CloseClipboard": (NUMBER, []),
        "GetClipboardData": (HANDLE, [NUMBER]),
        "RegisterClipboardFormatW": (NUMBER, [TEXT]),
        "GetForegroundWindow": (HANDLE, []),
        "GetWindowThreadProcessId": (NUMBER, [HANDLE, HANDLE]),
        "CreateWindowExW": (
            HANDLE,
            [NUMBER, TEXT, TEXT, NUMBER, *[ctypes.c_int] * 4, *[HANDLE] * 4],
        ),
        "DestroyWindow": (NUMBER, [HANDLE]),
        "SetWindowLongPtrW": (HANDLE, [HANDLE, ctypes.c_int, HANDLE]),
        "DefWindowProcW": (ctypes.c_ssize_t, [HANDLE, NUMBER, HANDLE, HANDLE]),
        "DispatchMessageW": (ctypes.c_ssize_t, [HANDLE]),
        "LoadIconW": (HANDLE, [HANDLE, HANDLE]),
        "SendMessageW": (ctypes.c_ssize_t, [HANDLE, NUMBER, HANDLE, HANDLE]),
        "PostThreadMessageW": (NUMBER, [NUMBER, NUMBER, HANDLE, HANDLE]),
    },
}


def library(name: str) -> Any:
    if name not in _KEPT:
        load = getattr(ctypes, "WinDLL", None)
        if load is None:
            raise OSError("Windows")  # simulé sur un autre système, pour les tests
        opened = load(name, use_last_error=True)
        for function, (result, arguments) in _LIBRARIES[name].items():
            getattr(opened, function).restype = result
            getattr(opened, function).argtypes = arguments
        _KEPT[name] = opened
    return _KEPT[name]


def last() -> int:
    """Code de la dernière erreur."""
    return getattr(ctypes, "get_last_error")()  # noqa: B009


def failure(code: int | None = None) -> OSError:
    """L'erreur, avec le message de Windows."""
    return getattr(ctypes, "WinError")(last() if code is None else code)  # noqa: B009


class Handle:
    """Se ferme tout seul à la fin du bloc `with`."""

    BAD = HANDLE(-1).value

    def __init__(self, value: Any) -> None:
        if not value or value == self.BAD:
            raise failure()
        self.value = value

    def __enter__(self) -> Any:
        return self.value

    def __exit__(self, *_: object) -> None:
        library("kernel32").CloseHandle(self.value)
