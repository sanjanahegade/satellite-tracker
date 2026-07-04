from flask import Flask, render_template, request, jsonify
from tle_fetcher import fetch_tle, fetch_visual_satellites
from position_calculator import get_current_position
from pass_predictor import predict_passes, get_visible_now
from cli import get_timezone

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/satellites', methods=['GET'])
def api_satellites():
    sats = fetch_visual_satellites()
    sat_list = []
    for sat in sats:
        name = sat.name
        norad_id = sat.model.satnum
        
        desc = ""
        if norad_id == 25544:
            desc = "International Space Station - largest crewed station in orbit"
        elif norad_id == 20580:
            desc = "Hubble Space Telescope"
        elif norad_id == 48274:
            desc = "Chinese Space Station"
        elif "STARLINK" in name.upper():
            desc = "Starlink internet satellite"
        elif "IRIDIUM" in name.upper():
            desc = "Iridium communications satellite"
            
        sat_list.append({
            'name': name,
            'norad_id': norad_id,
            'description': desc
        })
    return jsonify({'satellites': sat_list})

from cli import search_city

@app.route('/api/search_city', methods=['GET'])
def api_search_city():
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'No query provided'}), 400
    
    results = search_city(query)
    return jsonify({'results': results})

@app.route('/api/passes', methods=['POST'])
def api_passes():
    data = request.json
    if not data or 'lat' not in data or 'lon' not in data:
        return jsonify({'error': 'Missing lat or lon'}), 400
        
    lat = float(data['lat'])
    lon = float(data['lon'])
    norad_id = int(data.get('norad_id', 25544))
    days = int(data.get('days', 5))
    
    sat = fetch_tle(norad_id)
    if not sat:
        return jsonify({'error': 'Could not load satellite data.'}), 500
        
    tz_str = get_timezone(lat, lon)
    passes = predict_passes(sat, lat, lon, elevation_m=0, days_ahead=days, timezone_str=tz_str)
    
    formatted_passes = []
    for p in passes:
        formatted_passes.append({
            'date': p['start_time'].strftime('%Y-%m-%d'),
            'rise_time': p['start_time'].strftime('%H:%M:%S'),
            'rise_dir': p['rise_dir'],
            'peak_time': p['peak_time'].strftime('%H:%M:%S'),
            'max_elevation': int(p['max_elevation']),
            'set_time': p['end_time'].strftime('%H:%M:%S'),
            'set_dir': p['set_dir']
        })
        
    return jsonify({
        'timezone': tz_str,
        'passes': formatted_passes
    })

@app.route('/api/visible_now', methods=['GET'])
def api_visible_now():
    lat_str = request.args.get('lat')
    lon_str = request.args.get('lon')
    
    if not lat_str or not lon_str:
        return jsonify({'error': 'Missing lat or lon'}), 400
        
    try:
        lat = float(lat_str)
        lon = float(lon_str)
    except ValueError:
        return jsonify({'error': 'Invalid lat or lon'}), 400
        
    satellites = fetch_visual_satellites()
    if not satellites:
        return jsonify({'error': 'Could not load visual satellites'}), 500
        
    result = get_visible_now(satellites, lat, lon)
    return jsonify(result)

@app.route('/api/current_position', methods=['GET'])
def api_current_position():
    norad_id = int(request.args.get('norad_id', 25544))
    sat = fetch_tle(norad_id)
    if not sat:
        return jsonify({'error': 'Failed to load satellite data'}), 500
        
    t, current_lat, current_lon, alt = get_current_position(sat)
    lat_dir = "N" if current_lat >= 0 else "S"
    lon_dir = "E" if current_lon >= 0 else "W"
    
    return jsonify({
        'time_utc': t.utc_datetime().strftime('%H:%M:%S'),
        'latitude': round(abs(current_lat), 4),
        'lat_dir': lat_dir,
        'longitude': round(abs(current_lon), 4),
        'lon_dir': lon_dir,
        'altitude': round(alt, 2)
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
