import json,time,urllib.request,urllib.parse,sys
for q in sys.argv[1:]:
    url="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode({"q":q,"format":"json","limit":4,"accept-language":"ru","viewbox":"29,67,38,59.5","bounded":1})
    try: r=json.load(urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"karelia-trip-planner/1.0"}),timeout=20))
    except Exception as e: r=[];print(q,"ERR",e)
    print("==",q)
    for x in r: print(f'  {float(x["lat"]):.5f},{float(x["lon"]):.5f} {x["type"]:14} {x["display_name"][:100]}')
    time.sleep(1.1)
