# Experiment 3: GraphAlg/AvantGraph Robustly handles preprocessing
## Dataset
Download the OpenAIRE subgraph dumps from https://andrea.imsi.athenarc.gr/graphs-export-23092025.tar.
Extract the tar file.
You only need the energy graph. Leave `nodes.json.gz` and `rels.json.gz` compressed.

## Loading Data
Start by loading the data into DuckDB, as the other loaders are based on a loaded DuckDB graph.
```bash
./load_duckdb.py /tmp/cross-opt.duckdb <path to folder containing {nodes,rels}.json.gz>
./load_ag.py /tmp/cross-opt.duckdb /tmp/ag-cross-opt
# NOTE: Assumes you have installed Neo4j and set it up according to experiment 2
./load_neo4j.py /tmp/cross-opt.duckdb <neo4j installation dir>
```

## Running Benchmarks
```bash
./bench_duckdb.py
./bench_ag.py
./bench_neo4j.py
```

For Neo4j you need to start the server. 
In a separate terminal, run:
```bash
cd <neo4j installation dir>
./bin/neo4j-admin server console
```

## Plotting
Statistics are written to `/tmp/stats.duckdb`.
Export them to a CSV:

```bash
duckdb /tmp/stats.duckdb
> COPY stats TO /tmp/stats.csv
```

Then create a Latex plot:

```bash
./plot.py /tmp/stats.csv
```