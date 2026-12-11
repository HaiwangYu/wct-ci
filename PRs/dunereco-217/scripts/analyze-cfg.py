import sys, json, bz2, collections
wf, cfgs = sys.argv[1], sys.argv[2:]
store = json.load(bz2.open(wf))["Store"]
wire_anodes = sorted(a["Anode"]["ident"] for a in store["anodes"])
print("wire file anodes: n=%d idents %d..%d" % (len(wire_anodes), wire_anodes[0], wire_anodes[-1]))
for c in cfgs:
    cfg = json.load(open(c))
    types = collections.Counter(x.get("type") for x in cfg)
    ap = sorted(x["data"]["ident"] for x in cfg if x.get("type") == "AnodePlane")
    missing = [i for i in ap if i not in set(wire_anodes)]
    fans = collections.Counter((x["type"], x["data"].get("multiplicity")) for x in cfg if x.get("type") in ("DepoSetFanout","FrameFanin"))
    app = [x for x in cfg if x.get("type") in ("TbbFlow","Pgrapher")]
    edges = len(app[0]["data"]["edges"]) if app else None
    print("\n%s:\n  components %d, AnodePlane n=%d idents %d..%d, not in wire file: %d %s" % (c, len(cfg), len(ap), ap[0], ap[-1], len(missing), (missing[:3] if missing else "")))
    print("  fan nodes (type, multiplicity): %s" % dict(sorted(fans.items())))
    print("  graph app %s, edges %s; frame savers: %s" % (app[0]["type"] if app else None, edges, sorted(x["name"] for x in cfg if x.get("type") == "wclsFrameSaver")))
