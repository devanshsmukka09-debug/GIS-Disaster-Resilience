
import os
import time
import osmnx as ox

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CITIES = {
    "kalaburagi": "Kalaburagi, Karnataka, India",
    "mumbai": "Mumbai, Maharashtra, India",
    "hyderabad": "Hyderabad, Telangana, India",
    "chennai": "Chennai, Tamil Nadu, India",
    "delhi": "Delhi, India",
    "kolkata": "Kolkata, West Bengal, India"
}

FACILITY_TAGS = {
    "amenity": [
        "hospital",
        "clinic",
        "doctors",
        "police",
        "fire_station",
        "shelter"
    ],
    "healthcare": True
}

ox.settings.use_cache = True
ox.settings.log_console = True
ox.settings.requests_timeout = 180


def download_facilities(city_id, place):

    folder = os.path.join(
        BASE_DIR, "data", "cities", city_id
    )

    os.makedirs(folder, exist_ok=True)

    facilities_file = os.path.join(
        folder, "facilities.geojson"
    )

    if os.path.exists(facilities_file):
        print(f"{city_id}: Facilities already exist. Skipping.")
        return True

    print(f"\nDownloading facilities for {place}")

    for attempt in range(1, 5):

        try:
            print(f"Attempt {attempt} of 4...")

            facilities = ox.features_from_place(
                place,
                tags=FACILITY_TAGS
            )

            if facilities.empty:
                print(f"{city_id}: No matching facilities found.")
                return False

            columns = [
                col for col in [
                    "name",
                    "amenity",
                    "healthcare",
                    "emergency",
                    "operator",
                    "geometry"
                ]
                if col in facilities.columns
            ]

            facilities = facilities[columns].reset_index(drop=True)

            temp_file = facilities_file + ".tmp"

            facilities.to_file(
                temp_file,
                driver="GeoJSON"
            )

            os.replace(temp_file, facilities_file)

            print(
                f"{city_id}: Successfully saved "
                f"{len(facilities)} facilities."
            )

            return True

        except Exception as error:
            print(f"{city_id}: Download failed: {error}")

            if attempt < 4:
                wait_time = attempt * 20
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

    print(f"{city_id}: Failed after 4 attempts.")
    return False


if __name__ == "__main__":

    print("Starting missing facility downloads...")

    successful = []
    failed = []

    for city_id, place in CITIES.items():

        result = download_facilities(city_id, place)

        if result:
            successful.append(city_id)
        else:
            failed.append(city_id)

    print("\n========== DOWNLOAD SUMMARY ==========")
    print("Successful:", successful)
    print("Failed:", failed)
    print("======================================")
