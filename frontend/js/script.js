
const API = "http://127.0.0.1:5000";

let map;
let start = null;
let end = null;
let startMarker = null;
let endMarker = null;
let routeLayer = null;
let facilityLayer = null;
let selectedCity = "kalaburagi";

const statusBox = document.getElementById("status");
const routeInfo = document.getElementById("routeInfo");
const citySelect = document.getElementById("citySelect");

function initializeMap() {
    if (typeof L === "undefined") {
        statusBox.textContent =
            "Leaflet failed to load. Check your internet connection.";
        return;
    }

    map = L.map("map").setView([17.3297, 76.8343], 13);

    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            attribution: "&copy; OpenStreetMap contributors"
        }
    ).addTo(map);

    map.on("click", function(event) {
        const selection =
            document.getElementById("selection").value;

        if (selection === "start") {
            start = event.latlng;

            if (startMarker) {
                map.removeLayer(startMarker);
            }

            startMarker = L.marker(start)
                .addTo(map)
                .bindPopup("Starting Location")
                .openPopup();

            statusBox.textContent =
                "Starting location selected. Now select destination.";

        } else {
            end = event.latlng;

            if (endMarker) {
                map.removeLayer(endMarker);
            }

            endMarker = L.marker(end)
                .addTo(map)
                .bindPopup("Destination")
                .openPopup();

            statusBox.textContent =
                "Destination selected. Click Find Shortest Route.";
        }
    });

    setTimeout(() => map.invalidateSize(), 300);

    loadFacilities();
}

async function loadFacilities() {
    try {
        statusBox.textContent =
            "Loading emergency facilities for " + selectedCity + "...";

        const response = await fetch(
            API + "/facilities?city=" + encodeURIComponent(selectedCity)
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Facilities could not be loaded.");
        }

        if (facilityLayer) {
            map.removeLayer(facilityLayer);
        }

        facilityLayer = L.geoJSON(data, {
            pointToLayer: function(feature, latlng) {
                return L.circleMarker(latlng, {
                    radius: 7,
                    color: "#b91c1c",
                    fillColor: "#ef4444",
                    fillOpacity: 0.9
                });
            },

            onEachFeature: function(feature, layer) {
                const properties = feature.properties || {};
                const name = properties.name || "Emergency Facility";
                const type =
                    properties.amenity ||
                    properties.healthcare ||
                    properties.emergency ||
                    "";

                layer.bindPopup(
                    "<b>" + escapeHTML(name) + "</b><br>" +
                    escapeHTML(type)
                );
            }
        }).addTo(map);

        const count = data.features ? data.features.length : 0;

        statusBox.textContent =
            count + " emergency facilities displayed in " +
            citySelect.options[citySelect.selectedIndex].text + ".";

    } catch (error) {
        statusBox.textContent =
            "Facility error: " + error.message;
    }
}

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, function(character) {
        const replacements = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        };

        return replacements[character];
    });
}

function clearRoute() {
    if (routeLayer) map.removeLayer(routeLayer);
    if (startMarker) map.removeLayer(startMarker);
    if (endMarker) map.removeLayer(endMarker);

    start = null;
    end = null;
    startMarker = null;
    endMarker = null;
    routeLayer = null;

    routeInfo.textContent = "";

    statusBox.textContent =
        "Route cleared. Select new starting and destination locations.";
}

async function changeCity() {
    selectedCity = citySelect.value;

    clearRoute();

    const centers = {
        kalaburagi: [[17.3297, 76.8343], 13],
        mumbai: [[19.0760, 72.8777], 11],
        hyderabad: [[17.3850, 78.4867], 11],
        chennai: [[13.0827, 80.2707], 11],
        delhi: [[28.6139, 77.2090], 11],
        kolkata: [[22.5726, 88.3639], 11]
    };

    const cityView = centers[selectedCity];

    map.setView(cityView[0], cityView[1]);

    await loadFacilities();
}

async function findRoute() {
    if (!start || !end) {
        alert("Select both starting location and destination.");
        return;
    }

    try {
        statusBox.textContent =
            "Calculating shortest emergency route...";

        routeInfo.textContent = "";

        const response = await fetch(API + "/route", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                city: selectedCity,
                start_lat: start.lat,
                start_lon: start.lng,
                end_lat: end.lat,
                end_lon: end.lng
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Route calculation failed.");
        }

        if (!data.route || data.route.length === 0) {
            throw new Error("No route returned by backend.");
        }

        if (routeLayer) {
            map.removeLayer(routeLayer);
        }

        routeLayer = L.polyline(data.route, {
            color: "#075bd8",
            weight: 6
        }).addTo(map);

        map.fitBounds(routeLayer.getBounds(), {
            padding: [30, 30]
        });

        statusBox.textContent =
            "Emergency route calculated successfully.";

        routeInfo.innerHTML =
            "<b>Route Details</b><br>" +
            "City: " + escapeHTML(selectedCity) + "<br>" +
            "Distance: " + data.distance_km + " km";

    } catch (error) {
        statusBox.textContent =
            "Route error: " + error.message;
    }
}

document.getElementById("routeBtn")
    .addEventListener("click", findRoute);

document.getElementById("facilityBtn")
    .addEventListener("click", loadFacilities);

document.getElementById("clearBtn")
    .addEventListener("click", clearRoute);

citySelect.addEventListener("change", changeCity);

window.addEventListener("load", initializeMap);
