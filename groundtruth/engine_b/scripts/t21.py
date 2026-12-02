import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import paths as P  # noqa: E402
import csv, glob, json, os, subprocess
import numpy as np
from osgeo import gdal

IN = str(P.TASKS / "21" / "inputs") + "/"
SC = str(P.ARCHIVE / "scratch_engine_b_r2" / "t21") + "/"
OUT = str(P.ROOT / "groundtruth" / "engine_b" / "21") + "/"
PRE = "20250618"
ACRE = 4046.8564224
BAD = [0, 1, 3, 8, 9, 10, 11]
EXTENT = ["-te", "275100", "4132720", "288840", "4147080"]  # fixed below from the raster


def run(*a):
    subprocess.run(list(a), check=True)


def read(path):
    ds = gdal.Open(path)
    return ds.GetRasterBand(1).ReadAsArray()


def scale_offset(date, asset):
    j = json.load(open(glob.glob(f"{IN}*_{date}_L2A.json")[0]))
    b = j["assets"][asset]["raster:bands"][0]
    return b["scale"], b["offset"]


def refl(path, date, asset):
    dn = read(path).astype(np.float64)
    s, o = scale_offset(date, asset)
    return dn * s + o, dn == 0


def scene_path(date, band):
    return glob.glob(f"{IN}*_{date}_{band}.tif")[0]


def prepare(date, nir):
    """Return NIR, SWIR2, SCL arrays on the working grid."""
    if nir == "B8A":
        return (scene_path(date, "B8A"), scene_path(date, "B12"), scene_path(date, "SCL"), "nir08")
    ref = scene_path(date, "B08")
    ds = gdal.Open(ref)
    gt = ds.GetGeoTransform()
    te = [gt[0], gt[3] + gt[5] * ds.RasterYSize, gt[0] + gt[1] * ds.RasterXSize, gt[3]]
    te = ["-te"] + [str(v) for v in te]
    out = {}
    for band, alg in (("B12", "bilinear"), ("SCL", "near")):
        dst = f"{SC}{date}_{band}_10m.tif"
        run("gdalwarp", "-overwrite", "-tr", "10", "10", *te, "-r", alg, "-ot", "UInt16" if band == "B12" else "Byte",
            "-srcnodata", "0" if band == "B12" else "none", "-dstnodata", "0" if band == "B12" else "none",
            scene_path(date, band), dst)
        out[band] = dst
    return (scene_path(date, "B08"), out["B12"], out["SCL"], "nir")


def perimeter_mask(ref, tag):
    g = gdal.Open(ref)
    gt = g.GetGeoTransform()
    te = [gt[0], gt[3] + gt[5] * g.RasterYSize, gt[0] + gt[1] * g.RasterXSize, gt[3]]
    p32612 = f"{SC}perimeter_32612.gpkg"
    if not os.path.exists(p32612):
        run("ogr2ogr", "-t_srs", "EPSG:32612", p32612, IN + "forsyth_final_perimeter.geojson")
    dst = f"{SC}perim_{tag}.tif"
    run("gdal_rasterize", "-burn", "1", "-ot", "Byte", "-init", "0", "-a_nodata", "255",
        "-te", *[str(v) for v in te], "-tr", str(gt[1]), str(-gt[5]), p32612, dst)
    return read(dst) == 1


def nbr(date, nir):
    n, s, scl, asset = prepare(date, nir)
    nirr, nz = refl(n, date, asset)
    sw, sz = refl(s, date, "swir22")
    c = read(scl)
    bad = np.isin(c, BAD) | nz | sz
    with np.errstate(invalid="ignore", divide="ignore"):
        v = (nirr - sw) / (nirr + sw)
    return v, bad, n


CLASSES = [("low", 0.10, 0.27), ("moderate_low", 0.27, 0.44), ("moderate_high", 0.44, 0.66), ("high", 0.66, np.inf)]

for post in ("20250819", "20250916"):
    for nir in ("B8A", "B08"):
        pre_v, pre_bad, ref = nbr(PRE, nir)
        post_v, post_bad, _ = nbr(post, nir)
        d = pre_v - post_v
        bad = pre_bad | post_bad | ~np.isfinite(d)
        inside = perimeter_mask(ref, f"{nir}")
        px = abs(gdal.Open(ref).GetGeoTransform()[1]) ** 2
        rows = []
        for name, lo, hi in CLASSES:
            m = inside & ~bad & (d >= lo) & (d < hi)
            rows.append((name, m.sum() * px / ACRE))
        masked = (inside & bad).sum() * px / ACRE
        tot = inside.sum() * px / ACRE
        v = f"{post}_{nir}"
        os.makedirs(OUT + v, exist_ok=True)
        with open(OUT + v + "/burn_severity.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["severity_class", "acres"])
            for n_, a in rows:
                w.writerow([n_, f"{a:.2f}"])
        print(v, {n_: round(a, 1) for n_, a in rows}, "masked", round(masked, 1), "perimeter", round(tot, 1))
