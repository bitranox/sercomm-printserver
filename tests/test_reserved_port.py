"""The refusing port the connect tests use: it refuses, it can be opened, and nobody else gets it."""

from __future__ import annotations

import socket

import pytest
from reserved_port import PORTS, ReservedPort, reservation

pytestmark = pytest.mark.os_agnostic

#: Windows reports a refused connect only after about 2 s.
_PATIENT = 5.0


def test_a_reserved_port_refuses_until_the_test_listens_on_it() -> None:
    with ReservedPort() as reserved:
        address = ("127.0.0.1", reserved.port)
        with pytest.raises(ConnectionRefusedError):
            socket.create_connection(address, timeout=_PATIENT)
        with socket.create_server(address), socket.create_connection(address, timeout=_PATIENT) as client:
            assert client.getpeername() == address


def test_a_port_is_reserved_once_until_it_is_given_back() -> None:
    with ReservedPort() as reserved:
        assert reservation(reserved.port) is None

    again = reservation(reserved.port)
    assert again is not None
    again.close()


def test_a_port_something_listens_on_is_not_reserved() -> None:
    with ReservedPort() as reserved:
        port = reserved.port
    with socket.create_server(("127.0.0.1", port)):
        assert reservation(port) is None


def test_the_system_never_chooses_a_port_of_the_reserved_range() -> None:
    chosen: list[int] = []
    for _ in range(200):
        with socket.create_server(("127.0.0.1", 0)) as listener:
            chosen.append(listener.getsockname()[1])

    assert not [port for port in chosen if port in PORTS]
