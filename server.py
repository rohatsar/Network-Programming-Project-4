import logging 
import threading

from secure_trans import ReliableTransport,TransportSendError
from state_error_controller import new_page, rec_on, make_mes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s"


    )

SERVER_IP = "127.0.0.1"
CLIENT_IP = "127.0.0.1"


SERVER_ID = 2003#sunucu kimliği
CLIENT_ID = 1903 #istemci kimliği

def listen_s(tr,ses):
    """listen client for messeages."""
    while ses["state"]!="CLOSED":#oturum kapanmadıkça diinler
        raw=tr.receive(timeout=0.5)#0.5 bekle

        if raw is None:
            continue

        mes,err_ret=rec_on(ses,raw)#gelen veri çözümmlenir 

        if err_ret is not None:#mesaj hatalıysa error

            try:
                tr.send(err_ret)

            except TransportSendError as te:
                print("Error not send",te)

            continue


        t=mes["type"]
        sender=mes["sender"]

        if t=="HELLO":#istemci bğalnınca 
            print(f"\n{sender} connect.")
            try:
                mess=make_mes("HELLO",ses["name"])
                tr.send(mess)

            except TransportSendError as e:
                print("mess cannot sent")

        elif t=="CHAT":
            print(f"\n{sender}: {mes["text"]}")

        elif t=="ERROR":
            print(f"\n{sender}: {mes["text"]}")

        elif t=="BYE":#karşı taraf sohbeti bitirise
            print(f"\n{sender} gone. {mes.get("text","")}")

            break

def main():

    name=input("Enter sever name: ")
    if name=="":
        name="Server"

    ses=new_page(name)

    tr=ReliableTransport( #ipv4 başlatır
        local_ip=SERVER_IP,
        peer_ip=CLIENT_IP,
        local_id=SERVER_ID,
        peer_id=CLIENT_ID,


    )

    print("Server ok. Wait for cli.")
    print("If you want to exit print /bye \n")

#dinleme fonksiyonu ayrı threae alınır.
    t_listen=threading.Thread(target=listen_s,args=(tr,ses),daemon=True)
    t_listen.start()

    try:
        while ses["state"]!="CLOSED":
            text=input()

            if ses["state"]=="INIT":#hello lmadan mesaj atılmaz.
                print("No one connected yte.")
                continue


            if ses["state"]=="CLOSED":
                break

            if text=="/bye":#çıkış komutu

                try:
                    tr.send(make_mes("BYE",name,text="see you"))

                except TransportSendError as e:
                    print("Bye not gone",e)

                ses["state"]="CLOSED"
                break

            if text!="":#bş deise karşıya gönderir.
                try:
                    tr.send(make_mes("CHAT",name,text=text))

                except TransportSendError as e:
                    print("Meseage not gone.")

    except KeyboardInterrupt:#oturum kapatmak için 
        ses["state"]="CLOSED" 

    finally:
        tr.close()
        print("Server close.")

if __name__ == "__main__":
    main()               
