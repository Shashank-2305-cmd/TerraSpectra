import ctypes
import os


def format_bytes(byte_count):
    """Return a byte count in a readable format."""
    value = float(max(0, byte_count))
    units = ("B", "KB", "MB", "GB", "TB")

    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024


def estimate_array_ram_mb(array):
    """Estimate the in-memory size of a NumPy array in megabytes."""
    if hasattr(array, "nbytes"):
        return (int(array.nbytes) / (1024 * 1024))
    return 0.0


def get_available_ram_mb():
    """Get available system RAM in MB on Windows or common Unix systems."""
    if os.name == "nt":
        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("memory_load", ctypes.c_ulong),
                ("total_physical", ctypes.c_ulonglong),
                ("available_physical", ctypes.c_ulonglong),
                ("total_page", ctypes.c_ulonglong),
                ("available_page", ctypes.c_ulonglong),
                ("total_virtual", ctypes.c_ulonglong),
                ("available_virtual", ctypes.c_ulonglong),
                ("available_extended_virtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatusEx()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.available_physical / (1024 * 1024)

    try:
        import psutil

        return psutil.virtual_memory().available / (1024 * 1024)
    except (ImportError, AttributeError):
        return None
