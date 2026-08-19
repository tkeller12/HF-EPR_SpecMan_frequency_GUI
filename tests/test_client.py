from unittest.mock import Mock, patch

import pytest

from specman_frequency_gui.client import SpecManClient


@patch("specman_frequency_gui.client.socket.socket")
def test_connection_is_lazy_and_reused(socket_factory):
    connection = socket_factory.return_value
    connection.recv.return_value = b"OK\n"
    client = SpecManClient(response_delay=0)
    assert socket_factory.call_count == 0
    assert client.send_message("test") == "OK"
    assert client.send_message("test again\n") == "OK"
    socket_factory.assert_called_once()
    connection.connect.assert_called_once_with(("localhost", 8023))
    assert connection.sendall.call_args_list[0].args[0] == b"test\n"
    assert connection.sendall.call_args_list[1].args[0] == b"test again\n"


@pytest.mark.parametrize(("reply", "expected"), [(b"x=True\n", True), (b"x=False\n", False), (b"x=42\n", 42), (b"x=1.25\n", 1.25), (b"x=text\n", "text")])
def test_request_reply_conversion(reply, expected):
    client = SpecManClient(response_delay=0)
    client._socket = Mock()
    client._socket.recv.return_value = reply
    assert client.send_message("query", request=True) == expected


def test_raw_reply_and_source_commands():
    client = SpecManClient(response_delay=0)
    client._socket = Mock()
    client._socket.recv.side_effect = [b"raw", b"OK", b".spec.SRC.frequencyB=7000000000"]
    assert client.send_message("raw", convert=False) == b"raw"
    assert client.set_source_frequency("frequencyA", 6_500_000_000) == "OK"
    assert client.get_source_frequency("frequencyB") == 7_000_000_000
    sent = [call.args[0] for call in client._socket.sendall.call_args_list]
    assert b".spec.SRC.frequencyA = 6500000000\n" in sent
    assert b".spec.SRC.frequencyB\n" in sent
    assert all(b"BRIDGE" not in command for command in sent)


def test_invalid_source_is_rejected_before_connecting():
    client = SpecManClient()
    with pytest.raises(ValueError, match="Unsupported"):
        client.set_source_frequency("Frequency", 1)
    assert client._socket is None


def test_disconnect_closes_and_clears_socket():
    client = SpecManClient()
    connection = Mock()
    client._socket = connection
    client.disconnect()
    connection.close.assert_called_once_with()
    assert client._socket is None


@patch("specman_frequency_gui.client.socket.socket")
def test_failed_connection_closes_temporary_socket(socket_factory):
    connection = socket_factory.return_value
    connection.connect.side_effect = OSError("unavailable")
    client = SpecManClient()
    with pytest.raises(OSError, match="unavailable"):
        client.connect()
    connection.close.assert_called_once_with()
    assert client._socket is None

