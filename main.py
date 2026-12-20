
import time
import colors as c
import terminal as t
import interface
import access_point as ap
import app_config

def index_within_range( index : int, size : int ):
    return 0 <= index < size

def create_manual_ssid() -> dict[str, str]:

    while True:
        name = input("SSID name: ").strip()
        if not name:
            print(f"\n{c.RED} SSID cannot be empty!{c.RESET}\n")
            continue
        if len( name.encode("utf-8") ) > 32:
            print(f"\n{c.RED} SSID must be 32 bytes or fewer!{c.RESET}\n")
            continue
        break

    while True:
        chan = cast_selection_to_int( input("channel: ").strip() )
        if interface.is_valid_channel( chan ):
            break
        print(f"\n{c.RED} Not a valid Wi-Fi channel!{c.RESET}\n")

    # Match the key shape produced by the scan parser so the config builder
    # can treat clone and manual SSIDs identically. A non-empty "passphrase"
    # marks the network as WPA2; absent/empty means open.
    selected = { "ssid": name, "chan": str( chan ) }

    print( f"\n{ c.GREEN }[0]{ c.RESET }| { c.PURPLE }Open network\n{ c.GREEN }[1]{ c.RESET }| { c.PURPLE }WPA2 (password protected){ c.RESET }\n" )
    while True:
        security = cast_selection_to_int( input("selection: ").strip() )
        if security in (0, 1):
            break
        print(f"\n{c.RED} Invalid selection, choose 0 or 1{c.RESET}\n")

    if security == 1:
        selected["passphrase"] = prompt_wpa_passphrase()

    # No real AP to impersonate here, so let the user keep the card's hardware
    # MAC or use a random one. A "bssid" key means "spoof to this"; its absence
    # means "leave the hardware MAC alone".
    print( f"\n{ c.GREEN }[0]{ c.RESET }| { c.PURPLE }Use hardware MAC\n{ c.GREEN }[1]{ c.RESET }| { c.PURPLE }Random MAC{ c.RESET }\n" )
    while True:
        mac_choice = cast_selection_to_int( input("selection: ").strip() )
        if mac_choice in (0, 1):
            break
        print(f"\n{c.RED} Invalid selection, choose 0 or 1{c.RESET}\n")

    if mac_choice == 1:
        selected["bssid"] = interface.generate_random_mac()

    return selected

def prompt_wpa_passphrase() -> str:
    # WPA2-PSK passphrase: 8-63 printable ASCII characters. Not stripped,
    # since surrounding spaces are significant to the key.
    while True:
        passphrase = input("WPA2 passphrase: ")
        if not 8 <= len( passphrase ) <= 63:
            print(f"\n{c.RED} Passphrase must be 8-63 characters!{c.RESET}\n")
            continue
        if not passphrase.isascii() or not passphrase.isprintable():
            print(f"\n{c.RED} Passphrase must be printable ASCII!{c.RESET}\n")
            continue
        return passphrase

def display_ssid_creation_options() -> str:

    for i in range(5):
        print( f"\rLets create an SSID{i * "."}", end="", flush=True )
        time.sleep(.5)

    while True:
        print(f"\n{c.RESET }{ t.BANNER }\n"  )
        print( f"{ c.GREEN }[0]{ c.RESET }| { c.PURPLE }Clone a nearby SSID\n{ c.GREEN }[1]{ c.RESET }| { c.PURPLE }Create your own SSID{ c.RESET }\n" )
        response = input("selection: ").strip()

        if response:
            return response

def cast_selection_to_int( selection ) -> int:
    while True:
        try:
            cast = int( selection )
            return cast
        except ValueError:
            print(f"\n{c.RED} Response must be a number!{c.RESET}\n")
            selection = input("selection: ").strip()

        

def handle_ssid_selection_prompt( selected_radio : str,  ) -> dict[str, str]:

    while True:

        response = cast_selection_to_int( display_ssid_creation_options() )

        if response == 0:

            result = interface.scan_nearby_ssid( selected_radio )

            if result != None:

                nearby_ssid = interface.parse_wifi_scan( result )
                interface.display_nearby_ssid( nearby_ssid )
                ssid_list = interface.build_ssid_list( nearby_ssid )
                ssid_index = cast_selection_to_int( input("selection: ").strip() )

                if index_within_range( ssid_index, len( ssid_list ) ):
                    print(f"{t.BANNER}\n SSID set to: {ssid_list[ssid_index]}")
                    return nearby_ssid[ssid_index]

                else:
                    print(f"\n{c.RED} selected index out of range, select a lower value{c.RESET}\n")

        elif response == 1:

            selected = create_manual_ssid()
            print(f"{t.BANNER}\n SSID set to: {selected['ssid']}")
            return selected

        else:
            print(f"\n{c.RED} Invalid selection, choose 0 or 1{c.RESET}\n")


def init_ap_session():
    device_selection = interface.handle_device_selection_prompt()
    selected_radio = interface.DEVICE_DATA.device_names[ device_selection ]
    original_mac = interface.DEVICE_DATA.devices[selected_radio]

    selected_ssid_details = handle_ssid_selection_prompt( selected_radio )

    # Release the radio from NetworkManager now that scanning is done. Must come
    # before the MAC spoof (NM would otherwise revert the address) and generally be a PITA
    response = interface.stop_managing_radio( selected_radio )

    # Spoof the radio MAC before hostapd starts: the cloned AP's scanned BSSID,
    # or a random MAC the manual path generated. A missing/empty "bssid" (manual
    # "use hardware MAC") leaves the card's own MAC in place.
    desired_mac = selected_ssid_details.get("bssid")

    if desired_mac:
        interface.set_radio_mac( selected_radio, desired_mac )

    session = ap.build_ap_session(
        selected_radio,
        original_mac,
        desired_mac,
        selected_ssid_details["ssid"],
        selected_ssid_details["chan"],
        selected_ssid_details.get("bssid"),
        selected_ssid_details.get("passphrase"),
    )

    return session

running = True 

while running: 

    session = init_ap_session()

    hostapd_config = app_config.build_hostapd_config( session )

    app_config.write_ap_config( hostapd_config )




    running = False



