import ctypes
class M(ctypes.Structure):
    _fields_ = [("l", ctypes.c_ulong), ("y", ctypes.c_ulong)] + [(a, ctypes.c_ulonglong) for a in "abcdefg"]
def bos():
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.b / 2**30
