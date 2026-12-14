import struct
import zlib

PROTOCOL_VERSION = 1 
TYPE_DATA = 1 
TYPE_ACK = 2 

MAX_PAYLOAD_SIZE = 512 
HEADER_FORMAT = "!BBHHIIHI" 
# Header layout (big-endian, 20 bytes total):
#   version   : uint8
#   pkt_type  : uint8   (1=DATA, 2=ACK)
#   src_id    : uint16
#   dst_id    : uint16
#   seq_num   : uint32
#   ack_num   : uint32
#   payload_len : uint16
#   crc32     : uint32
HEADER_SIZE = struct.calcsize(HEADER_FORMAT) 


class PacketError(Exception): 
    pass


class TransportPacket: # Paket bilgilerini tutacak sınıfı oluşturdum.
    def __init__(self, version, pkt_type, src_id, dst_id, seq_num, ack_num, payload): # Paket bilgilerini alıyoruz.
        self.version = version # Protokol sürümünü kaydediyoruz.
        self.pkt_type = pkt_type
        self.src_id = src_id 
        self.dst_id = dst_id  
        self.seq_num = seq_num
        self.ack_num = ack_num
        self.payload = payload


def _crc32_al(veri):  # Verinin checksum değerini hesaplıyoruz.
    return zlib.crc32(veri) & 0xFFFFFFFF # Sonucu 32 bitlik değerde tutuyoruz.


def build_packet(pkt_type, src_id, dst_id, seq_num=0, ack_num=0, payload=b""): # Yeni paket oluşturuyoruz.
    if pkt_type not in (TYPE_DATA, TYPE_ACK):  # Paket türünü kontrol ediyoruz.
        raise PacketError("Gecersiz paket tipi")

    if len(payload) > MAX_PAYLOAD_SIZE:  # Veri boyutunu kontrol ediyoruz.
        raise PacketError(f"Payload 512 byte ustunde ({len(payload)})")  # Sınır aşılırsa hata veriyoruz.


    if pkt_type == TYPE_ACK and payload:  # ACK paketinde veri var mı? yok mu? diye kontrol ediyoruz.
        raise PacketError("ACK paketine veri eklenmez")

    
    taslak = struct.pack( # Checksum hesaplamak için geçici başlık oluşturuyoruz.
        HEADER_FORMAT, PROTOCOL_VERSION, pkt_type, src_id, dst_id, seq_num, ack_num, len(payload), 0
    )
    crc = _crc32_al(taslak + payload) # Başlık ve verinin checksum değerini hesaplıyoruz.


    header = struct.pack( # Checksum değerini içeren son başlığı oluşturuyoruz.
        HEADER_FORMAT, PROTOCOL_VERSION, pkt_type, src_id, dst_id, seq_num, ack_num, len(payload), crc
    )
    return header + payload  # Başlık ve veriyi birleştirip döndürüyoruz.


def parse_packet(raw_segment): # Gelen paketi çözümlemek için fonksiyon oluşturdum.
    if len(raw_segment) < HEADER_SIZE: # Paketin başlık boyutunu kontrol ediyoruz.
        raise PacketError("Segment 20 byte'tan kucuk")

    ver, ptype, src, dst, seq, ack, plen, gelen_crc = struct.unpack(  # Başlık bilgilerini ayırıyoruz.
        HEADER_FORMAT, raw_segment[:HEADER_SIZE]
    )

    if ver != PROTOCOL_VERSION:  # Protokol sürümünü kontrol ediyoruz.
        raise PacketError(f"Surum uyumsuz: {ver}")

    if ptype not in (TYPE_DATA, TYPE_ACK):   # Paket türünü kontrol ediyoruz.
        raise PacketError(f"Bilinmeyen tip: {ptype}")

    if plen > MAX_PAYLOAD_SIZE:   # Gelen veri boyutunu kontrol ediyoruz.
        raise PacketError(f"Payload boyutu sinir disi: {plen}")

    payload = raw_segment[HEADER_SIZE:]  # Başlıktan sonraki kısmı veri olarak alıyoruz.
    if len(payload) != plen:  # Gerçek veri boyutunu kontrol ediyoruz.
        raise PacketError(f"Boyut uyusmuyor ({plen} != {len(payload)})")

    kontrol_header = struct.pack( # Checksum kontrolü için başlığı tekrardan oluşturuyoruz.
        HEADER_FORMAT, ver, ptype, src, dst, seq, ack, plen, 0
    )
    if gelen_crc != _crc32_al(kontrol_header + payload): # Gelen checksum değerini tekrardan hesaplananla karşılaştırıyoruz.
        raise PacketError("Checksum tutmadi, paket bozuk")

    return TransportPacket(ver, ptype, src, dst, seq, ack, payload)
