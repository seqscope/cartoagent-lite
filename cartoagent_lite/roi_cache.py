# Provenance: written by Yichen Si for cartoagent-lite (pull request 1, 2026-12), merged 2026-12-16. Transform:
#   adapt (the saved area is the padded box of each outline, so that the sums read from a cache equal those read
#   from the molecule file; the web request is lite's plain urllib request; stops are RoiCacheError sentences).
"""roi_cache — the molecules of a region, saved once as a weighted binary export of punkst and read again later.

`punkst export-pmtiles --binary` writes the molecules of an area with the labels and probabilities of chosen pixel
models into two files, <prefix>.bin and <prefix>.index. `punkst tiles2rois` (the sums per region,
cartoagent_lite.roi_sums) and `punkst conditional-de-region-pixel` (the region test, region_de.py) read that pair
in place of the Dataset's molecule file, which saves the download when several analyses use the same regions.
cache_roi.py is the command that saves a cache; nothing else writes one.

What is saved is not the region itself but the box around each of its outlines, PAD µm wider on every side
(`boxes`). punkst cuts an export on a coarser grid than it uses to decide which molecules are inside a region, so
an export cut along the outline loses a few molecules within 0.01 µm of it. With the wider box every molecule of
the region is in the cache, and the punkst command that reads it decides which are inside by its own rule: the
sums are those of the molecule file.

A cache is kept in <work>/weighted-rois/<key>/<export-...>/molecules.{bin,index}. The key (`request`) names the
molecule file, the boxes, the models with their numbers of factors in order, the zoom level, the field names and
the punkst program (its bytes). `lookup` gives a cache only when the key is the same and the molecule file has
not changed since (its size and time for a local file; ETag, Last-Modified and Content-Length of a HEAD request
for a remote one). When that cannot be read, no cache is used. Standard library only.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import shutil
import tempfile
import urllib.request
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = "weighted-rois"      # the folder of the caches inside the working folder
PAD = 1.0                   # µm added on every side of the box around an outline
SCHEMA = 2                  # 2: padded boxes (1, the pull request's, cut along the outline)
REMOTE = ("s3", "http", "https")


class RoiCacheError(ValueError):
    """A stop while a cache is saved; str(e) is the sentence."""


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _polygons(obj):
    """The polygons (lists of rings) of a GeoJSON object: a FeatureCollection, a Feature, a CartoScope ROI file
    (a Feature under `geometry`), a list of them, a Polygon or a MultiPolygon."""
    if isinstance(obj, list):
        return [p for o in obj for p in _polygons(o)]
    kind = (obj or {}).get("type")
    if kind == "FeatureCollection":
        return [p for f in obj.get("features") or [] for p in _polygons(f)]
    if kind == "Feature" or (kind is None and "geometry" in (obj or {})):
        return _polygons(obj["geometry"])
    if kind == "MultiPolygon":
        return list(obj.get("coordinates") or [])
    if kind == "Polygon":
        return [obj.get("coordinates") or []]
    return []


def boxes(geojson_obj, pad=PAD):
    """The area a cache holds for a region: [[xmin, ymin, xmax, ymax]] in µm, the box around the outer outline of
    every polygon of a GeoJSON object, `pad` µm wider on every side, each box once, sorted. ValueError for an
    object without an outline."""
    out = set()
    for poly in _polygons(geojson_obj):
        ring = [(float(p[0]), float(p[1])) for p in (poly[0] if poly else [])]
        if len(ring) < 3:
            continue
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        out.add((round(min(xs) - pad, 4), round(min(ys) - pad, 4), round(max(xs) + pad, 4), round(max(ys) + pad, 4)))
    if not out:
        raise ValueError("The region has no outline.")
    return [list(b) for b in sorted(out)]


def box_file(box_list, path):
    """Write boxes as a GeoJSON FeatureCollection (one Polygon each) for punkst's export; returns the path."""
    feats = [{"type": "Feature", "properties": {"title": f"box{i}"},
              "geometry": {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}}
             for i, (x0, y0, x1, y1) in enumerate(box_list, 1)]
    Path(path).write_text(json.dumps({"type": "FeatureCollection", "features": feats}) + "\n", encoding="utf-8")
    return str(path)


@lru_cache(maxsize=8)
def _build_digest(path, size, mtime_ns):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_remote(src):
    return urlsplit(str(src)).scheme in REMOTE


def _head(url, timeout=8):
    """The headers of an anonymous HEAD request, as lite's other reads are made: urllib takes the proxy from the
    environment (HTTPS_PROXY) and checks certificates against the bundle named by SSL_CERT_FILE."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "cartoagent-lite"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.headers


def source_version(src):
    """What tells one version of a molecule file from the next: [size, time] of a local file, [ETag,
    Last-Modified, Content-Length] of a remote one (a HEAD request); None when it cannot be read."""
    src = str(src)
    if not _is_remote(src):
        try:
            st = Path(src).stat()
            return [st.st_size, st.st_mtime_ns]
        except OSError:
            return None
    url = src
    if src.startswith("s3://"):
        parts = urlsplit(src)
        url = f"https://{parts.netloc}.s3.amazonaws.com{quote(parts.path, safe='/%=')}"
        if parts.query:
            url += "?" + parts.query
    try:
        headers = _head(url)
        etag, modified, length = (headers.get(h) for h in ("ETag", "Last-Modified", "Content-Length"))
        if etag or (modified and length):
            return [etag, modified, length]
    except (OSError, ValueError, http.client.HTTPException):    # no answer, or one that cannot be read
        pass
    return None


def request(source, geojson, models, binary, *, zoom=None, feature_field=None, count_field=None):
    """The key of a cache, a dict: the molecule file `source`, the boxes around the outlines of the GeoJSON file
    `geojson` (`boxes`: two files with the same outlines give the same key, whatever their titles and form), the
    models [(decode id, number of factors)] in order, the zoom level, the field names of the molecule file and
    the punkst program `binary` (a digest of its bytes)."""
    binary = Path(shutil.which(str(binary)) or str(binary)).resolve()
    st = binary.stat()
    src = str(source)
    if not _is_remote(src):
        src = str(Path(src).resolve())
    area = boxes(json.loads(Path(geojson).read_text(encoding="utf-8")))
    return {
        "schema": SCHEMA, "source": src, "geometry": _digest(area), "boxes": area,
        "models": [[str(name), int(k)] for name, k in models], "zoom": zoom,
        "feature_field": feature_field, "count_field": count_field,
        "build": _build_digest(str(binary), st.st_size, st.st_mtime_ns),
    }


def pmtiles_fields(spec):
    """punkst's options for the field names of a molecule file, from {feature_field, count_field}: empty when
    neither is set, so that punkst uses its own (gene or feature; count or ct)."""
    return [arg for field in ("feature", "count") if spec.get(f"{field}_field")
            for arg in (f"--pmtiles-{field}-field", spec[f"{field}_field"])]


def catalog_fields(config):
    """{feature_field, count_field} of a Catalog entry: its pmtiles_feature_field and pmtiles_count_field, None
    where the Catalog does not name one."""
    return {name: config.get(f"pmtiles_{name}") for name in ("feature_field", "count_field")}


def _key(spec):
    return _digest({k: v for k, v in spec.items() if k != "boxes"})


def lookup(root, spec):
    """The prefix (a Path; add .bin and .index) of the cache of `spec` under the folder `root`, or None: when
    there is none, when one of its two files is missing, or when the molecule file changed since or its version
    cannot be read."""
    folder = Path(root) / _key(spec)
    try:
        manifest = json.loads((folder / "ready.json").read_text(encoding="utf-8"))
        generation = manifest["generation"]
        if Path(generation).name != generation or not generation.startswith("export-"):
            return None
        prefix = folder / generation / "molecules"
        if not all(prefix.with_suffix(s).is_file() for s in (".bin", ".index")):
            return None
        version = source_version(spec["source"])
        if version is not None and manifest["archive_version"] == version:
            return prefix
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def export_args(spec, area_file, prefix):
    """The arguments of `punkst export-pmtiles --binary` (no program name) that save the cache of `spec`: the
    molecules inside the boxes of `area_file`, with the labels of the models in order."""
    cmd = ["export-pmtiles", "--binary", "--in", spec["source"], "--out", prefix,
           "--extract-region-geojson", area_file, "--pmtiles-factor-prefix",
           *(name for name, _ in spec["models"]), "--K", *(k for _, k in spec["models"])]
    if spec["zoom"] is not None:
        cmd += ["--zoom", spec["zoom"]]
    return cmd + pmtiles_fields(spec)


def create(root, spec, run, *, refresh=False):
    """Save the cache of `spec` under `root` with run(arguments), a function that runs punkst, unless a valid one
    is there (refresh: save a new one anyway). Returns (prefix, reused). A cache becomes visible only when both
    files are written: the export goes into a folder of its own, and the small file ready.json that names it is
    replaced last, so a run that reads the earlier cache at the same time keeps reading whole files.
    RoiCacheError when the version of the molecule file cannot be read (nothing is exported then: no later run
    could trust the cache), when punkst wrote no cache, or when the molecule file changed during the export."""
    if not refresh:
        cached = lookup(root, spec)
        if cached:
            return cached, True
    version = source_version(spec["source"])
    if version is None:
        raise RoiCacheError(f"The version of the molecule file {spec['source']} could not be read"
                            + (" (a HEAD request got no answer)" if _is_remote(spec["source"]) else "")
                            + ", so a cache of it could not be told from an outdated one; nothing was saved.")
    folder = Path(root) / _key(spec)
    folder.mkdir(parents=True, exist_ok=True)
    generation = Path(tempfile.mkdtemp(prefix="export-", dir=folder))
    prefix = generation / "molecules"
    try:
        run(export_args(spec, box_file(spec["boxes"], generation / "area.geojson"), prefix))
        if not all(prefix.with_suffix(s).is_file() for s in (".bin", ".index")):
            raise RoiCacheError("punkst did not write both files of the cache (.bin and .index).")
        final_version = source_version(spec["source"])
        if version != final_version:
            raise RoiCacheError("The molecule file changed, or its version could not be read again, while the "
                                "cache was saved; run the command again.")
        manifest = generation / "manifest.json"
        manifest.write_text(json.dumps({**spec, "archive_version": version, "generation": generation.name},
                                       indent=2) + "\n", encoding="utf-8")
        ready = generation / "publish.json"       # the export folder is never changed again; only ready.json is
        ready.write_bytes(manifest.read_bytes())
        ready.replace(folder / "ready.json")
    except BaseException:
        shutil.rmtree(generation, ignore_errors=True)
        raise
    return prefix, False


def cached_roi(binary, source, geo, models, work, *, fields=None, zoom=None, subcommand="tiles2rois",
               options=("--in-bin", "--in-index", "--factor-model")):
    """The prefix of a valid cache in <work>/weighted-rois for the molecule file `source`, the outlines of the
    GeoJSON file `geo` and the models [(decode id, number of factors)], or None. None also when no cache was ever
    saved in `work` (nothing is read then, no web request is made), when there is no model, and when the punkst at
    `binary` cannot read a cache with `subcommand` (its --help lacks one of `options`). fields: {feature_field,
    count_field} of the Catalog (catalog_fields)."""
    from cartoagent_lite import punkst_run as pr

    root = Path(work) / ROOT
    if not binary or not models or not root.is_dir() or not set(options) <= pr.options(binary, subcommand):
        return None
    try:
        return lookup(root, request(source, geo, models, binary, zoom=zoom, **(fields or {})))
    except (OSError, ValueError):
        return None
