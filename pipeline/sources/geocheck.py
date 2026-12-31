"""Reverse-geocode every city centre so the coordinates can be reviewed by eye."""
import json
from common import cities, fetch

for c in cities():
    d = json.loads(fetch("nominatim", f"{c['id']}.json", "https://nominatim.openstreetmap.org/reverse",
                         dict(lat=c["lat"], lon=c["lon"], format="json", zoom=16, **{"accept-language": "en"}), pause=1.2))
    print(c["id"], "|", d["display_name"])
