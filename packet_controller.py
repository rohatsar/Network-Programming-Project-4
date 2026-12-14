import struct
import zlib

PROTOCOL_VERSION = 1 # Protokol sürümünü belirliyoruz.
TYPE_DATA = 1 # Data paketinin türünü belirliyoruz.
TYPE_ACK = 2 # ACK paketinin türünü belirliyoruz.
MAX_PAYLOAD_SIZE = 512 # Maksimum veri boyutunu belirliyoruz.
HEADER_FORMAT = "!BBHHIIHI" # Paket başlığının byte düzenini belirliyoruz.
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  


class PacketError(Exception): # Paket hataları için sınıf oluşturuyoruz.
    pass


class TransportPacket: # Paket bilgilerini tutacak sınıfı oluşturuyoruz.
    
    def __init__(self, version, pkt_type, src_id, dst_id, seq_num, ack_num, payload): # Paket bilgilerini alıyoruz.
        self.version = version # Protokol sürümünü kaydediyoruz.
        self.pkt_type = pkt_type
        self.src_id = src_id # Gönderenin kimliğini kaydediyoruz.
        self.dst_id = dst_id  # Alıcının kimliğini kaydediyoruz.
        self.seq_num = seq_num
        self.ack_num = ack_num
        self.payload = payload


def _crc32_al(veri):# Verinin checksum değerini hesaplıyoruz.
    
    return zlib.crc32(veri)&0xFFFFFFFF # Sonucu 32 bitlik değerde tutuyoruz.


def build_packet(pkt_type, src_id, dst_id, seq_num=0, ack_num=0, payload=b""): #Yeni paket oluşturuyoruz.


    if pkt_type not in (TYPE_DATA, TYPE_ACK):  # Paket türünü kontrol ediyoruz.
        raise PacketError("Gecersiz paket tipi")

    if len(payload)>MAX_PAYLOAD_SIZE:  # Veri boyutunu kontrol ediyoruz.

        raise PacketError(f"Payload 512 byte ustunde ({len(payload)})")  #Sınır aşılırsa hata veriyoruz.


   
    if pkt_type==TYPE_ACK and payload:  #ACK paketinde veri var mı? yok mu? diye kontrol ediyoruz.
        raise PacketError("ACK paketine veri eklenmez")

    
    taslak=struct.pack( #Checksum hesaplamak için geçici başlık oluşturuyoruz.
        
        HEADER_FORMAT, PROTOCOL_VERSION, pkt_type, src_id, dst_id, seq_num, ack_num, len(payload), 0
    )
    crc= _crc32_al(taslak + payload) # Başlık ve verinin checksum değerini hesaplıyoruz.


    header=struct.pack( # Checksum değerini içeren son başlığı oluşturuyoruz.
        HEADER_FORMAT, PROTOCOL_VERSION, pkt_type, src_id, dst_id, seq_num, ack_num, len(payload), crc
    )
    return header+payload  # Başlık ve veriyi birleştirip döndürüyoruz.


def parse_packet(raw_segment): # Gelen paketi çözümlemek için fonksiyon oluşturuyoruz.
    if len(raw_segment)<HEADER_SIZE: #Paketin başlık boyutunu kontrol ediyoruz.
        raise PacketError("Segment 20 byte'tan kucuk")

    ver,ptype,src,dst, seq,ack,plen,gelen_crc=struct.unpack(
        
        # Başlık bilgilerini ayırıyruz.
        HEADER_FORMAT, raw_segment[:HEADER_SIZE]
   
    )

    if ver!=PROTOCOL_VERSION:  # Protokol sürümünü kontrol ediyoruz.
        raise PacketError(f"Surum uyumsuz:{ver}")

    if ptype not in (TYPE_DATA, TYPE_ACK):# Paket türünü kontrol ediyoruz.
        raise PacketError(f"Bilinmeyen tip: {ptype}")

    if plen>MAX_PAYLOAD_SIZE:   # Gelen veri boyutunu kontrol ediyoruz.
        raise PacketError(f"Payload boyutu sinir disi:{plen}")

    payload=raw_segment[HEADER_SIZE:] # Başlıktan sonraki kısmı veri olarak alıyoruz.
    if len(payload)!=plen: # Gerçek veri boyutunu kontrol ediyoruz.

        raise PacketError(f"Boyut uyusmuyor ({plen} != {len(payload)})")

    kontrol_header=struct.pack( # Checksum kontrolü için başlığı tekrardan oluşturuyoruz.
    HEADER_FORMAT, ver, ptype, src, dst, seq, ack, plen, 0
    )
    if gelen_crc!=_crc32_al(kontrol_header + payload): # Gelen checksum değerini tekrardan hesaplananla karşılaştırıyoruz.
        raise PacketError("Checksum tutmadi, paket bozuk")

    return TransportPacket(ver, ptype, src, dst, seq, ack, payload)
