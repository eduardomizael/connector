from unittest import TestCase
from unittest.mock import Mock, patch
from connector.transport import TcpTransport

class TcpTransportTests(TestCase):
    @patch("connector.transport.socket.socket")
    def test_connect_now_connects_socket(self, socket_ctor):
        socket_instance = Mock()
        socket_instance.getpeername.side_effect = OSError()
        socket_ctor.return_value = socket_instance

        transport = TcpTransport("127.0.0.1", 1771, connect_now=True)

        self.assertEqual(transport.destination, ("127.0.0.1", 1771))
        socket_instance.connect.assert_called_once_with(("127.0.0.1", 1771))
        socket_instance.settimeout.assert_called_once_with(2.0)

    @patch("connector.transport.socket.socket")
    def test_send_receive_and_reconnect(self, socket_ctor):
        first_socket = Mock()
        first_socket.getpeername.side_effect = [OSError(), None]
        first_socket.recv.return_value = b"ACK"
        second_socket = Mock()
        second_socket.getpeername.side_effect = [OSError(), None]
        socket_ctor.side_effect = [first_socket, second_socket]

        transport = TcpTransport("127.0.0.1", 1771, connect_now=True)
        response = transport.send_receive("PING")

        self.assertEqual(response, "ACK")
        first_socket.send.assert_called_once_with(b"PING")

        transport.reconnect()

        first_socket.close.assert_called()
        second_socket.connect.assert_called_once_with(("127.0.0.1", 1771))
