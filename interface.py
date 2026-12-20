import subprocess
import types
import colors as c
import terminal as t
import re
import random

class IwDataclass: 
    def __init__( self ) -> None:
        self.devices: dict[str, str] = parse_iw_dev( list_iw_dev() )
        self.device_names: list[str] = init_device_names( self.devices )

def try_run_command( command : list[str], timeout: int = 30 ) -> subprocess.CompletedProcess[str] | None:

    try: 
        return subprocess.run( command, check = True, capture_output = True, text = True )
    
    except subprocess.CalledProcessError as error:
        print(f"Return code:{error.returncode}\nError:{error.stderr}\nText:{error.stdout} ")

    except FileNotFoundError:
        print(f"Command not found: {command[0]}")

    except subprocess.TimeoutExpired:
        print(f"Command timed out after {timeout}s: {' '.join(command)}")

    return None

def print_command_result( result : subprocess.CompletedProcess[str] ) :
    
    if result:
        print(result.stdout)

def stop_managing_radio( device_name : str ) -> subprocess.CompletedProcess[str] | None:

    command = ["nmcli" , "device", "set", device_name, "managed", "no"]
    return try_run_command( command, 30 )

def generate_random_mac() -> str:
    # Random unicast, locally-administered MAC (clear bit0, set bit1 of the
    # first octet) so it is a valid AP address that isn't a real vendor OUI.
    first = ( random.randint( 0, 255 ) & 0xFE ) | 0x02
    octets = [first] + [ random.randint( 0, 255 ) for _ in range(5) ]
    return ":".join( f"{o:02x}" for o in octets )

def set_radio_mac( radio : str, mac : str ) -> subprocess.CompletedProcess[str] | None:
    # Spoof the interface MAC so hostapd advertises it as the BSSID.
    # Must run before hostapd starts; the link has to be down to change it.
    try_run_command( ["ip", "link", "set", "dev", radio, "down"], 30 )
    result = try_run_command( ["ip", "link", "set", "dev", radio, "address", mac], 30 )
    try_run_command( ["ip", "link", "set", "dev", radio, "up"], 30 )
    return result
    

def scan_nearby_ssid( radio : str ):
    command = [
        "nmcli", "-t",
        "-f", "BSSID,SSID,MODE,CHAN,RATE,SIGNAL,SECURITY",
        "device", "wifi", "list",
        "ifname", radio,
    ]
    return try_run_command( command, 30 )

def parse_wifi_scan(result: subprocess.CompletedProcess[str] | None) -> list[dict[str, str]]:
    networks: list[dict[str, str]] = []
    if result is None:
        return networks

    fields = ["bssid", "ssid", "mode", "chan", "rate", "signal", "security"]

    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        # split on ":" but not "\:" (escaped colons inside the MAC)
        # RETURN OF THE MAC 
        parts = re.split(r'(?<!\\):', line)
        parts = [p.replace(r'\:', ':') for p in parts]
        networks.append(dict(zip(fields, parts)))

    return networks

def build_ssid_list( nearby_ssid : list[dict[str,str]] ) -> list[str]:

    ssids = []

    for listing in nearby_ssid:
        for k, v in listing.items():
            if k == "ssid":
                ssids.append( v )

    return ssids

def hw_mode_for_channel( chan : str | None ) -> str:
    # 2.4 GHz channels are 1-14 (hw_mode=g); 5 GHz is 36+ (hw_mode=a).
    # Default to "g" if the channel is missing/unparseable (most compatible).
    if chan:

        try:
            return "g" if int( chan ) <= 14 else "a"
        except ValueError:
            return "g"

    return "g"

def band_label_for_channel( chan : str ) -> str:
    # Human-readable band for display. Blank if the channel is unparseable.
    try:
        return "2.4GHz" if int( chan ) <= 14 else "5GHz"
    except ValueError:
        return ""

# 2.4 GHz: 1-14. 5 GHz: the standard non-DFS/DFS channels hostapd accepts.
VALID_5GHZ_CHANNELS = {
    36, 40, 44, 48, 52, 56, 60, 64,
    100, 104, 108, 112, 116, 120, 124, 128, 132, 136, 140, 144,
    149, 153, 157, 161, 165,
}

def is_valid_channel( chan : int ) -> bool:
    return 1 <= chan <= 14 or chan in VALID_5GHZ_CHANNELS

def list_iw_dev() -> subprocess.CompletedProcess[str] | None:

    command = ["iw", "dev"]
    return try_run_command( command, 30 )

def parse_iw_dev( result : subprocess.CompletedProcess[str] | None ) -> dict[str, str]:

    devices: dict[str, str] = {}

    if result != None:

        interfaces = []
        macs = []

        for line in result.stdout.splitlines():
            
            line = line.strip()

            if line.startswith("Interface"):

                iface = line.split()[1]
                interfaces.append( iface )

            if line.startswith("addr"):

                mac = line.split()[1]
                macs.append( mac )


        for idx, iface in enumerate( interfaces ):
            devices[iface] = macs[idx]

    return devices

def display_nearby_ssid( nearby_ssid : list[dict[str,str]] ):

    ssid_count = 0

    for field in nearby_ssid:

        name = field.get("ssid", "") or "hidden"
        chan = field.get("chan", "")
        band = band_label_for_channel( chan )

        details = " ".join( part for part in ( band, f"chan {chan}" if chan else "" ) if part )
        suffix = f"{c.YELLOW} ({details}){c.RESET}" if details else ""

        print(f"{c.GREEN}[{ssid_count}]{c.YELLOW}|{c.PURPLE} {name}{suffix}{c.RESET}")

        ssid_count += 1

def display_device_dict( devices : dict [str,str] ):
    print("")
    for i, ( k,v ) in enumerate( devices.items() ):
        # formatted -> index | dev_name : mac_addr
        print(f"{ c.GREEN }[{ i }]{ c.RESET }|{ c.YELLOW } { k } { c.RESET }:{ c.BLUE } { v }{ c.RESET }")
    print("")

def init_device_names( devices : dict[str, str] ) -> list[str]:

    device_names : list[str] = []

    for device in devices:
        device_names.append( device )

    return device_names 

DEVICE_DATA = IwDataclass()

def handle_device_selection_prompt() -> int:


    while True:
        
        display_device_dict( DEVICE_DATA.devices )

        selected_device = input( "indicate desired radio to use as AP: " ).strip()

        try:
            selected_device = int(selected_device)

            if not 0 <= selected_device < len( DEVICE_DATA.devices ):

                print( f"\n{ c.RED }selected device index out of range pick choose a listed value{ c.RESET }" )

            else:

                print( f"\n{ c.YELLOW }{ t.BANNER }\n{ c.GREEN }{" " * int( t.calculate_center_space( "AP will be initalized on" ) )}AP will be initalized on { DEVICE_DATA.device_names[selected_device] }!\n{ c.YELLOW }{ t.BANNER }{ c.RESET }\n")

                return selected_device

        except ValueError:

            print(f"\n{ c.RED }device selection value must be a number{ c.RESET }\n")


