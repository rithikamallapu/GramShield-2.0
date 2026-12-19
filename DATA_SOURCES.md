# Evidence register

* data/zones.csv and data/corridor.geojson are entirely synthetic, with assumed sign geometry and exposure flags from BUILD_SPEC §4. Coordinates illustrate a route only. Chainage is cumulative approximate equirectangular distance using 111195 m per degree and longitude scaled by cosine of mean latitude. Eastbound signs have lower chainage, westbound higher. No local features or sign inventory have been verified.
* data/osm.geojson contains a separate mapped example, © OpenStreetMap contributors, licensed under the Open Database License 1.0 (https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/). Derived from https://github.com/gboeing/osmnx/blob/main/tests/input_data/West-Oakland.osm.bz2 (Git blob 8cf84a8abccdf84f110ecf315654c68c77f9b496). All 31 complete ways tagged highway were converted to longitude/latitude line strings. The derived data is distributed under ODbL. This sample demonstrates offline rendering only.
* Vehicle triangles, target, reading assumptions, cost tiers and weather scenarios come from BUILD_SPEC and the GramShield v2 blueprint or explicit demo defaults. They have no field calibration. Dry, fog, night and wet presets use 100, 20, 50 and 50 m. Wet selects wet comfort parameters. Stopping capability remains independently editable.
* Sensor simulation uses deterministic example profiles plus seeded uniform integer speeds and illustrative timestamps. No personal data or observations are bundled. CSV and USB provenance is declared by the operator.
* No authorised IRC baseline is supplied. No field interviews or local incident statistics are included.

## Archived Route 16 reference layer

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The derived database in `data/route16.json` is distributed under ODbL 1.0. Source is the [Geofabrik Liechtenstein PBF](https://download.geofabrik.de/europe/liechtenstein-latest.osm.pbf), replication timestamp 2026-12-16T21:21:18Z from the file header. SHA-256 is `10096bba67a2e63c6cb2f612712bf3ac8ce33859d1ff2846f39754f82ade082b`. The rolling URL changes. Reproduce from the matching input with osmium 4.4.0 using `python scripts/extract_route16.py input.osm.pbf output.json`.

The extract preserves OSM IDs, WGS84 latitude/longitude pairs, selected named places, roads and context features within or crossing the selected area. The former green alignment follows ref 16 ways on Feldkircher Strasse, HILTI-Kreisel, Churer Strasse and Vorarlberger-Strasse. Place nodes include [Schaan](https://www.openstreetmap.org/node/240079149), [Nendeln](https://www.openstreetmap.org/node/240046176) and [Schaanwald](https://www.openstreetmap.org/node/240060684). Amber symbols are `traffic_sign=city_limit` nodes [1165835622](https://www.openstreetmap.org/node/1165835622), [355295216](https://www.openstreetmap.org/node/355295216) and [413773768](https://www.openstreetmap.org/node/413773768) on those ways. These points have no verified warning sign or sensor records. Check current OSM and field conditions before operational use.

Leaflet 1.9.4 is bundled in static/map with its BSD license. Online tiles are opt-in. No raster tiles are bundled.

## Active NH 65 study section in Telangana

[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The derived database in `data/nh65.json` is distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The source is the [Geofabrik Southern Zone extract](https://download.geofabrik.de/asia/india/southern-zone/southern-zone-261217.osm.pbf) dated 17 December 2026, SHA-256 `6aa58a842cfe3821e3d34947030d5c976d0f33c897f931ec0c5dfefcdeb22c2b`. The study area is bounded by 78.72–79.02° E and 17.18–17.36° N. The retained street and land layers are a subset of OSM. Individual records retain OSM IDs. The file contains 130 named place nodes, including [Tupranpet](https://www.openstreetmap.org/node/5515818507), [Malkapur](https://www.openstreetmap.org/node/571358646) and [Choutuppal](https://www.openstreetmap.org/node/4456260987).

The 26 connected eastbound NH65 ways run from [node 2284186179](https://www.openstreetmap.org/node/2284186179) to [node 5384775291](https://www.openstreetmap.org/node/5384775291). Each place node is projected onto its nearest segment in local equirectangular coordinates. Segment lengths use 111195 metres per degree with longitude scaled by cosine of mean latitude. Estimated distance along the line is relative to the first node. The line is approximately 27.63 km long. Place nodes are representative points, not entrances. The 1 km offset filter flags 17 candidate places for survey, without assigning measured speeds, warning distances or risk. This threshold is a display choice, not an engineering standard. Markers are thinned at low zoom. Search covers all 130 names, mapped Telugu aliases when present, named roads, route references and configured stations.

Rebuild only if needed with osmium-tool 1.18.0 and Python osmium 4.4.0. The runtime reads local files directly.

```sh
osmium extract --strategy simple -b 78.69,17.15,79.05,17.40 southern-zone-261217.osm.pbf -o hyd.osm.pbf
python scripts/extract_nh65.py hyd.osm.pbf data/nh65.json
```

### Satellite imagery

Contains modified Copernicus Sentinel data (2025). [Copernicus legal notice and terms](https://www.copernicus.eu/en/access-data/copyright-and-licences). The product is S2B_MSIL2A_20250206T050909_N0511_R019_T44QKE_20250206T072338.SAFE, 6 February 2025, Sentinel-2B L2A true colour at 10 m source sampling. [Source product metadata](https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/44/Q/KE/2025/2/S2B_44QKE_20250206_0_L2A/S2B_44QKE_20250206_0_L2A.json) and [original TCI.jp2](https://sentinel-s2-l2a.s3.eu-central-1.amazonaws.com/tiles/44/Q/KE/2025/2/6/0/R10m/TCI.jp2). Original SHA-256 `a2186f5e94f27d99ada800de80baeb6b81400ea9ab12b12693b3d0ce787022ce`. The local image was cropped, projected to Web Mercator, resampled and encoded as JPEG. It provides geographical context only. It cannot verify signs or current conditions.

```sh
gdalwarp -te_srs EPSG:4326 -te 78.72 17.18 79.02 17.36 -t_srs EPSG:3857 -ts 3100 0 -r bilinear -of GTiff TCI.jp2 sat.tif
gdal_translate -of JPEG -co QUALITY=88 sat.tif static/map/nh65.jpg
```

## Virtual station demonstration

The highway scene in virtual_panel is an original schematic. The virtual clock starts at a fixed UTC epoch. The level road, station positions, visibility presets, driver choices, rebound acceleration and batch variation are assumed for demonstration. All emitted records are synthetic, full-scale and assumed. They do not describe NH 65, field sensors or verified measurements. See docs/VIRTUAL_DEMO.md for assumptions and bounds.
