import argparse
import json
import urllib.request
import urllib.parse
import urllib.error
import sys

# Force UTF-8 output to prevent crashes on Windows terminals when printing international city names
if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

from tle_fetcher import fetch_tle
from position_calculator import get_current_position
from pass_predictor import predict_passes
from timezonefinder import TimezoneFinder

# Default fallback location
DEFAULT_LAT = 12.2958
DEFAULT_LON = 76.6394
DEFAULT_CITY = "Mysuru (Default Fallback)"

def get_timezone(lat, lon):
    tf = TimezoneFinder()
    tz = tf.timezone_at(lng=lon, lat=lat)
    return tz if tz else "Asia/Kolkata"

def auto_detect_location():
    try:
        req = urllib.request.Request("http://ip-api.com/json/", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data['status'] == 'success':
                city = f"{data.get('city', 'Unknown City')}, {data.get('country', 'Unknown Country')}"
                return data['lat'], data['lon'], city
            else:
                print(f"[!] Geolocation API returned an error: {data.get('message')}")
    except (urllib.error.URLError, json.JSONDecodeError, KeyError) as e:
        print(f"[!] Geolocation network request failed: {e}")
        
    print(f"[*] Falling back to default location: {DEFAULT_CITY}")
    return DEFAULT_LAT, DEFAULT_LON, DEFAULT_CITY

def search_city(query):
    try:
        url = f"https://nominatim.openstreetmap.org/search?q={urllib.parse.quote(query)}&format=json&limit=3"
        req = urllib.request.Request(url, headers={'User-Agent': 'SatelliteTracker/1.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data
    except Exception as e:
        print(f"[!] City search failed: {e}")
        return []

def interactive_menu():
    print("\nHow would you like to set your location?")
    print(" 1. Auto-detect (IP-based)")
    print(" 2. Enter a city name")
    print(" 3. Enter coordinates manually (lat,lon)")
    
    choice = input("\nChoice [1]: ").strip()
    if choice == "" or choice == "1":
        print("\n[*] Detecting location via IP...")
        return auto_detect_location()
        
    elif choice == "2":
        while True:
            city_query = input("\nEnter city name: ").strip()
            if not city_query:
                continue
            
            print(f"[*] Searching for '{city_query}'...")
            results = search_city(city_query)
            
            if not results:
                print("[!] No results found. Try again or enter 'q' to quit.")
                continue
                
            print("\nFound these locations:")
            for i, res in enumerate(results):
                print(f" {i+1}. {res['display_name']} ({res['lat']}, {res['lon']})")
                
            if len(results) == 1:
                sel = "1"
            else:
                sel = input(f"\nSelect a location [1-{len(results)}] or 'r' to retry: ").strip()
                if sel == 'r' or sel == '':
                    continue
                    
            try:
                idx = int(sel) - 1
                if 0 <= idx < len(results):
                    return float(results[idx]['lat']), float(results[idx]['lon']), results[idx]['display_name']
            except ValueError:
                print("[!] Invalid selection.")

    elif choice == "3":
        while True:
            coord_input = input("\nEnter coordinates (lat,lon): ").strip()
            try:
                parts = coord_input.split(',')
                if len(parts) != 2:
                    raise ValueError("Must contain a comma")
                lat = float(parts[0].strip())
                lon = float(parts[1].strip())
                if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                    print("[!] Latitude must be -90 to 90 and Longitude -180 to 180.")
                    continue
                return lat, lon, f"Manual Coordinates ({lat}, {lon})"
            except ValueError:
                print("[!] Invalid format. Expected something like '12.2958,76.6394'.")
    else:
        print("[!] Invalid choice. Defaulting to Auto-detect.")
        return auto_detect_location()

def main():
    parser = argparse.ArgumentParser(description="Satellite Pass Predictor & Live Tracker")
    parser.add_argument("--satellite", type=int, default=25544, help="NORAD ID of the satellite (default: 25544 for ISS)")
    parser.add_argument("--days", type=int, default=5, help="Number of days to predict passes for (default: 5)")
    parser.add_argument("--location", type=str, help="Override location format 'lat,lon' (e.g. '12.2958,76.6394')")
    
    args = parser.parse_args()
    
    print("="*60)
    print(f"   Satellite Pass Predictor & Tracker")
    print("="*60)

    # 1. Determine Location
    if args.location:
        try:
            parts = args.location.split(',')
            lat = float(parts[0].strip())
            lon = float(parts[1].strip())
            city = f"Manual Override ({lat}, {lon})"
        except (ValueError, IndexError):
            print("[!] Invalid --location format. Expected 'lat,lon'.")
            return
    else:
        lat, lon, city = interactive_menu()

    # Determine timezone using timezonefinder
    tz = get_timezone(lat, lon)
    print(f"\n[+] Using Location: {city}")
    print(f"[+] Coordinates:    {lat}°, {lon}°")
    print(f"[+] Timezone:       {tz}")

    print("-" * 60)
    
    # 2. Fetch TLE Data
    print(f"[*] Fetching TLE data for NORAD ID: {args.satellite}...")
    sat = fetch_tle(args.satellite)
    if not sat:
        print("[!] Failed to load satellite data. Exiting.")
        return
        
    print(f"[+] Tracking: {sat.name}")
    print("-" * 60)

    # 3. Get Current Position
    t, current_lat, current_lon, alt = get_current_position(sat)
    lat_dir = "N" if current_lat >= 0 else "S"
    lon_dir = "E" if current_lon >= 0 else "W"
    print(f"--- Current Satellite Position (as of {t.utc_datetime().strftime('%H:%M:%S')} UTC) ---")
    print(f"Latitude:   {abs(current_lat):.4f}° {lat_dir}")
    print(f"Longitude:  {abs(current_lon):.4f}° {lon_dir}")
    print(f"Altitude:   {alt:.2f} km")
    print("-" * 60)

    # 4. Predict Passes
    print(f"[*] Calculating visible passes for the next {args.days} days...")
    elev = 0 if args.location else 770 # Approximate default if we don't know it
    passes = predict_passes(sat, lat, lon, elev, args.days, tz)
    
    if not passes:
        print("\nNo visible passes found in this time window.")
    else:
        print(f"\nFound {len(passes)} visible passes:\n")
        print(f"{'Date':<12} | {'Rise Time':<9} ({'Dir':<3}) | {'Peak Time':<9} ({'Alt':<3}) | {'Set Time':<9} ({'Dir':<3})")
        print("-" * 75)
        
        for p in passes:
            date_str = p['start_time'].strftime('%Y-%m-%d')
            rise_time = p['start_time'].strftime('%H:%M:%S')
            peak_time = p['peak_time'].strftime('%H:%M:%S')
            set_time = p['end_time'].strftime('%H:%M:%S')
            
            print(f"{date_str:<12} | {rise_time:<9} ({p['rise_dir']:<3}) | "
                  f"{peak_time:<9} ({int(p['max_elevation']):>2}°) | "
                  f"{set_time:<9} ({p['set_dir']:<3})")
                  
    print("="*60)

if __name__ == "__main__":
    main()
