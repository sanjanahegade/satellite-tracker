from skyfield.api import load, wgs84
from tle_fetcher import fetch_tle

def get_current_position(satellite):
    """
    Calculates the current geographic position of the satellite.
    
    Why we use WGS84:
    The satellite.at(t) method returns an (x, y, z) position in a geocentric 
    (Earth-centered) coordinate system (ICRF). To make this human-readable, 
    we need to project that point straight down onto the Earth's surface 
    to get latitude, longitude, and altitude. 
    
    WGS84 is the standard reference ellipsoid used by GPS. It models the Earth 
    as an oblate spheroid (slightly squashed at the poles) rather than a 
    perfect sphere, providing accurate subpoint coordinates.
    """
    # Load the standard timescale which provides leap second data to keep UTC accurate
    ts = load.timescale()
    t = ts.now()
    
    # Calculate the satellite's position in 3D space at this exact time
    geocentric = satellite.at(t)
    
    # Calculate the subpoint (the point on Earth's surface directly beneath the satellite)
    subpoint = wgs84.subpoint(geocentric)
    
    # Extract human-readable values
    latitude = subpoint.latitude.degrees
    longitude = subpoint.longitude.degrees
    altitude = subpoint.elevation.km
    
    return t, latitude, longitude, altitude

if __name__ == "__main__":
    print("--- Phase 2: Position Calculator Test ---")
    iss_id = 25544
    
    # Re-use our Phase 1 function
    sat = fetch_tle(iss_id)
    
    if sat:
        print("\n--- Current Satellite Position ---")
        t, lat, lon, alt = get_current_position(sat)
        
        # Display the time in UTC
        print(f"Time (UTC): {t.utc_datetime().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Format the output to be clean and readable
        lat_dir = "N" if lat >= 0 else "S"
        lon_dir = "E" if lon >= 0 else "W"
        
        print(f"Latitude:   {abs(lat):.4f}° {lat_dir}")
        print(f"Longitude:  {abs(lon):.4f}° {lon_dir}")
        print(f"Altitude:   {alt:.2f} km")
        
        print("\n--- Phase 2 Successful! ---")
    else:
        print("\n--- Phase 2 Failed to load TLE! ---")
