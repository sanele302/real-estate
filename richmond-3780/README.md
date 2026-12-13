# Richmond 3780 — 3D map

Published as the "Richmond 3780" artifact. `index.html` is built from `src.html` with the ward and main-road data in `area.json` inlined:

```
python3 -c "s=open('src.html').read();open('index.html','w').write(s.replace('/*AREA*/',open('area.json').read()))"
```

`town.json` holds buildings, streets, land use, water and the curated places. It's built from the Overture Maps release 2026-11-18 by `tools/fetch.py` (reads only the matching parquet row groups from S3) and `tools/build.py`. `g/` holds gzip glyph files (Barlow) for map labels.

The pin for 102 High Street (30.2753, -29.8793) is estimated from the house numbering on Shepstone, Fielden and Beaulieu streets; Overture has no house-number data for Richmond yet.
