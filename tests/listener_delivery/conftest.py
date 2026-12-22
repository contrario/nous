import signal
import sys

import pytest


@pytest.fixture(autouse=True)
def restore_process_state():
    paths = sys.path[:]
    handlers = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        yield
    finally:
        sys.path[:] = paths
        for sig, handler in handlers.items():
            if handler is not None and signal.getsignal(sig) != handler:
                signal.signal(sig, handler)
