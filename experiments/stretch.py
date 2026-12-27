"""Offline mono time mapping with the local Rubber Band library."""

import ctypes as c
from ctypes.util import find_library

import numpy as np

lib = c.CDLL(find_library("rubberband"))
ptr = c.c_void_p
size = c.c_uint
real = c.c_double
channel = c.POINTER(c.c_float)
channels = c.POINTER(channel)
indices = c.POINTER(size)


def bind(name, result, *args):
    fn = getattr(lib, "rubberband_" + name)
    fn.restype = result
    fn.argtypes = args
    return fn


create = bind("new", ptr, size, size, c.c_int, real, real)
release = bind("delete", None, ptr)
duration = bind("set_expected_input_duration", None, ptr, size)
map_frames = bind("set_key_frame_map", None, ptr, size, indices, indices)
study = bind("study", None, ptr, channels, size, c.c_int)
process = bind("process", None, ptr, channels, size, c.c_int)
available = bind("available", c.c_int, ptr)
retrieve = bind("retrieve", size, ptr, channels, size)


def stretch(y, sr, source, target):
    y = np.ascontiguousarray(y, dtype=np.float32)
    x, z = [np.asarray(v, dtype=np.uint32) for v in (source, target)]
    state = create(sr, 1, 0x20000000, float(z[-1]) / len(y), 1.0)
    if not state:
        raise RuntimeError("Rubber Band could not start")
    chunks = []
    try:
        duration(state, len(y))
        map_frames(
            state,
            len(x) - 2,
            x[1:].ctypes.data_as(indices),
            z[1:].ctypes.data_as(indices),
        )
        for step in (study, process):
            for i in range(0, len(y), 1024):
                a = y[i : i + 1024]
                step(
                    state,
                    c.byref(a.ctypes.data_as(channel)),
                    len(a),
                    int(i + len(a) == len(y)),
                )
                if step is process:
                    while (n := available(state)) > 0:
                        buf = np.empty(n, np.float32)
                        used = retrieve(state, c.byref(buf.ctypes.data_as(channel)), n)
                        chunks.append(buf[:used])
        return np.concatenate(chunks)
    finally:
        release(state)
