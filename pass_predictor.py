import datetime
import pytz
from skyfield.api import load, wgs84
from tle_fetcher import fetch_tle

def degrees_to_compass(d):
    """Convert degrees (0-360) to a 16-point compass direction."""
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    ix = round(d / (360. / 16)) % 16
    return dirs[ix]

def predict_passes(satellite, lat, lon, elevation_m, days_ahead=5, timezone_str='Asia/Kolkata'):
    """
    Predicts visible passes for a satellite over a given location.
    
    A "visible pass" is defined as:
    1. The satellite is at least 10 degrees above the horizon.
    2. The observer is in darkness (sun is below the horizon).
    3. The satellite is illuminated by the sun (not in Earth's shadow).
    """
    ts = load.timescale()
    t0 = ts.now()
    t1 = ts.utc(t0.utc_datetime() + datetime.timedelta(days=days_ahead))
    
    # Load ephemeris data (needed for sun position and shadow calculations)
    eph = load('de421.bsp')
    sun = eph['sun']
    
    # Define observer location
    observer_location = wgs84.latlon(lat, lon, elevation_m=elevation_m)
    
    # Find all passes above 10 degrees
    # find_events returns a tuple of (times, events)
    # events: 0 = rise, 1 = culminate (max elevation), 2 = set
    t, events = satellite.find_events(observer_location, t0, t1, altitude_degrees=10.0)
    
    # Group the events into complete passes
    passes = []
    current_pass = {}
    for ti, event in zip(t, events):
        if event == 0:
            current_pass = {'rise': ti}
        elif event == 1 and 'rise' in current_pass:
            current_pass['peak'] = ti
        elif event == 2 and 'peak' in current_pass:
            current_pass['set'] = ti
            passes.append(current_pass)
            current_pass = {}
            
    visible_passes = []
    
    # Analyze each pass for visibility
    for p in passes:
        peak_time = p['peak']
        
        # 1. Check if the observer is in darkness at the peak time
        # We calculate the angle of the sun from the observer's perspective
        sun_alt, _, _ = (observer_location + eph['earth']).at(peak_time).observe(sun).apparent().altaz()
        is_dark = sun_alt.degrees < 0
        
        # 2. Check if the satellite is illuminated by the sun at the peak time
        is_sunlit = satellite.at(peak_time).is_sunlit(eph)
        
        # If both conditions are met, it's a visible pass!
        if is_dark and is_sunlit:
            # Get max elevation
            alt, az, _ = (satellite - observer_location).at(peak_time).altaz()
            max_elevation = alt.degrees
            
            # Get rise direction
            _, rise_az, _ = (satellite - observer_location).at(p['rise']).altaz()
            rise_dir = degrees_to_compass(rise_az.degrees)
            
            # Get set direction
            _, set_az, _ = (satellite - observer_location).at(p['set']).altaz()
            set_dir = degrees_to_compass(set_az.degrees)
            
            # Convert times to local timezone
            tz = pytz.timezone(timezone_str)
            
            visible_passes.append({
                'start_time': p['rise'].utc_datetime().astimezone(tz),
                'peak_time': p['peak'].utc_datetime().astimezone(tz),
                'end_time': p['set'].utc_datetime().astimezone(tz),
                'max_elevation': max_elevation,
                'rise_dir': rise_dir,
                'set_dir': set_dir
            })
            
    return visible_passes

def get_visible_now(satellites, lat, lon, elevation_m=0):
    """
    Checks a list of satellites to see which ones are currently visible.
    Visible means:
    1. Altitude > 10 degrees
    2. Observer in darkness (sun < 0 altitude)
    3. Satellite is sunlit
    """
    ts = load.timescale()
    t0 = ts.now()
    
    eph = load('de421.bsp')
    sun = eph['sun']
    
    observer_location = wgs84.latlon(lat, lon, elevation_m=elevation_m)
    
    # Check if observer is in darkness
    sun_alt, _, _ = (observer_location + eph['earth']).at(t0).observe(sun).apparent().altaz()
    is_dark = sun_alt.degrees < 0
    
    if not is_dark:
        return {'is_dark': False, 'visible_satellites': []}
        
    visible_sats = []
    
    for sat in satellites:
        # Check altitude
        alt, az, _ = (sat - observer_location).at(t0).altaz()
        if alt.degrees > 10.0:
            # Check if sunlit
            if sat.at(t0).is_sunlit(eph):
                visible_sats.append({
                    'name': sat.name,
                    'norad_id': sat.model.satnum,
                    'altitude': round(alt.degrees, 2),
                    'azimuth': round(az.degrees, 2),
                    'direction': degrees_to_compass(az.degrees)
                })
                
    # Sort by highest altitude
    visible_sats.sort(key=lambda x: x['altitude'], reverse=True)
    
    return {'is_dark': True, 'visible_satellites': visible_sats}

if __name__ == "__main__":
    print("--- Phase 3: Visible Pass Predictor Test ---")
    iss_id = 25544
    sat = fetch_tle(iss_id)
    
    if sat:
        # Default observer location: Mysuru, Karnataka, India
        lat = 12.2958
        lon = 76.6394
        elev = 770
        days = 5
        tz = 'Asia/Kolkata'
        
        print(f"\nCalculating passes for {sat.name} over the next {days} days...")
        print(f"Location: {lat}° N, {lon}° E (Elevation: {elev}m)\n")
        
        passes = predict_passes(sat, lat, lon, elev, days, tz)
        
        if not passes:
            print("No visible passes found in this time window.")
        else:
            print(f"Found {len(passes)} visible passes:\n")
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
                      
        print("\n--- Phase 3 Successful! ---")
    else:
        print("\n--- Phase 3 Failed to load TLE! ---")
