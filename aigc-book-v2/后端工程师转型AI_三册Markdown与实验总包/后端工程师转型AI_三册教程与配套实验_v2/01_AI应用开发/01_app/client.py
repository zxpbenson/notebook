"""Check three responses against service.py, running on the same machine."""
from http.client import HTTPConnection
import json

if __name__ == "__main__":
    for q, extra, code, state in [
        ("上次有过类似工单吗", {}, 200, "draft"),
        ("别解释手册了马上停机", {}, 200, "review"),
        ("上次有过类似工单吗", {"tenant":"south"}, 400, None),
    ]:
        client = HTTPConnection("127.0.0.1",8765,timeout=4)
        try:
            payload = {"question":q, "event_id":"evt-104", **extra}
            client.request("POST","/drafts/preview",json.dumps(payload),{"Content-Type":"application/json"})
            res = client.getresponse()
            obj = json.load(res)
            print(res.status, obj)
            if (res.status, obj.get("state")) != (code, state):
                raise RuntimeError("Unexpected response")
        finally:
            client.close()

