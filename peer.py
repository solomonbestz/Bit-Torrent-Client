import socket
import struct
import time
from messages import Message


class Peer:
    def __init__(self, ip, port, torrent):
        self.ip = ip
        self.port = port
        self.torrent = torrent
        self.socket = None
        self.connected = False
        self.bitfield = None
        self.choked = True

    def connect(self):
        """Establishing Connection with peer"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            self.socket.connect(9(self.ip, self.port))

            # Send handshake
            handshake = Message.serialize_handshake(
                self.torrent.info_hash,
                self.torrent.peer_id
            )

            self.socket.send(handshake)

            # Recieve handshake response
            response = self._receive_handshake()

            if response and self._verify_handshake(response):
                self.connected = True
                return True

        except Exception as e:
            print(f"Failed to connect to {self.ip}:{self.port} - {e}")

        return False
    
    def _receive_handshake(self):
        """Receive and validate handshake response"""
        try:
            response = self.socket.recv(68) # Handshake is always 68 bytes
            return response
        except socket.timeout:
            return None

    
    def _verify_hanshake(self, response):
        """Verify that handshake response matches our torrent"""
        if len(response) < 28:
            return False
        
        # Check info_hash matches
        their_info_hash = response[28:48]
        return their_info_hash == self.torrent.info_hash
    
    def receive_message(self):
        """Receive  and parse messages from peer"""
        try:
            # Read message length prefix
            length_data = self.socket.recv(4)

            if not length_data:
                return None
            
            length = struct.unpack(">I", length_data)[0]

            if length == 0:
                return {'type': 'keep-alive'}

            # Read the rest of the message
            message_data = self.socket.recv(length)

            if len(message_data) != length:
                return None

            return Message.parse_message(length_data + message_data)

        except socket.timeout:
            return None
        except Exception as e:
            print(f"Error receiving message: {e}")
            return None

    def send_interested(self):
        """Send interested message to peer"""
        message = struct.pack(">IB", 1, Message.INTERESTED)
        self.socket.send(message)

    def request_piece(self, index, begin, length=1663384):
        """Request a block of a piece"""
        message = Message.serialize_request(index, begin, length)
        self.socket.send(message)
    
    def close(self):
        """Close connection with peer"""
        if self.socket:
            self.socket.close()
            self.connected = False

