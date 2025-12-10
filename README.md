# Spacecraft Trajectory Extraction and Visualization

This repository contains tools for extracting / visualizing the trajectory of a Spacecraft in a SPICE kernel file like `somename_somedate_someversion.bsp`

## Features

- **Automatic Kernel Downloading**: Required SPICE kernels are downloaded automatically from NASA NAIF
- **Multiple Coordinate Frames**: Support for J2000, ECLIPJ2000, GSE, GSM, RTN, HCI, and HAE frames
- **Flexible Time Ranges**: Extract trajectory data for any time period within kernel coverage
- **Multiple Visualization Options**: 2D plots and interactive 3D web visualization

## Setup

### 1. Install Dependencies

```bash
# You should probably do this in a venv!
python -m venv .venv
source .venv/bin/activate

# Upgrade pip if required
pip install --upgrade pip

# Now fetch the python libraries we need
pip install -r requirements.txt
```

### 2. SPICE Kernels (Automatic Download)

SPICE kernels are now **downloaded automatically** when you run the extraction script. The required kernels are:

- `naif0012.tls` - Leapseconds kernel (time conversions)
- `pck00010.tpc` - Planetary constants kernel
- `de430.bsp` - Planetary ephemeris kernel (Sun, Earth, etc. positions) - 128MB+

If you prefer to download manually:
```bash
wget https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/naif0012.tls
wget https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00010.tpc
wget https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de430.bsp
```

## Coordinate Frames

The extraction tool supports multiple coordinate reference frames:

| Frame | Name | Description |
|-------|------|-------------|
| `J2000` | Earth Mean Equator J2000 | Inertial frame, default. X toward vernal equinox, Z toward celestial north pole |
| `ECLIPJ2000` | Ecliptic J2000 | Inertial ecliptic frame. X toward vernal equinox, Z toward ecliptic north pole |
| `GSE` | Geocentric Solar Ecliptic | Earth-centered. X toward Sun, Z toward ecliptic north, Y completes RH system |
| `GSM` | Geocentric Solar Magnetospheric | Earth-centered. X toward Sun, Z toward magnetic north dipole projection |
| `RTN` | Radial-Tangential-Normal | Spacecraft-centered. R from Sun, T perpendicular in orbital plane, N normal to orbit |
| `HCI` | Heliocentric Inertial | Sun-centered inertial frame (same as J2000 from Sun) |
| `HAE` | Heliocentric Aries Ecliptic | Sun-centered ecliptic coordinates |

### Frame Selection Guide

- **J2000/ECLIPJ2000**: General purpose, good for orbital mechanics
- **GSE**: Magnetospheric physics, solar wind studies relative to Earth
- **GSM**: Magnetospheric research involving Earth's magnetic field
- **RTN**: Solar wind analysis, heliospheric studies, in-situ measurements

## Scripts

### `explore_kernel.py`

Explore the SPICE kernel to see what trajectory data is available.

```bash
python explore_kernel.py <name_of_kernel.bsp>
```

Output includes:
- Spacecraft ID (NAIF ID)
- Time coverage intervals
- Duration of available data

### `extract_trajectory.py`

Extract spacecraft trajectory data from the SPICE kernel in your chosen coordinate frame.

**Usage:**
```bash
python extract_trajectory.py <kernel.bsp> [--frame FRAME] [--start-date YYYYMMDD] [--end-date YYYYMMDD] [--interval SECONDS]
```

**Parameters:**
- `<kernel.bsp>`: Path to the SPICE kernel file containing trajectory information
- `--frame`: Coordinate frame (default: J2000). Options: J2000, ECLIPJ2000, GSE, GSM, RTN, HCI, HAE
- `--start-date`: Start date in YYYYMMDD format (default: 20250101)
- `--end-date`: End date in YYYYMMDD format (default: 20500101)
- `--interval`: Time interval in seconds (default: 86400 for daily)
  - Daily: 86400
  - Hourly: 3600
  - 10-day: 864000 etc.
- `--observer`: Observer body (default: SUN)
- `--output`: Output file name (default: trajectory_data.json)
- `--no-auto-download`: Disable automatic kernel downloading

**Examples:**
```bash
# Extract full trajectory in default J2000 frame
python extract_trajectory.py somename_somedate_someversion.bsp

# Extract in GSE (Geocentric Solar Ecliptic) frame
python extract_trajectory.py somename_somedate_someversion.bsp --frame GSE

# Extract in RTN frame with hourly data
python extract_trajectory.py somename_somedate_someversion.bsp --frame RTN --interval 3600

# Extract in GSM frame for specific date range
python extract_trajectory.py somename_somedate_someversion.bsp --frame GSM --start-date 20251112 --end-date 20260228

# Disable auto-download (use local kernels only)
python extract_trajectory.py somename_somedate_someversion.bsp --no-auto-download
```

**Output:**
- `trajectory_data.json`: Position data for Sun, Earth, and the spacecraft in the chosen coordinate frame

### `plot_trajectory.py`

Create png plots from extracted spacecraft trajectory data.

**Usage:**
```bash
python plot_trajectory.py [--start-date YYYYMMDD] [--end-date YYYYMMDD]
```

**Parameters:**
- `--start-date`: Start date in YYYYMMDD format (default: 20250101)
- `--end-date`: End date in YYYYMMDD format (default: 20500101)

**Examples:**
```bash
# Plot all data from trajectory_data.json
python plot_trajectory.py

# Plot specific date range and plots show the name of the spacecraft
python plot_trajectory.py --start-date 20251201 --end-date 20260301 --name "NASA IMAP"
```

**Output:**
- `trajectory_details.png`: 4-panel analysis (XY, XZ, YZ planes + distance-time graph)
- `trajectory_simple.png`: Plot with centered Sun (orange), Earth (blue), Spacecraft (black)

### `orbit_visualizer.html`

Interactive 3D web-based visualization of the spacecraft trajectory file `trajectory_data.json` you have created above.

**Usage:**
1. Ensure `trajectory_data.json` is in the same directory as `orbit_visualizer.html`
2. Run a local web server, e.g., using Python:
   ```bash
   python -m http.server 8000
   ```
3. Open `orbit_visualizer.html` in a browser at `http://localhost:8000/orbit_visualizer.html`

**Features:**
- **3D Orbit View**: Interactive 3D visualization of Sun, Earth, and spacecraft orbits
- **Time Navigation**: Slider to navigate through mission timeline
- **Playback Controls**: Play/pause animation with adjustable speed
- **Camera Controls**:
  - Mouse drag to rotate view
  - Mouse wheel to zoom in/out
  - Reset button to return to default view

**Controls:**
- **Drag**: Rotate the view
- **Scroll**: Zoom in/out

## Python API

You can also use the modules programmatically:

### Kernel Manager

```python
from kernel_manager import KernelManager, ensure_base_kernels

# Ensure base kernels are available (auto-download if missing)
ensure_base_kernels()

# Or use the manager directly for more control
manager = KernelManager(verbose=True)
manager.ensure_kernels_for_frame("GSE")  # Get kernels for GSE frame
```

### Coordinate Frame Transformer

```python
import spiceypy as spice
import numpy as np
from coordinate_frames import CoordinateFrameTransformer, get_supported_frames

# Initialize transformer
transformer = CoordinateFrameTransformer()

# Transform position from J2000 to GSE
position_j2000 = np.array([150000000.0, 0.0, 0.0])  # km
velocity_j2000 = np.array([0.0, 30.0, 0.0])  # km/s
et = spice.utc2et("2025-06-15 12:00:00")

result = transformer.transform_to_gse(position_j2000, et, velocity_j2000)
print(f"Position in GSE: {result.position}")

# List supported frames
print(get_supported_frames())  # ['J2000', 'ECLIPJ2000', 'GSE', 'GSM', 'RTN', 'HCI', 'HAE']
```

## Coordinate Frame Details

### GSE (Geocentric Solar Ecliptic)
- **Origin**: Earth center
- **X-axis**: Points from Earth toward Sun
- **Z-axis**: Perpendicular to ecliptic plane (ecliptic north pole)
- **Y-axis**: Completes right-handed system (duskward, opposite Earth's orbital motion)
- **Use case**: Magnetospheric studies, solar wind interaction with Earth

### GSM (Geocentric Solar Magnetospheric)
- **Origin**: Earth center
- **X-axis**: Points from Earth toward Sun
- **Z-axis**: Projection of Earth's magnetic dipole axis onto plane perpendicular to X (northward)
- **Y-axis**: Completes right-handed system
- **Use case**: Magnetospheric physics, geomagnetic studies
- **Note**: Uses IGRF-13 approximate dipole parameters

### RTN (Radial-Tangential-Normal)
- **Origin**: Spacecraft position
- **R (Radial)**: Points from Sun toward spacecraft
- **T (Tangential)**: Perpendicular to R in the orbital plane, in direction of motion
- **N (Normal)**: Completes right-handed system (perpendicular to orbital plane)
- **Use case**: Solar wind analysis, heliospheric magnetic field studies, in-situ data analysis

## References

- Hapgood, M.A. (1992), Space physics coordinate transformations: A user guide, Planet. Space Sci., 40, 711-717
- Russell, C.T. (1971), Geophysical coordinate transformations, Cosmic Electrodynamics, 2, 184-196
- NASA NAIF SPICE Toolkit: https://naif.jpl.nasa.gov/naif/toolkit.html
