# Align a surveyed site

Use [align.py](../../scripts/geo/align.py) for local blockouts and control points. Work on a clipped, dated extract. Keep raw inputs, license terms, the conversion command and the [reference measurements](reference.md) with the project. Choose one origin near the action, in WGS84 longitude, latitude and surveyed ground height in metres. Check the vertical datum separately. The tool preserves height differences and does no geoid or tide conversion.

## Prepare layers

- **OSM XML** supplies building footprints, road and rail centerlines. Include all nodes of the selected ways. Simple closed buildings with positive metric `height` become flat extrusions from local zero. Unknown heights remain outlines. Relations, terrain, bridges and actual track profiles need separate modeling. Resolve multipolygons before exporting. Credit the data provider.
- **CityGML** supplies inline Polygon and Triangle exterior LinearRings of XYZ triples using posList or pos. Select one level of detail and a single CRS before processing. Resolve external references and triangulate holes first. Check `srsName` and the actual coordinate sequence. Some PLATEAU files store latitude before longitude. Use `yx` for latitude/longitude or northing/easting and `xy` for longitude/latitude or easting/northing.
- **LiDAR** accepts headerless space or comma separated XYZ in the first three columns, LAS with `laspy`, or LAZ with a compatible decoder such as `lazrs`. Preselect the desired return classes. Thin a dense cloud with `--stride 10` for every tenth point. Verify important corners against full density. The output retains sampled points for measurement.

OSM and EPSG:4326 text inputs work with Python 3.9+ alone. Other horizontal CRSs use `pyproj`. Set the origin variables from the chosen site, the layer variables to local paths and `SURVEY` to a fresh JSON path. Omit absent layers and their flags. Set each layer’s CRS and axis order from the actual coordinate sequence. The converter trusts those values over file metadata.

```sh
python3 "$R/scripts/geo/align.py" --origin "$LON" "$LAT" "$HEIGHT_M" \
  --osm "$OSM" --city "$CITY" --city-crs "$CITY_CRS" --city-order "$CITY_ORDER" \
  --lidar "$LIDAR" --lidar-crs "$LIDAR_CRS" --lidar-order "$LIDAR_ORDER" --out "$SURVEY"
```

Coordinates are metres east, north and up on a local tangent plane, with surveyed height relative to the origin. Inputs more than 5 km away trigger an error. Clip large data before conversion.

## Bring the survey into a scene

In [Blender](../../scripts/geo/load_site.py), use a metre-scale scene and export `SURVEY` with the absolute output path before launching the build.

```python
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["R"]) / "scripts" / "geo"))
from load_site import load_site, check_control
survey = load_site(os.environ["SURVEY"])
```

The new collection contains editable faces, edge guides and loose survey vertices. In [Three.js](../../scripts/geo/load_site.mjs), import the module and set `surveyURL` to the served JSON asset.

```js
import {loadSite, checkControl} from './load_site.mjs';
const response = await fetch(surveyURL);
if (!response.ok) throw Error(response.statusText);
const survey = loadSite(THREE, await response.json());
scene.add(survey); // X east, Y up, Z south
```

## Check alignment before detailing

Hold out one surveyed landmark from the fit. Identify its zero-based index in a retained point cloud or line after thinning. Use a local east/north/up position measured independently of the converter. For example, if the second retained point should be 9.05 m east, 11.10 m north and 12 m up with a 0.1 m tolerance, use either call below. Choose a tolerance appropriate to the survey. Both helpers check world coordinates in metres and raise on excessive error.

- Blender with a fresh survey collection — `check_control(survey.objects["survey"], 1, (9.05, 11.10, 12), 0.1)`.
- Three.js — `checkControl(survey.getObjectByName("survey"), 1, [9.05, 11.10, 12], 0.1)`.

Verify a known height difference independently. Resolve inconsistent dates, vertical offsets and swapped axes at the source. Where shells overlap, keep the one that fits the evidence. Treat mapped envelopes as evidence of massing only.
