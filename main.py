#! /bin/env python3
import json, requests, sys, argparse
import os


stations_vgn = []
departures = []

Search_char = ""
Station_type = "all"
update = ""

# Program Arguments

parser = argparse.ArgumentParser(
                    prog='VAG_Log',
                    description='utility for finding specific characters on VAG station displays',
                    epilog='beep boop')

parser.add_argument('search')
parser.add_argument('-d', '--display', help='what kind of display to search for [good, all]')
parser.add_argument('-u', '--update', help='which stations to update [good, all]')
#parser.add_argument('-f', '--filter', const='tram,bus,info',  help='[tram, bus, info]')
parser.add_argument('--notify', help='send notification when done', action='store_true')



good_stations = [
    545,  # Wodanstr.
    536,  # Schweiggerstr.
    427,  # Dürrenhof
    535,  # Hummelsteiner Weg
    532,  # Heynestr.
    1730, # Gibitzenhof
    1758, # Finkenbrunn
    1731, # Worzeldorfer Str.
    1764, # Am Rangierbahnhof
    1765, # Trafowerk
    532,  # Heynestr.
    538,  # Alemannenstr.
    233,  # Tiergärtnertor
    730,  # Obere Turnstr.
    630,  # Kohlenhof
    336,  # Tauroggenstr. NOT VERIFIED
]


def update_stations():
    url = "https://start.vag.de/dm/api/v1/haltestellen/VGN?name=%25"
    response = requests.get(url)

    stations = response.json()["Haltestellen"]

    with open("stations.txt", "w") as f:
        for s in stations:
            f.write(str(s) + "\n")


def update_departures():
    count = 1
    for vgn_code in stations_vgn:
        print(str(count) + " / " + str(len(stations_vgn)))
        count += 1
        # api results can be up until betriesbsschluss of next day. so we query 2 days to cover all edge cases
        # default limitcount is 8, so we need to increase it for more results. there's no max value for limitcount, so we use a high number just to be sure 
        url = "https://start.vag.de/dm/api/v1/abfahrten/VGN/" + str(vgn_code) + "?timespan=2880&limitcount=10000000"
        response = requests.get(url).text
        with open("departures/" + str(vgn_code) + ".txt", "w") as f:
            f.write(response)
    return

def update_good_departures():
    count = 1
    for vgn_code in good_stations:
        print(str(count) + " / " + str(len(good_stations)))
        count += 1
        # api results can be up until betriesbsschluss of next day. so we query 2 days to cover all edge cases
        # default limitcount is 8, so we need to increase it for more results. there's no max value for limitcount, so we use a high number just to be sure 
        url = "https://start.vag.de/dm/api/v1/abfahrten/VGN/" + str(vgn_code) + "?timespan=2880&limitcount=10000000"
        response = requests.get(url).text
        with open("departures/" + str(vgn_code) + ".txt", "w") as f:
            f.write(response)
    return


def loadStations():
    if(not os.path.isfile('stations.txt')): return

    global stations_vgn
    with open("stations.txt", "r") as f:
        for s in f.readlines():
            station = json.loads(s.replace("\'", "\""))
            products = ''
            if('Produkte' in station):
                products = station['Produkte']
            if('Bus' in products or 'Tram' in products):
                stations_vgn.append(json.loads(s.replace("\'", "\""))["VGNKennung"])
    stations_vgn.sort()



def load_departures():

    global departures
    for s in stations_vgn:
        with open("departures/" + str(s) + ".txt", "r") as f:
            departures.append(json.loads(f.read()))


    return

def load_good_departures():

    global departures
    for s in good_stations:
        with open("departures/" + str(s) + ".txt", "r") as f:
            departures.append(json.loads(f.read()))



def find_chars(chars):

    all_matches = []


    for station in departures:
        station_name = station["Haltestellenname"]
        matches = set()

        dp = station["Abfahrten"]
        for abfahrt in dp:

            # skip if not tram or bus
            if(abfahrt['Produkt'] != 'Bus' and abfahrt['Produkt'] != 'Tram'):
                #print(abfahrt['Produkt'])
                continue

            text = abfahrt["Richtungstext"]

            
            
            # check for matches in direction text

            for c in chars:
                if(c in text):
                    matches.add(abfahrt["Linienname"] + " Richtung " + text)



        # check for matches in special information (Sonderinformationen)
        information = []
        if("Sonderinformationen" in station):
            information = station["Sonderinformationen"]
        
        for i in information:
            for c in chars:
                if(c in i):
                    matches.add("info: " + i)


        # log if match was found
        if(matches):
            all_matches.append([station_name, matches])
            print("+++  " + station_name + "  +++")
            for m in matches:
                print(m)
    

    return all_matches

def handle_args():
    global Search_char
    global Station_type
    global update

    Search_char = sys.argv[1]
    Station_type = sys.argv[2]

    if(len(sys.argv) > 3):
        update = sys.argv[3]


def send_notification(messages):
    print("NOTIFIED!!!")
    
    message = "+++ Stations found +++\n"

    for m in messages:
        message += m[0] + "\n"
        for i in m[1]:
            message += i + "\n"
        message += "\n"

    url = "https://ntfy.catgirl.cloud/Luc3SsMbYpyfO9HK"
    requests.post(url, data=message)
    



def __main__():

    args = parser.parse_args()    

    #handle_args()

    loadStations()

    if(args.update == "all"):
        update_stations()
        loadStations()
        update_departures()
    elif(args.update == "good"):
        update_good_departures()


    if(args.display == "all"):
        load_departures()
    elif(args.display == "good"):
        load_good_departures()
    else:
        #error
        print("invalid station type")
        return -1


    result = find_chars(args.search)
    
    if(args.notify and result):
        send_notification(result)


    return


__main__()