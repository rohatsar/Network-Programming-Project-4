import logging
from raw_read import FaultInjector
from secure_trans import ReliableTransport, TransportSendError

logging.basicConfig( # Log kayıtlarının nasıl gösterileceğini ayarlıyoruz.
    level=logging.INFO,  # INFO seviyesindeki ve daha önemli log mesajlarını gösteriyoruz.
    format="%(asctime)s - %(levelname)s - %(message)s",  # Log mesajlarının tarih, seviye ve içerik bilgilerini belirliyoruz.
    datefmt="%H:%M:%S",
)

 
def testi_calistir():# Transport katmanının testlerini çalıştıracak fonksiyonu tanımlıyoruz.
    hata_istemci = FaultInjector() #  Yapay ağ hataları oluşturmak için nesne oluşturuyoruz.
    hata_sunucu = FaultInjector() # Sunucu için hata nesnesi oluşturuyoruz.

    istemci = ReliableTransport(  # İstemci bağlantısını oluşturuyoruz.
        "127.0.0.1", "127.0.0.1",
        local_id=1903, peer_id=2003, # Tarafların kimliklerini belirliyoruz.
        timeout=0.82, max_retries=3, # Zaman aşımı ve tekrar sayısını belirliyoruz.
        fault_injector=hata_istemci, # İstemcinin hata nesnesini bağlıyoruz.
    )
    sunucu = ReliableTransport(  # Sunucu bağlantısını oluşturuyoruz.
        "127.0.0.1", "127.0.0.1",
        local_id=2003, peer_id=1903,
        timeout=0.82, max_retries=3,
        fault_injector=hata_sunucu,
    )

    try:
      
        print("\n[1] Normal gonderim testi")
        istemci.send(b"selam sunucu") # İstemciden sunucuya mesaj gönderiyoruz.
        gelen = sunucu.receive(timeout=2.0) # Sunucuda mesajı bekliyoruz.
        assert gelen == b"selam sunucu", f"Beklenen gelmedi: {gelen}" # Gelen mesajı kontrol ediyoruz.

        sunucu.send(b"aleykum selam") # Sunucudan istemciye cevap gönderiyoruz.
        gelen = istemci.receive(timeout=2.0)
        assert gelen == b"aleykum selam", f"Beklenen gelmedi: {gelen}"

       
        print("\n[2] DATA paketi dusurme testi")
        hata_istemci.drop_next_data = 1 # Gönderilecek ilk Data paketini düşürüyoruz.
        istemci.send(b"ilk denemede dusecek mesaj")
        gelen = sunucu.receive(timeout=3.0)
        assert gelen == b"ilk denemede dusecek mesaj"

       
        print("\n[3] ACK dusurme ve duplikat testi")
        hata_sunucu.drop_next_ack = 1
        istemci.send(b"ack kaybi testi")
        assert sunucu.receive(timeout=3.0) == b"ack kaybi testi"

    
        tekrar_var_mi = sunucu.receive(timeout=0.5)  # Aynı mesajın tekrar gelmiş mi gelmemiş mi diye kontrol ediyoruz.
        assert tekrar_var_mi is None, f"Duplikat mesaj ust katmana cikti: {tekrar_var_mi}"

       
        print("\n[4a] Checksum bozma testi")
        hata_istemci.corrupt_next_data = 1
        istemci.send(b"bozuk gidecek paket")
        assert sunucu.receive(timeout=3.0) == b"bozuk gidecek paket" # Bozuk paket sonrası mesajın doğru ulaştığını kontrol ediyoruz.

        print("\n[4b] Retry limiti asimi testi")
        hata_istemci.drop_all_outgoing = True  # İstemciden çıkan bütün paketleri düşürüyoruz.
        try:
            istemci.send(b"bu mesaj ulasmayacak")
            print("HATA: TransportSendError firlatilmasi gerekiyordu!")
        except TransportSendError as e: # Beklenen gönderim hatasını yakalıyoruz.
            print(f"Tamam, beklenen hata yakalandi -> {e}")

        print("\nHepsi gecti, transport katmani sorunsuz calisiyor.")

    finally:  # Hata oluşsa bile bağlantıları kapatıyoruz.
        istemci.close()
        sunucu.close()


if __name__ == "__main__":
    testi_calistir()