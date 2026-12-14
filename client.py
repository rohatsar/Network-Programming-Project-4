import logging
import threading

from secure_trans import ReliableTransport,TransportSendError
from state_error_controller import new_page,rec_on,make_mes  

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s"


)

CLIENT_IP = "127.0.0.1"
SERVER_IP = "127.0.0.1"


CLIENT_ID = 1903  # istemcinin kimliği
SERVER_ID = 2003  # sunucunun kimliği

def listen_c(tr,ses):
    """Listen server"""

    while ses["state"]!="CLOSED":
        raw=tr.receive(timeout=0.5)

        if raw is None:
            continue


        mes,err_ret=rec_on(ses,raw)

        if err_ret is not None:  # Mesaj hatalıysa eeror yollar
            try:
                tr.send(err_ret)

            except TransportSendError as te:

                print("Error not send",te)
            continue

        t=mes["type"]
        sender=mes["sender"]

        if t=="HELLO":#hello mesaı ile sohbete başlanır.
            print(f"\n{sender}connected.Message ok.")

        elif t=="CHAT":
            print(f"\n{sender}: {mes['text']}")

        elif t=="ERROR":
            print(f"\n{sender}: {mes['text']}")

        elif t=="BYE":#sunucu kapandıysa.
            print(f"\n{sender} gone. {mes.get('text','')}")
            break


def main():


    name=input("Enter client name: ")

    if name=="":
        name="Client"

    ses=new_page(name)#yeni session 

    tr=ReliableTransport(#ipv4 başlar
        
        local_ip=CLIENT_IP,
        peer_ip=SERVER_IP,
        local_id=CLIENT_ID,
        peer_id=SERVER_ID,
    
    
    )

    #thread mesaj alma ve okuma kontrolü için
    t_listen=threading.Thread(target=listen_c,args=(tr,ses),daemon=True)
    t_listen.start()

    print("Send to hello .")

    try:

        tr.send(make_mes("HELLO",name))#ilk hello mesaj

    except TransportSendError as e:

        print("Sunucuya ulasilamadi:",e)
        tr.close()
        
        return

    print("If you want to exi print:: /bye \n")

    try:

        while ses["state"]!="CLOSED":
            text=input()

            if ses["state"]=="CLOSED":
                break

            if ses["state"]=="INIT":#hello kontrol
                print("Wait for hello from server." \
                "")
                continue

            if text=="/bye":#çıkış komutu

                try:

                    tr.send(make_mes("BYE",name,text="see you"))

                except TransportSendError as e:

                    print("Bye not goned",e)

                ses["state"]="CLOSED"

                break

            if text!="":#text boş olamaz

                try:

                    tr.send(make_mes("CHAT",name,text=text))

                except TransportSendError as e:

                    print("Message not gone.")

    except KeyboardInterrupt:
        
        ses["state"]="CLOSED"

    finally:
        
        tr.close()
        print("Client close.")


if __name__=="__main__":
    main()

