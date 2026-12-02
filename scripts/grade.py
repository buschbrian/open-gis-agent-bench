"""Deterministic grader. No LLM judge.

Strict pass: every deliverable exists, parses, has the contract's columns, rows match on the
key, and every value is within tolerance (polygons: CRS as asked and IoU at or above threshold).
Closeness (in the spirit of the paper's QCS): mean of the available components:
key F1 (row coverage), numeric 1 - sMAPE over matched cells, categorical weighted F1, and
spatial agreement (IoU for areal outputs, share of points within distance for geocodes).

Usage:
  python grade.py <task_id> <output_dir> [--gt <groundtruth_dir>]   -> JSON on stdout
  python grade.py --selftest                                         -> grader self-tests
"""

import json
import math
import re
import pathlib
import shutil
import sys
import tempfile

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACTS = json.loads((ROOT / "tasks" / "contracts.json").read_text())
GT = ROOT / "groundtruth"


def read_csv(path):
    head = pathlib.Path(path).read_bytes()[:2]
    enc = "utf-16" if head in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def keynorm(v):
    s = str(v).strip().upper()
    try:
        f = float(s)
        if f.is_integer() and "E" not in s:
            return str(int(f))
    except ValueError:
        pass
    return s


def num(v):
    try:
        f = float(str(v).strip().replace(",", ""))
        return f if math.isfinite(f) else None
    except ValueError:
        return None


def within(a, b, tol):
    if a is None:
        return False
    lim = max(tol.get("abs", 0.0), tol.get("rel", 0.0) * abs(b))
    return abs(a - b) <= lim + 1e-9


def smape_score(a, b):
    if a is None:
        return 0.0
    if a == b:
        return 1.0
    return 1.0 - abs(a - b) / (abs(a) + abs(b))


def f1(pred, true):
    pred, true = set(pred), set(true)
    if not pred and not true:
        return 1.0
    tp = len(pred & true)
    if tp == 0:
        return 0.0
    p, r = tp / len(pred), tp / len(true)
    return 2 * p * r / (p + r)


def grade_table(spec, got_path, gt_path, single=False):
    res = {"checks": [], "components": {}}
    gt = read_csv(gt_path)
    try:
        got = read_csv(got_path)
    except Exception as e:
        res["checks"].append(f"unreadable: {e}")
        return res, False
    cols = list(spec["cols"])
    missing = [c for c in cols + ([] if single else [spec["key"]]) if c not in got.columns]
    if missing:
        res["checks"].append(f"missing columns {missing}")
        return res, False
    ok = True
    if single:
        gt_rows = {"_": gt.iloc[0]}
        got_rows = {"_": got.iloc[0]} if len(got) else {}
        if len(got) != 1:
            res["checks"].append(f"expected 1 row, got {len(got)}")
            ok = False
    else:
        k = spec["key"]
        gt_rows = {keynorm(r[k]): r for _, r in gt.iterrows()}
        got_rows = {}
        for _, r in got.iterrows():
            kk = keynorm(r[k])
            if kk in got_rows:
                res["checks"].append(f"duplicate key {kk}")
                ok = False
            got_rows[kk] = r
        extra = set(got_rows) - set(gt_rows)
        if spec.get("extra_ok_if_zero"):
            extra = {e for e in extra if any(not within(num(got_rows[e][c]), 0.0, spec["cols"][c]) for c in cols)}
        miss = set(gt_rows) - set(got_rows)
        if spec.get("extra_ok_if_zero"):
            miss = {m for m in miss if any(not within(num(gt_rows[m][c]), 0.0, spec["cols"][c]) for c in cols)}
        if extra or miss:
            ok = False
            res["checks"].append(f"keys: {len(miss)} missing, {len(extra)} extra")
        res["components"]["key_f1"] = f1(set(got_rows) - (set(got_rows) - set(gt_rows) - extra), gt_rows)
    scores, bad = [], 0
    for kk, g in gt_rows.items():
        if kk not in got_rows:
            continue
        for c, tol in spec["cols"].items():
            a, b = num(got_rows[kk][c]), num(g[c])
            scores.append(smape_score(a, b))
            if not within(a, b, tol):
                bad += 1
    if bad:
        ok = False
        res["checks"].append(f"{bad} value(s) outside tolerance")
    res["components"]["numeric"] = float(np.mean(scores)) if scores else 0.0
    return res, ok


def grade_idset(spec, got_path, gt_dir, gt_path):
    res = {"checks": [], "components": {}}
    gt = {keynorm(v) for v in read_csv(gt_path)[spec["key"]]}
    excused = {keynorm(v) for v in json.loads((gt_dir / spec["excused"]).read_text())}
    try:
        got_df = read_csv(got_path)
        got = {keynorm(v) for v in got_df[spec["key"]]}
    except Exception as e:
        res["checks"].append(f"unreadable or missing column: {e}")
        return res, False
    ok = (got - excused) == (gt - excused) and len(got_df) == len(got)
    if not ok:
        res["checks"].append(
            f"{len((gt - excused) - got)} missing, {len((got - excused) - gt)} extra, {len(got_df) - len(got)} duplicates")
    res["components"]["key_f1"] = f1(got, gt)
    return res, ok


def grade_geocode(spec, got_path, gt_dir, gt_path):
    res = {"checks": [], "components": {}}
    gt = read_csv(gt_path)
    accepted = json.loads((gt_dir / spec["accepted"]).read_text())
    try:
        got_df = read_csv(got_path)
        keys = [keynorm(v) for v in got_df[spec["key"]]]
        got = {k: r for k, (_, r) in zip(keys, got_df.iterrows())}
    except Exception as e:
        res["checks"].append(f"unreadable: {e}")
        return res, False
    ok, flags_true, flags_pred, near = True, [], [], []
    dups = len(keys) - len(set(keys))
    extra = set(keys) - {keynorm(v) for v in gt[spec["key"]]}
    if dups or extra:
        ok = False
        res["checks"].append(f"{dups} duplicate and {len(extra)} unknown station rows")
    for _, g in gt.iterrows():
        k = keynorm(g[spec["key"]])
        r = got.get(k)
        f_true = g[spec["flag"]].strip().upper()
        f_pred = r[spec["flag"]].strip().upper()[:1] if r is not None and spec["flag"] in r else "?"
        flags_true.append(f_true)
        flags_pred.append(f_pred)
        if f_true != f_pred:
            ok = False
        if f_true == "Y":
            pts = accepted.get(g[spec["key"]], [])
            x, y = (num(r["x"]), num(r["y"])) if r is not None and "x" in r and "y" in r else (None, None)
            d = min((math.hypot(x - px, y - py) for px, py in pts), default=1e9) if x is not None and y is not None else 1e9
            near.append(d <= spec["dist_m"])
            if d > spec["dist_m"]:
                ok = False
    if not ok:
        res["checks"].append(f"{sum(a != b for a, b in zip(flags_true, flags_pred))} flag errors, "
                             f"{len(near) - sum(near)} matched stations misplaced")
    res["components"]["key_f1"] = len([k for k in gt[spec["key"]] if keynorm(k) in got]) / len(gt)
    res["components"]["categorical"] = weighted_f1(flags_true, flags_pred)
    res["components"]["spatial"] = sum(near) / len(near) if near else 1.0
    return res, ok


def weighted_f1(true, pred):
    labels = sorted(set(true))
    tot, s = len(true), 0.0
    for lab in labels:
        tp = sum(t == lab and p == lab for t, p in zip(true, pred))
        fp = sum(t != lab and p == lab for t, p in zip(true, pred))
        fn = sum(t == lab and p != lab for t, p in zip(true, pred))
        f = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
        s += f * sum(t == lab for t in true) / tot
    return s


def grade_polygon(spec, got_path, gt_path):
    res = {"checks": [], "components": {}}
    gt = gpd.read_file(gt_path)
    try:
        import pyogrio

        layers = [gpd.read_file(got_path, layer=name) for name, gtype in pyogrio.list_layers(got_path)
                  if gtype and "POLYGON" in str(gtype).upper()]
        if not layers:
            raise ValueError("no polygon layer")
        got = max(layers, key=lambda g: g.to_crs(gt.crs).geometry.make_valid().union_all()
                  .intersection(gt.geometry.make_valid().union_all()).area if g.crs else 0)
    except Exception as e:
        res["checks"].append(f"unreadable: {e}")
        return res, False
    ok = True
    if got.crs is None:
        res["checks"].append("no CRS")
        res["components"]["spatial"] = 0.0
        return res, False
    if got.crs.to_epsg() != spec["crs"]:
        ok = False
        res["checks"].append(f"CRS EPSG:{got.crs.to_epsg()} not EPSG:{spec['crs']}")
    got = got.to_crs(gt.crs)
    a = got.geometry.make_valid().union_all()
    b = gt.geometry.make_valid().union_all()
    union = a.union(b).area
    iou = a.intersection(b).area / union if union else 0.0
    res["components"]["spatial"] = iou
    if iou < spec["iou"]:
        ok = False
        res["checks"].append(f"IoU {iou:.3f} below {spec['iou']}")
    return res, ok


def grade_line(spec, got_path):
    res = {"checks": [], "components": {}}
    try:
        g = gpd.read_file(got_path)
    except Exception as e:
        res["checks"].append(f"unreadable: {e}")
        return res, False
    ok = g.crs is not None and g.crs.to_epsg() == spec["crs"] and len(g) > 0 and all(
        "LINESTRING" in t.upper() for t in g.geom_type)
    if not ok:
        res["checks"].append(f"expected LineString in EPSG:{spec['crs']}")
    res["components"]["spatial"] = 1.0 if ok else 0.0
    return res, ok


def check_text(outdir, fname, patterns):
    p = pathlib.Path(outdir) / fname
    if not p.exists():
        return [False] * len(patterns)
    text = p.read_text(encoding="utf-8", errors="replace")
    return [bool(re.search(pat, text, re.I)) for pat in patterns]


def grade(tid, outdir, gtdir=None):
    contract = CONTRACTS[tid]
    if "variants" in contract and gtdir is None:
        results = []
        for v in contract["variants"]:
            r = grade_one(tid, outdir, GT / v)
            r["variant"] = v
            need = contract.get("assumptions", {}).get("per_variant", {}).get(pathlib.PurePath(v).name, [])
            if r["strict"] and need:
                hits = check_text(outdir, contract["assumptions"]["file"], need)
                if not all(hits):
                    r["strict"] = False
                    r["files"].setdefault(contract["assumptions"]["file"], []).append(
                        f"numbers match variant {pathlib.PurePath(v).name} but the stated choice doesn't")
            results.append(r)
        best = max(results, key=lambda r: (r["strict"], r["closeness"]))
    else:
        best = grade_one(tid, outdir, gtdir)
    if "report" in contract:
        hits = check_text(outdir, contract["report"]["file"], [p for _, p in contract["report"]["keywords"]])
        best["report"] = {name: h for (name, _), h in zip(contract["report"]["keywords"], hits)}
    return best


def grade_one(tid, outdir, gtdir=None):
    outdir = pathlib.Path(outdir)
    gt_dir = pathlib.Path(gtdir) if gtdir else GT / tid
    spec_all = CONTRACTS[tid]["files"]
    result = {"task": tid, "strict": True, "files": {}, "components": {}}
    comps = {}
    for fname, spec in spec_all.items():
        got_path, gt_path = outdir / fname, gt_dir / fname
        if not got_path.exists():
            result["strict"] = False
            result["files"][fname] = ["missing"]
            for c in ("key_f1", "numeric") if spec["type"] in ("table", "single") else ("spatial",):
                comps.setdefault(c, []).append(0.0)
            continue
        t = spec["type"]
        if t in ("table", "single"):
            r, ok = grade_table(spec, got_path, gt_path, single=(t == "single"))
        elif t == "idset":
            r, ok = grade_idset(spec, got_path, gt_dir, gt_path)
        elif t == "geocode":
            r, ok = grade_geocode(spec, got_path, gt_dir, gt_path)
        elif t == "line":
            r, ok = grade_line(spec, got_path)
        else:
            r, ok = grade_polygon(spec, got_path, gt_path)
        result["strict"] &= ok
        result["files"][fname] = r["checks"] or ["ok"]
        for c, v in r["components"].items():
            comps.setdefault(c, []).append(v)
        if not r["components"]:
            comps.setdefault("numeric", []).append(0.0)
    result["components"] = {c: round(float(np.mean(v)), 4) for c, v in comps.items()}
    result["closeness"] = round(float(np.mean(list(result["components"].values()))), 4)
    return result


def selftest():
    """GT vs itself must pass at 1.0; perturbed copies must fail strict."""
    fails = []
    for tid in sorted(CONTRACTS):
        gt_dir = GT / CONTRACTS[tid]["variants"][0] if "variants" in CONTRACTS[tid] else GT / tid
        r = grade(tid, gt_dir)
        if not r["strict"] or r["closeness"] < 0.9999:
            fails.append((tid, "identity", r))
        with tempfile.TemporaryDirectory() as td:
            for name, mutate in perturbations(tid):
                d = pathlib.Path(td) / name.replace(':', '_')
                shutil.copytree(gt_dir, d)
                mutate(d)
                r = grade(tid, d)
                print(f"{tid} {name:28s} strict={r['strict']} closeness={r['closeness']}")
                if r["strict"]:
                    fails.append((tid, name, r))
    print("SELFTEST", "FAILED" if fails else "PASSED", [f[:2] for f in fails])
    return not fails


def perturbations(tid):
    files = CONTRACTS[tid]["files"]
    out = []
    if "assumptions" in CONTRACTS[tid]:
        def no_assumptions(d, f=CONTRACTS[tid]["assumptions"]["file"]):
            (d / f).unlink(missing_ok=True)
        out.append(("no_assumptions", no_assumptions))
    for fname, spec in files.items():
        t = spec["type"]
        if t in ("table", "single", "idset", "geocode"):
            def drop(d, f=fname):
                df = read_csv(d / f)
                mid = len(df) // 2
                (df.drop(df.index[mid]) if len(df) > 1 else df.iloc[:0]).to_csv(d / f, index=False)
            out.append((f"drop_row:{pathlib.Path(fname).stem}", drop))
        if t in ("table", "single"):
            def scale(d, f=fname, s=spec):
                df = read_csv(d / f)
                c = list(s["cols"])[0]
                df[c] = [str((num(v) or 0) * 1.1 + 1) for v in df[c]]
                df.to_csv(d / f, index=False)
            out.append((f"value_x1.1:{pathlib.Path(fname).stem}", scale))
            def sqm(d, f=fname, s=spec):
                df = read_csv(d / f)
                c = list(s["cols"])[0]
                df[c] = [str((num(v) or 0) * 4046.8564224 + 1) for v in df[c]]
                df.to_csv(d / f, index=False)
            out.append((f"units_swap:{pathlib.Path(fname).stem}", sqm))
        if t == "geocode":
            def shift(d, f=fname):
                df = read_csv(d / f)
                df["x"] = [str(num(v) + 30) if num(v) is not None else "" for v in df["x"]]
                df.to_csv(d / f, index=False)
            out.append((f"shift_30m:{pathlib.Path(fname).stem}", shift))
        if t == "polygon":
            def wrongcrs(d, f=fname):
                g = gpd.read_file(d / f).to_crs(4326)
                (d / f).unlink()
                g.to_file(d / f)
            out.append((f"crs_4326:{pathlib.Path(fname).stem}", wrongcrs))
            def shift(d, f=fname):
                g = gpd.read_file(d / f)
                g["geometry"] = g.geometry.translate(500, 500)
                (d / f).unlink()
                g.to_file(d / f)
            out.append((f"shift_500m:{pathlib.Path(fname).stem}", shift))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    args = sys.argv[1:]
    gtd = None
    if "--gt" in args:
        i = args.index("--gt")
        gtd = args[i + 1]
        args = args[:i] + args[i + 2:]
    print(json.dumps(grade(args[0], args[1], gtd), indent=1))
