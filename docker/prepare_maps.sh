#!/bin/bash
# Rebuild the two maps of the paper, whose Google Drive folder is offline, from OpenStreetMap
# (map data (c) OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright):
# Geofabrik's extracts of 1 January 2022, https://download.geofabrik.de
# docker/maps/*.txt holds the destinations read from the authors' figures (source, objectives,
# target; latitude longitude). Usage: prepare_maps.sh [seattle] [sanfrancisco]
set -euo pipefail
maps="${MAPS_DIR:-/maps}"
here="$(cd "$(dirname "$0")" && pwd)"
base=https://download.geofabrik.de/north-america/us

prepare() {  # name, Geofabrik path, osmium extract options
    local name="$1" pbf="$maps/$(basename "$2")"
    shift 2
    [ -f "$pbf.done" ] || { curl -fL --retry 5 -C - -o "$pbf" "$base/$path"; touch "$pbf.done"; }
    osmium tags-filter "$pbf" w/highway w/footway w/sidewalk w/cycleway -O -o "$maps/$name.ways.pbf"
    osmium extract "$@" -s complete_ways "$maps/$name.ways.pbf" -O -o "$maps/$name.osm"
    rm "$maps/$name.ways.pbf"
    "$here/nearest_nodes" "$maps/$name.osm" < "$here/maps/$name.txt" | tee "$maps/$name.nodes"
}

[ "$#" -gt 0 ] || set -- seattle sanfrancisco
for map in "$@"; do
    case "$map" in
        # The box is BBBike's "Seattle" extract, which matches the figure and the paper's node count.
        seattle) path=washington-220101.osm.pbf; prepare seattle "$path" -b -122.46,47.39,-122.01,47.83 ;;
        sanfrancisco) path=california/norcal-220101.osm.pbf; prepare sanfrancisco "$path" -p "$here/maps/sanfrancisco.poly" ;;
        *) echo "unknown map $map" >&2; exit 2 ;;
    esac
done
