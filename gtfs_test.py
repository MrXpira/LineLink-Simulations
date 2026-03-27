from google.transit import gtfs_realtime_pb2
import requests
## For the Real Time Feed: https://www.transit.land/feeds/f-9ydy-wichitatransit~rt
url = "https://bus.wichitatransit.org/InfoPoint/GTFS-Realtime.ashx?Type=TripUpdate"
r = requests.get(url, timeout=10)
r.raise_for_status()

print("content-type:", r.headers.get("Content-Type"))
print("content len:", len(r.content))

# quick sanity
if b"<!DOCTYPE html>" in r.content or b"zip" in r.content[:80].lower():
    raise ValueError("Response is not GTFS-RT protobuf payload")

feed = gtfs_realtime_pb2.FeedMessage()
feed.ParseFromString(r.content)   # now valid protobuf input
print(feed)