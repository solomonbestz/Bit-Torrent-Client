import struct

class Message:
    CHOKE = 0
    UNCHOKE = 1
    INTERESTED = 2
    NOT_INTERESTED = 3
    HAVE = 4
    BITFIELD = 5
    REQUEST = 6
    PIECE = 7
    CANCEL = 8

    @staticmethod
    def serialize_handshake(info_hash, peer_id):
        """Create handshake message"""
        protocol = b"BitTorrent protocol"
        return (
            struct.pack("B", len(protocol)) +
            protocol +
            b"\x00" * 8 + 
            info_hash +
            peer_id.encode()
            )

    @staticmethod
    def serialize_request(index, begin, length):
        """Create request message for a piece block"""
        return (
            struct.pack(">IBIII", 13, Message.REQUEST, index, begin, length)
        )

    @staticmethod
    def parse_message(data):
        """Parse incoming message from peer"""
        if len(data) < 4:
            return None
        
        length = struct.unpack(">I", data[:4])[0]

        if length == 0:
            return {'type': 'keep-alive'}

        if len(data) < length + 4:
            return None #Incomplete message

        message_id = struct.unpack(">8", data[4:5])[0]
        payload = data[5:4+length]

        message_types = {
            Message.CHOKE: 'choke',
            Message.UNCHOKE: 'unchoke',
            Message.INTERESTED: 'interested',
            Message.NOT_INTERESTED: 'not_interested',
            Message.HAVE: 'have',
            Message.BITFIELD: 'bitfield',
            Message.REQUEST: 'request',
            Message.PIECE: 'piece',
            Message.CANCEL: 'cancel'
        }

        return {
            'type': message_types.get(message_id, 'unknown'),
            'payload': payload,
            'length': length
        }