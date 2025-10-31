#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import subprocess

def ag_schema_init(output_dir, args):
    print("Initialize schema")
    for filename in ['main', 'strings']:
        full_path = output_dir / filename
        if full_path.exists():
            full_path.unlink()

    subprocess.run([
        args.ag_schema,
        "create-graph",
        output_dir,
    ])
    subprocess.run([
        args.ag_schema,
        "create-vertex-table",
        output_dir,
        "--vertex-label=Product",
        "--vertex-property=id=U64",
    ])
    subprocess.run([
        args.ag_schema,
        "create-edge-table",
        output_dir,
        "--edge-label=CITES",
        "--src-labels=Product",
        "--trg-labels=Product",
        "--edge-property=is_self_ref=BOOLEAN",
    ])

def load_vertices(conn, vertices_path, graph_dir, args):
    subprocess.run([
        args.ag_load_graph,
        "--graph-format=json",
        vertices_path,
        graph_dir,
    ])

    vertices_path.unlink()

def load_edges(conn, edges_path, graph_dir, args):
    subprocess.run([
        args.ag_load_graph,
        "--graph-format=json",
        "--load-direction=forwards",
        edges_path,
        graph_dir,
    ])

    edges_path.unlink()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--ag-schema', type=Path, default="build-release/src/tools/schema/ag-schema")
    parser.add_argument('--ag-load-graph', type=Path, default="build-release/src/tools/load-graph/ag-load-graph")
    parser.add_argument('dbfile', type=Path)
    parser.add_argument('graph_dir', type=Path)
    args = parser.parse_args()

    ag_schema_init(args.graph_dir, args)

    conn = duckdb.connect(args.dbfile)

    nodes_path = Path('/tmp/nodes.json')
    conn.execute(f"""
        COPY (
            SELECT
                'node' AS type,
                id::VARCHAR as id,
                ['Product'] as labels
            FROM Product
        ) TO '{nodes_path}' (FORMAT JSON)
    """)
    load_vertices(conn, nodes_path, args.graph_dir, args)

    edges_path = Path('/tmp/edges.json')
    conn.execute(f"""
        COPY (
            SELECT
                'relationship' AS type,
                'CITES' AS label,
                struct_pack(
                    id := source::VARCHAR,
                    labels := ['Product']) AS start,
                struct_pack(
                    id := target::VARCHAR,
                    labels := ['Product']) AS end
            FROM CITES
            ORDER BY source, target
        ) TO '{edges_path}' (FORMAT JSON)
    """)
    load_edges(conn, edges_path, args.graph_dir, args)
