"""A canonicalized *subset* of streaming events. Local fixtures only, no network."""
import json

def item(slot, ticket):
    return {"type": "function_call", "id": "fc_"+str(slot),
            "call_id":"call_"+str(slot), "name":"read_ticket",
            "arguments":json.dumps({"ticket":ticket},separators=(",",":"))}

def events():
    a,b = item(0,"T-17"), item(1,"T-19")
    result = []
    for n,call in enumerate([a,b]):
        result.append({"type":"response.output_item.added", "output_index":n,
                       "item":{**call, "arguments":""}})
    # Same prefix. Call 1 finishes first, followed by call 0.
    for i,delta in [(0,'{"ticket":"T-1'), (1,'{"ticket":"T-1'), (1,'9"}'), (0,'7"}')]:
        result.append({"type":"response.function_call_arguments.delta",
                       "item_id":"fc_"+str(i), "output_index":i, "delta":delta})
    for i,call in [(1,b),(0,a)]:
        result.append({"type":"response.function_call_arguments.done",
                       "output_index":i,"item_id":call["id"],"arguments":call["arguments"]})
        result.append({"type":"response.output_item.done","output_index":i,"item":call})
    result.append({"type":"response.completed",
                   "response":{"status":"completed","output":[a,b]}})
    return result

def distinct_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate_key")
    return obj

def collect(stream):
    """One response only. Input is a sequence of parsed, projected events."""
    pending, registered, sealed, done = {},set(),set(),set()
    complete = False
    for event in stream:
        kind = event["type"]
        if complete:
            raise ValueError("after_completion")
        if kind == "response.completed":
            body = event["response"]
            if (body["status"] != "completed" or not pending or done != set(pending)
                    or sorted(pending) != list(range(len(pending)))
                    or body["output"] != [pending[i] for i in sorted(pending)]):
                raise ValueError("inconsistent_final")
            complete = True
            continue
        if kind in {"error","response.failed","response.incomplete"}:
            raise ValueError("upstream_failed")
        i = event["output_index"]
        if type(i) is not int or i<0 or i>=8 or i in done:
            raise ValueError("bad_slot")
        if kind == "response.output_item.added":
            x = event["item"]
            if (i in pending or x["type"] != "function_call" or x["name"] != "read_ticket"
                    or type(x["id"]) is not str or type(x["call_id"]) is not str
                    or not x["call_id"] or x["call_id"] in registered
                    or not x["id"] or any(y["id"]==x["id"] for y in pending.values())
                    or x["arguments"] != ""):
                raise ValueError("bad_identity")
            pending[i] = dict(x)
            registered.add(x["call_id"])
        elif i not in pending:
            raise ValueError("missing_start")
        elif kind == "response.output_item.done":
            if i not in sealed or pending[i] != event["item"]:
                raise ValueError("bad_item")
            done.add(i)
        elif event["item_id"] != pending[i]["id"] or i in sealed:
            raise ValueError("bad_fragment")
        elif kind == "response.function_call_arguments.delta":
            pending[i]["arguments"] += event["delta"]
            if len(pending[i]["arguments"])>256:
                raise ValueError("too_long")
        elif kind == "response.function_call_arguments.done":
            if event["arguments"]!=pending[i]["arguments"]:
                raise ValueError("argument_mismatch")
            sealed.add(i)
        else:
            raise ValueError("unexpected_event")
    if not complete:
        raise ValueError("interrupted")
    result = []
    for i in sorted(pending):
        x = pending[i]
        args = json.loads(x["arguments"],object_pairs_hook=distinct_keys)
        if type(args) is not dict or set(args)!={"ticket"} or type(args["ticket"]) is not str:
            raise ValueError("bad_schema")
        result.append((x["call_id"],args["ticket"]))
    return result

def preview(stream,allowed):
    # Authorization happens after collecting the whole response, before any read.
    try:
        calls=collect(stream)
        if any(ticket not in allowed for _,ticket in calls):
            raise ValueError("denied")
    except (KeyError, TypeError, ValueError) as exc:
        return ("review",str(exc))
    return ("ready",calls)

if __name__ == "__main__":
    visible = {"T-17","T-19"}
    rows = events()
    print("complete",preview(rows,visible))
    print("no terminal",preview(rows[:-1],visible))
    print("denied",preview(rows,{"T-17"}))
    rows[2]["item_id"]="fc_1"
    print("misrouted",preview(rows,visible))

