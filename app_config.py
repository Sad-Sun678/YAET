import interface
import access_point as ap 

def build_hostapd_config( ap_session : ap.APSession ) -> dict[str,str]:

    config = {
        "interface": ap_session.radio,
        "driver": "nl80211",
        "ssid": ap_session.ssid,
        "channel": ap_session.channel,
        "hw_mode": interface.hw_mode_for_channel( ap_session.channel ),
        "auth_algs": 1,
    }

    passphrase = ap_session.passphrase

    if passphrase:
        config["wpa"] = 2
        config["wpa_passphrase"] = passphrase
        config["wpa_key_mgmt"] = "WPA-PSK"
        config["rsn_pairwise"] = "CCMP"
    else:
        config["wpa"] = 0

    return config

def write_ap_config( hostapd_config ):
    with open( "config.conf", "w", encoding= "utf-8" ) as file:
        for k,v in hostapd_config.items():
            text = f"{ k }={ v }\n"
            file.write( text )