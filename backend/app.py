
import os
import json

import osmnx as ox
import geopandas as gpd
import networkx as nx

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__)

CORS(app, resources={
    r"/*": {
        "origins": [
            "http://localhost:5500",
            "http://127.0.0.1:5500"
        ]
    }
})

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
CITIES_DIR = os.path.join(DATA_DIR, "cities")

CITIES = {
    "kalaburagi": {
        "name": "Kalaburagi",
        "center": [17.3297, 76.8343],
        "zoom": 13
    },
    "mumbai": {
        "name": "Mumbai",
        "center": [19.0760, 72.8777],
        "zoom": 11
    },
    "hyderabad": {
        "name": "Hyderabad",
        "center": [17.3850, 78.4867],
        "zoom": 11
    },
    "chennai": {
        "name": "Chennai",
        "center": [13.0827, 80.2707],
        "zoom": 11
    },
    "delhi": {
        "name": "Delhi",
        "center": [28.6139, 77.2090],
        "zoom": 11
    },
    "kolkata": {
        "name": "Kolkata",
        "center": [22.5726, 88.3639],
        "zoom": 11
    }
}

# Load each city's data only when needed.
graph_cache = {}
facility_cache = {}


def valid_city(city):
    return city in CITIES


def get_graph(city):
    if city not in graph_cache:
        graph_file = os.path.join(
            CITIES_DIR, city, "graph.graphml"
        )

        if not os.path.exists(graph_file):
            raise FileNotFoundError(
                f"Road network not found for {city}"
            )

        print(f"Loading road network: {city}")

        graph_cache[city] = ox.load_graphml(graph_file)

        print(f"Road network loaded: {city}")

    return graph_cache[city]


def get_facilities(city):
    if city not in facility_cache:
        facilities_file = os.path.join(
            CITIES_DIR, city, "facilities.geojson"
        )

        if not os.path.exists(facilities_file):
            raise FileNotFoundError(
                f"Facilities not found for {city}"
            )

        print(f"Loading facilities: {city}")

        facilities = gpd.read_file(facilities_file)
        facility_cache[city] = json.loads(
            facilities.to_json()
        )

        print(
            f"Facilities loaded for {city}: "
            f"{len(facilities)}"
        )

    return facility_cache[city]


@app.route("/")
def home():
    return jsonify({
        "message": "GIS Disaster Resilience API is running",
        "cities": len(CITIES),
        "status": "success"
    })


@app.route("/web")
def web():
    return send_from_directory(FRONTEND_DIR, "index.html")
@app.route("/css/<path:filename>")
def frontend_css(filename):
    return send_from_directory(
        os.path.join(FRONTEND_DIR, "css"),
        filename
    )


@app.route("/js/<path:filename>")
def frontend_js(filename):
    return send_from_directory(
        os.path.join(FRONTEND_DIR, "js"),
        filename
    )

@app.route("/cities")
def get_cities():
    result = []

    for city_id, details in CITIES.items():
        result.append({
            "id": city_id,
            "name": details["name"],
            "center": details["center"],
            "zoom": details["zoom"]
        })

    return jsonify(result)


@app.route("/facilities")
def facilities_api():
    city = request.args.get("city", "kalaburagi").lower()

    if not valid_city(city):
        return jsonify({"error": "Invalid city selected"}), 400

    try:
        return jsonify(get_facilities(city))

    except Exception as error:
        return jsonify({"error": str(error)}), 500


@app.route("/route", methods=["POST"])
def find_route():
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "No location data provided"
            }), 400

        city = data.get("city", "kalaburagi").lower()

        if not valid_city(city):
            return jsonify({
                "error": "Invalid city selected"
            }), 400

        start_lat = float(data["start_lat"])
        start_lon = float(data["start_lon"])
        end_lat = float(data["end_lat"])
        end_lon = float(data["end_lon"])

        graph = get_graph(city)

        start_node = ox.distance.nearest_nodes(
            graph,
            X=start_lon,
            Y=start_lat
        )

        end_node = ox.distance.nearest_nodes(
            graph,
            X=end_lon,
            Y=end_lat
        )

        route_nodes = nx.shortest_path(
            graph,
            source=start_node,
            target=end_node,
            weight="length"
        )

        route = []

        for node in route_nodes:
            route.append([
                graph.nodes[node]["y"],
                graph.nodes[node]["x"]
            ])

        distance = 0

        for i in range(len(route_nodes) - 1):
            edge_data = graph.get_edge_data(
                route_nodes[i],
                route_nodes[i + 1]
            )

            distance += min(
                edge["length"] for edge in edge_data.values()
            )

        return jsonify({
            "status": "success",
            "city": city,
            "route": route,
            "distance_nodes": len(route_nodes),
            "distance_meters": round(distance, 2),
            "distance_km": round(distance / 1000, 2)
        })

    except (KeyError, TypeError, ValueError) as error:
        return jsonify({
            "error": "Invalid location data: " + str(error)
        }), 400

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return jsonify({
            "error": "No connecting road route found"
        }), 404

    except Exception as error:
        return jsonify({"error": str(error)}), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
