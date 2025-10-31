# Experiment 2: GraphAlg/AvantGraph is Competitive on LDBC Graphalytics
## Datasets
Download the small and test datasets: https://ldbcouncil.org/benchmarks/graphalytics/datasets/.

```bash
# Assuming you want to download to this directory.
cd ~/Downloads/
mkdir graphalytics
cd graphalytics/
wget https://ldbcouncil.org/scripts/download-graphalytics-data-sets-r2-test.sh
wget https://ldbcouncil.org/scripts/download-graphalytics-data-sets-r2-s.sh
chmod +x *.sh
./download-graphalytics-data-sets-r2-test.sh
./download-graphalytics-data-sets-r2-s.sh
```

## Running benchmarks
Benchmark harnesses:
- AvantGraph: `ldbc_graphalytics_platforms_avantgraph`
- DuckDB: `ldbc_graphalytics_platforms_duckdb`
- Neo4j: `ldbc_graphalytics_platforms_neo4j`. 
  Note that our implement is distinct from https://github.com/atlarge-research/graphalytics-platforms-neo4j, as our experiments use the Pregel API.
- PostgreSQL: `ldbc_graphalytics_platforms_umbra`. 
  It is exactly the same as https://github.com/ldbc/ldbc_graphalytics_platforms_umbra at commit `17d5eea` with patch `0001-Use-BIGINT.patch` applied.

Follow the instructions in the harness folders to run the benchmarks for each platform.
The `custom.properties` file specifies the benchmark configuration used in the paper.

## Plotting
Copy JSON report files of the benchmark runs into a directory of your choice.
As an example, collected results used in the paper are under `results/`.
To generate a LaTeX table for the results, run:
```bash
python3 table.py -o table.tex results/*
pdflatex main.tex
```