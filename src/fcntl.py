"""
Minimal Windows-compatible subset of fcntl used by Astra Engine.

Astra currently imports fcntl unconditionally for session locking, but Python
does not ship that module on Windows. This shim gives Astra the lockf constants
and behavior it needs inside this project.
"""

import os
import msvcrt

LOCK_EX = 2
LOCK_NB = 4
LOCK_UN = 8


def lockf(file_handle, operation):
    if operation & LOCK_UN:
        file_handle.seek(0)
        try:
            msvcrt.locking(file_handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        return

    mode = msvcrt.LK_NBLCK if operation & LOCK_NB else msvcrt.LK_LOCK
    file_handle.seek(0)
    if os.path.getsize(file_handle.name) == 0:
        file_handle.write("\0")
        file_handle.flush()
        file_handle.seek(0)
    msvcrt.locking(file_handle.fileno(), mode, 1)
