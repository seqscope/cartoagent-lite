#!/usr/bin/env python3
# Provenance: written by Yichen Si for cartoagent-lite (pull request 1, 2026-12), merged 2026-12-16. Transform:
#   adapt (the options, the stops and the exit codes of lite's other scripts; the saved area is roi_cache's).
"""cache_roi — save the molecules of regions once, so that later analyses of the same regions read a local file.

    python3 cartoagent_lite/cache_roi.py --dataset ADDRESS --models MODEL[,MODEL] \
        --rois FILE [FILE ..] [--box NAME=xmin,ymin,xmax,ymax ..] [--work DIR] [--refresh]

It runs `punkst export-pmtiles --binary` once (punkst v0.1.6 or newer) and keeps the result, a weighted ROI cache,
in <work>/weighted-rois (cartoagent_lite.roi_cache): the molecules in a box around every outline, with the labels
and probabilities of the models. The scripts that sum per region (composition.py, marker_shares.py and the
others that use region_counts.region_sums) and the region test (region_de.py) then read the cache in place
of the Dataset's molecule file when they are run with the same --work, the same regions and the same models in
the same order; each says so in the line it prints and in its settings file. Their numbers are the same with and
without a cache. For the region test, give the ROI files of both sides here.

It is worth it when several analyses will read the same regions; one analysis is faster without. A cache is used
only while the molecule file is unchanged; --refresh saves a new one.

Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after 'error: ').
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

EXPORT_OPTIONS = ("--binary", "--K", "--pmtiles-factor-prefix", "--extract-region-geojson")


class CacheRoiError(ValueError):
    """A stop with one sentence for the user."""


def _say(msg):
    print(msg, flush=True)


def models_of(catalog, names):
    """[(decode id, number of factors)] of the pixel models `names`, as the sums per region name them
    (region_counts.label_column and the factors of composition.layer_of), and the field names of the molecule
    file from the Catalog (region_counts.molecule_fields)."""
    from cartoagent_lite import composition as C
    from cartoagent_lite import region_counts as rc
    out = []
    for m in names:
        if C.cell_model(catalog, m):
            raise CacheRoiError(f"{m} is a layer of cell clusters; a cache holds models decoded per pixel only.")
        C.decode_id(catalog, m)
        k = C.layer_of(catalog, m).n_labels or rc._n_factors(catalog, m)
        out.append((rc.label_column(catalog.factor(m), m)[:-3], int(k)))
    return out, rc.molecule_fields(catalog, names)


def save(binary, catalog, names, regions, work, refresh=False, log=None):
    """Save (or find) the cache for regions [(name, [(title, feature)])] and the pixel models `names` in the
    working folder `work`. Returns {prefix, reused, bytes, source, models, boxes}. RoiCacheError when the version
    of the molecule file cannot be read (roi_cache.create), CacheRoiError for a punkst older than v0.1.6."""
    from cartoagent_lite import punkst_run as pr
    from cartoagent_lite import regions as R
    from cartoagent_lite import roi_cache
    from cartoagent_lite import roi_sums as rs
    if not set(EXPORT_OPTIONS) <= pr.options(binary, "export-pmtiles"):
        raise CacheRoiError(f"The punkst at {binary} cannot save a weighted ROI cache; punkst v0.1.6 or newer can.")
    models, fields = models_of(catalog, names)
    src = R.molecules_source(catalog)
    root = Path(work) / roi_cache.ROOT
    root.mkdir(parents=True, exist_ok=True)
    feats = [item for _name, group in regions for item in group]
    with tempfile.TemporaryDirectory(prefix="request-", dir=root) as tmp:     # the outlines, as the sums write them
        geo = rs.region_file(feats, Path(tmp) / "rois.geojson")
        spec = roi_cache.request(src, geo, models, binary, **(fields or {}))
    prefix, reused = roi_cache.create(root, spec, lambda cmd: pr.run(binary, cmd, log=log), refresh=refresh)
    return {"prefix": str(prefix), "reused": reused, "source": src, "models": models, "boxes": spec["boxes"],
            "bytes": sum(prefix.with_suffix(s).stat().st_size for s in (".bin", ".index"))}


def _parser():
    p = argparse.ArgumentParser(
        prog="cache_roi.py",
        description="Save the molecules of regions of a deployed Dataset once (a weighted ROI cache in the working "
                    "folder), so that later runs of composition.py, marker_shares.py and region_de.py with the same "
                    "--work, regions and models read a local file. Worth it when several analyses read the same "
                    "regions. Needs punkst v0.1.6 or newer.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a "
                        "CartoStore id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--models", required=True, metavar="MODEL[,MODEL]",
                   help="the models decoded per pixel whose labels the cache holds; later runs must name the same "
                        "models in the same order")
    p.add_argument("--rois", nargs="+", default=[], metavar="FILE",
                   help="ROI files (CartoScope GeoJSON, µm); for the region test, the files of both sides")
    p.add_argument("--box", action="append", default=[], metavar="NAME=xmin,ymin,xmax,ymax",
                   help="a box in µm as one more region (repeatable)")
    p.add_argument("--refresh", action="store_true", help="save a new cache even when a valid one is there")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    return p


def _run(args):
    from cartoagent_lite import composition as C
    from cartoagent_lite import punkst_run as pr
    from cartoagent_lite import roi_cache
    names = [m.strip() for m in args.models.split(",") if m.strip()]
    if not names or len(set(names)) != len(names):
        raise CacheRoiError("Give each model once in --models, separated by commas.")
    regions = C.plan(args.rois, [C.parse_box(b) for b in args.box])
    catalog, _dataset = C._open(args.dataset, args.catalog_dir)
    binary = pr.require(pr.ensure(args.work, args.punkst, note=_say), ["export-pmtiles"])
    out = save(binary, catalog, names, regions, args.work, refresh=args.refresh)
    size = f"{out['bytes'] / 1e6:,.1f} MB"
    print(("weighted ROI cache found, nothing new was saved" if out["reused"] else "weighted ROI cache saved")
          + f": {out['prefix']}.bin and .index ({size})")
    print(f"  molecule file: {out['source']}")
    print("  models, in this order: " + ", ".join(f"{d} ({k} factors)" for d, k in out["models"]))
    print(f"  area: {len(out['boxes'])} box(es), each around one outline of {len(regions)} region(s) and "
          f"{roi_cache.PAD:g} µm wider")
    print(f"  read again by later runs with --work {args.work}, these regions and these models")
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import dotplot as dp
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except cartostore.StoreError as e:
        msg = str(e)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (CacheRoiError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, ...: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "CompositionError", "RoiCacheError", "SumsError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
