import logging
from raw_read import FaultInjector
from secure_trans import ReliableTransport,TransportSendError
from state_error_controller import new_page,rec_on,make_mes

logging.basicConfig(

    level=logging.INFO,
    format="%(asctime)s %(message)s",

)

def run_test():
    #all test run hera.

    c_fault=FaultInjector()
    s_fault=FaultInjector()


    c_tr=ReliableTransport(

        "127.0.0.1","127.0.0.1",
        local_id=1903,peer_id=2003,
        timeout=0.8,max_retries=3,
        fault_injector=c_fault
    
    
    )



    s_tr=ReliableTransport(

        "127.0.0.1","127.0.0.1",
        local_id=2003,peer_id=1903,
        timeout=0.8,max_retries=3,
        fault_injector=s_fault
    
    )


    c_ses=new_page("Client")
    s_ses=new_page("Server")


    try:

        #normal durum
        print("\n[1] Normal flov test")

        c_tr.send(make_mes( "HELLO","Client"))

        mes,err=rec_on(s_ses,s_tr.receive (timeout=2.0))

        assert mes["type"]=="HELLO" and s_ses["state"]== "ACTIVE"
        s_tr.send( make_mes("HELLO","Server"))

        mes,err=rec_on(c_ses,c_tr.receive(timeout=2.0))
        assert mes["type"]=="HELLO" and c_ses["state"]=="ACTIVE"


        c_tr.send( make_mes("CHAT","Client" ,text="hi server"))
        mes, err=rec_on(s_ses,s_tr.receive(timeout=2.0))

        assert mes["text"]=="hi server"
        print("Sever take:",mes["text"])

        s_tr.send(make_mes( "CHAT","Server",text="hi cli"))

        mes,err=rec_on(c_ses,c_tr.receive(timeout=2.0))
        assert mes["text"]=="hi cli"
        print("Cli take:  ",mes["text"])
        
        #bad json
        mes,err=rec_on(s_ses, b"not_good_json")
        assert mes is None and err is not None

        print("Bad mes error ok, no crsh.")


        #2. drop data
        print("\n"
        "[2] Drop data test")

        c_fault.drop_next_data=1 

        c_tr.send(make_mes("CHAT","Client",text="this mes. go again"))

        mes,err=rec_on(s_ses,s_tr.receive(timeout=3.0))

        assert mes["text"]=="this mes. go again"
        print("Data drop ok:",mes["text"])

        #3. drop ack
        print("\n[3] Drop ack test")

        s_fault.drop_next_ack=1
        c_tr.send(make_mes("CHAT", "Client",text="ak drop tes"))
        mes ,err=rec_on (s_ses,s_tr.receive (timeout= 3.0))

        assert mes["text"]=="ack drop tes"

        assert s_tr.receive(timeout=0.5) is None

        print("Ack drop ok, no duplcate.")


        #4a. corrupt packet
        print("\n[4a] Bad packt test")
        c_fault.corrupt_next_data=1
        c_tr.send(make_mes("CHAT","Client",text="corupt packet tes"))
        mes,err=rec_on(s_ses,s_tr.receive(timeout=3.0))
        assert mes["text"]=="corupt packet tes"
        print("Bad packt droped, new one comed.")

        #bye close
        c_tr.send( make_mes("BYE","Client", text="see u"))
        
        mes,err=rec_on(s_ses,s_tr.receive (timeout =2.0))


        assert mes["type"]=="BYE" and s_ses["state"]=="CLOSED"

        print("Bye comed, sesion close.")

        #4b. retry limit
        print("\n[4b] Retry lmit test")

        c_fault.drop_all_outgoing=True
       
        try:

            c_tr.send(make_mes("CHAT","Client",text="not go"))
            assert False,"Need error here"


        except TransportSendError as e:
            print("Expected eror comed:",e)


        print("\nAll tes pass.")

    finally:
        c_tr.close()
        s_tr.close()

if __name__=="__main__":
    run_test()