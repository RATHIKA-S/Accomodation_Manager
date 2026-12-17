"""Port selection tests that also run on machines without Windows."""

import errno
from unittest import TestCase
from unittest.mock import Mock, call
from server import bind_local


class LauncherTests(TestCase):
    def test_preferred_port(self):
        listener = Mock()
        bind_local(listener, 8740)
        listener.bind.assert_called_once_with(("127.0.0.1", 8740))

    def test_access_denied_or_busy(self):
        for err in (
            PermissionError(errno.EACCES, "Access denied"),
            OSError(errno.EADDRINUSE, "Already used"),
        ):
            with self.subTest(error=err):
                listener = Mock()
                listener.bind.side_effect = [err, None]
                bind_local(listener, 8740)
                self.assertEqual(
                    listener.bind.call_args_list,
                    [call(("127.0.0.1", 8740)), call(("127.0.0.1", 0))],
                )

    def test_unrelated_errors_propagate(self):
        listener = Mock()
        listener.bind.side_effect = OSError(errno.EBADF, "Bad file descriptor")
        with self.assertRaises(OSError):
            bind_local(listener, 8740)
        self.assertEqual(listener.bind.call_count, 1)
