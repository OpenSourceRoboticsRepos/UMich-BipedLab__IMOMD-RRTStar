// Prints, for every "lat lon" line on stdin, the node index that main.cpp uses for the nearest
// node of the largest connected component. Indices follow the iteration order of an
// unordered_map in OSMParser, so they are only valid for one map file.
// Usage: nearest_nodes map.osm < coordinates.txt
#include <cmath>
#include <iostream>
#include <limits>
#include <unordered_set>
#include <vector>

#include "osm_converter/osm_parser.h"
#include "osm_converter/compute_haversine.hpp"

int DEBUG_LEVEL = 100;

int main(int argc, char** argv)
{
    if (argc != 2)
    {
        std::cerr << "usage: nearest_nodes map.osm < coordinates.txt" << std::endl;
        return 2;
    }
    map_properties_t properties;
    properties.key = {"highway", "footway", "sidewalk", "cycleway"};  // osm_show_ways: 0
    OSMParser parser(argv[1], properties);
    parser.parse();
    const auto nodes = parser.getMap();
    const auto graph = parser.getConnection();

    std::vector<int> component(nodes->size(), -1);
    std::vector<size_t> sizes;
    for (size_t seed = 0; seed < nodes->size(); ++seed)
    {
        if (component[seed] >= 0)
        {
            continue;
        }
        const int id = static_cast<int>(sizes.size());
        std::vector<size_t> stack{seed};
        component[seed] = id;
        size_t count = 0;
        while (!stack.empty())
        {
            const size_t node = stack.back();
            stack.pop_back();
            ++count;
            for (const auto& edge : (*graph)[node])
            {
                if (component[edge.first] < 0)
                {
                    component[edge.first] = id;
                    stack.push_back(edge.first);
                }
            }
        }
        sizes.push_back(count);
    }
    int largest = 0;
    size_t edges = 0;
    for (size_t i = 0; i < sizes.size(); ++i)
    {
        largest = sizes[i] > sizes[largest] ? static_cast<int>(i) : largest;
    }
    for (const auto& adjacency : *graph)
    {
        edges += adjacency.size();
    }
    std::cout << "map nodes " << nodes->size() << " edges " << edges / 2
              << " largest_component " << sizes[largest] << std::endl;

    location_t query;
    while (std::cin >> query.latitude >> query.longitude)
    {
        double best = std::numeric_limits<double>::infinity();
        size_t best_node = 0;
        for (size_t i = 0; i < nodes->size(); ++i)
        {
            if (component[i] != largest)
            {
                continue;
            }
            const double distance = computeHaversineDistance((*nodes)[i], query);
            if (distance < best)
            {
                best = distance;
                best_node = i;
            }
        }
        std::cout << "node " << best_node << " " << best << std::endl;
    }
    return 0;
}
