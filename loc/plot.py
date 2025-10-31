#!/usr/bin/env python3

import os
from collections import defaultdict

def count_lines(file_path):
    """Count non-empty lines in a file."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return sum(1 for line in f if line.strip())
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return 0

def extract_algorithm_from_filename(filename):
    """Extract algorithm name from filename (without extension)."""
    return os.path.splitext(filename)[0]

def get_platform_label(platform):
    """Map platform names to display labels."""
    platform_labels = {
        'ag': 'GraphAlg',
        'duckdb': 'SQL/Python',
        'postgres': 'SQL/Python', 
        'neo4j': 'Pregel/Java'
    }
    return platform_labels.get(platform, platform)

def analyze_loc():
    """Analyze lines of code across different platforms and algorithms."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    platforms = ['ag', 'duckdb', 'neo4j', 'postgres']
    
    # Dictionary to store results: platform -> algorithm -> loc
    results = defaultdict(dict)
    
    for platform in platforms:
        platform_dir = os.path.join(base_dir, platform)
        if not os.path.exists(platform_dir):
            print(f"Warning: Platform directory {platform} not found")
            continue
            
        for filename in os.listdir(platform_dir):
            file_path = os.path.join(platform_dir, filename)
            if os.path.isfile(file_path):
                algorithm = extract_algorithm_from_filename(filename)
                loc = count_lines(file_path)
                results[platform][algorithm] = loc
                print(f"{platform}/{filename}: {loc} lines")
    
    return results

def create_pgfplots_output(results):
    """Create pgfplots LaTeX code for the bar chart."""
    # Get all unique algorithms
    all_algorithms = set()
    for platform_data in results.values():
        all_algorithms.update(platform_data.keys())
    all_algorithms = sorted(list(all_algorithms))
    
    # Get platforms that have data
    platforms = [p for p in results.keys() if results[p]]
    
    if not platforms or not all_algorithms:
        print("No data for pgfplots output")
        return
    
    # Generate pgfplots code
    pgf_output = []
    pgf_output.append("\\begin{tikzpicture}")
    pgf_output.append("\\begin{axis}[")
    pgf_output.append("    ybar,")
    pgf_output.append("    bar width=8pt,")
    pgf_output.append("    height=6cm,")
    pgf_output.append("    enlargelimits=0.15,")
    pgf_output.append("    legend style={at={(0.5,-0.15)},")
    pgf_output.append("        anchor=north,legend columns=-1},")
    pgf_output.append("    ylabel={Lines of code},")
    pgf_output.append("    symbolic x coords={" + ",".join(alg.upper() for alg in all_algorithms) + "},")
    pgf_output.append("    xtick=data,")
    pgf_output.append("    nodes near coords,")
    pgf_output.append("    nodes near coords align={vertical},")
    pgf_output.append("    nodes near coords style={font=\\tiny},")
    pgf_output.append("]")
    
    # Add data for each platform
    colors = ['red', 'yellow', 'blue']
    for i, platform in enumerate(platforms):
        platform_data = results[platform]
        pgf_output.append(f"\\addplot[fill={colors[i % len(colors)]}] coordinates {{")
        for alg in all_algorithms:
            loc = platform_data.get(alg, 0)
            pgf_output.append(f"    ({alg.upper()},{loc})")
        pgf_output.append("};")
        pgf_output.append(f"\\addlegendentry{{{get_platform_label(platform)}}}")
    
    pgf_output.append("\\end{axis}")
    pgf_output.append("\\end{tikzpicture}")
    
    # Save to file
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'loc-comparison.tex')
    with open(output_path, 'w') as f:
        f.write('\n'.join(pgf_output))
    
    print(f"PGFPlots code saved to: {output_path}")
    
    # Also print to console
    print("\nPGFPlots LaTeX code:")
    print("=" * 40)
    for line in pgf_output:
        print(line)

def main():
    """Main function to run the LOC analysis and create the plot."""
    print("Analyzing lines of code across platforms and algorithms...")
    print("=" * 60)
    
    results = analyze_loc()
    
    print("\n" + "=" * 60)
    print("Summary by platform:")
    for platform, algorithms in results.items():
        if algorithms:
            total_loc = sum(algorithms.values())
            print(f"{get_platform_label(platform)}: {len(algorithms)} algorithms, {total_loc} total LOC")
    
    print("\n" + "=" * 60)
    print("Creating PGFPlots output...")
    create_pgfplots_output(results)

if __name__ == "__main__":
    main()