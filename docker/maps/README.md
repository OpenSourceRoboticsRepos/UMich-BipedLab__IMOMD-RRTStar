# Destinations and map outline

- `seattle.txt`, `sanfrancisco.txt`: source, objectives and target (latitude, longitude), read from `graphics/seattle.png`
  and `graphics/bugtrap_pseudo.png` after aligning these figures with the OpenStreetMap road network.
- `sanfrancisco.poly`: outline of the San Francisco map, traced from the same figure in the same way.

The maps themselves are not included: `docker/prepare_maps.sh` downloads and cuts them.

Map data © OpenStreetMap contributors, available under the Open Database License (ODbL):
https://www.openstreetmap.org/copyright. Extracts by Geofabrik: https://download.geofabrik.de
