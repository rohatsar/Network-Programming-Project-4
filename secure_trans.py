import logging
import queue
import threading

from packet_controller import (
     
    # Paket işlemleri için gerekli olanları alıyoruz.
    PacketError,
    TYPE_ACK,
    TYPE_DATA,
    build_packet,
    parse_packet, # Gelen paketi çözümlemek için kullanıyoruz.


)
from raw_read import RawIPv4Carrier # Raw IPv4 bağlantısını kullanıyoruz.

log = logging.getLogger("secure_trans") # Log kaydedicisini oluşturuyoruz.


class TransportSendError(Exception): # Hata sınıfımızı oluşturuyoruz.
    pass


class ReliableTransport: # Taşıma katmanı sınıfımızı tanımlıyruz.
    
    def __init__( # Sınıfın başlangıç ayarlarını yapıyoruz.
        self,
        local_ip,
        peer_ip,
        local_id,
        peer_id,
        timeout=1.0,
        max_retries=5,
        fault_injector=None,
    
    ):
        
        self.local_ip = local_ip # Yerel IP adresini ayarlıyoruz.
        self.peer_ip = peer_ip # Karşı tarafın IP adresını kaydediyoruz.
        self.local_id = local_id # Yerel uç nokta ID değerini kaydediyoruz
        self.peer_id = peer_id # Karşı tarafın ID değerini kaydedyoruz.
        self.timeout = timeout # Bekleme süresini belirliyoruz.
        self.max_retries = max_retries # Maksimum deneme sayısını belirliyoruz.

        self.carrier = RawIPv4Carrier(local_ip=local_ip, fault_injector=fault_injector) # IPv4 bağlantısını oluşturuyoruz.

        
        self.send_seq = 1 # İlk gönderim sıra no'sunu 1 olarak belirliyoruz.
        self.expected_seq = 1 # İlk beklenen sıra no'sunu 1 olarak belirliyoruz.

        self.send_lock = threading.Lock() # İşlemleri kitliyoruz.
        self.ack_geldi = threading.Event() # ACK'yı takip ediyoruz.
        self.beklenen_ack = None

        self.gelen_kuyruk = queue.Queue() # Gelen veriler için kuyruk oluşturuyoruz.
        self.aktif = True

        self.dinleme_thread = threading.Thread(target=self._dinle, daemon=True)
        self.dinleme_thread.start()

    
    def send(self, payload): # Veri gönderme fonksiyonunu tanımlıyoruz.
        with self.send_lock: # Gönderim işlemini kilitliyoruz.
            seq = self.send_seq # Sıradaki gönderim sıra numarısnı alıyoruz.
            paket = build_packet(
                
                 # Gönderilecek paketi oluşturuyoruz.
                pkt_type=TYPE_DATA,
                src_id=self.local_id, # Kaynak ID'sini belirliyoruz.
                dst_id=self.peer_id, # Hedef ID değerini belirliyoruz.
                seq_num=seq,
                ack_num=0,
                payload=payload,
            
            )

            self.beklenen_ack = seq #Beklenen ACK numarasını kaydediyoruz.
            
            for deneme in range(1, self.max_retries + 1): # # Belirlenen sayıda gönderim denemesi yapıyoruz.
                self.ack_geldi.clear()

                if deneme == 1: # İlk gönderimi kontrol ediyoruz.
                    log.info("DATA gonderildi (seq=%d, %d byte)", seq, len(payload)) # İlk gönderim bilgisini kaydediyoruz.
                else:
                    log.warning("Timeout, DATA tekrar gonderiliyor (seq=%d, deneme=%d/%d)", seq, deneme, self.max_retries) #Tekrar gönderim bilgisini kaydediyoruz.

                self.carrier.send_segment(self.peer_ip, paket, pkt_type_name="DATA", seq_or_ack=seq) # Paketi karşı tarafa göndereiyoruz.

                if self.ack_geldi.wait(self.timeout): # ACK yanıtını belirlenen süre boyunca bekliyoruz.
                    log.info("ACK onaylandi (seq=%d)", seq)
                    self.beklenen_ack = None
                    self.send_seq += 1 #Gönderim sıra numarasını artırıyoruz.
                    return

            self.beklenen_ack = None
            log.error("Gonderim basarisiz: seq=%d icin %d denemede ACK gelmedi", seq, self.max_retries) # Gönderim hatasını kaydediyoruz.
            raise TransportSendError(f"seq={seq} gonderilemedi (retry limiti doldu)") #Gönderim başarısız olduğunda hata oluşturuyoruz.

    
    def receive(self, timeout=None):  # Gelen verileri almak için fonksiyonu tanımlıyoruz.
        try:
            return self.gelen_kuyruk.get(timeout=timeout)  # Kuyruktan gelen veriyi alıyoruz.
        except queue.Empty: # Kuyruk boşşa hatayı yakalıyoruz.
            return None

   
    def _ack_yolla(self, ack_no):  # ACK gönderme fonksiyonunu tanımlıyoruz.
        ack_pkt = build_packet(  # ACK paketini oluşturuyoruz.
            pkt_type=TYPE_ACK,
            src_id=self.local_id,
            dst_id=self.peer_id,
            seq_num=0,
            ack_num=ack_no,
            payload=b"",
        )
        log.info("ACK gonderildi (ack=%d)", ack_no)
        self.carrier.send_segment(self.peer_ip, ack_pkt, pkt_type_name="ACK", seq_or_ack=ack_no)

    
    def _dinle(self):  # Gelen paketleri dinleyen fonksiyonu tanımlıyoruz.
        while self.aktif:  # Program aktif olduğu sürece dinlemeye devam ediyoruz.
            
            veri = self.carrier.recv_segment()  # Gelen paketi alıyoruz.
            if not veri:  # Veri gelmiş mi? gelmemiş mi? diye kontrol ediyoruz.
                continue

            src_ip, segment = veri  # Kaynak IP ve paket verisini ayırıyoruz.
            if src_ip != self.peer_ip:   # Kaynak IP adresini kontrol ediyoruz.
                continue  # Farklı IP'den gelen paketi atlıyoruz.

            try:
                pkt = parse_packet(segment)  # Gelen paketi çözümlüyoruz.
            except PacketError as e:
                log.warning("Hatali paket atildi:%s",e)
                continue

           
            if pkt.src_id != self.peer_id or pkt.dst_id != self.local_id: # Kaynak ve hedef ID değerlerini kontrol ediyoruz. 
                continue

            if pkt.pkt_type == TYPE_ACK: # Gelen paketin ACK mı? değil mi diye kontrol ediyoruz.
                if self.beklenen_ack is not None and pkt.ack_num == self.beklenen_ack: # Beklenen ACK numarasını kontrol ediyoruz.
                    self.ack_geldi.set()
                else:
                    log.warning("Beklenmeyen ACK yoksayildi (gelen=%d, beklenen=%s)", pkt.ack_num, self.beklenen_ack)

            elif pkt.pkt_type == TYPE_DATA:  # Gelen paketin Data mı? değil mi diye kontrol ediyoruz.
                if pkt.seq_num == self.expected_seq: # Paket sıra numarasını kontrol ediyoruz.
                    log.info("DATA alindi (seq=%d)",pkt.seq_num)
                    self.expected_seq += 1
                    self.gelen_kuyruk.put(pkt.payload)  # Gelen veriyi kuyruğa ekliyoruz.
                    self._ack_yolla(pkt.seq_num) # Gelen paketin ACK yanıtını gönderiyoruz.
                    
                elif pkt.seq_num < self.expected_seq:  # Paketin daha önce gelip gelmediğini kontrol ediyoruz

                    log.warning("Duplikat DATA (seq=%d), tekrar ACK yollaniyor", pkt.seq_num) # Tekrarlanan paket bilgisini kaydediyoruz.

                    self._ack_yolla(pkt.seq_num)
                else:
                    log.warning("Sira disi DATA atildi (gelen=%d, beklenen=%d)", pkt.seq_num, self.expected_seq) # Sıra dışı paket bilgisini kaydediyoruz.

    def close(self):  # Bağlantıyı kapatma fonksiyonunu tanımlıyoruz.
        self.aktif = False # Dinleme işlemini durduruyoruz.
        
        if self.dinleme_thread.is_alive(): # Thread'in çalışıp çalışmadığını kontrol ediyoruz.
            self.dinleme_thread.join(timeout=1.0) # Thread'in kapanmasını bekliyoruz.
        self.carrier.close()
