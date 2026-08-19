"""TCP client for the subset of the SpecMan protocol used by the GUI."""

import socket
import time

SERVER_ADDRESS = ("localhost", 8023)
SOURCE_PARAMETERS = frozenset(("frequencyA", "frequencyB"))


class SpecManClient:
    """Manage a lazy TCP connection and SpecMan source-frequency commands."""

    def __init__(self, address: tuple[str, int] = SERVER_ADDRESS, *, timeout: float = 3.0, response_delay: float = 0.2) -> None:
        self.address = address
        self.timeout = timeout
        self.response_delay = response_delay
        self._socket: socket.socket | None = None

    def connect(self) -> None:
        if self._socket is not None:
            return
        connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            connection.settimeout(self.timeout)
            connection.connect(self.address)
        except Exception:
            connection.close()
            raise
        self._socket = connection

    def disconnect(self) -> None:
        if self._socket is not None:
            try:
                self._socket.close()
            finally:
                self._socket = None

    def send_message(self, message: str, *, convert: bool = True, request: bool = False) -> bytes | str | bool | int | float:
        self.connect()
        if not message.endswith("\n"):
            message += "\n"
        assert self._socket is not None
        self._socket.sendall(message.encode("utf-8"))
        time.sleep(self.response_delay)
        data = self._socket.recv(4096)
        if not convert:
            return data
        text = data.decode("utf-8").strip()
        if not request:
            return text
        if "=" in text:
            text = text.split("=", 1)[1].splitlines()[0].strip()
        if text == "True":
            return True
        if text == "False":
            return False
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                return text

    def set_source_frequency(self, parameter: str, frequency_hz: int) -> bytes | str | bool | int | float:
        self._validate_source_parameter(parameter)
        return self.send_message(f".spec.SRC.{parameter} = {int(frequency_hz)}")

    def get_source_frequency(self, parameter: str) -> bool | int | float | str:
        self._validate_source_parameter(parameter)
        result = self.send_message(f".spec.SRC.{parameter}", request=True)
        assert not isinstance(result, bytes)
        return result

    @staticmethod
    def _validate_source_parameter(parameter: str) -> None:
        if parameter not in SOURCE_PARAMETERS:
            raise ValueError("Unsupported source-frequency parameter.")

