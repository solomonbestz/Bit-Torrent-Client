import bencodepy
import hashlib


class Torrent:
    def __init__(self, torrent_file):
        self.torrent_file = torrent_file
        self.data = self._parse_torrent_file()
        self.info_hash = self._calculate_info_hash()
        self.peer_id = self._generate_peer_id()

    def _parse_torrent_file(self):
        """Parse the .torrent file using bencode encoding"""
        with open(self.torrent_file, 'rb') as f:
            return bencodepy.decode(f.read())

    def _calculate_info_hash(self):
        """Calculate the unique fingerprint of the torrent"""
        info_bencoded = bencodepy.encode(self.data[b'info'])
        return hashlib.sha1(info_bencoded).digest()

    def _generate_peer_id(self):
        """Generate a unique ID for this client"""
        return '-PC0001-' + ''.join([str(i) for i in range(12)])

    def get_announce_url(self):
        """Get the tracker URL from torrent file"""
        return self.data[b'announce'].decode('utf-8')

    def get_piece_length(self):
        """Get the size of each piece in bytes"""
        return self.data[b'info'][b'piece length']

    def get_piece(self):
        """Get all piece hashes concatenated together"""
        return self.data[b'info'][b'pieces']

    def get_name(self):
        """Get the name of the file being shared"""
        return self.data[b'info'][b'name'].decode('utf-8')

    def get_total_size(self):
        """Calculate total size of all files in torrent"""
        info = self.data[b'info']
        if b'files' in info:
            return sum(f[b'length'] for f in info[b'files'])
        else:
            return info[b'length']