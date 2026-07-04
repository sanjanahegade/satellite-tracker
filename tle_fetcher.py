import os
import time
import urllib.request
import urllib.error
from skyfield.api import load, EarthSatellite

def fetch_visual_satellites(cache_dir='.'):
    """
    Fetches the CelesTrak 'visual' group TLE file. Also fetches a few Starlinks 
    so the search demo works, and caches them. Returns a list of EarthSatellite objects.
    """
    filename = os.path.join(cache_dir, "tle_combined.txt")
    
    file_exists = os.path.exists(filename)
    age_seconds = time.time() - os.path.getmtime(filename) if file_exists else float('inf')
    is_stale = age_seconds > (24 * 3600)
    
    if not file_exists or is_stale:
        urls = [
            "https://celestrak.org/NORAD/elements/gp.php?GROUP=visual&FORMAT=tle",
            "https://celestrak.org/NORAD/elements/gp.php?GROUP=starlink&FORMAT=tle"
        ]
        combined_content = ""
        try:
            for url in urls:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=15) as response:
                    content = response.read().decode('utf-8')
                    # Starlink is huge, let's just grab the first 300 lines (100 satellites) to not overwhelm the frontend UI
                    if "starlink" in url:
                        lines = content.strip().split('\n')
                        combined_content += '\n'.join(lines[:300]) + '\n'
                    else:
                        combined_content += content + '\n'
            
            with open(filename, 'w') as f:
                f.write(combined_content)
            print("[+] Successfully downloaded and cached TLE groups.")
        except (urllib.error.URLError, ValueError) as e:
            if file_exists:
                print(f"[!] Network or API failure: {e}. Falling back to stale cache.")
            else:
                print(f"[!] Critical Error: Could not fetch TLEs and no cache exists: {e}")
                return []
    
    try:
        satellites = load.tle_file(filename)
        return satellites
    except Exception as e:
        print(f"[!] Error parsing TLE data: {e}")
        return []

def fetch_tle(norad_id=25544, cache_dir='.'):
    """
    Fetches the TLE for a specific satellite by checking the visual group first.
    If not found or if the user requests a non-visual sat, it fetches it individually.
    """
    # Try looking in visual group first to save API calls
    visual_sats = fetch_visual_satellites(cache_dir)
    for sat in visual_sats:
        if sat.model.satnum == norad_id:
            return sat
            
    # Fallback to individual fetch
    filename = os.path.join(cache_dir, f"tle_{norad_id}.txt")
    
    file_exists = os.path.exists(filename)
    age_seconds = time.time() - os.path.getmtime(filename) if file_exists else float('inf')
    is_stale = age_seconds > (24 * 3600)
    
    if not file_exists or is_stale:
        url = f"https://celestrak.org/NORAD/elements/gp.php?CATNR={norad_id}&FORMAT=tle"
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                content = response.read().decode('utf-8')
                if "No TLE found" in content or len(content.strip().split('\n')) < 3:
                    raise ValueError(f"Invalid TLE data received for NORAD ID: {norad_id}")
                with open(filename, 'w') as f:
                    f.write(content)
        except (urllib.error.URLError, ValueError) as e:
            if not file_exists:
                print(f"[!] Critical Error: Could not fetch TLE for {norad_id}: {e}")
                return None

    try:
        satellites = load.tle_file(filename)
        if not satellites:
            return None
        return satellites[0]
    except Exception as e:
        print(f"[!] Error parsing TLE data: {e}")
        return None

if __name__ == "__main__":
    visual = fetch_visual_satellites()
    print(f"Loaded {len(visual)} visual satellites.")
