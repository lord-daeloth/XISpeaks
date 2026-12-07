import errno
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'companion'))
import companion_instance as instance


class CompanionInstanceTests(unittest.TestCase):
    def connection(self, pid, port=49152):
        return SimpleNamespace(pid=pid, laddr=SimpleNamespace(ip='127.0.0.1', port=port))

    @patch.object(instance.psutil, 'Process')
    @patch.object(instance.psutil, 'net_connections')
    def test_replaces_only_listener_on_requested_port(self, connections, process):
        connections.return_value=[self.connection(10), self.connection(20, 49153)]
        process.return_value.exe.return_value='C:/apps/XISpeaks-Companion.exe'
        instance.replace_listener(49152)
        process.assert_called_once_with(10)
        process.return_value.terminate.assert_called_once()
        process.return_value.wait.assert_called_once_with(timeout=10)

    @patch.object(instance.psutil, 'Process')
    @patch.object(instance.psutil, 'net_connections')
    def test_unrelated_owner_is_not_terminated(self, connections, process):
        connections.return_value=[self.connection(10)]
        process.return_value.exe.return_value='C:/apps/unrelated.exe'
        with self.assertRaisesRegex(RuntimeError, 'another application'):
            instance.replace_listener(49152)
        process.return_value.terminate.assert_not_called()

    @patch.object(instance, 'replace_listener')
    @patch.object(instance.socket, 'socket')
    def test_reserves_socket_without_releasing_it(self, socket, replace):
        listener=socket.return_value
        self.assertIs(instance.reserve_listener(49152), listener)
        listener.bind.assert_called_once_with(('127.0.0.1',49152))
        listener.close.assert_not_called()
        replace.assert_not_called()

    @patch.object(instance, 'replace_listener')
    @patch.object(instance.socket, 'socket')
    def test_retries_bind_after_replacement(self, socket, replace):
        socket.return_value.bind.side_effect=[OSError(errno.EADDRINUSE,'busy'),None]
        instance.reserve_listener(49152)
        replace.assert_called_once_with(49152)
        self.assertEqual(socket.return_value.bind.call_count,2)

    @patch.object(instance, 'replace_listener')
    @patch.object(instance.socket, 'socket')
    def test_windows_exclusive_listener_is_replaced(self, socket, replace):
        socket.return_value.bind.side_effect=[OSError(10013,'exclusive listener'),None]
        instance.reserve_listener(49152)
        replace.assert_called_once_with(49152)

    @patch.object(instance, 'replace_listener')
    @patch.object(instance.socket, 'socket')
    def test_permission_failure_does_not_terminate_anything(self, socket, replace):
        socket.return_value.bind.side_effect=OSError(errno.EACCES,'denied')
        with self.assertRaisesRegex(RuntimeError,'Cannot start XISpeaks'):
            instance.reserve_listener(49152)
        replace.assert_not_called()
        socket.return_value.close.assert_called_once()

    @patch.object(instance, 'replace_listener')
    @patch.object(instance.socket, 'socket')
    def test_failed_replacement_closes_socket(self, socket, replace):
        socket.return_value.bind.side_effect=OSError(errno.EADDRINUSE,'busy')
        replace.side_effect=instance.psutil.AccessDenied(10)
        with self.assertRaisesRegex(RuntimeError,'Cannot start XISpeaks'):
            instance.reserve_listener(49152)
        socket.return_value.close.assert_called_once()
