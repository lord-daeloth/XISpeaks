"""Reserve the listener before loading models; replace only a known companion."""
import errno
import logging
from pathlib import Path
import socket

import psutil

NAMES = {'xispeaks-companion.exe', 'xispeaks-pocket-companion.exe'}


def replace_listener(port):
    owners = {c.pid for c in psutil.net_connections(kind='udp4')
              if c.laddr and c.laddr.port == port
              and c.laddr.ip in ('127.0.0.1', '0.0.0.0') and c.pid}
    processes = []
    # Validate every owner before terminating any of them.
    for pid in owners:
        try:
            process = psutil.Process(pid)
            if Path(process.exe()).name.lower() not in NAMES:
                raise RuntimeError(f'Port {port} belongs to another application (PID {pid}). '
                                   'Close that application or choose a different --port.')
            processes.append(process)
        except psutil.NoSuchProcess:
            continue
    if not owners:
        raise RuntimeError(f'Port {port} is unavailable and its owner could not be identified. '
                           'Close the other companion or choose a different --port.')
    for process in processes:
        try:
            logging.info('Replacing existing XISpeaks companion (PID %s)', process.pid)
            process.terminate()
            process.wait(timeout=10)
        except psutil.NoSuchProcess:
            pass


def reserve_listener(port):
    listener = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind(('127.0.0.1', port))
        except OSError as error:
            # An existing Windows exclusive listener can report WSAEACCES,
            # rather than WSAEADDRINUSE. Owner verification still applies.
            if error.errno not in (errno.EADDRINUSE, 10048, 10013) and getattr(error, 'winerror', None) not in (10048, 10013):
                raise
            replace_listener(port)
            listener.bind(('127.0.0.1', port))
        return listener
    except (OSError, psutil.Error, RuntimeError) as error:
        listener.close()
        raise RuntimeError(f'Cannot start XISpeaks: {error}') from error
