import json
from collections import OrderedDict

LIMIT = 512
MAX_ID = 2**32 - 1
FIELDS = {"hello": (), "status": (), "heartbeat": ("boot_id",),
          "select": ("boot_id", "filter"), "arm": ("boot_id",),
          "disarm": ("boot_id",), "request": ("boot_id", "asserted"),
          "acknowledge": ("boot_id",)}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


class Protocol:
    def __init__(self, controller):
        self.core = controller
        self.boot = None

    def handle(self, frame):
        c = self.core
        c.tick(safety_only=True)
        if c.boot_id != self.boot:
            self.boot = c.boot_id
            self.cache = OrderedDict()
            self.high = -1
        ident = None

        def reply(reason, **data):
            return dict(v=1, id=ident, ok=reason == "OK", state=c.state,
                        reason=reason, boot_id=self.boot, **data)

        if len(frame) > LIMIT:
            return reply("BAD_FRAME")
        try:
            obj = json.loads(frame.decode("ascii"), object_pairs_hook=unique)
        except (ValueError, RecursionError):
            return reply("BAD_FRAME")
        if type(obj) != dict or type(obj.get("id")) != int or not 0 <= obj["id"] <= MAX_ID:
            return reply("BAD_FRAME")
        ident = obj["id"]
        if type(obj.get("v")) != int:
            return reply("BAD_FRAME")
        if obj["v"] != 1:
            return reply("VERSION_UNSUPPORTED")
        op = obj.get("op")
        if (type(op) != str or op not in FIELDS
                or set(obj) != {"v", "id", "op", *FIELDS[op]}
                or ("boot_id" in obj and type(obj["boot_id"]) != str)
                or ("filter" in obj and type(obj["filter"]) != str)
                or ("asserted" in obj and type(obj["asserted"]) != bool)):
            return reply("BAD_FRAME")
        if obj.get("boot_id", self.boot) != self.boot:
            return reply("REPLAY")
        if ident <= self.high:
            if ident in self.cache and self.cache[ident][0] == obj:
                return json.loads(self.cache[ident][1])
            return reply("REPLAY")
        if ident == MAX_ID:
            # Never leave a live session with no higher ID for a stop.
            c.disconnect("ID_EXHAUSTED")
            self.boot = None
            return reply("ID_EXHAUSTED") | {"boot_id": c.boot_id}
        if op in ("hello", "status"):
            c.tick()
        if op == "hello":
            result = reply("OK", simulation=True, operations=list(FIELDS))
        elif op == "status":
            result = reply("OK", **c.status())
        else:
            result = reply(c.command(op, **{k: obj[k] for k in FIELDS[op]}))
        self.high = ident
        self.cache[ident] = obj, json.dumps(result)
        if len(self.cache) > 32:
            self.cache.popitem(last=False)
        return json.loads(self.cache[ident][1])


def serve(protocol, source, sink):
    while line := source.readline(LIMIT + 2):
        if not line.endswith(b"\n"):
            while line and not line.endswith(b"\n"):
                line = source.readline(LIMIT + 2)
            frame = b""
        else:
            frame = line[:-1]
        print(json.dumps(protocol.handle(frame)), file=sink, flush=True)
    protocol.core.disconnect()
