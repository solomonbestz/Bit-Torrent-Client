import requests
import socket
import struct
from urllib.parse import urlparse

class Tracker:
    def __init__(self, torrent):
        self.torrent = torrent
        self.peers = []

    def get_peers(self, port=6881):
        """Contact tracker and get list of peers"""
        params = {
            'info_hash': self.torrent.info_hash,
            'peer_id': self.torrent.peer_id,
            'port': port,
            'uploaded': 0,
            'downloaded': 0,
            'left': self.torrent.get_total_size(),
            'compact': 1
        }

        try:
            response = requests.get(
                self.torrent.get_announce_url(),
                params=params,
                timeout=10
            )

            return self._decode_tracker_response(response.content)
        except Exception as e:
            print(f"Tracker error: {e}")
            return []

    def _decode_tracker_response(self, response):
        """Parse tracker response to extract peer list"""
        decoded = bencodepy.decode(response)

        if b'peers' not in decoded:
            return []

        peers_data = decoded[b'peers']
        peers = []

        # Compact format: 6 bytes per peer (4 for IP, 2 for port)
        if isinstance(peers_data, bytes):
            for i in range(0, len(peers_data), 6):
                ip = socket.inet_ntoa(peers_data[i:i+4])
                port = struct.unpack(">H", peers_data[i+4: i+6])[0]
                peers.append({'ip': ip, 'port': port})
        return peers
