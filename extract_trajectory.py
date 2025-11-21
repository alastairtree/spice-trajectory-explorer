#!/usr/bin/env python3
"""
Extract spacecraft trajectory data and create visualization

Usage:
  python extract_trajectory.py [--start-date YYYYMMDD] [--end-date YYYYMMDD] [--interval INTERVAL]

Examples:
  python extract_trajectory.py --start-date 20250901 --end-date 20260228
  python extract_trajectory.py --interval 3600  # Hourly data
  python extract_trajectory.py --interval 864000  # 10-day intervals
"""

import spiceypy as spice
import numpy as np
from datetime import datetime
import json
import argparse

# Parse command-line arguments
parser = argparse.ArgumentParser(
    description="Extract spacecraft trajectory data",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""
Examples:
  %(prog)s somefile.bsp --start-date 20250901 --end-date 20260228
  %(prog)s somefile.bsp --interval 3600  # Hourly data
  %(prog)s somefile.bsp --interval 864000  # 10-day intervals
    """,
)
parser.add_argument(
    "kernel",
    type=str,
    help="Path to the SPICE kernel file (e.g., 548day_20251112_01.bsp)",
)
parser.add_argument(
    "--start-date",
    type=str,
    default="20250101",
    help="Start date in YYYYMMDD format (default: 20250101)",
)
parser.add_argument(
    "--end-date",
    type=str,
    default="20500101",
    help="End date in YYYYMMDD format (default: 20500101)",
)
parser.add_argument(
    "--interval",
    type=int,
    default=86400,
    help="Time interval in seconds (default: 86400 for daily, 3600 for hourly, 864000 for 10 days)",
)
parser.add_argument(
    "--frame",
    type=str,
    default="J2000",
    help="Reference frame for the trajectory data (default: J2000)",
)
parser.add_argument(
    "--observer",
    type=str,
    default="SUN",
    help="Observer for the trajectory data (default: SUN)",
)
args = parser.parse_args()

# Parse dates
try:
    kernel_path = args.kernel
    user_start_date = datetime.strptime(args.start_date, "%Y%m%d")
    user_end_date = datetime.strptime(args.end_date, "%Y%m%d")
except ValueError as e:
    print("Error: Invalid date format. Please use YYYYMMDD format.")
    print(f"Details: {e}")
    exit(1)

if kernel_path is None or not kernel_path.endswith(".bsp"):
    print(
        "Error: Please provide a valid SPICE kernel file path (e.g., 548day_20251112_01.bsp)."
    )
    exit(1)

# We use a heliocentric frame J2000 by default, need other kernels for other frames?
reference_frame = args.frame
observer = args.observer

# Load necessary SPICE kernels
spice.furnsh("naif0012.tls")  # Leapseconds kernel
spice.furnsh("pck00010.tpc")  # Planetary constants
spice.furnsh("de430.bsp")  # Planetary ephemeris (Sun, Earth, etc.)
spice.furnsh(kernel_path)  # trajectory

print("=" * 80)
print("Extracting Trajectory Data")
print("=" * 80)
print(f"\nCommand-line parameters:")
print(f"  Kernel file: {kernel_path}")
print(f"  Start date: {args.start_date} ({user_start_date.strftime('%Y-%m-%d')})")
print(f"  End date:   {args.end_date} ({user_end_date.strftime('%Y-%m-%d')})")
print(
    f"  Interval:   {args.interval} seconds ({args.interval / 3600:.2f} hours, {args.interval / 86400:.2f} days)"
)

spacecraft_to_plot = None
try:
    ids = spice.spkobj(kernel_path)
    found_objects = list(ids)
    if found_objects:
        print(f"\nObjects found in kernel: {found_objects}")
        print(f"Using spacecraft ID: {found_objects[0]}")
        spacecraft_to_plot = found_objects[0]

except Exception as e:
    print(f"Error getting object IDs: {e}")

if spacecraft_to_plot is None:
    print("\nError: No spacecraft object IDs found in kernel.")
    spice.kclear()
    exit(1)

# Get the coverage window
cover = spice.stypes.SPICEDOUBLE_CELL(2000)
spice.scard(0, cover)
spice.spkcov(kernel_path, spacecraft_to_plot, cover)
interval = spice.wnfetd(cover, 0)
et_start = interval[0]
et_end = interval[1]

# Convert user-specified dates to ephemeris time
user_et_start = spice.utc2et(user_start_date.strftime("%Y-%m-%d 00:00:00"))
user_et_end = spice.utc2et(user_end_date.strftime("%Y-%m-%d 23:59:59"))

# Use the intersection of user-requested range and available data
et_start = max(et_start, user_et_start)
et_end = min(et_end, user_et_end)

# Check if the requested range overlaps with available data
if et_start > et_end:
    print(
        "\nError: Requested date range does not overlap with available data in kernel."
    )
    print(
        f"  Available: {spice.et2utc(interval[0], 'C', 0)} to {spice.et2utc(interval[1], 'C', 0)}"
    )
    print(
        f"  Requested: {user_start_date.strftime('%Y-%m-%d')} to {user_end_date.strftime('%Y-%m-%d')}"
    )
    spice.kclear()
    exit(1)

print("\nKernel coverage:")
print(
    f"  Available: {spice.et2utc(interval[0], 'C', 0)} to {spice.et2utc(interval[1], 'C', 0)}"
)
print("\nData extraction period (intersection of requested and available):")
print(f"  Start: {spice.et2utc(et_start, 'C', 0)}")
print(f"  End:   {spice.et2utc(et_end, 'C', 0)}")

# Calculate positions at midnight UTC each day
current_et = et_start
positions_data = []

print(f"\nExtracting positions (observer: {observer}, frame: {reference_frame})...")

day_count = 0
while current_et <= et_end:
    # Get positions relative to Sun in J2000 frame
    try:
        # Spacecraft (SC) position relative to Sun
        sc_state, _ = spice.spkezr(
            str(spacecraft_to_plot), current_et, reference_frame, "NONE", observer
        )

        sc_pos = sc_state[:3]  # Position in km

        # Earth position relative to Sun
        earth_state, _ = spice.spkezr(
            "EARTH", current_et, reference_frame, "NONE", observer
        )
        earth_pos = earth_state[:3]  # Position in km

        # Sun is at origin in this frame
        if observer == "SUN":
            sun_pos = [0.0, 0.0, 0.0]
        else:
            sun_state, _ = spice.spkezr(
                "SUN", current_et, reference_frame, "NONE", observer
            )
            sun_pos = sun_state[:3]

        utc_time = spice.et2utc(current_et, "C", 0)

        positions_data.append(
            {
                "et": current_et,
                "utc": utc_time,
                "sc_x": sc_pos[0],
                "sc_y": sc_pos[1],
                "sc_z": sc_pos[2],
                "earth_x": earth_pos[0],
                "earth_y": earth_pos[1],
                "earth_z": earth_pos[2],
                "sun_x": sun_pos[0],
                "sun_y": sun_pos[1],
                "sun_z": sun_pos[2],
            }
        )

        day_count += 1

    except Exception as e:
        print(f"Error at ET {current_et}: {e}")

    # Move to next interval
    current_et += args.interval

interval_name = f"{args.interval}s"
if args.interval == 86400:
    interval_name = "daily"
elif args.interval == 3600:
    interval_name = "hourly"
elif args.interval % 86400 == 0:
    interval_name = f"{args.interval // 86400}-day"

print(f"Extracted {day_count} positions at {interval_name} intervals")

# Save trajectory data to JSON file
output_file = "trajectory_data.json"
with open(output_file, "w") as f:
    json.dump(positions_data, f, indent=2)
print(f"\nTrajectory data saved to: {output_file}")

# Extract coordinate arrays
sc_x = np.array([p["sc_x"] for p in positions_data])
sc_y = np.array([p["sc_y"] for p in positions_data])
earth_x = np.array([p["earth_x"] for p in positions_data])
earth_y = np.array([p["earth_y"] for p in positions_data])

# Convert from km to AU (1 AU = 149597870.7 km) for better scale
km_to_au = 1.0 / 149597870.7
sc_x_au = sc_x * km_to_au
sc_y_au = sc_y * km_to_au
earth_x_au = earth_x * km_to_au
earth_y_au = earth_y * km_to_au

print("\n" + "=" * 80)
print("Trajectory Summary")
print("=" * 80)
print("\nSpacecraft distance from Sun:")
sc_dist = np.sqrt(sc_x_au**2 + sc_y_au**2)
print(f"  Minimum: {np.min(sc_dist):.4f} AU")
print(f"  Maximum: {np.max(sc_dist):.4f} AU")
print(f"  Average: {np.mean(sc_dist):.4f} AU")
print("\nEarth distance from Sun:")
earth_dist = np.sqrt(earth_x_au**2 + earth_y_au**2)
print(f"  Average: {np.mean(earth_dist):.4f} AU")

# Clean up SPICE kernels
spice.kclear()