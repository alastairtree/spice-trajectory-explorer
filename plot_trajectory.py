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


def extract_trajectory_data(input_file, start_date_str, end_date_str):
    """
    Extract and filter trajectory data from JSON file.

    Args:
        input_file (str): Path to trajectory data JSON file
        start_date_str (str): Start date in YYYYMMDD format
        end_date_str (str): End date in YYYYMMDD format

    Returns:
        tuple: (filtered_data, first_date_str, last_date_str)
    """
    # Parse dates
    try:
        filter_start = datetime.strptime(start_date_str, '%Y%m%d')
        filter_end = datetime.strptime(end_date_str, '%Y%m%d')
    except ValueError as e:
        print(f"Error: Invalid date format. Please use YYYYMMDD format.")
        print(f"Details: {e}")
        exit(1)

    # Load the trajectory data
    with open(input_file, 'r') as f:
        all_data = json.load(f)

    print(f"Loaded {len(all_data)} data points from {input_file}")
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
        print(f"  Requested: {start_date_str} to {end_date_str}")
        exit(1)

    print(f"\nFiltered to {len(data)} data points")
    print(f"Filtered time range: {data[0]['utc']} to {data[-1]['utc']}")

    # Get formatted date strings
    first_date_str = datetime.strptime(data[0]['utc'], '%Y %b %d %H:%M:%S').strftime("%d %b %Y")
    last_date_str = datetime.strptime(data[-1]['utc'], '%Y %b %d %H:%M:%S').strftime("%d %b %Y")

    return data, first_date_str, last_date_str


def plot_trajectory(data, spacecraft_name, first_date_str, last_date_str):
    """
    Create trajectory plots from filtered data.

    Args:
        data (list): List of trajectory data points
        spacecraft_name (str): Name of the spacecraft
        first_date_str (str): Formatted first date string
        last_date_str (str): Formatted last date string

    Returns:
        tuple: (output_file1, output_file2) - names of created plot files
    """
    # Convert to AU
    km_to_au = 1.0 / 149597870.7

    # Extract arrays
    sc_x = np.array([p['sc_x'] for p in data]) * km_to_au
    sc_y = np.array([p['sc_y'] for p in data]) * km_to_au
    sc_z = np.array([p['sc_z'] for p in data]) * km_to_au
    earth_x = np.array([p['earth_x'] for p in data]) * km_to_au
    earth_y = np.array([p['earth_y'] for p in data]) * km_to_au
    earth_z = np.array([p['earth_z'] for p in data]) * km_to_au

    # Plot styling constants
    sun_plot_size = 600
    sun_legend_size = 12
    legend_label_spacing = 1.11

    # Create detailed trajectory plot (4 subplots)
    fig = plt.figure(figsize=(18, 12))

    # Main XY plane view
    ax1 = plt.subplot(2, 2, 1)
    ax1.scatter(0, 0, s=sun_plot_size, c='orange', marker='o', zorder=5,
                edgecolors='darkorange', linewidths=3)
    ax1.plot(earth_x, earth_y, 'b-', linewidth=2, alpha=0.6, label='Earth orbit')
    ax1.plot(sc_x, sc_y, 'k-', linewidth=2.5, label=f'{spacecraft_name} trajectory', zorder=3)
    ax1.scatter(earth_x[0], earth_y[0], s=120, c='blue', marker='o',
                edgecolors='darkblue', linewidths=2, label='Earth (start)', zorder=4)
    ax1.scatter(earth_x[-1], earth_y[-1], s=120, c='cyan', marker='o',
                edgecolors='darkblue', linewidths=2, label='Earth (end)', zorder=4)
    ax1.scatter(sc_x[0], sc_y[0], s=100, c='green', marker='D',
                edgecolors='darkgreen', linewidths=2, label=f'{spacecraft_name} start', zorder=6)
    ax1.scatter(sc_x[-1], sc_y[-1], s=100, c='red', marker='D',
                edgecolors='darkred', linewidths=2, label=f'{spacecraft_name} end', zorder=6)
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
    ax2.plot(earth_x, earth_z, 'b-', linewidth=2, alpha=0.6, label='Earth orbit')
    ax2.plot(sc_x, sc_z, 'k-', linewidth=2.5, label=f'{spacecraft_name} trajectory', zorder=3)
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
    ax3.plot(earth_y, earth_z, 'b-', linewidth=2, alpha=0.6, label='Earth orbit')
    ax3.plot(sc_y, sc_z, 'k-', linewidth=2.5, label=f'{spacecraft_name} trajectory', zorder=3)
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
    ax4.plot(days, sc_dist, 'k-', linewidth=2, label=f'{spacecraft_name} distance from Sun')
    ax4.plot(days, earth_dist, 'b--', linewidth=1.5, alpha=0.7, label='Earth distance from Sun')
    ax4.set_xlabel('Days from Start', fontsize=11, fontweight='bold')
    ax4.set_ylabel('Distance (AU)', fontsize=11, fontweight='bold')
    ax4.set_title('Distance from Sun vs Time', fontsize=13, fontweight='bold')
    ax4.grid(True, alpha=0.3, linestyle='--')
    ax4.legend(loc='best', fontsize=9)

    plt.suptitle(f'{spacecraft_name} Trajectory \n{first_date_str} to {last_date_str}',
                 fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout()

    output_file1 = 'trajectory_details.png'
    plt.savefig(output_file1, dpi=300, bbox_inches='tight')
    print(f"\nCreated {output_file1}")

    # Create simple trajectory plot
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
    ax.plot(sc_x, sc_y, 'k-', linewidth=2, label=f'{spacecraft_name} trajectory', zorder=3)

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
    ax.set_title(f'{spacecraft_name}  Trajectory\n{first_date_str} to {last_date_str}',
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

    return output_file1, output_file2

def main():
    """Main function to parse arguments and run the trajectory plotting."""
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
                        help='Start date in YYYYMMDD format (default: 20251130)')
    parser.add_argument('--end-date', type=str, default='20251130',
                        help='End date in YYYYMMDD format (default: 20500101)')
    parser.add_argument('--input-file', type=str, default='trajectory_data.json',
                        help='Path to trajectory data JSON file (default: trajectory_data.json)')
    parser.add_argument('--name', type=str, default='Spacecraft',
                        help='Name of the spacecraft (default: Spacecraft)')
    parser.add_argument('--interactive', action='store_true',
                        help='Create interactive Plotly plots instead of static matplotlib plots')

    args = parser.parse_args()

    # Extract trajectory data
    data, first_date_str, last_date_str = extract_trajectory_data(
        args.input_file, args.start_date, args.end_date
    )

    if args.interactive:
        # Create interactive plots
        plot_trajectory_interactive(data, args.name, first_date_str, last_date_str)
    else:
        # Create static plots
        plot_trajectory(data, args.name, first_date_str, last_date_str)


import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import datetime, timedelta
import json
import numpy as np
import matplotlib.pyplot as plt
import argparse
from matplotlib.lines import Line2D  # For custom legend entries



def plot_trajectory_interactive(data, spacecraft_name, first_date_str, last_date_str):
    """
    Create interactive Plotly trajectory plots with dual time sliders for start/end selection.
    """
    # Convert to AU
    km_to_au = 1.0 / 149597870.7

    # Extract arrays
    sc_x = np.array([p['sc_x'] * km_to_au for p in data])
    sc_y = np.array([p['sc_y'] * km_to_au for p in data])
    sc_z = np.array([p['sc_z'] * km_to_au for p in data])
    earth_x = np.array([p['earth_x'] * km_to_au for p in data])
    earth_y = np.array([p['earth_y'] * km_to_au for p in data])
    earth_z = np.array([p['earth_z'] * km_to_au for p in data])

    # Parse dates
    dates = []
    for point in data:
        try:
            dates.append(datetime.strptime(point['utc'], '%Y %b %d %H:%M:%S'))
        except:
            dates.append(datetime.now())

    # Calculate distances
    sc_distances = np.sqrt(sc_x**2 + sc_y**2 + sc_z**2)
    earth_distances = np.sqrt(earth_x**2 + earth_y**2 + earth_z**2)
    days = np.arange(len(data))

    # Calculate geocentric coordinates for L1 view
    sc_geo_x = sc_x - earth_x
    sc_geo_y = sc_y - earth_y
    sc_geo_z = sc_z - earth_z

    # Calculate L1 position (approximately 1.5 million km from Earth towards Sun = ~0.01 AU)
    l1_distance_au = 0.01  # L1 is about 1.5 million km from Earth

    # Create subplots for heliocentric view
    fig = make_subplots(
        rows=2, cols=2,
        specs=[[{"type": "scatter"}, {"type": "scatter"}],
               [{"type": "scatter"}, {"type": "scatter"}]],
        subplot_titles=("XY Plane View", "XZ Plane View", "YZ Plane View", "Sun Distance vs Time"),
        horizontal_spacing=0.1, vertical_spacing=0.15
    )

    # Add all traces in order for heliocentric view

    # XY Plot (subplot 1,1) - Traces 0-8
    fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', marker=dict(size=20, color='orange', symbol='circle', line=dict(width=2, color='darkorange')), name='Sun', hovertemplate='Sun<extra></extra>'), row=1, col=1)
    fig.add_trace(go.Scatter(x=earth_x, y=earth_y, mode='lines', line=dict(color='lightgrey', width=1, dash='dash'), opacity=0.5, name='Earth orbit (full)', hoverinfo='skip'), row=1, col=1)
    fig.add_trace(go.Scatter(x=sc_x, y=sc_y, mode='lines', line=dict(color='lightgrey', width=2), opacity=0.5, name=f'{spacecraft_name} trajectory (full)', hoverinfo='skip'), row=1, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines', line=dict(color='blue', width=2), name='Earth orbit (selected)'), row=1, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color='black', width=3), marker=dict(size=4, color='black'), name=f'{spacecraft_name} trajectory (selected)'), row=1, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='green', symbol='circle', line=dict(width=2, color='darkgreen')), name='Start position'), row=1, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='red', symbol='circle', line=dict(width=2, color='darkred')), name='End position'), row=1, col=1)
    # Add L1 markers for XY view - calculate L1 position for each Earth position
    l1_x = earth_x + l1_distance_au * (0 - earth_x) / np.sqrt(earth_x**2 + earth_y**2)  # Towards Sun
    l1_y = earth_y + l1_distance_au * (0 - earth_y) / np.sqrt(earth_x**2 + earth_y**2)
    fig.add_trace(go.Scatter(x=l1_x, y=l1_y, mode='markers', marker=dict(size=8, color='purple', symbol='x'), opacity=0.3, name='L1 Points (full)', hoverinfo='skip'), row=1, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=10, color='purple', symbol='x', line=dict(width=2, color='indigo')), name='L1 Points (selected)'), row=1, col=1)


    # XZ Plot (subplot 1,2) - Traces 9-17
    fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', marker=dict(size=20, color='orange', symbol='circle', line=dict(width=2, color='darkorange')), showlegend=False, hovertemplate='Sun<extra></extra>'), row=1, col=2)
    fig.add_trace(go.Scatter(x=earth_x, y=earth_z, mode='lines', line=dict(color='lightgrey', width=1, dash='dash'), opacity=0.5, showlegend=False, hoverinfo='skip'), row=1, col=2)
    fig.add_trace(go.Scatter(x=sc_x, y=sc_z, mode='lines', line=dict(color='lightgrey', width=2), opacity=0.5, showlegend=False, hoverinfo='skip'), row=1, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines', line=dict(color='blue', width=2), showlegend=False), row=1, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color='black', width=3), marker=dict(size=4, color='black'), showlegend=False), row=1, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='green', symbol='circle', line=dict(width=2, color='darkgreen')), showlegend=False), row=1, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='red', symbol='circle', line=dict(width=2, color='darkred')), showlegend=False), row=1, col=2)
    # L1 markers for XZ view
    l1_z = earth_z  # L1 stays in Earth's orbital plane
    fig.add_trace(go.Scatter(x=l1_x, y=l1_z, mode='markers', marker=dict(size=8, color='purple', symbol='x'), opacity=0.3, showlegend=False, hoverinfo='skip'), row=1, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=10, color='purple', symbol='x'), showlegend=False), row=1, col=2)
    fig.update_xaxes(range=[-1, 1], row=1, col=1)
    # YZ Plot (subplot 2,1) - Traces 18-26
    fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', marker=dict(size=20, color='orange', symbol='circle', line=dict(width=2, color='darkorange')), showlegend=False, hovertemplate='Sun<extra></extra>'), row=2, col=1)
    fig.add_trace(go.Scatter(x=earth_y, y=earth_z, mode='lines', line=dict(color='lightgrey', width=1, dash='dash'), opacity=0.5, showlegend=False, hoverinfo='skip'), row=2, col=1)
    fig.add_trace(go.Scatter(x=sc_y, y=sc_z, mode='lines', line=dict(color='lightgrey', width=2), opacity=0.5, showlegend=False, hoverinfo='skip'), row=2, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines', line=dict(color='blue', width=2), showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color='black', width=3), marker=dict(size=4, color='black'), showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='green', symbol='circle', line=dict(width=2, color='darkgreen')), showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=12, color='red', symbol='circle', line=dict(width=2, color='darkred')), showlegend=False), row=2, col=1)
    # L1 markers for YZ view
    fig.add_trace(go.Scatter(x=l1_y, y=l1_z, mode='markers', marker=dict(size=8, color='purple', symbol='x'), opacity=0.3, showlegend=False, hoverinfo='skip'), row=2, col=1)
    fig.add_trace(go.Scatter(x=[], y=[], mode='markers', marker=dict(size=10, color='purple', symbol='x'), showlegend=False), row=2, col=1)

    # Distance Plot (subplot 2,2) - Traces 27-28
    fig.add_trace(go.Scatter(x=days, y=sc_distances, mode='lines', line=dict(color='lightgrey', width=2), opacity=0.5, name=f'{spacecraft_name} distance (full)', hoverinfo='skip'), row=2, col=2)
    fig.add_trace(go.Scatter(x=days, y=earth_distances, mode='lines', line=dict(color='lightgrey', width=1, dash='dash'), opacity=0.3, name='Earth distance (full)', hoverinfo='skip'), row=2, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines+markers', line=dict(color='black', width=3), marker=dict(size=4, color='black'), name=f'{spacecraft_name} distance (selected)'), row=2, col=2)
    fig.add_trace(go.Scatter(x=[], y=[], mode='lines', line=dict(color='blue', width=2, dash='dash'), name='Earth distance (selected)'), row=2, col=2)

    # Calculate fixed ranges
    xy_range = max(np.max(np.abs(sc_x)), np.max(np.abs(sc_y)), np.max(np.abs(earth_x)), np.max(np.abs(earth_y))) * 1.1
    xz_range = max(np.max(np.abs(sc_x)), np.max(np.abs(sc_z)), np.max(np.abs(earth_x)), np.max(np.abs(earth_z))) * 1.1
    yz_range = max(np.max(np.abs(sc_y)), np.max(np.abs(sc_z)), np.max(np.abs(earth_y)), np.max(np.abs(earth_z))) * 1.1

    # Calculate geocentric ranges
    geo_xy_range = max(np.max(np.abs(sc_geo_x)), np.max(np.abs(sc_geo_y))) * 1.2
    geo_xz_range = max(np.max(np.abs(sc_geo_x)), np.max(np.abs(sc_geo_z))) * 1.2
    geo_yz_range = max(np.max(np.abs(sc_geo_y)), np.max(np.abs(sc_geo_z))) * 1.2

    # Update layout
    fig.update_layout(
        title=f'{spacecraft_name} Interactive Trajectory<br>{first_date_str} to {last_date_str}',
        showlegend=True,
        height=1200
    )

    # Update axes with fixed ranges and labels
    fig.update_xaxes(range=[-1.2, 1.2], title_text="X (AU)", scaleanchor="y", scaleratio=1, row=1, col=1)
    fig.update_yaxes(range=[-1.2, 1.2], title_text="Y (AU)", row=1, col=1)
    fig.update_xaxes(range=[-1.2, 1.2], title_text="X (AU)", scaleanchor="y2", scaleratio=1, row=1, col=2)
    fig.update_yaxes(range=[-1.2, 1.2], title_text="Z (AU)", row=1, col=2)
    fig.update_xaxes(range=[-1.2, 1.2], title_text="Y (AU)", scaleanchor="y3", scaleratio=1, row=2, col=1)
    fig.update_yaxes(range=[-1.2, 1.2], title_text="Z (AU)", row=2, col=1)
    fig.update_xaxes(title_text="Days from Start", row=2, col=2)
    fig.update_yaxes(title_text="Distance (AU)", row=2, col=2)

    # Create HTML with corrected JavaScript
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>SPICE Trajectory Explorer</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <link rel="stylesheet" href="https://code.jquery.com/ui/1.12.1/themes/ui-lightness/jquery-ui.css">
        <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
        <script src="https://code.jquery.com/ui/1.12.1/jquery-ui.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; background: #f0f0f0; }}
            .header {{ background: #2c3e50; color: white; padding: 20px; text-align: center; }}
            .header h1 {{ margin: 0; font-size: 28px; }}
            .header p {{ margin: 5px 0 0 0; opacity: 0.9; }}

            .tab-container {{ background: white; }}
            .tab-buttons {{ display: flex; background: #34495e; }}
            .tab-button {{
                flex: 1; padding: 15px 20px; color: white; background: #34495e;
                border: none; cursor: pointer; font-size: 16px; font-weight: bold;
                transition: background-color 0.3s;
            }}
            .tab-button:hover {{ background: #4a6741; }}
            .tab-button.active {{ background: #27ae60; }}

            .tab-content {{ display: none; padding: 20px; }}
            .tab-content.active {{ display: block; }}

            .slider-container {{
                margin: 20px 0;
                padding: 20px;
                background: #ecf0f1;
                border-radius: 8px;
                border-left: 4px solid #27ae60;
            }}

            .range-slider-container {{
                margin: 20px 0;
                padding: 10px 0;
            }}

            .range-slider {{
                width: 100%;
                height: 20px;
                position: relative;
                background: #ddd;
                border-radius: 10px;
                margin: 20px 0;
            }}

            .range-slider .ui-slider-range {{
                background: #27ae60;
                border-radius: 10px;
                height: 100%;
            }}

            .range-slider .ui-slider-handle {{
                width: 24px;
                height: 24px;
                background: #27ae60;
                border: 2px solid #fff;
                border-radius: 50%;
                cursor: pointer;
                top: -2px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.3);
            }}

            .range-slider .ui-slider-handle:focus {{
                outline: none;
                box-shadow: 0 0 0 3px rgba(39, 174, 96, 0.3);
            }}

            .date-display-row {{
                display: flex;
                justify-content: space-between;
                margin: 10px 0;
                font-weight: bold;
            }}

            .date-display {{
                font-family: 'Courier New', monospace;
                background: white; padding: 8px 12px; border-radius: 4px;
                border: 1px solid #bdc3c7; color: #2c3e50;
            }}

            #info, #l1-info, #3d-info {{
                font-weight: bold; color: #27ae60; margin-top: 15px;
                padding: 10px; background: white; border-radius: 4px;
                border: 1px solid #27ae60;
            }}

            .l1-description {{
                background: linear-gradient(135deg, #667eea, #764ba2);
                color: white;
                padding: 20px;
                border-radius: 8px;
                margin: 20px 0;
            }}

            .l1-description h3 {{ margin: 0 0 10px 0; }}
            .l1-description p {{ margin: 5px 0; opacity: 0.9; }}

            .l1-info-box {{
                background: linear-gradient(135deg, #8e44ad, #3498db);
                color: white;
                padding: 15px;
                border-radius: 8px;
                margin: 15px 0;
                font-size: 14px;
            }}

            .3d-description {{
                background: linear-gradient(135deg, #e74c3c, #f39c12);
                color: white;
                padding: 20px;
                border-radius: 8px;
                margin: 20px 0;
            }}

            .3d-description h3 {{ margin: 0 0 10px 0; }}
            .3d-description p {{ margin: 5px 0; opacity: 0.9; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>SPICE Trajectory Explorer</h1>
            <p>Interactive visualization of spacecraft trajectories using NASA SPICE data</p>
        </div>

        <div class="tab-container">
            <div class="tab-buttons">
                <button class="tab-button active" onclick="showTab('deep-space')">Heliocentric View</button>
                <button class="tab-button" onclick="showTab('l1-missions')">Geocentric View</button>
                <button class="tab-button" onclick="showTab('3d-view')">3D Interactive (Heliocentric View)</button>
            </div>

            <div id="deep-space" class="tab-content active">
                <div class="l1-info-box">
                    <strong>🟣 Purple X markers</strong> show the approximate L1 Lagrange point positions (~1.5 million km sunward from Earth).
                    L1 is a gravitationally stable point where spacecraft can "hover" between Earth and Sun with minimal fuel requirements.
                </div>

                <!-- Add orbital plane view guide -->
                <div style="background: linear-gradient(135deg, #3498db, #2c3e50); color: white; padding: 15px; border-radius: 8px; margin: 15px 0; font-size: 14px;">
                    <strong>🛰️ Orbital Plane Views Guide:</strong><br>
                    <strong>• XY View:</strong> Top-down view of the solar system (ecliptic plane) - shows orbital shapes and relative positions<br>
                    <strong>• XZ View:</strong> Side view showing spacecraft motion above/below the ecliptic plane - reveals out-of-plane maneuvers<br>
                    <strong>• YZ View:</strong> Edge-on view of orbital motion - useful for seeing inclination changes and polar orbits<br>
                    <strong>• Distance Plot:</strong> Shows how far the spacecraft is from the Sun over time - reveals orbital periods and closest approaches
                </div>

                <div class="slider-container">
                    <h4 style="margin: 0 0 10px 0; color: #2c3e50;">📅 Time Range Selection</h4>
                    <div class="range-slider-container">
                        <div id="range-slider" class="range-slider"></div>
                        <div class="date-display-row">
                            <div>
                                <strong>Start:</strong> <span class="date-display" id="start-date"></span>
                            </div>
                            <div>
                                <strong>End:</strong> <span class="date-display" id="end-date"></span>
                            </div>
                        </div>
                    </div>
                    <div id="info"></div>
                </div>
                <div id="plotly-div" style="width:100%;height:900px;"></div>
            </div>

            <div id="l1-missions" class="tab-content">
                <div class="l1-description">
                    <h3>🛰️ {spacecraft_name} - L1 Mission Geocentric View</h3>
                    <p>This view shows the spacecraft position relative to Earth in a geocentric coordinate system.</p>
                    <p>For L1 missions, this perspective reveals the small orbital motions around the Lagrange point.</p>
                </div>

                <div class="slider-container">
                    <h4 style="margin: 0 0 10px 0; color: #2c3e50;">📅 Time Range Selection</h4>
                    <div class="range-slider-container">
                        <div id="l1-range-slider" class="range-slider"></div>
                        <div class="date-display-row">
                            <div>
                                <strong>Start:</strong> <span class="date-display" id="l1-start-date"></span>
                            </div>
                            <div>
                                <strong>End:</strong> <span class="date-display" id="l1-end-date"></span>
                            </div>
                        </div>
                    </div>
                    <div id="l1-info"></div>
                </div>
                <div id="l1-plotly-div" style="width:100%;height:900px;"></div>
            </div>

            <div id="3d-view" class="tab-content">
                <div class="3d-description">
                    <h3>🌌 {spacecraft_name} - 3D Interactive View</h3>
                    <p>Explore the full 3D trajectory in space. Use mouse controls to rotate, zoom, and pan the view.</p>
                    <p><strong>Mouse Controls:</strong> Left-click + drag to rotate • Scroll wheel to zoom • Right-click + drag to pan</p>
                </div>

                <div class="slider-container">
                    <h4 style="margin: 0 0 10px 0; color: #2c3e50;">📅 Time Range Selection</h4>
                    <div class="range-slider-container">
                        <div id="3d-range-slider" class="range-slider"></div>
                        <div class="date-display-row">
                            <div>
                                <strong>Start:</strong> <span class="date-display" id="3d-start-date"></span>
                            </div>
                            <div>
                                <strong>End:</strong> <span class="date-display" id="3d-end-date"></span>
                            </div>
                        </div>
                    </div>
                    <div id="3d-info"></div>
                </div>
                <div id="3d-plotly-div" style="width:100%;height:900px;"></div>
            </div>
        </div>

        <script>
            function showTab(tabName) {{
                const tabs = document.querySelectorAll('.tab-content');
                tabs.forEach(tab => tab.classList.remove('active'));

                const buttons = document.querySelectorAll('.tab-button');
                buttons.forEach(button => button.classList.remove('active'));

                document.getElementById(tabName).classList.add('active');
                event.target.classList.add('active');

                if (tabName === 'l1-missions' && !window.l1Initialized) {{
                    initializeL1Plot();
                    window.l1Initialized = true;
                }}
                if (tabName === '3d-view' && !window.threeDInitialized) {{
                    initialize3DPlot();
                    window.threeDInitialized = true;
                }}
            }}

            // Data
            const data = {{
                sc_x: {sc_x.tolist()}, sc_y: {sc_y.tolist()}, sc_z: {sc_z.tolist()},
                earth_x: {earth_x.tolist()}, earth_y: {earth_y.tolist()}, earth_z: {earth_z.tolist()},
                sc_distances: {sc_distances.tolist()}, earth_distances: {earth_distances.tolist()},
                dates: {[d.strftime('%Y-%m-%d') for d in dates]},
                n_points: {len(data)},
                sc_geo_x: {sc_geo_x.tolist()}, sc_geo_y: {sc_geo_y.tolist()}, sc_geo_z: {sc_geo_z.tolist()},
                l1_x: {l1_x.tolist()}, l1_y: {l1_y.tolist()}, l1_z: {l1_z.tolist()}
            }};

            let start_idx = 0, end_idx = data.n_points - 1;
            let l1_start_idx = 0, l1_end_idx = data.n_points - 1;
            let threeDstart_idx = 0, threeDend_idx = data.n_points - 1;

            const plotlyData = {fig.to_json()};

            window.onload = function() {{
                Plotly.newPlot('plotly-div', plotlyData.data, plotlyData.layout);

                // Initialize range sliders
                $("#range-slider").slider({{
                    range: true,
                    min: 0,
                    max: data.n_points - 1,
                    values: [0, data.n_points - 1],
                    slide: function(event, ui) {{
                        start_idx = ui.values[0];
                        end_idx = ui.values[1];
                        document.getElementById('start-date').textContent = data.dates[start_idx];
                        document.getElementById('end-date').textContent = data.dates[end_idx];
                        updateTrajectory();
                    }}
                }});

                $("#l1-range-slider").slider({{
                    range: true,
                    min: 0,
                    max: data.n_points - 1,
                    values: [0, data.n_points - 1],
                    slide: function(event, ui) {{
                        l1_start_idx = ui.values[0];
                        l1_end_idx = ui.values[1];
                        document.getElementById('l1-start-date').textContent = data.dates[l1_start_idx];
                        document.getElementById('l1-end-date').textContent = data.dates[l1_end_idx];
                        if (window.l1Initialized) {{
                            updateL1Trajectory();
                        }}
                    }}
                }});

                $("#3d-range-slider").slider({{
                    range: true,
                    min: 0,
                    max: data.n_points - 1,
                    values: [0, data.n_points - 1],
                    slide: function(event, ui) {{
                        threeDstart_idx = ui.values[0];
                        threeDend_idx = ui.values[1];
                        document.getElementById('3d-start-date').textContent = data.dates[threeDstart_idx];
                        document.getElementById('3d-end-date').textContent = data.dates[threeDend_idx];
                        if (window.threeDInitialized) {{
                            update3DTrajectory();
                        }}
                    }}
                }});

                document.getElementById('start-date').textContent = data.dates[0];
                document.getElementById('end-date').textContent = data.dates[data.n_points-1];
                document.getElementById('l1-start-date').textContent = data.dates[0];
                document.getElementById('l1-end-date').textContent = data.dates[data.n_points-1];
                document.getElementById('3d-start-date').textContent = data.dates[0];
                document.getElementById('3d-end-date').textContent = data.dates[data.n_points-1];
                updateTrajectory();
            }};

            function updateTrajectory() {{
                const start = Math.min(start_idx, end_idx);
                const end = Math.max(start_idx, end_idx);

                const selected = {{
                    sc_x: data.sc_x.slice(start, end + 1),
                    sc_y: data.sc_y.slice(start, end + 1),
                    sc_z: data.sc_z.slice(start, end + 1),
                    earth_x: data.earth_x.slice(start, end + 1),
                    earth_y: data.earth_y.slice(start, end + 1),
                    earth_z: data.earth_z.slice(start, end + 1),
                    sc_distances: data.sc_distances.slice(start, end + 1),
                    earth_distances: data.earth_distances.slice(start, end + 1),
                    days: Array.from({{length: end - start + 1}}, (_, i) => start + i),
                    l1_x: data.l1_x.slice(start, end + 1),
                    l1_y: data.l1_y.slice(start, end + 1),
                    l1_z: data.l1_z.slice(start, end + 1)
                }};

                // Update traces - now including L1 markers
                // XY: 3,4,5,6,8  XZ: 12,13,14,15,17  YZ: 21,22,23,24,26  Distance: 29,30
                const updates = {{
                    x: [
                        selected.earth_x, selected.sc_x, [data.sc_x[start]], [data.sc_x[end]], selected.l1_x,  // XY
                        selected.earth_x, selected.sc_x, [data.sc_x[start]], [data.sc_x[end]], selected.l1_x,  // XZ
                        selected.earth_y, selected.sc_y, [data.sc_y[start]], [data.sc_y[end]], selected.l1_y,  // YZ
                        selected.days, selected.days  // Distance
                    ],
                    y: [
                        selected.earth_y, selected.sc_y, [data.sc_y[start]], [data.sc_y[end]], selected.l1_y,  // XY
                        selected.earth_z, selected.sc_z, [data.sc_z[start]], [data.sc_z[end]], selected.l1_z,  // XZ
                        selected.earth_z, selected.sc_z, [data.sc_z[start]], [data.sc_z[end]], selected.l1_z,  // YZ
                        selected.sc_distances, selected.earth_distances  // Distance
                    ]
                }};

                const trace_indices = [3,4,5,6,8, 12,13,14,15,17, 21,22,23,24,26, 29,30];
                Plotly.restyle('plotly-div', updates, trace_indices);

                document.getElementById('info').innerHTML =
                    `📊 Selected: ${{data.dates[start]}} to ${{data.dates[end]}} (${{end-start+1}} points) | 🚀 Mission: {spacecraft_name} | 🟣 L1 points shown`;
            }}

            function initializeL1Plot() {{
                const l1Layout = {{
                    title: '{spacecraft_name} L1 Mission - Geocentric View<br>{first_date_str} to {last_date_str}',
                    showlegend: true,
                    height: 900,
                    annotations: [
                        {{text: 'XY View (Earth-Centered)', x: 0.225, y: 0.95, xref: 'paper', yref: 'paper', showarrow: false}},
                        {{text: 'XZ View (Earth-Centered)', x: 0.775, y: 0.95, xref: 'paper', yref: 'paper', showarrow: false}},
                        {{text: 'YZ View (Earth-Centered)', x: 0.225, y: 0.45, xref: 'paper', yref: 'paper', showarrow: false}},
                        {{text: 'Distance from Earth vs Time', x: 0.775, y: 0.45, xref: 'paper', yref: 'paper', showarrow: false}}
                    ]
                }};

                const l1Traces = [
                    // XY plot
                    {{x: [0], y: [0], mode: 'markers', marker: {{size: 20, color: 'blue', symbol: 'circle'}}, name: 'Earth', xaxis: 'x', yaxis: 'y'}},
                    {{x: [-{geo_xy_range}, {geo_xy_range}], y: [0, 0], mode: 'lines', line: {{color: 'orange', width: 2, dash: 'dash'}}, name: 'Sun-Earth Line', xaxis: 'x', yaxis: 'y'}},
                    {{x: data.sc_geo_x, y: data.sc_geo_y, mode: 'lines', line: {{color: 'lightgrey', width: 2}}, opacity: 0.5, name: '{spacecraft_name} trajectory (full)', xaxis: 'x', yaxis: 'y', hoverinfo: 'skip'}},
                    {{x: [], y: [], mode: 'lines+markers', line: {{color: 'red', width: 3}}, marker: {{size: 4, color: 'red'}}, name: '{spacecraft_name} trajectory (selected)', xaxis: 'x', yaxis: 'y'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'green', symbol: 'circle'}}, name: 'Start position', xaxis: 'x', yaxis: 'y'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'red', symbol: 'circle'}}, name: 'End position', xaxis: 'x', yaxis: 'y'}},

                    // XZ plot
                    {{x: [0], y: [0], mode: 'markers', marker: {{size: 20, color: 'blue'}}, showlegend: false, xaxis: 'x2', yaxis: 'y2'}},
                    {{x: [-{geo_xz_range}, {geo_xz_range}], y: [0, 0], mode: 'lines', line: {{color: 'orange', width: 2, dash: 'dash'}}, showlegend: false, xaxis: 'x2', yaxis: 'y2'}},
                    {{x: data.sc_geo_x, y: data.sc_geo_z, mode: 'lines', line: {{color: 'lightgrey', width: 2}}, opacity: 0.5, showlegend: false, xaxis: 'x2', yaxis: 'y2', hoverinfo: 'skip'}},
                    {{x: [], y: [], mode: 'lines+markers', line: {{color: 'red', width: 3}}, showlegend: false, xaxis: 'x2', yaxis: 'y2'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'green'}}, showlegend: false, xaxis: 'x2', yaxis: 'y2'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'red'}}, showlegend: false, xaxis: 'x2', yaxis: 'y2'}},

                    // YZ plot
                    {{x: [0], y: [0], mode: 'markers', marker: {{size: 20, color: 'blue'}}, showlegend: false, xaxis: 'x3', yaxis: 'y3'}},
                    {{x: data.sc_geo_y, y: data.sc_geo_z, mode: 'lines', line: {{color: 'lightgrey', width: 2}}, opacity: 0.5, showlegend: false, xaxis: 'x3', yaxis: 'y3', hoverinfo: 'skip'}},
                    {{x: [], y: [], mode: 'lines+markers', line: {{color: 'red', width: 3}}, showlegend: false, xaxis: 'x3', yaxis: 'y3'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'green'}}, showlegend: false, xaxis: 'x3', yaxis: 'y3'}},
                    {{x: [], y: [], mode: 'markers', marker: {{size: 12, color: 'red'}}, showlegend: false, xaxis: 'x3', yaxis: 'y3'}},

                    // Distance plot
                    {{x: Array.from({{length: data.n_points}}, (_, i) => i), y: data.sc_geo_x.map((x, i) => Math.sqrt(x*x + data.sc_geo_y[i]*data.sc_geo_y[i] + data.sc_geo_z[i]*data.sc_geo_z[i])), mode: 'lines', line: {{color: 'lightgrey', width: 2}}, opacity: 0.5, name: 'Distance from Earth (full)', xaxis: 'x4', yaxis: 'y4', hoverinfo: 'skip'}},
                    {{x: [], y: [], mode: 'lines+markers', line: {{color: 'red', width: 3}}, name: 'Distance from Earth (selected)', xaxis: 'x4', yaxis: 'y4'}}
                ];

                l1Layout.xaxis = {{domain: [0, 0.45], range: [-{geo_xy_range}, {geo_xy_range}], title: 'X (AU, Earth-Centered)', scaleanchor: 'y', scaleratio: 1}};
                l1Layout.yaxis = {{domain: [0.55, 1], range: [-{geo_xy_range}, {geo_xy_range}], title: 'Y (AU, Earth-Centered)'}};
                l1Layout.xaxis2 = {{domain: [0.55, 1], range: [-{geo_xz_range}, {geo_xz_range}], title: 'X (AU, Earth-Centered)', scaleanchor: 'y2', scaleratio: 1}};
                l1Layout.yaxis2 = {{domain: [0.55, 1], range: [-{geo_xz_range}, {geo_xz_range}], title: 'Z (AU, Earth-Centered)'}};
                l1Layout.xaxis3 = {{domain: [0, 0.45], range: [-{geo_yz_range}, {geo_yz_range}], title: 'Y (AU, Earth-Centered)', scaleanchor: 'y3', scaleratio: 1}};
                l1Layout.yaxis3 = {{domain: [0, 0.45], range: [-{geo_yz_range}, {geo_yz_range}], title: 'Z (AU, Earth-Centered)'}};
                l1Layout.xaxis4 = {{domain: [0.55, 1], title: 'Days from Start'}};
                l1Layout.yaxis4 = {{domain: [0, 0.45], title: 'Distance from Earth (AU)'}};

                Plotly.newPlot('l1-plotly-div', l1Traces, l1Layout);
                updateL1Trajectory();
            }}

            function updateL1Trajectory() {{
                const start = Math.min(l1_start_idx, l1_end_idx);
                const end = Math.max(l1_start_idx, l1_end_idx);

                const selected = {{
                    sc_geo_x: data.sc_geo_x.slice(start, end + 1),
                    sc_geo_y: data.sc_geo_y.slice(start, end + 1),
                    sc_geo_z: data.sc_geo_z.slice(start, end + 1),
                    days: Array.from({{length: end - start + 1}}, (_, i) => start + i)
                }};

                const earth_distances = selected.sc_geo_x.map((x, i) =>
                    Math.sqrt(x*x + selected.sc_geo_y[i]*selected.sc_geo_y[i] + selected.sc_geo_z[i]*selected.sc_geo_z[i])
                );

                const l1Updates = {{
                    x: [
                        selected.sc_geo_x, [data.sc_geo_x[start]], [data.sc_geo_x[end]],  // XY
                        selected.sc_geo_x, [data.sc_geo_x[start]], [data.sc_geo_x[end]],  // XZ
                        selected.sc_geo_y, [data.sc_geo_y[start]], [data.sc_geo_y[end]],  // YZ
                        selected.days  // Distance
                    ],
                    y: [
                        selected.sc_geo_y, [data.sc_geo_y[start]], [data.sc_geo_y[end]],  // XY
                        selected.sc_geo_z, [data.sc_geo_z[start]], [data.sc_geo_z[end]],  // XZ
                        selected.sc_geo_z, [data.sc_geo_z[start]], [data.sc_geo_z[end]],  // YZ
                        earth_distances  // Distance
                    ]
                }};

                const l1TraceIndices = [3,4,5, 9,10,11, 14,15,16, 18];
                Plotly.restyle('l1-plotly-div', l1Updates, l1TraceIndices);

                document.getElementById('l1-info').innerHTML =
                    `📊 Selected: ${{data.dates[start]}} to ${{data.dates[end]}} (${{end-start+1}} points) | 🛰️ Mission: {spacecraft_name} (Geocentric View)`;
            }}

            function initialize3DPlot() {{
                const maxRange = Math.max(...data.sc_x.map(Math.abs), ...data.sc_y.map(Math.abs), ...data.sc_z.map(Math.abs),
                                          ...data.earth_x.map(Math.abs), ...data.earth_y.map(Math.abs), ...data.earth_z.map(Math.abs)) * 1.2;

                const threeDTraces = [
                    // Sun
                    {{
                        type: 'scatter3d',
                        x: [0], y: [0], z: [0],
                        mode: 'markers',
                        marker: {{size: 15, color: 'orange', symbol: 'circle'}},
                        name: 'Sun',
                        hovertemplate: 'Sun<br>Center of Solar System<extra></extra>'
                    }},
                    // Earth orbit (full)
                    {{
                        type: 'scatter3d',
                        x: data.earth_x, y: data.earth_y, z: data.earth_z,
                        mode: 'lines',
                        line: {{color: 'lightblue', width: 3, dash: 'dash'}},
                        opacity: 0.4,
                        name: 'Earth orbit (full)',
                        hoverinfo: 'skip'
                    }},
                    // Spacecraft trajectory (full)
                    {{
                        type: 'scatter3d',
                        x: data.sc_x, y: data.sc_y, z: data.sc_z,
                        mode: 'lines',
                        line: {{color: 'lightgray', width: 4}},
                        opacity: 0.4,
                        name: '{spacecraft_name} trajectory (full)',
                        hoverinfo: 'skip'
                    }},
                    // Earth orbit (selected)
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'lines+markers',
                        line: {{color: 'blue', width: 5}},
                        marker: {{size: 3, color: 'blue'}},
                        name: 'Earth orbit (selected)'
                    }},
                    // Spacecraft trajectory (selected)
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'lines+markers',
                        line: {{color: 'red', width: 6}},
                        marker: {{size: 4, color: 'red'}},
                        name: '{spacecraft_name} trajectory (selected)'
                    }},
                    // Earth positions
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'markers',
                        marker: {{size: 8, color: 'blue', symbol: 'circle'}},
                        name: 'Earth (start)'
                    }},
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'markers',
                        marker: {{size: 8, color: 'lightblue', symbol: 'circle'}},
                        name: 'Earth (end)'
                    }},
                    // Spacecraft positions
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'markers',
                        marker: {{size: 10, color: 'green', symbol: 'diamond'}},
                        name: '{spacecraft_name} (start)'
                    }},
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'markers',
                        marker: {{size: 10, color: 'red', symbol: 'diamond'}},
                        name: '{spacecraft_name} (end)'
                    }},
                    // L1 points (full)
                    {{
                        type: 'scatter3d',
                        x: data.l1_x, y: data.l1_y, z: data.l1_z,
                        mode: 'markers',
                        marker: {{size: 3, color: 'purple', symbol: 'x'}},
                        opacity: 0.3,
                        name: 'L1 Points (full)',
                        hoverinfo: 'skip'
                    }},
                    // L1 points (selected)
                    {{
                        type: 'scatter3d',
                        x: [], y: [], z: [],
                        mode: 'markers',
                        marker: {{size: 5, color: 'purple', symbol: 'x'}},
                        name: 'L1 Points (selected)'
                    }}
                ];

                const threeDLayout = {{
                    title: '{spacecraft_name} 3D Interactive Trajectory<br>{first_date_str} to {last_date_str}',
                    scene: {{
                        xaxis: {{title: 'X (AU)', range: [-maxRange, maxRange]}},
                        yaxis: {{title: 'Y (AU)', range: [-maxRange, maxRange]}},
                        zaxis: {{title: 'Z (AU)', range: [-maxRange, maxRange]}},
                        aspectmode: 'cube',
                        camera: {{
                            eye: {{x: 1.5, y: 1.5, z: 1.5}},
                            center: {{x: 0, y: 0, z: 0}},
                            up: {{x: 0, y: 0, z: 1}}
                        }}
                    }},
                    showlegend: true,
                    height: 900
                }};

                Plotly.newPlot('3d-plotly-div', threeDTraces, threeDLayout);
                update3DTrajectory();
            }}

            function update3DTrajectory() {{
                const start = Math.min(threeDstart_idx, threeDend_idx);
                const end = Math.max(threeDstart_idx, threeDend_idx);

                const selected = {{
                    sc_x: data.sc_x.slice(start, end + 1),
                    sc_y: data.sc_y.slice(start, end + 1),
                    sc_z: data.sc_z.slice(start, end + 1),
                    earth_x: data.earth_x.slice(start, end + 1),
                    earth_y: data.earth_y.slice(start, end + 1),
                    earth_z: data.earth_z.slice(start, end + 1),
                    l1_x: data.l1_x.slice(start, end + 1),
                    l1_y: data.l1_y.slice(start, end + 1),
                    l1_z: data.l1_z.slice(start, end + 1)
                }};

                const threeDUpdates = {{
                    x: [
                        selected.earth_x,
                        selected.sc_x,
                        [data.earth_x[start]],
                        [data.earth_x[end]],
                        [data.sc_x[start]],
                        [data.sc_x[end]],
                        selected.l1_x
                    ],
                    y: [
                        selected.earth_y,
                        selected.sc_y,
                        [data.earth_y[start]],
                        [data.earth_y[end]],
                        [data.sc_y[start]],
                        [data.sc_y[end]],
                        selected.l1_y
                    ],
                    z: [
                        selected.earth_z,
                        selected.sc_z,
                        [data.earth_z[start]],
                        [data.earth_z[end]],
                        [data.sc_z[start]],
                        [data.sc_z[end]],
                        selected.l1_z
                    ]
                }};

                const threeDTraceIndices = [3, 4, 5, 6, 7, 8, 10];
                Plotly.restyle('3d-plotly-div', threeDUpdates, threeDTraceIndices);

                document.getElementById('3d-info').innerHTML =
                    `📊 Selected: ${{data.dates[start]}} to ${{data.dates[end]}} (${{end-start+1}} points) | 🌌 3D View: {spacecraft_name} | 🟣 L1 points included`;
            }}
        </script>
    </body>
    </html>
    """

    # Save HTML file
    output_file = 'trajectory_interactive.html'
    with open(output_file, 'w') as f:
        f.write(html_template)

    print(f"Created interactive plot with range sliders: {output_file}")
    return output_file

if __name__ == '__main__':
    main()