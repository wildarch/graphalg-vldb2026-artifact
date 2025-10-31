#!/usr/bin/env python3
"""
Plot execution times creating separate plots for filter and aggregate cases.
"""

import argparse
import pandas as pd
from pathlib import Path


def get_platform_label(platform):
    """Map platform names to display labels."""
    platform_labels = {
        'ag': 'AvantGraph',
        'duckdb': 'DuckDB',
        'neo4j': 'Neo4j'
    }
    return platform_labels.get(platform, platform)


def create_pgfplots_output(data, output_path, view_type):
    """Create pgfplots LaTeX code for a single view type."""
    # Get all unique platforms for this view type
    platforms = sorted(set(key.split('_')[0] for key in data.keys() if key.endswith(f'_{view_type}')))
    
    if not platforms:
        print(f"No data for {view_type} view type")
        return

    # Generate pgfplots code
    pgf_output = []
    pgf_output.append("\\begin{tikzpicture}")
    pgf_output.append("\\begin{axis}[")
    pgf_output.append("    height=6.5cm,")
    pgf_output.append("    width=8.5cm,")
    pgf_output.append("    xlabel={Number of Iterations},")
    pgf_output.append("    ylabel={Execution Time (s)},")
    pgf_output.append("    legend style={at={(0.02,0.98)},")
    pgf_output.append("        anchor=north west},")
    pgf_output.append("    grid=major,")
    pgf_output.append("    mark size=1pt,")
    pgf_output.append("]")
    
    # Add data for each platform (using default pgfplots styling)
    for platform in platforms:
        key = f"{platform}_{view_type}"
        if key in data:
            values = data[key]
            pgf_output.append("\\addplot coordinates {")
            for iteration, avg_millis in zip(values['iterations'], values['avg_millis']):
                avg_seconds = avg_millis / 1000.0  # Convert milliseconds to seconds
                pgf_output.append(f"    ({iteration},{avg_seconds:.3f})")
            pgf_output.append("};")
            pgf_output.append(f"\\addlegendentry{{{get_platform_label(platform)}}}")
    
    pgf_output.append("\\end{axis}")
    pgf_output.append("\\end{tikzpicture}")
    
    # Save to file
    with open(output_path, 'w') as f:
        f.write('\n'.join(pgf_output))
    
    print(f"PGFPlots code for {view_type} saved to: {output_path}")


def plot_execution_times(stats_path, output_dir):
    df = pd.read_csv(stats_path)
    
    # Filter out baseline results
    df = df[df['view_type'] != 'baseline']
    
    # Group by platform, view_type, and iterations, then calculate average millis
    grouped = df.groupby(['platform', 'view_type', 'iterations'])['millis'].mean().reset_index()
    grouped = grouped.sort_values(['platform', 'view_type', 'iterations'])

    data = {}
    for _, row in grouped.iterrows():
        platform, view_type, iterations, avg_millis = row['platform'], row['view_type'], row['iterations'], row['millis']
        key = f"{platform}_{view_type}"
        if key not in data:
            data[key] = {'iterations': [], 'avg_millis': []}
        data[key]['iterations'].append(iterations)
        data[key]['avg_millis'].append(avg_millis)

    # Create separate plots for filter and aggregate
    filter_output = output_dir / 'execution_times_filter.tex'
    aggregate_output = output_dir / 'execution_times_aggregate.tex'
    
    create_pgfplots_output(data, filter_output, 'filter')
    create_pgfplots_output(data, aggregate_output, 'aggregate')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Plot execution times from benchmark stats with separate plots')
    parser.add_argument('stats', type=Path, help='Path to CSV stats file')
    parser.add_argument('-o', '--output-dir', type=Path, default='.', help='Output directory for plot files (default: current directory)')

    args = parser.parse_args()

    # Resolve output directory relative to script directory
    script_dir = Path(__file__).parent
    if not args.output_dir.is_absolute():
        output_dir = script_dir / args.output_dir
    else:
        output_dir = args.output_dir

    plot_execution_times(args.stats, output_dir)