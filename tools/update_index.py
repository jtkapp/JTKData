#!/usr/bin/env python3
"""JTKData — manifest/index स्वतः अपडेट (GitHub Action ले चलाउँछ; हातले पनि चल्छ)।

काम:
  • index.json मा नभएका तर manifest.json भएका फोल्डर (नयाँ प्याक) आफैँ index मा थप्छ।
  • manifest मा "autolist": true भए प्याक-फोल्डरका सबै फायल (उपफोल्डरसहित, manifest.json बाहेक) आफैँ parts बनाउँछ
    — फायल थप्दा/मेट्दा manifest हातले सच्याउन पर्दैन (फलादेश `phala/` यही तरिकाले)।
  • हरेक भागको bytes/sha1 फेरि गणना; केही फेरिए (वा फायल थपिए/घटे) प्याकको ver +१ (manifest र index.json दुवैमा)।
  • कुनै .json भाग अवैध JSON भए exit 1 (Action फेल → बिग्रेको फायल एपमा पुग्दैन)। .bin भित्र हेर्दैन।
प्रयोग:  python3 tools/update_index.py [रेपो-फोल्डर]   (पूर्वनिर्धारित: हालको फोल्डर)
"""
import hashlib, json, os, sys

root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")

def dump(o): return json.dumps(o, ensure_ascii=False, indent=1) + "\n"
def sha1(b): return hashlib.sha1(b).hexdigest()
def read_json(p): return json.load(open(p, encoding="utf-8"))
def write(p, s): open(p, "w", encoding="utf-8", newline="\n").write(s)

idx_path = os.path.join(root, "index.json")
idx = read_json(idx_path)
known = {p["id"] for p in idx["packs"]}

# नयाँ प्याक खोज्ने: <फोल्डर>/manifest.json भएको तर index मा नभएको
for d in sorted(os.listdir(root)):
    mp = os.path.join(root, d, "manifest.json")
    if os.path.isfile(mp) and not d.startswith(".") and d not in known:
        m = read_json(mp)
        idx["packs"].append({"id": m.get("id", d), "title": m.get("title", d), "ver": int(m.get("ver", 1)),
                             "files": 0, "bytes": 0, "manifest": f"{d}/manifest.json"})
        print(f"➕ नयाँ प्याक index मा: {d}")

changed_files, errors = [], []

for p in idx["packs"]:
    mpath = os.path.join(root, p["manifest"])
    m = read_json(mpath)
    pdir = os.path.dirname(mpath)
    old = {x["file"]: x for x in m.get("parts", [])}
    dirty = False

    if m.get("autolist"):
        files = []
        for dp, dn, fn in os.walk(pdir):
            dn[:] = sorted(x for x in dn if not x.startswith("."))
            for f in sorted(fn):
                if f.startswith(".") or (dp == pdir and f == "manifest.json") or f.endswith(".tmp"):
                    continue
                files.append(os.path.relpath(os.path.join(dp, f), pdir).replace(os.sep, "/"))
        files.sort()
        if files != [x["file"] for x in m.get("parts", [])]:
            dirty = True
            for f in files:
                if f not in old: changed_files.append(f"{p['id']}/{f}  (नयाँ)")
            for f in old:
                if f not in files: changed_files.append(f"{p['id']}/{f}  (हटाइयो)")
        m["parts"] = [dict(old.get(f, {"file": f}), file=f) for f in files]

    for part in m["parts"]:
        f = os.path.join(pdir, part["file"])
        if not os.path.isfile(f):
            errors.append(f"{p['id']}/{part['file']}: फायल छैन (manifest मा छ)"); continue
        b = open(f, "rb").read()
        if f.endswith(".json"):
            try: json.loads(b.decode("utf-8"))
            except Exception as e: errors.append(f"{p['id']}/{part['file']}: अवैध JSON — {e}")
        if part.get("bytes") != len(b) or part.get("sha1") != sha1(b):
            if f"{p['id']}/{part['file']}" not in " ".join(changed_files):
                changed_files.append(f"{p['id']}/{part['file']}")
            part["bytes"], part["sha1"] = len(b), sha1(b)
            dirty = True

    if not m.get("autolist"):
        listed = {x["file"] for x in m["parts"]} | {"manifest.json"}
        for fn in sorted(os.listdir(pdir)):
            if fn not in listed and not fn.startswith("."):
                print(f"⚠️ {p['id']}/{fn}: manifest मा छैन — एपले तान्दैन")
    if dirty:
        m["ver"] = int(m.get("ver", 1)) + 1
        write(mpath, dump(m))
        p["ver"] = m["ver"]
    p["files"] = len(m["parts"])
    p["bytes"] = sum(x["bytes"] for x in m["parts"])

if errors:
    print("❌ समस्या:\n  " + "\n  ".join(errors)); sys.exit(1)

new = dump(idx)
if new != open(idx_path, encoding="utf-8").read():
    write(idx_path, new)
print("फेरिएका फायल:" if changed_files else "कुनै परिवर्तन छैन।")
for c in changed_files: print("  •", c)
