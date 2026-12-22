# IMOMD-RRT* (ICRA 2023) - build and headless benchmark against the bundled Bi-A* and ANA*.
#
# Build:
#   docker build -t osrr/umich-bipedlab__imomd-rrtstar:demo .
# Get the maps (about 700 MB of OpenStreetMap extracts, once) and run the benchmark:
#   mkdir -p maps results && chmod a+w maps results
#   docker run --rm -v "$PWD/maps:/maps" osrr/umich-bipedlab__imomd-rrtstar:demo bash docker/prepare_maps.sh
#   docker run --rm -v "$PWD/maps:/maps:ro" -v "$PWD/results:/results" \
#       osrr/umich-bipedlab__imomd-rrtstar:demo
# Without /maps the default command stops with a message; `python3 docker/run_benchmark.py --quick`
# runs a small check on the bundled osm_data/quincy.osm instead.
FROM ubuntu:20.04

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl g++ osmium-tool python3 python3-matplotlib python3-numpy python3-pil python3-scipy \
 && rm -rf /var/lib/apt/lists/* \
 && useradd -m -u 1000 demo

WORKDIR /opt/imomd
COPY . .
# main_goal_bias differs only in reading goal_bias as a fraction (main truncates 0.3 to 0).
# build.sh is the authors' script; nearest_nodes uses their OSM parser to turn coordinates into node indices.
RUN bash build.sh \
 && g++ -O3 -std=c++11 -Iinclude docker/nearest_nodes.cpp src/osm_parser.cpp src/tinyxml2/tinyxml2.cpp \
      -o docker/nearest_nodes \
 && sed 's/setting.goal_bias = std::stoi/setting.goal_bias = std::stod/' main.cpp > main_goal_bias.cpp \
 && sed 's/ main.cpp / main_goal_bias.cpp /; s/-o main;/-o main_goal_bias/' build.sh > docker/build_goal_bias.sh \
 && bash docker/build_goal_bias.sh \
 && mkdir -p /maps /results && chown demo /maps /results

USER demo
CMD ["python3", "docker/run_benchmark.py"]
