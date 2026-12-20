from dataclasses import dataclass

@dataclass
class APSession:
    radio:str | None
    original_mac:str | None
    spoofed_mac:str | None
    ssid:str | None
    bssid:str| None
    channel:str | None
    passphrase:str | None
    nm_released:bool = False
    is_clone:bool = False

def init_empty_session() -> APSession:
    session = APSession(None,None,None,None,None,None,None,False,False)
    return session

def build_ap_session( radio:str, original_mac:str, spoofed_mac:str|None, ssid:str, chan:str, bssid:str|None, passphrase:str|None ) -> APSession:

    session = init_empty_session()
    session.radio = radio
    session.original_mac = original_mac
    session.spoofed_mac = spoofed_mac
    session.ssid = ssid
    session.channel = chan
    session.bssid = bssid
    session.passphrase = passphrase

    return session