#!/usr/bin/env python3
import spiceypy as spice
import numpy as np

# get the first argument as the kernel path if provided
import sys

if len(sys.argv) > 1:
    kernel_path = sys.argv[1]
    spice.furnsh(kernel_path)

else:
    print("Usage: python explore_kernel.py 548day_20251112_01.bsp")
    sys.exit(1)
# Get information about the kernel
print(f"\nExploring Kernel file: {kernel_path}")

# Load the necessary other SPICE kernels
spice.furnsh("naif0012.tls")  # Leapseconds kernel
spice.furnsh("pck00010.tpc")  # Planetary constants
spice.furnsh(kernel_path)  # Trajectory kernel

# Common spacecraft and body IDs
# NAIF IDs: Sun=10, Earth=399, Moon=301
# Spacecraft IDs are typically negative numbers

found_objects = []
try:
    ids = spice.spkobj(kernel_path)
    found_objects = list(ids)
except Exception as e:
    print(f"Error getting object IDs: {e}")

if not found_objects:
    print("No objects found in the kernel.")
elif len(found_objects) > 1:
    print(f"\nObjects found in kernel: {found_objects}")

# For each object, get the time coverage
for obj_id in found_objects:
    print(f"\n--- Object ID: {obj_id} ---")

    # Get coverage window
    cover = spice.stypes.SPICEDOUBLE_CELL(2000)
    spice.scard(0, cover)
    spice.spkcov(kernel_path, obj_id, cover)

    niv = spice.wncard(cover)
    print(f"Number of coverage intervals: {niv}")

    for i in range(niv):
        interval = spice.wnfetd(cover, i)
        et_start = interval[0]
        et_end = interval[1]

        # Convert to calendar dates
        start_date = spice.et2utc(et_start, "C", 0)
        end_date = spice.et2utc(et_end, "C", 0)

        print(f"  Interval {i + 1}:")
        print(f"    Start: {start_date} (ET: {et_start})")
        print(f"    End:   {end_date} (ET: {et_end})")

        # Calculate duration in days
        duration_days = (et_end - et_start) / 86400.0
        print(f"    Duration: {duration_days:.2f} days")

# Clean up
spice.kclear()

print("\nFinished exploring the kernel.")