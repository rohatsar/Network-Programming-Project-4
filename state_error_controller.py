import json

mess=("HELLO","CHAT","BYE","ERROR")

def make_mes(type,sender,text="",code=""):
    """put mes. into dictionary and transforms to the json and send them to network."""
    data={

        "type":type,
        "sender":sender

    }

    if type=="CHAT" or type=="BYE":
        data["text"]=text

    elif type=="ERROR":
        if code:
            data["code"]=code
        else:
            data["code"]="ERR"
             

        data["text"]=text

    satr=json.dumps(data,sort_keys=True, ensure_ascii=False).encode("utf-8")
    return satr


def read_mes(r_mes):
    """"resolvs bytes into the text and check is  it valid dict,sender adn text's propereties."""

    try:
        r_mes.decode("utf-8")
        data=json.loads(r_mes)

    except Exception as eror:
        raise ValueError("not json like taht.")

    if not isinstance(data,dict):
        raise ValueError("messeage not dict.")

    m_tip=data.get("type")
    sender=data.get("sender")

    if m_tip not in mess:
        raise ValueError("No valid messeage ttype.")


    if type(sender)!=str:
        raise ValueError("Sender should string")
    
    if sender=="":

        raise ValueError("Sender shoudl not empty.")

    if m_tip=="CHAT"or m_tip=="ERROR":

        text=data.get("text")

        if type(text)!=str:
            raise ValueError("Text should str.")

    return data


def new_page(name):
    """open new page/sesion"""
    n_ses={
        "name":name,
        "state":"INIT"


        }
    return n_ses

def rec_on(ses,raw):
    """It solves raw mess and change station and control errors."""

    try:
        mes=read_mes(raw)

    except ValueError as err:
        err_mes=make_mes("ERROR",ses["name"],text=str(err))

        return None,err_mes

    t=mes["type"]

    if t=="ERROR":
        return mes,None

    if ses["state"]=="INIT":
        if t=="HELLO":

            ses["state"]="ACTIVE"
            return mes,None

        mes2=make_mes("ERROR",ses["name"],text="You first should write hello")
        return None,mes2


    if ses["state"]=="ACTIVE":
        if t=="CHAT":
            return mes,None

        
        if t=="BYE":
            ses["state"]="CLOSED"
            return mes,None

        if t=="HELLO":

            mes3=make_mes("ERROR",ses["name"],text="You already connected.")
            return None,mes3

    mess_gen=make_mes("ERROR",ses["name"],text="Closed")
    return None,mess_gen    






