import os
import hashlib
import time
from torrent import Torrent
from tracker import Tracker
from peer import Peer
import requests


class BitTorrentClient:
    def __init__(self, torrent_file_or_url, download_path="./downloads"):

        if torrent_file_or_url.startswith(("http://", 'https://')):
            self.torrent_file = self._download_torrent_file(torrent_file_or_url)
        else:
            self.torrent_file = torrent_file_or_url

        self.torrent = Torrent(self.torrent_file)
        self.tracker = Tracker(self.torrent)
        self.download_path = download_path
        self.peers = []
        self.pieces = []
        self.downloaded_pieces = set()
        self.total_pieces = self._calculate_total_pieces()


        # Initiaalize piece status
        self.piece_status = [False] * self.total_pieces

        # Create download directory
        os.makedirs(download_path, exist_ok=True)

    def _download_torrent_file(self, url):
        """Download .torrent file from URL"""
        local_path = "download.torrent"
        print(f"Downloading torrent file from {url}...")

        response = requests.get(url)
        response.raise_for_status()

        with open(local_path, 'wb') as f:
            f.write(response.content)

        print(f"Torrent file saved as: {local_path}")
        return local_path


    def _calculate_total_pieces(self):
        """Calculate total number of pieces in torrent"""
        total_size = self.torrent.get_total_size()
        piece_length = self.torrent.get_piece_length()
        return (total_size + piece_length - 1) // piece_length

    def start_download(self):
        """Main download loop"""
        print(f"Starting download: {self.torrent.get_name()}")
        print(f"Total pieces: {self.total_pieces}")
        print(f"Total size: {self.torrent.get_total_size()} bytes")

        # Get peers from tracker
        print("Connecting tracker....")
        peer_list = self.tracker.get_peers()
        print(f"Found {len(peer_list)} peers")

        if not peer_list:
            print("No peers found. Cannot download")
            return

        # Connect to peers
        print("COnnecting to pers...")
        connected_peers = []
        for peer_info in peer_list[:5]:
            peer = Peer(peer_info['ip'], peer_info['port'], self.torrent)

            if peer.connect():
                connected_peers.append(peer)
                print(f"Connected to {peer_info['ip']}:{peer_info['port']}")

        if not connected_peers:
            print("Could not connect to any peers.")
            return 

        
        self.peers = connected_peers

        # Start downloading pieces
        print("Starting download....")
        self._download_pieces()


        # Clean Up
        for peer in self.peers:
            peer.close()

    def _download_pieces(self):
        """Download all pieces from connected peers"""
        # For this simple version, we'll just download from first peer
        if not self.peers:
            return

        peer = self.peers[0]


        # Send intrested message
        peer.send_interested()

        # Wait for unchoke
        print("Waiting for peer to unchoke us...")

        start_time = time.time()

        while time.time() - start_time < 30:
            message = peer.receive_message()

            if message and message['type'] == 'unchoke':
                print("Peer unchoked us! Starting download...")
                break
            
            time.sleep(0.1)
        else:
            print("Peer did not unchoke us. Download failed.")
            return

        
        # Download each piece

        for piece_index in range(self.total_pieces):
            if self.piece_status[piece_index]:
                continue
            
            print(f"Downloading piece {piece_index + 1}/{self.total_pieces}")
            if self._download_piece(peer, piece_index):
                self.piece_status[piece_index] = True
                completion = (sum[self.piece_status] / self.total_pieces) * 1

                print(f"Progress: {completion:.1f}%")

            else:
                print(f"Failed to download piece {piece_index}")
                break

        ## Verify all pieces downloaded
        if all(self.piece_status):
            print("Download completed successfully!")
            self._assemble_file()
        else:
            downloaded = sum(self.piece_status)
            print(f"Download incomplete. {downloaded}/{self.total_pieces} pieces downloaded.")

    def _download_piece(self, peer, piece_index):
        """Download a single piece from a peer"""
        piece_length = self.torrent.get_piece_length()
        total_size = self.torrent.get_total_size()

        # Calculate actual piece size (last piece might be smaller)
        if piece_index == self.total_pieces - 1:
            piece_size = total_size - (piece_index * piece_length)
        else:
            piece_size = piece_length

        
        piece_data = b''
        block_size = 16384

        # Download piece in blocks
        for block_begin in range(0, piece_size, block_size):
            block_end = min(block_begin + block_size, piece_size)
            actual_block_size = block_end - block_begin

            # Request block
            peer.request_piece(piece_index, block_begin, actual_block_size)

            # Wait for piece message
            start_time = time.time()

            while time.time() - start_time < 10:
                message = peer.receive_message()

                if message and message['type'] == 'piece':
                    # Parse piece message
                    if len(message['payload']) >= 8:
                        index = struct.unpack(">I", message['payload'][0:4])

                        begin = struct.unpack(">I", message['payload'][4:8])

                        block_data = message['payload'][8:]

                        if index == piece_index and begin == block_begin:
                            piece_data += block_data
                            break
                time.sleep(0.1)
            else:
                print(f"Timeout downloading block {block_begin} of piece {piece_index}")

                return False

            # Verify piece hash
            if self._verify_piece(piece_index, piece_data):
                self.pieces_append((piece_index, piece_data))
                return data
            else:
                print(f"Piece {piece_index} failed verification")
                return False

    
    def _verify_piece(self, piece_index, piece_data):
        """Verify piece against hash in torrent file"""
        pieces_data = self.torrent.get_pieces()

        piece_hash = piece_data[piece_index * 20: (piece_index * 20) + 20]
        calculated_hash = hashlib.shal(piece_data).digest()

        return piece_hash == calculated_hash


    def _assemble_file(self):
        """Assemble all pieces into final file"""
        file_path = os.path.join(self.download_path, self.torrent.get_name())


        with open(file_path, 'wb') as f:
            # Sort pieces by index and write them in order
            self.pieces.sort(key=lambda x: x[0])

            for index, data in self.pieces:
                f.write(data)

        print(f"File assembled: {file_path}") 




if __name__=="__main__":
    client = BitTorrentClient("https://webtorrent.io/torrents/big-buck-bunny.torrent")
    client.start_download()