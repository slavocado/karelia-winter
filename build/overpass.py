import json,urllib.request,urllib.parse,sys
names=sys.argv[1:]
for n in names:
    q=f'[out:json][timeout:60];(nwr["name"~"{n}",i](59.5,29.0,67.0,38.0););out center 8;'
    d=urllib.parse.urlencode({"data":q}).encode()
    try:
        r=json.load(urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter",data=d,headers={"User-Agent":"karelia-trip-planner/1.0"}),timeout=90))
    except Exception as e:
        print(n,"ERR",e); continue
    print("==",n)
    for e in r["elements"][:8]:
        c=e.get("center",e); t=e.get("tags",{})
        print(f'  {c.get("lat"):.5f},{c.get("lon"):.5f}  {t.get("name")} | {t.get("natural") or t.get("waterway") or t.get("place") or t.get("tourism") or t.get("historic") or t.get("amenity") or ""}')
