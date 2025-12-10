#!/usr/bin/env python3
"""
Extract spacecraft trajectory data and create visualization

Supports multiple coordinate frames including:
- J2000: Earth Mean Equator and Equinox of J2000 (default)
- ECLIPJ2000: Ecliptic coordinates with J2000 equinox
- GSE: Geocentric Solar Ecliptic
- GSM: Geocentric Solar Magnetospheric
- RTN: Radial-Tangential-Normal (spacecraft-centered)

Usage:
  python extract_trajectory.py kernel.bsp [--frame FRAME] [--start-date YYYYMMDD] [--end-date YYYYMMDD]

Examples:
  python extract_trajectory.py somefile.bsp --frame GSE --start-date 20250901 --end-date 20260228
  python extract_trajectory.py somefile.bsp --frame RTN --interval 3600  # Hourly data
"""

import spiceypy as spice
import numpy as np
from datetime import datetime
import json
import argparse
import sys
import os

# Import local modules
from kernel_manager import KernelManager, ensure_frame_kernels
from coordinate_frames import (
    CoordinateFrameTransformer,
    get_supported_frames,
    get_frame_description,
)


def parse_arguments():
    """Parse command-line arguments."""
    supported_frames = get_supported_frames()

    parser = argparse.ArgumentParser(
        description="Extract spacecraft trajectory data in various coordinate frames",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Supported coordinate frames:
  J2000      - Earth Mean Equator and Equinox of J2000 (inertial)
  ECLIPJ2000 - Ecliptic coordinates with J2000 equinox (inertial)
  GSE        - Geocentric Solar Ecliptic (X toward Sun, Z ecliptic north)
  GSM        - Geocentric Solar Magnetospheric (X toward Sun, Z magnetic north)
  RTN        - Radial-Tangential-Normal (spacecraft-centered)

Examples:
  %(prog)s somefile.bsp --frame GSE
  %(prog)s somefile.bsp --frame RTN --interval 3600
  %(prog)s somefile.bsp --frame GSM --start-date 20250901 --end-date 20260228
        """,
    )
    parser.add_argument(
        "kernel",
        type=str,
        help="Path to the SPICE kernel file (e.g., mission_trajectory.bsp)",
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
        help="Time interval in seconds (default: 86400 for daily, 3600 for hourly)",
    )
    parser.add_argument(
        "--frame",
        type=str,
        default="J2000",
        choices=supported_frames,
        help=f"Output coordinate frame (default: J2000). Options: {', '.join(supported_frames)}",
    )
    parser.add_argument(
        "--observer",
        type=str,
        default="SUN",
        help="Observer body for base calculations (default: SUN)",
    )
    parser.add_argument(
        "--no-auto-download",
        action="store_true",
        help="Disable automatic kernel downloading",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="trajectory_data.json",
        help="Output JSON file name (default: trajectory_data.json)",
    )

    return parser.parse_args()


def load_kernels(frame: str, kernel_path: str, auto_download: bool = True) -> bool:
    """
    Load required SPICE kernels, downloading if necessary.

    Args:
        frame: Target coordinate frame
        kernel_path: Path to spacecraft kernel
        auto_download: Whether to auto-download missing kernels

    Returns:
        True if all kernels loaded successfully
    """
    if auto_download:
        # Use kernel manager to ensure required kernels are available
        kernel_manager = KernelManager(verbose=True)
        if not kernel_manager.ensure_kernels_for_frame(frame):
            print("\nError: Could not obtain required kernels.")
            print("Try running with --no-auto-download and manually download kernels.")
            return False

    # Load the kernels
    try:
        spice.furnsh("naif0012.tls")  # Leapseconds kernel
        spice.furnsh("pck00010.tpc")  # Planetary constants
        spice.furnsh("de430.bsp")  # Planetary ephemeris
        spice.furnsh(kernel_path)  # Spacecraft trajectory
        return True
    except Exception as e:
        print(f"Error loading kernels: {e}")
        return False


def extract_trajectory(args) -> bool:
    """
    Main trajectory extraction function.

    Args:
        args: Parsed command-line arguments

    Returns:
        True if extraction successful
    """
    kernel_path = args.kernel
    output_frame = args.frame.upper()
    observer = args.observer.upper()

    # Parse dates
    try:
        user_start_date = datetime.strptime(args.start_date, "%Y%m%d")
        user_end_date = datetime.strptime(args.end_date, "%Y%m%d")
    except ValueError as e:
        print("Error: Invalid date format. Please use YYYYMMDD format.")
        print(f"Details: {e}")
        return False

    if not kernel_path.endswith(".bsp"):
        print("Error: Kernel file must be a .bsp file.")
        return False

    if not os.path.exists(kernel_path):
        print(f"Error: Kernel file not found: {kernel_path}")
        return False

    print("=" * 80)
    print("Spacecraft Trajectory Extraction")
    print("=" * 80)

    # Load kernels
    auto_download = not args.no_auto_download
    if not load_kernels(output_frame, kernel_path, auto_download):
        return False

    print(f"\nConfiguration:")
    print(f"  Kernel file:   {kernel_path}")
    print(f"  Output frame:  {output_frame} - {get_frame_description(output_frame)}")
    print(f"  Observer:      {observer}")
    print(f"  Start date:    {args.start_date} ({user_start_date.strftime('%Y-%m-%d')})")
    print(f"  End date:      {args.end_date} ({user_end_date.strftime('%Y-%m-%d')})")
    print(
        f"  Interval:      {args.interval} seconds ({args.interval / 3600:.2f} hours)"
    )

    # Find spacecraft in kernel
    spacecraft_to_plot = None
    try:
        ids = spice.spkobj(kernel_path)
        found_objects = list(ids)
        if found_objects:
            print(f"\nObjects in kernel: {found_objects}")
            print(f"Using spacecraft ID: {found_objects[0]}")
            spacecraft_to_plot = found_objects[0]
    except Exception as e:
        print(f"Error getting object IDs: {e}")

    if spacecraft_to_plot is None:
        print("\nError: No spacecraft object IDs found in kernel.")
        spice.kclear()
        return False

    # Get coverage window
    cover = spice.stypes.SPICEDOUBLE_CELL(2000)
    spice.scard(0, cover)
    spice.spkcov(kernel_path, spacecraft_to_plot, cover)
    interval = spice.wnfetd(cover, 0)
    et_start = interval[0]
    et_end = interval[1]

    # Convert user dates to ET
    user_et_start = spice.utc2et(user_start_date.strftime("%Y-%m-%d 00:00:00"))
    user_et_end = spice.utc2et(user_end_date.strftime("%Y-%m-%d 23:59:59"))

    # Use intersection of user range and available data
    et_start = max(et_start, user_et_start)
    et_end = min(et_end, user_et_end)

    if et_start > et_end:
        print("\nError: Requested date range does not overlap with kernel data.")
        print(
            f"  Available: {spice.et2utc(interval[0], 'C', 0)} to {spice.et2utc(interval[1], 'C', 0)}"
        )
        print(
            f"  Requested: {user_start_date.strftime('%Y-%m-%d')} to {user_end_date.strftime('%Y-%m-%d')}"
        )
        spice.kclear()
        return False

    print(f"\nKernel coverage:")
    print(
        f"  Available: {spice.et2utc(interval[0], 'C', 0)} to {spice.et2utc(interval[1], 'C', 0)}"
    )
    print(f"\nExtraction period:")
    print(f"  Start: {spice.et2utc(et_start, 'C', 0)}")
    print(f"  End:   {spice.et2utc(et_end, 'C', 0)}")

    # Initialize transformer for coordinate frame conversions
    transformer = CoordinateFrameTransformer(verbose=False)

    # Extract positions
    current_et = et_start
    positions_data = []

    print(f"\nExtracting positions in {output_frame} frame...")

    point_count = 0
    while current_et <= et_end:
        try:
            # Get spacecraft state relative to observer in J2000
            sc_state, _ = spice.spkezr(
                str(spacecraft_to_plot), current_et, "J2000", "NONE", observer
            )
            sc_pos_j2000 = np.array(sc_state[:3])
            sc_vel_j2000 = np.array(sc_state[3:6])

            # Get Earth state relative to observer in J2000
            earth_state, _ = spice.spkezr("EARTH", current_et, "J2000", "NONE", observer)
            earth_pos_j2000 = np.array(earth_state[:3])
            earth_vel_j2000 = np.array(earth_state[3:6])

            # Sun position
            if observer == "SUN":
                sun_pos = np.array([0.0, 0.0, 0.0])
            else:
                sun_state, _ = spice.spkezr("SUN", current_et, "J2000", "NONE", observer)
                sun_pos = np.array(sun_state[:3])

            # Transform to output frame
            if output_frame == "J2000":
                sc_pos_out = sc_pos_j2000
                earth_pos_out = earth_pos_j2000
                sun_pos_out = sun_pos

            elif output_frame == "ECLIPJ2000":
                sc_pos_out = transformer.j2000_to_eclipj2000(sc_pos_j2000)
                earth_pos_out = transformer.j2000_to_eclipj2000(earth_pos_j2000)
                sun_pos_out = transformer.j2000_to_eclipj2000(sun_pos)

            elif output_frame == "GSE":
                # For GSE, positions are relative to Earth
                sc_result = transformer.transform_to_gse(
                    sc_pos_j2000 - earth_pos_j2000, current_et
                )
                sc_pos_out = sc_result.position
                # Earth is at origin in GSE
                earth_pos_out = np.array([0.0, 0.0, 0.0])
                # Sun direction in GSE is always [+X, 0, 0], distance from Earth
                sun_result = transformer.transform_to_gse(
                    sun_pos - earth_pos_j2000, current_et
                )
                sun_pos_out = sun_result.position

            elif output_frame == "GSM":
                # For GSM, positions are relative to Earth
                sc_result = transformer.transform_to_gsm(
                    sc_pos_j2000 - earth_pos_j2000, current_et
                )
                sc_pos_out = sc_result.position
                # Earth is at origin in GSM
                earth_pos_out = np.array([0.0, 0.0, 0.0])
                # Sun in GSM
                sun_result = transformer.transform_to_gsm(
                    sun_pos - earth_pos_j2000, current_et
                )
                sun_pos_out = sun_result.position

            elif output_frame == "RTN":
                # RTN is spacecraft-centered
                # Spacecraft is at "origin" of RTN, but we output its radial distance
                sc_result = transformer.transform_to_rtn(
                    sc_pos_j2000, sc_vel_j2000
                )
                sc_pos_out = sc_result.position
                # Earth position relative to spacecraft in RTN
                earth_result = transformer.transform_to_rtn(
                    sc_pos_j2000, sc_vel_j2000,
                    target_position_sun=earth_pos_j2000
                )
                earth_pos_out = earth_result.position
                # Sun position relative to spacecraft in RTN
                sun_result = transformer.transform_to_rtn(
                    sc_pos_j2000, sc_vel_j2000,
                    target_position_sun=sun_pos
                )
                sun_pos_out = sun_result.position

            elif output_frame in ["HCI", "HAE"]:
                # Use the general transform
                sc_result = transformer.transform_position(
                    sc_pos_j2000, sc_vel_j2000, current_et, output_frame
                )
                sc_pos_out = sc_result.position
                earth_result = transformer.transform_position(
                    earth_pos_j2000, earth_vel_j2000, current_et, output_frame
                )
                earth_pos_out = earth_result.position
                sun_result = transformer.transform_position(
                    sun_pos, np.array([0.0, 0.0, 0.0]), current_et, output_frame
                )
                sun_pos_out = sun_result.position

            else:
                # Fallback to J2000
                sc_pos_out = sc_pos_j2000
                earth_pos_out = earth_pos_j2000
                sun_pos_out = sun_pos

            utc_time = spice.et2utc(current_et, "C", 0)

            positions_data.append(
                {
                    "et": current_et,
                    "utc": utc_time,
                    "frame": output_frame,
                    "sc_x": float(sc_pos_out[0]),
                    "sc_y": float(sc_pos_out[1]),
                    "sc_z": float(sc_pos_out[2]),
                    "earth_x": float(earth_pos_out[0]),
                    "earth_y": float(earth_pos_out[1]),
                    "earth_z": float(earth_pos_out[2]),
                    "sun_x": float(sun_pos_out[0]),
                    "sun_y": float(sun_pos_out[1]),
                    "sun_z": float(sun_pos_out[2]),
                }
            )

            point_count += 1

        except Exception as e:
            print(f"Error at ET {current_et}: {e}")

        current_et += args.interval

    # Interval name for display
    interval_name = f"{args.interval}s"
    if args.interval == 86400:
        interval_name = "daily"
    elif args.interval == 3600:
        interval_name = "hourly"
    elif args.interval % 86400 == 0:
        interval_name = f"{args.interval // 86400}-day"

    print(f"Extracted {point_count} positions at {interval_name} intervals")

    # Save to JSON
    output_file = args.output
    with open(output_file, "w") as f:
        json.dump(positions_data, f, indent=2)
    print(f"\nTrajectory data saved to: {output_file}")

    # Compute and display summary statistics
    print_summary(positions_data, output_frame)

    # Clean up
    spice.kclear()
    return True


def print_summary(positions_data: list, frame: str) -> None:
    """Print summary statistics for the extracted trajectory."""
    if not positions_data:
        return

    sc_x = np.array([p["sc_x"] for p in positions_data])
    sc_y = np.array([p["sc_y"] for p in positions_data])
    sc_z = np.array([p["sc_z"] for p in positions_data])

    earth_x = np.array([p["earth_x"] for p in positions_data])
    earth_y = np.array([p["earth_y"] for p in positions_data])
    earth_z = np.array([p["earth_z"] for p in positions_data])

    km_to_au = 1.0 / 149597870.7
    km_to_re = 1.0 / 6371.0  # Earth radii

    print("\n" + "=" * 80)
    print(f"Trajectory Summary ({frame} frame)")
    print("=" * 80)

    # Frame-specific summaries
    if frame in ["GSE", "GSM"]:
        # Earth-centered frames - use Earth radii
        sc_dist_re = np.sqrt(sc_x**2 + sc_y**2 + sc_z**2) * km_to_re
        print(f"\nSpacecraft distance from Earth:")
        print(f"  Minimum: {np.min(sc_dist_re):.2f} RE ({np.min(sc_dist_re) * 6371:.0f} km)")
        print(f"  Maximum: {np.max(sc_dist_re):.2f} RE ({np.max(sc_dist_re) * 6371:.0f} km)")
        print(f"  Average: {np.mean(sc_dist_re):.2f} RE")

        # GSE/GSM X component (sunward direction)
        print(f"\nSpacecraft X component (sunward):")
        print(f"  Min: {np.min(sc_x) * km_to_re:.2f} RE")
        print(f"  Max: {np.max(sc_x) * km_to_re:.2f} RE")

    elif frame == "RTN":
        # RTN frame - R component is radial distance from Sun
        print(f"\nSpacecraft RTN components:")
        print(f"  R (radial):    Min={np.min(sc_x) * km_to_au:.4f} AU, Max={np.max(sc_x) * km_to_au:.4f} AU")
        print(f"  T (tangential): Min={np.min(sc_y) * km_to_au:.4f} AU, Max={np.max(sc_y) * km_to_au:.4f} AU")
        print(f"  N (normal):    Min={np.min(sc_z) * km_to_au:.4f} AU, Max={np.max(sc_z) * km_to_au:.4f} AU")

    else:
        # Heliocentric frames - use AU
        sc_dist_au = np.sqrt(sc_x**2 + sc_y**2 + sc_z**2) * km_to_au
        earth_dist_au = np.sqrt(earth_x**2 + earth_y**2 + earth_z**2) * km_to_au

        print(f"\nSpacecraft distance from Sun:")
        print(f"  Minimum: {np.min(sc_dist_au):.4f} AU")
        print(f"  Maximum: {np.max(sc_dist_au):.4f} AU")
        print(f"  Average: {np.mean(sc_dist_au):.4f} AU")

        if np.any(earth_dist_au > 0):
            print(f"\nEarth distance from Sun:")
            print(f"  Average: {np.mean(earth_dist_au):.4f} AU")


def main():
    """Main entry point."""
    args = parse_arguments()

    success = extract_trajectory(args)

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
