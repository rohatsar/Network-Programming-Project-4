import logging
import socket

PROTO_NUM = 253  # Özel IP protokol numarasını belirliyoruz.

log = logging.getLogger("raw_read") # Dosya için log nesnesi oluşturuyoruz.


class FaultInjector:  # Test amaçlı ağ hataları oluşturacak sınıfı tanımlıyoruz.
    
    def __init__(self): 
        
        self.drop_next_data = 0
        self.drop_next_ack = 0
        self.corrupt_next_data = 0
        self.drop_all_outgoing = False

    def kontrol_et(self, segment, pkt_type, no):  # Gönderilecek paketi kontrol ediyoruz.
        
        if self.drop_all_outgoing:  # Bütün paketlerin düşürülmesi aktif mi? diye kontrol ediyoruz.
            log.warning("Kalici kayip aktif, %s (%d) gonderilmedi", pkt_type, no)
            return None
         #****************************************************************************#
         # Paket türüne göre düşürme ve bozma işlemini kontrol ediyoruz. Data paketi,#
         # ACK paketi ve bozulacak data paketi var mı yok mu diye kontrol ediyoruz.#
         #****************************************************************************#
        if pkt_type == "DATA" and self.drop_next_data > 0:  
            
            self.drop_next_data -= 1 # Kalan düşürme sayısını azaltıyoruz.
            log.warning("DATA (seq=%d) test icin dusuruldu", no)
            return None

        if pkt_type == "ACK" and self.drop_next_ack > 0:  
            
            self.drop_next_ack -= 1
            log.warning("ACK (ack=%d) test icin dusuruldu", no)
            return None

        if pkt_type == "DATA" and self.corrupt_next_data > 0: 
            
            self.corrupt_next_data -= 1
            bozuk = bytearray(segment) # Paketi değiştirilebilir byte dizisine çeviriyoruz.
            bozuk[-1] ^= 0xFF # Paketin son byte değerini bozuyoruz.
            log.warning("DATA (seq=%d) son byte bozuldu", no)
            return bytes(bozuk)

        return segment


class RawIPv4Carrier:  # Ham IPv4 paketlerini taşıyacak sınıfı tanımlıyoruz.
    
    def __init__(self, local_ip="127.0.0.1", fault_injector=None): # Bağlantı ayarlarını alıyoruz.
        
        self.local_ip = local_ip 
        self.fault_injector = fault_injector if fault_injector else FaultInjector() # Hata nesnesi verilmezse yenisini oluşturuyoruz.
 
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, PROTO_NUM)  # Raw IPv4 soketi oluşturuyoruz.
            self.sock.bind((self.local_ip, 0))
            self.sock.settimeout(0.25)
        except PermissionError:
            
            raise PermissionError("Raw soket acilamadi, terminali Yonetici olarak calistir.")

    def send_segment(self, dest_ip, segment, pkt_type_name="DATA", seq_or_ack=0): 
        
        veri = self.fault_injector.kontrol_et(segment, pkt_type_name, seq_or_ack) # Paketi hata kontrolünden geçiriyoruz.
        
        if veri is None:   # Paket düşürülmüş mü? diye kontrol ediyoruz.
            
            return
        
        self.sock.sendto(veri, (dest_ip, 0))  # Paketi hedef IP adresine gönderiyoruz.

    def recv_segment(self): # Gelen ham paketi alma fonksiyonunu tanımlıyoruz.
        
        try:
            paket, addr = self.sock.recvfrom(65535)   # Gelen paketi ve gönderen adresini alıyoruz.
        except socket.timeout:
            return None

        if len(paket) < 20:  # Paketin minimum IP başlık boyutunu kontrol ediyoruz.
            return None

        
        ip_ver = paket[0] >> 4 # IP sürümünü ilk byte üzerinden alıyoruz.
        
        ihl_len = (paket[0] & 0x0F) * 4 # IP başlığının uzunluğunu hesaplıyoruz.
        
        proto = paket[9] # Paketin protokol numarasını alıyoruz.

        if ip_ver != 4 or proto != PROTO_NUM:  # IP sürümünü ve protokol numarasını kontrol ediyoruz.
            return None

        if len(paket) < ihl_len:  # Paketin başlık uzunluğunu kontrol ediyoruz.
            return None

        return addr[0], paket[ihl_len:]  # Gönderen IP adresini ve üst katman verisini döndürüyoruz.

    def close(self): 
        
        self.sock.close()
