import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import re, itertools, csv
import pandas as pd, numpy as np
from pyproj import Transformer
B = str(P.TASKS / "02" / "inputs") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "02") + "/"
import duckdb
con = duckdb.connect(); con.execute("LOAD spatial")
ap = con.execute(f"""select utaddptid, fulladd, addnum, prefixdir, streetname, streettype, suffixdir, zipcode,
   ST_X(geometry) lon, ST_Y(geometry) lat from read_parquet('{B}address_points.parquet')""").fetchdf()
DIRS = {"NORTH":"N","SOUTH":"S","EAST":"E","WEST":"W","N":"N","S":"S","E":"E","W":"W"}
TYPES = {"STREET":"ST","ST":"ST","AVENUE":"AVE","AVE":"AVE","ROAD":"RD","RD":"RD","DRIVE":"DR","DR":"DR","LANE":"LN","LN":"LN",
 "BOULEVARD":"BLVD","BLVD":"BLVD","PARKWAY":"PKWY","PKWY":"PKWY","COURT":"CT","CT":"CT","CIRCLE":"CIR","CIR":"CIR","PLACE":"PL","PL":"PL",
 "HIGHWAY":"HWY","HWY":"HWY"}
# other type words (WAY, CV, CYN...) stay as they are; parses() treats any final token as a type candidate below
def nz(s): return re.sub(r"\s+"," ",str(s or "").upper().strip())
ap["k_num"] = ap.addnum.map(nz).str.lstrip("0")
ap["k_pre"] = ap.prefixdir.map(lambda s: DIRS.get(nz(s), nz(s)))
ap["k_suf"] = ap.suffixdir.map(lambda s: DIRS.get(nz(s), nz(s)))
ap["k_typ"] = ap.streettype.map(lambda s: TYPES.get(nz(s), nz(s)))
ap["k_nam"] = ap.streetname.map(nz)
ap["k_zip"] = ap.zipcode.map(lambda s: nz(s)[:5])
idx = {k: g for k, g in ap.groupby(["k_num","k_pre","k_nam","k_suf"])}

def parses(addr):
    street = addr.split(",")[0]
    street = re.sub(r"\(.*?\)", " ", street).upper().replace(".", " ")
    toks = street.split()
    num, toks = toks[0], toks[1:]
    # unit stripping
    toks = [t for t in toks if not re.fullmatch(r"(#\S*|APT|UNIT|STE|SUITE)", t)]
    out = []
    for pre in ([None] + ([toks[0]] if toks and toks[0] in DIRS else [])):
        t1 = toks[1:] if pre else toks
        for suf in ([None] + ([t1[-1]] if len(t1) > 1 and t1[-1] in DIRS else [])):
            t2 = t1[:-1] if suf else t1
            for typ in ([None] + ([t2[-1]] if len(t2) > 1 and not t2[-1].isdigit() else [])):
                t3 = t2[:-1] if typ else t2
                if not t3: continue
                out.append((num.lstrip("0"), DIRS.get(pre, "") if pre else "", " ".join(t3),
                            DIRS.get(suf, "") if suf else "", TYPES.get(typ, typ) if typ else None))
    return out

st = pd.read_csv(B + "fire_stations.csv", dtype=str)
class _T:
    def transform(self, a, b): return a, b
tr = _T()
rows, notes = [], []
for _, s in st.iterrows():
    addr = s.address; zp = re.search(r"\b(\d{5})\s*$", addr); zp = zp.group(1) if zp else ""
    cands = []
    plist = parses(addr)
    pm = re.search(r"\((.*?)\)", addr.split(",")[0])
    def collect(plist):
        out = []
        for num, pre, nam, suf, typ in plist:
            g = idx.get((num, pre, nam, suf))
            if g is None: continue
            if typ is not None: g = g[g.k_typ == typ]
            for r in g.itertuples(): out.append((r, (num, pre, nam, suf, typ)))
        return out
    cands = collect(plist)
    if False:
        m0 = addr.split(",")[0].split("(")[0].split()
        alt = m0[0] + " " + (m0[1] if m0[1] in DIRS else "") + " " + pm.group(1)
        cands = collect(parses(alt))
        if cands: notes.append(f"{s.station_id} {s['name']} | {addr}: main address not in data; matched via parenthetical alternate name ({alt}). JUDGEMENT CALL - strict reading gives N")
        else: notes.append(f"{s.station_id} {s['name']} | {addr}: parenthetical alternate ({alt}) also not found")
    for num, pre, nam, suf, typ in []:
        g = idx.get((num, pre, nam, suf))
        if g is None: continue
        if typ is not None: g = g[g.k_typ == typ]
        for r in g.itertuples(): cands.append((r, (num, pre, nam, suf, typ)))
    if not cands:
        rows.append((s.station_id, "N", "", ""))
        near = set()
        for num, pre, nam, suf, typ in plist:
            g = ap[(ap.k_num == num) & (ap.k_nam == nam)]
            near |= {(r.fulladd, r.zipcode) for r in g.itertuples()}
        notes.append(f"{s.station_id} {s['name']} | {addr}: NO MATCH (no point with these parsed fields). Near misses ignoring directions: {sorted(near)[:4] or 'none'}")
        continue
    ids = {c[0].utaddptid for c in cands}
    parseset = {c[1] for c in cands}
    zs = [c for c in cands if c[0].k_zip == zp]
    if len(parseset) > 1:
        notes.append(f"{s.station_id} {s['name']} | {addr}: multiple parses matched: {sorted(parseset, key=str)}")
    # distinct locations (street identity) after zip filter
    pool = zs if zs else cands
    street_keys = {(c[0].k_pre, c[0].k_nam, c[0].k_typ, c[0].k_suf) for c in pool}
    zips_all = {c[0].k_zip for c in cands}
    if not zs and len(zips_all) >= 1:
        notes.append(f"{s.station_id} {s['name']} | {addr}: ZIP {zp} not among matches {sorted(zips_all)}; used any match")
    if len(street_keys) > 1:
        notes.append(f"{s.station_id} {s['name']} | {addr}: AMBIGUOUS street keys after zip filter: {sorted(street_keys)}")
    # prefer the parse with a type when station lacks type? take most specific: first by most points sharing
    r = pool[0][0]
    # if several distinct locations (>150 m apart) remain, flag
    x, y = tr.transform(r.lon, r.lat)
    xs = [tr.transform(c[0].lon, c[0].lat) for c in pool]
    spread = max(np.hypot(a[0]-x, a[1]-y) for a in xs)
    if spread > 150: notes.append(f"{s.station_id} {s['name']} | {addr}: matched points spread {spread:.0f} m after zip filter; used first")
    rows.append((s.station_id, "Y", round(x, 3), round(y, 3)))
with open(OUT + "geocoded_stations.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["station_id","matched","x","y"]); w.writerows(rows)
open(OUT + "notes.txt", "w").write("\n".join(notes) + "\n")
print(sum(r[1]=="Y" for r in rows), "matched of", len(rows)); print("\n".join(notes))
