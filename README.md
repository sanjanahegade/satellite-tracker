# 🛰️ Satellite Pass Predictor & Live Tracker

A Python web application that predicts when satellites (ISS, Hubble, and ~150 others) will be visible from your location, tracks them live in real time, and shows a sky map of what's overhead right now.

Built from scratch using Flask, Skyfield, and real orbital data from CelesTrak.

---

## Features

- **Visible Right Now** — sky dome diagram showing which satellites are currently overhead, with plain-language directions ("low in the sky, looking North") and telescope Alt/Az coordinates
- **Pass Predictor** — upcoming visible passes for any satellite over the next 1–7 days, with rise/peak/set times, directions, and max elevation
- **Live Satellite Tracker** — real-time position (latitude, longitude, altitude) updating every 5 seconds
- **~150 Satellites** — searchable dropdown of bright, trackable satellites from CelesTrak's visual group (ISS, Hubble Space Telescope, Tiangong, Starlink chains, and more)
- **Smart Location Detection** — browser geolocation (accurate, GPS/Wi-Fi based), city name search via OpenStreetMap Nominatim, or manual coordinate entry
- **Automatic TLE Caching** — orbital data refreshes every 24 hours; falls back to cached data if network is unavailable
- **CLI Tool** — a fully working command-line version (`cli.py`) also included

---

## Tech Stack

- **Python 3.10+**
- **Flask** — web framework
- **Skyfield** — orbital mechanics (TLE propagation, pass prediction, sun/shadow geometry)
- **timezonefinder** — timezone detection from coordinates
- **HTML/CSS/JavaScript** — plain frontend, no heavy framework

---

## Data Sources

- **[CelesTrak](https://celestrak.org)** — TLE orbital data for all satellites
- **[OpenStreetMap Nominatim](https://nominatim.openstreetmap.org)** — city name to coordinates geocoding
- **[ip-api.com](http://ip-api.com)** — IP-based location fallback
- **[NASA JPL](https://ssd.jpl.nasa.gov)** — de421.bsp ephemeris file (downloaded automatically on first run)

---

## Setup

### Prerequisites
- Python 3.10 or higher
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/satellite-tracker.git
cd satellite-tracker

# Create and activate virtual environment
python -m venv venv

# Windows
.\venv\Scripts\activate

# Linux / Mac
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Web App

```bash
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

> **Note:** On first run, Skyfield will automatically download de421.bsp (~17MB) from NASA's servers. This is a one-time download needed for sun/shadow visibility calculations.

### Run the CLI Tool

```bash
python cli.py                               # Interactive location menu
python cli.py --location 14.4239,74.4189    # Manual coordinates (Kumta)
python cli.py --satellite 20580 --days 7    # Hubble, 7-day window
```

---

## Project Structure

```
satellite-tracker/
├── app.py                  # Flask web application (main entry point)
├── cli.py                  # Command-line interface
├── tle_fetcher.py          # TLE download, caching, visual group fetch
├── position_calculator.py  # Current satellite position (lat/lon/alt)
├── pass_predictor.py       # Visible pass prediction logic
├── templates/
│   └── index.html          # Web UI (sky map, live tracker, pass table)
├── requirements.txt
└── README.md
```

---

## How It Works

A satellite's position is described by a **Two-Line Element (TLE)** set — two lines of orbital parameters updated regularly. This app fetches TLEs from CelesTrak, uses the **Skyfield** library to propagate them forward in time using the SGP4 model, and computes:

1. **Current position** — where the satellite is right now (lat/lon/altitude)
2. **Visible passes** — future moments where the satellite is above 10° elevation, the observer is in darkness, and the satellite is illuminated by the Sun (all three must be true simultaneously for a naked-eye sighting)
3. **Sky position** — altitude and azimuth from the observer's location, plotted on a dome diagram

---

## Tips

- The **best passes** are typically at dusk or dawn — when it's dark enough for you to see, but the satellite is still catching sunlight at altitude
- A pass with **elevation above 40°** is excellent; above 60° is nearly overhead and very bright
- The ISS is typically the brightest object in the night sky after the Moon — visible to the naked eye as a fast-moving steady point of light
- Satellite positions update every ~30 seconds on CelesTrak; this app refreshes its TLE cache every 24 hours

---

*Built as a learning project covering orbital mechanics, Python backend development, and real-time web applications.*
