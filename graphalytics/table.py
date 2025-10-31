#!/home/daan/workspace/venv/bin/python

import argparse
import json
from pathlib import Path
import numpy as np
from collections import defaultdict

NO_SSSP = {
    'cit-Patents',
    'graph500-22',
    'wiki-Talk',
}

def generate_latex_table(datasets, all_platforms, all_algorithms):
    """Generate LaTeX table code with datasets as rows and algorithm/platform as columns."""
    
    # Platform name mapping for shorter names
    platform_names = {
        'AvantGraph': 'GAA',
        'DuckDB': 'DDB', 
        'Neo4j': 'N4J'
    }
    
    latex_code = []
    
    # Create column mapping: algorithm -> list of platforms that have data
    alg_platform_map = {}
    for alg in all_algorithms:
        alg_platforms = []
        for platform in all_platforms:
            if any(platform in datasets[d].get(alg, {}) for d in datasets):
                alg_platforms.append(platform)
        if alg_platforms:
            alg_platform_map[alg] = alg_platforms
    
    # Calculate total columns
    total_cols = sum(len(platforms) for platforms in alg_platform_map.values())
    
    # Start table
    #latex_code.append(r"\begin{tabular}{l" + "c" * total_cols + "}")
    latex_code.append(r"\begin{tabular}{l|ccc|ccc|ccc|ccc|ccc}")
    latex_code.append(r"\toprule")
    
    # Create header with algorithm groups
    header_line1 = ["Dataset"]
    header_line2 = [""]
    
    for alg in all_algorithms:
        if alg in alg_platform_map:
            platforms = alg_platform_map[alg]
            if len(platforms) > 1:
                header_line1.append(f"\\multicolumn{{{len(platforms)}}}{{c}}{{{alg}}}")
            else:
                header_line1.append(alg)
            
            # Add platform names in second row (use short names)
            short_platform_names = [platform_names.get(platform, platform) for platform in platforms]
            header_line2.extend(short_platform_names)
    
    latex_code.append(" & ".join(header_line1) + r" \\")
    latex_code.append(" & ".join(header_line2) + r" \\")
    latex_code.append(r"\midrule")
    
    # Add data rows - sort with datagen- datasets last
    all_dataset_names = [d for d in datasets.keys() if datasets[d]]
    regular_datasets = sorted([d for d in all_dataset_names if not d.startswith('datagen-')])
    datagen_datasets = sorted([d for d in all_dataset_names if d.startswith('datagen-')])
    dataset_names = regular_datasets + datagen_datasets
    
    for dataset in dataset_names:
        row = [dataset.replace('_', '\\_').replace('-', '{-}')]
        
        for alg in all_algorithms:
            if alg in alg_platform_map:
                # Best time
                best_times = []
                for platform in alg_platform_map[alg]:
                    if alg in datasets[dataset] and platform in datasets[dataset][alg]:
                        time_val = datasets[dataset][alg][platform]
                        if time_val:
                            best_times.append(time_val)
                best_times = sorted(set(best_times))
                # Guarantee we always have a #1 and #2
                best_times.append(1_000_000)
                best_times.append(2_000_000)

                for platform in alg_platform_map[alg]:
                    if alg in datasets[dataset] and platform in datasets[dataset][alg]:
                        time_val = datasets[dataset][alg][platform]
                        if time_val == best_times[0]:
                            row.append(f"\\textbf{{{time_val:.2f}}}")
                        elif time_val == best_times[1]:
                            row.append(f"\\underline{{{time_val:.2f}}}")
                        else:
                            row.append(f"{time_val:.2f}")
                    elif alg == 'SSSP' and dataset in NO_SSSP:
                        row.append(r" \textit{\tiny N/A} ")
                    else:
                        row.append("{\\tiny OOM}")
        
        latex_code.append(" & ".join(row) + r" \\")
    
    latex_code.append(r"\bottomrule")
    latex_code.append(r"\end{tabular}")
    
    return "\n".join(latex_code)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate LaTeX table from JSON data")
    parser.add_argument("json_files", type=Path, nargs='+', help="Path to one or more JSON files")
    parser.add_argument("--output", "-o", type=Path, default="table.tex", help="Output LaTeX file")
    args = parser.parse_args()

    # Load and concatenate all JSON files
    all_data = []
    for json_file in args.json_files:
        with open(json_file, 'r') as f:
            data = json.load(f)
            all_data.append(data)

    # Process each file and associate jobs with their platforms
    # Structure: datasets[dataset][algorithm][platform] = mean_time
    datasets = defaultdict(lambda: defaultdict(dict))
    all_platforms = set()

    for data in all_data:
        result = data.get("result", {})
        jobs = result.get("jobs", {})
        runs_data = result.get("runs", {})

        platform_name = data.get("system", {}).get("platform", {}).get("name", "unknown")
        all_platforms.add(platform_name)

        for job_id, job_data in jobs.items():
            algorithm = job_data.get("algorithm", "unknown")
            dataset = job_data.get("dataset", "unknown")

            run_ids = job_data.get("runs", [])
            if run_ids:
                processing_times = []
                for run_id in run_ids:
                    if run_id in runs_data:
                        proc_time = runs_data[run_id]['processing_time']
                        processing_times.append(float(proc_time))

                if processing_times:
                    mean_time = sum(processing_times) / len(processing_times)
                    # Check if the result is NaN and treat it as missing data
                    if not np.isnan(mean_time):
                        datasets[dataset][algorithm][platform_name] = mean_time
                        print(f"{platform_name} {algorithm}-{dataset}: {mean_time:.3f} seconds")
                    else:
                        print(f"{platform_name} {algorithm}-{dataset}: nan seconds")
                else:
                    print(f"{platform_name} {algorithm}-{dataset}: No processing times found")
            else:
                print(f"{platform_name} {algorithm}-{dataset}: No runs found")

    all_platforms = sorted(list(all_platforms))
    
    # Get all algorithms
    all_algorithms = set()
    for dataset_data in datasets.values():
        all_algorithms.update(dataset_data.keys())
    all_algorithms = sorted(list(all_algorithms))

    # Generate table
    latex_code = generate_latex_table(datasets, all_platforms, all_algorithms)
    
    with open(args.output, 'w') as f:
        f.write(latex_code)
    
    print(f"Generated LaTeX table: {args.output}")
    print(f"Use \\input{{{args.output}}} in your document (requires booktabs package)")