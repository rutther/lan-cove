"""Read-only Windows installer preflight. Never closes a process or a file owner."""
import ctypes
from ctypes import wintypes as w
import http.client
import json
import os
from pathlib import Path
import socket
import sys


class _UniqueProcess(ctypes.Structure):
    _fields_ = [("pid", w.DWORD), ("start", w.FILETIME)]


class _ProcessInfo(ctypes.Structure):
    _fields_ = [
        ("process", _UniqueProcess), ("name", w.WCHAR * 256),
        ("service", w.WCHAR * 64), ("app_type", w.DWORD), ("status", w.DWORD),
        ("session", w.DWORD), ("restartable", w.BOOL),
    ]


def _api(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype = result
    function.argtypes = arguments
    return function


def _write_probe(kernel, executable):
    create = _api(kernel, "CreateFileW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD,
                  w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
    handle = create(str(executable), 0x40000000, 7, None, 3, 0, None)
    if handle == ctypes.c_void_p(-1).value:
        return ctypes.get_last_error()
    _api(kernel, "CloseHandle", w.BOOL, w.HANDLE)(handle)
    return 0


def _holders(executable):
    rm = ctypes.WinDLL("rstrtmgr", use_last_error=True)
    dword_ptr = ctypes.POINTER(w.DWORD)
    start = _api(rm, "RmStartSession", w.DWORD, dword_ptr, w.DWORD, w.LPWSTR)
    register = _api(rm, "RmRegisterResources", w.DWORD, w.DWORD, w.UINT,
                    ctypes.POINTER(w.LPCWSTR), w.UINT, ctypes.POINTER(_UniqueProcess),
                    w.UINT, ctypes.POINTER(w.LPCWSTR))
    get = _api(rm, "RmGetList", w.DWORD, w.DWORD, dword_ptr, dword_ptr,
               ctypes.POINTER(_ProcessInfo), dword_ptr)
    end = _api(rm, "RmEndSession", w.DWORD, w.DWORD)
    handle = w.DWORD()
    error = start(ctypes.byref(handle), 0, ctypes.create_unicode_buffer(33))
    if error:
        raise ctypes.WinError(error)
    try:
        names = (w.LPCWSTR * 1)(str(executable))
        error = register(handle, 1, names, 0, None, 0, None)
        if error:
            raise ctypes.WinError(error)
        count, needed, reasons = w.DWORD(), w.DWORD(), w.DWORD()
        rows = None
        # The list may grow between sizing and fetching it.
        for _ in range(4):
            error = get(handle, ctypes.byref(needed), ctypes.byref(count), rows,
                        ctypes.byref(reasons))
            if error == 0:
                return [(row.process.pid, row.name or row.service,
                         (row.process.start.dwHighDateTime << 32) | row.process.start.dwLowDateTime)
                        for row in (rows or [])[:count.value]]
            if error != 234 or not 0 < needed.value <= 16384:
                break
            count.value = needed.value
            rows = (_ProcessInfo * count.value)()
        raise ctypes.WinError(error)
    finally:
        end(handle)


def _matches_process(kernel, pid, started, executable):
    """Match both the image and the Restart Manager creation time across PID reuse."""
    handle = _api(kernel, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)(
        0x1000, False, pid)
    if not handle:
        return False
    try:
        size = w.DWORD(32768)
        path = ctypes.create_unicode_buffer(size.value)
        query = _api(kernel, "QueryFullProcessImageNameW", w.BOOL, w.HANDLE, w.DWORD,
                     w.LPWSTR, ctypes.POINTER(w.DWORD))
        times = [w.FILETIME() for _ in range(4)]
        get_times = _api(kernel, "GetProcessTimes", w.BOOL, w.HANDLE,
                         *([ctypes.POINTER(w.FILETIME)] * 4))
        if not query(handle, 0, path, ctypes.byref(size)) or not get_times(
                handle, *(ctypes.byref(item) for item in times)):
            return False
        created = times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
        return created == started and os.path.samefile(path.value, executable)
    finally:
        _api(kernel, "CloseHandle", w.BOOL, w.HANDLE)(handle)


def _listeners():
    """Read the local OS listener/owner table. No port probing or discovery."""
    api = _api(ctypes.WinDLL("iphlpapi"), "GetExtendedTcpTable", w.DWORD, w.LPVOID,
               ctypes.POINTER(w.DWORD), w.BOOL, w.DWORD, w.DWORD, w.DWORD)
    found = {}
    # MIB_TCPROW_OWNER_PID and MIB_TCP6ROW_OWNER_PID with TCP_TABLE_OWNER_PID_LISTENER.
    for family, stride in ((socket.AF_INET, 24), (socket.AF_INET6, 56)):
        size = w.DWORD()
        buffer = None
        for _ in range(3):
            error = api(buffer, ctypes.byref(size), False, family, 3, 0)
            if error != 122 or not 4 <= size.value <= 16 * 1024 * 1024:
                break
            buffer = ctypes.create_string_buffer(size.value)
        if error or buffer is None:
            continue
        data = buffer.raw
        count = int.from_bytes(data[:4], "little")
        for index in range(min(count, (len(data) - 4) // stride)):
            row = data[4 + index * stride:4 + (index + 1) * stride]
            if family == socket.AF_INET:
                host = socket.inet_ntop(family, row[4:8])
                host = "127.0.0.1" if host == "0.0.0.0" else host
                port = int.from_bytes(row[8:10], "big")
            else:
                host = socket.inet_ntop(family, row[:16])
                host = "::1" if host == "::" else host
                scope = int.from_bytes(row[16:20], "little")
                if scope:
                    host += "%" + str(scope)
                port = int.from_bytes(row[20:22], "big")
            pid = int.from_bytes(row[-4:], "little")
            found.setdefault(pid, set()).add((host, port))
    return found


def _library_at(host, port):
    # Direct connection: never follow redirects to another host or use a proxy.
    connection = http.client.HTTPConnection(host, port, timeout=.65)
    try:
        # v2/info carries library identity on both old releases; v1/info
        # in 1.8.1 omits it and can include the entire catalog navigation.
        connection.request("GET", "/api/v2/info", headers={"Accept": "application/json"})
        response = connection.getresponse()
        if response.status != 200 or "application/json" not in response.getheader("Content-Type", ""):
            return None
        limit = 32768
        raw = response.read(limit + 1)
        if len(raw) > limit:
            return None
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("instance_id"), str):
            return None
        info = {"instance_id": data["instance_id"]}
        if isinstance(data.get("name"), str):
            info["library_name"] = data["name"]
        return info
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        connection.close()


def inspect_update(executable, managed_pids=()):
    """Before shutdown, allow only the verified, explicitly managed executable owners.

    ready means no external blocker was identified. The installer repeats the
    write probe after shutdown to handle a newly opened copy. Return only
    observed owner names and PIDs. Service details come from the process's own
    listeners and a successful local API reply; missing evidence stays empty.
    """
    executable = Path(executable)
    owners = []

    def result(state, code=0):
        return {"state": state, "owners": owners, "code": code,
                "detail": ctypes.FormatError(code).strip() if code and os.name == "nt" else ""}

    if os.name != "nt":
        return result("unknown")
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        executable = executable.resolve(strict=True)
        error = _write_probe(kernel, executable)
        if error == 0:
            return result("ready")
        if error not in (32, 33):
            return result("unknown", error)
        allowed = set(managed_pids)
        if getattr(sys, "frozen", False) and os.path.samefile(sys.executable, executable):
            allowed.add(os.getpid())
            # The one-file bootloader waits for this child and releases its
            # image when the child exits. Other copies of the same EXE stay external.
            if getattr(sys, "_MEIPASS", None) and os.getenv("_PYI_PARENT_PROCESS_LEVEL") == "1":
                allowed.add(os.getppid())
        listeners = _listeners()
        for pid, name, started in _holders(executable):
            same_image = _matches_process(kernel, pid, started, executable)
            services = []
            if same_image:
                for host, port in sorted(listeners.get(pid, ()))[:3]:
                    library = _library_at(host, port)
                    if library is not None and (host, port) in _listeners().get(pid, ()):
                        services.append({"host": host, "port": port, **library})
            owners.append({"pid": pid, "name": name, "managed": same_image and pid in allowed,
                           "services": services})
        if owners and all(owner["managed"] for owner in owners):
            return result("ready")
        return result("blocked", error)
    except OSError as exc:
        return result("unknown", exc.winerror or 1)
