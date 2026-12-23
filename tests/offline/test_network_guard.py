import socket

import pytest


def test_the_network_is_blocked() -> None:
    with pytest.raises(AssertionError, match="network"):
        socket.create_connection(("example.com", 443), timeout=1)
