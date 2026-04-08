import socket


class TcpTransport:
    def __init__(self, host: str, port: int, timeout: float = 2.0, connect_now: bool = True):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.destination = (host, port)
        self.socket = self._build_socket()
        if connect_now:
            self.connect()

    def _build_socket(self) -> socket.socket:
        tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp.settimeout(self.timeout)
        return tcp

    def connect(self) -> None:
        if self.is_connected():
            return
        try:
            self.socket.connect(self.destination)
        except TimeoutError:
            raise ConnectionError(f"A conexão com o equipamento {self.host}:{self.port} excedeu o tempo limite ({self.timeout}s).")
        except ConnectionRefusedError:
            raise ConnectionError(f"A conexão foi recusada pelo equipamento {self.host}:{self.port}. Verifique se a aplicação da automação está rodando.")
        except OSError as e:
            raise ConnectionError(f"Falha de rede ao conectar no equipamento {self.host}:{self.port} - {str(e)}")

    def reconnect(self) -> None:
        self.close()
        self.socket = self._build_socket()
        self.connect()

    def is_connected(self) -> bool:
        try:
            self.socket.getpeername()
            return True
        except OSError:
            return False

    def send(self, payload: str | bytes) -> None:
        if isinstance(payload, str):
            payload = payload.encode()
        self.socket.send(payload)

    def receive(self, size: int = 1024) -> str:
        return str(self.socket.recv(size))[2:-1]

    def send_receive(self, payload: str | bytes, size: int = 1024) -> str:
        self.send(payload)
        return self.receive(size=size)

    def close(self) -> None:
        try:
            self.socket.close()
        except OSError:
            pass
