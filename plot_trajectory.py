#!/usr/bin/env python3
"""
Create plots of the trajectory data

Usage:
  python plot_trajectory.py [--start-date YYYYMMDD] [--end-date YYYYMMDD]

Examples:
  python plot_trajectory.py --start-date 20250901 --end-date 20260228
  python plot_trajectory.py  # Uses all data from trajectory_data.json
"""
import json
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import argparse
from matplotlib.lines import Line2D  # For custom legend entries

# Parse command-line arguments
parser = argparse.ArgumentParser(
    description='Plot spacecraft trajectory data',
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""
Examples:
  %(prog)s --start-date 20250901 --end-date 20260228
  %(prog)s  # Uses all data from trajectory_data.json
    """
)
parser.add_argument('--start-date', type=str, default='20250101',
                    help='Start date in YYYYMMDD format (default: 20250101)')
parser.add_argument('--end-date', type=str, default='20500101',
                    help='End date in YYYYMMDD format (default: 20500101)')
# Load the trajectory data
parser.add_argument('--input-file', type=str, default='trajectory_data.json',
                    help='Path to trajectory data JSON file (default: trajectory_data.json)')
parser.add_argument('--name', type=str, default='Spacecraft',
                    help='Name of the spacecraft (default: Spacecraft)')

args = parser.parse_args()

# Parse dates
try:
    filter_start = datetime.strptime(args.start_date, '%Y%m%d')
    filter_end = datetime.strptime(args.end_date, '%Y%m%d')
except ValueError as e:
    print(f"Error: Invalid date format. Please use YYYYMMDD format.")
    print(f"Details: {e}")
    exit(1)

# Load the trajectory data
with open(args.input_file, 'r') as f:
    all_data = json.load(f)

print(f"Loaded {len(all_data)} data points from {args.input_file}")
print(f"Data time range: {all_data[0]['utc']} to {all_data[-1]['utc']}")

# Filter data based on date range
data = []
for point in all_data:
    # Parse UTC timestamp (format: "2025 NOV 12 00:00:00")
    try:
        point_date = datetime.strptime(point['utc'], '%Y %b %d %H:%M:%S')
        if filter_start <= point_date <= filter_end:
            data.append(point)
    except:
        # If parsing fails, include the point
        print(f"Warning: Could not parse date '{point['utc']}'. Including point by default.")
        data.append(point)

if len(data) == 0:
    print(f"\nError: No data points found in the specified date range.")
    print(f"  Requested: {args.start_date} to {args.end_date}")
    exit(1)

print(f"\nFiltered to {len(data)} data points")
print(f"Filtered time range: {data[0]['utc']} to {data[-1]['utc']}")

# Convert to AU
km_to_au = 1.0 / 149597870.7

# Extract arrays
sc_x = np.array([p['sc_x'] for p in data]) * km_to_au
sc_y = np.array([p['sc_y'] for p in data]) * km_to_au
sc_z = np.array([p['sc_z'] for p in data]) * km_to_au
earth_x = np.array([p['earth_x'] for p in data]) * km_to_au
earth_y = np.array([p['earth_y'] for p in data]) * km_to_au
earth_z = np.array([p['earth_z'] for p in data]) * km_to_au

sun_plot_size = 600
sun_legend_size = 12
legend_label_spacing = 1.11

fig = plt.figure(figsize=(18, 12))

# get dates as 1st Jan 225
first_date_str = datetime.strptime(data[0]['utc'], '%Y %b %d %H:%M:%S').strftime("%d %b %Y")
last_date_str = datetime.strptime(data[-1]['utc'], '%Y %b %d %H:%M:%S').strftime("%d %b %Y")

# Main XY plane view
ax1 = plt.subplot(2, 2, 1)
ax1.scatter(0, 0, s=sun_plot_size, c='orange', marker='o', zorder=5,
            edgecolors='darkorange', linewidths=3)
ax1.plot(earth_x, earth_y, 'b--', linewidth=1.5, alpha=0.4, label='Earth orbit')
ax1.plot(sc_x, sc_y, 'k-', linewidth=2.5, label=f'{args.name} trajectory', zorder=3)
ax1.scatter(earth_x[0], earth_y[0], s=120, c='blue', marker='o',
            edgecolors='darkblue', linewidths=2, label='Earth (start)', zorder=4)
ax1.scatter(earth_x[-1], earth_y[-1], s=120, c='cyan', marker='o',
            edgecolors='darkblue', linewidths=2, label='Earth (end)', zorder=4)
ax1.scatter(sc_x[0], sc_y[0], s=100, c='green', marker='D',
            edgecolors='darkgreen', linewidths=2, label=f'{args.name} start', zorder=6)
ax1.scatter(sc_x[-1], sc_y[-1], s=100, c='red', marker='D',
            edgecolors='darkred', linewidths=2, label=f'{args.name} end', zorder=6)
# Add sun to legend with custom size
sun_legend1 = Line2D([0], [0], marker='o', color='w', markerfacecolor='orange', markersize=sun_legend_size,
                     markeredgecolor='darkorange', markeredgewidth=1, label='Sun')
ax1.legend(handles=ax1.get_legend_handles_labels()[0] + [sun_legend1], loc='best', fontsize=9, labelspacing=legend_label_spacing)
ax1.set_xlabel('X (AU)', fontsize=11, fontweight='bold')
ax1.set_ylabel('Y (AU)', fontsize=11, fontweight='bold')
ax1.set_title('XY Plane View (Heliocentric)', fontsize=13, fontweight='bold')
ax1.grid(True, alpha=0.3, linestyle='--')
ax1.axis('equal')

# XZ plane view
ax2 = plt.subplot(2, 2, 2)
ax2.scatter(0, 0, s=sun_plot_size, c='orange', marker='o', zorder=5,
            edgecolors='darkorange', linewidths=3)
ax2.plot(earth_x, earth_z, 'b--', linewidth=1.5, alpha=0.4, label='Earth orbit')
ax2.plot(sc_x, sc_z, 'k-', linewidth=2.5, label=f'{args.name} trajectory', zorder=3)
ax2.scatter(sc_x[0], sc_z[0], s=100, c='green', marker='D',
            edgecolors='darkgreen', linewidths=2, label='Start', zorder=6)
ax2.scatter(sc_x[-1], sc_z[-1], s=100, c='red', marker='D',
            edgecolors='darkred', linewidths=2, label='End', zorder=6)
# Add sun to legend with custom size
sun_legend2 = Line2D([0], [0], marker='o', color='w', markerfacecolor='orange', markersize=sun_legend_size,
                     markeredgecolor='darkorange', markeredgewidth=1, label='Sun')
ax2.legend(handles=ax2.get_legend_handles_labels()[0] + [sun_legend2], loc='lower right', fontsize=9, labelspacing=legend_label_spacing)
ax2.set_xlabel('X (AU)', fontsize=11, fontweight='bold')
ax2.set_ylabel('Z (AU)', fontsize=11, fontweight='bold')
ax2.set_title('XZ Plane View (Heliocentric)', fontsize=13, fontweight='bold')
ax2.grid(True, alpha=0.3, linestyle='--')
ax2.axis('equal')

# YZ plane view
ax3 = plt.subplot(2, 2, 3)
ax3.scatter(0, 0, s=sun_plot_size, c='orange', marker='o', zorder=5,
            edgecolors='darkorange', linewidths=3)
ax3.plot(earth_y, earth_z, 'b--', linewidth=1.5, alpha=0.4, label='Earth orbit')
ax3.plot(sc_y, sc_z, 'k-', linewidth=2.5, label=f'{args.name} trajectory', zorder=3)
ax3.scatter(sc_y[0], sc_z[0], s=100, c='green', marker='D',
            edgecolors='darkgreen', linewidths=2, label='Start', zorder=6)
ax3.scatter(sc_y[-1], sc_z[-1], s=100, c='red', marker='D',
            edgecolors='darkred', linewidths=2, label='End', zorder=6)
# Add sun to legend with custom size
sun_legend3 = Line2D([0], [0], marker='o', color='w', markerfacecolor='orange', markersize=sun_legend_size,
                     markeredgecolor='darkorange', markeredgewidth=1, label='Sun')
ax3.legend(handles=ax3.get_legend_handles_labels()[0] + [sun_legend3], loc='best', fontsize=9, labelspacing=legend_label_spacing)
ax3.set_xlabel('Y (AU)', fontsize=11, fontweight='bold')
ax3.set_ylabel('Z (AU)', fontsize=11, fontweight='bold')
ax3.set_title('YZ Plane View (Heliocentric)', fontsize=13, fontweight='bold')
ax3.grid(True, alpha=0.3, linestyle='--')
ax3.axis('equal')

# Distance vs time plot
ax4 = plt.subplot(2, 2, 4)
days = np.arange(len(data))
sc_dist = np.sqrt(sc_x**2 + sc_y**2 + sc_z**2)
earth_dist = np.sqrt(earth_x**2 + earth_y**2 + earth_z**2)
ax4.plot(days, sc_dist, 'k-', linewidth=2, label=f'{args.name} distance from Sun')
ax4.plot(days, earth_dist, 'b--', linewidth=1.5, alpha=0.7, label='Earth distance from Sun')
ax4.set_xlabel('Days from Start', fontsize=11, fontweight='bold')
ax4.set_ylabel('Distance (AU)', fontsize=11, fontweight='bold')
ax4.set_title('Distance from Sun vs Time', fontsize=13, fontweight='bold')
ax4.grid(True, alpha=0.3, linestyle='--')
ax4.legend(loc='best', fontsize=9)

plt.suptitle(f'{args.name} Trajectory \n{first_date_str} to {last_date_str}',
             fontsize=16, fontweight='bold', y=0.995)
plt.tight_layout()

output_file = 'trajectory_details.png'
plt.savefig(output_file, dpi=300, bbox_inches='tight')
print(f"\nCreated {output_file}")

fig2, ax = plt.subplots(1, 1, figsize=(14, 14))

# Sun (orange circle)
ax.scatter(0, 0, s=1000, c='orange', marker='o', zorder=5,
           edgecolors='darkorange', linewidths=4)

# Earth (smaller blue circle at final position)
ax.scatter(earth_x[-1], earth_y[-1], s=300, c='blue', marker='o',
           label='Earth', zorder=4, edgecolors='darkblue', linewidths=3)

# Plot Earth trajectory and position
ax.plot(earth_x, earth_y, 'b--', linewidth=1, alpha=0.3, label='Earth orbit')
ax.scatter(earth_x[0], earth_y[0], s=100, c='blue', marker='o', edgecolors='darkblue', linewidths=2, zorder=4)
ax.scatter(earth_x[-1], earth_y[-1], s=100, c='lightblue', marker='o', edgecolors='darkblue', linewidths=2, zorder=4)

# Spacecraft trajectory as black arc
ax.plot(sc_x, sc_y, 'k-', linewidth=2, label=f'{args.name} trajectory', zorder=3)

# Mark start and end
ax.scatter(sc_x[0], sc_y[0], s=150, c='green', marker='s',
           edgecolors='darkgreen', linewidths=2, label=f'Start ({first_date_str})', zorder=6)
ax.scatter(sc_x[-1], sc_y[-1], s=150, c='red', marker='s',
           edgecolors='darkred', linewidths=2, label=f'End ({last_date_str})', zorder=6)

# Add sun to legend with smaller size
sun_legend_large = Line2D([0], [0], marker='o', color='w', markerfacecolor='orange', markersize=sun_legend_size,
                          markeredgecolor='darkorange', markeredgewidth=1.5, label='Sun')
ax.legend(handles=ax.get_legend_handles_labels()[0] + [sun_legend_large], loc='best', fontsize=12, labelspacing=legend_label_spacing)

# Formatting
ax.set_xlabel('X (AU)', fontsize=14, fontweight='bold')
ax.set_ylabel('Y (AU)', fontsize=14, fontweight='bold')
ax.set_title(f'{args.name}  Trajectory\n{first_date_str} to {last_date_str}',
             fontsize=16, fontweight='bold')
ax.grid(True, alpha=0.3, linestyle='--', linewidth=1)
ax.axis('equal')

# Add annotations
ax.annotate('', xy=(0.5, 0), xytext=(0, 0),
            arrowprops=dict(arrowstyle='->', lw=1.5, color='gray', alpha=0.5))
ax.text(0.25, -0.05, '0.5 AU', fontsize=10, color='gray', ha='center')

plt.tight_layout()
output_file2 = 'trajectory_simple.png'
plt.savefig(output_file2, dpi=300, bbox_inches='tight')
print(f"Created {output_file2}")

plt.close('all')
