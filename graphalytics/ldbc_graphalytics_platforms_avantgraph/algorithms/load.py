#!/usr/bin/env python3
from pathlib import Path
import argparse
import duckdb
import hashlib
import shutil
import subprocess

def load_duckdb(conn, edges_path, weighted=False, undirected=False):
    conn.execute("DROP TABLE IF EXISTS e")
    conn.execute("DROP TABLE IF EXISTS u")

    # Create edges table
    loader_conf = "(DELIMITER ' ', FORMAT csv)"
    if weighted:
        conn.execute("CREATE TABLE e(source INT64, target INT64, weight DOUBLE)")
        conn.execute(f"COPY e (source, target, weight) FROM '{edges_path}' {loader_conf}")
        if undirected:
            # For undirected graphs only one way is stored.
            # Also copy the reverse direction.
            conn.execute(f"COPY e (target, source, weight) FROM '{edges_path}' {loader_conf}")
    else:
        conn.execute("CREATE TABLE e(source INT64, target INT64)")
        conn.execute(f"COPY e (source, target) FROM '{edges_path}' {loader_conf}")
        if undirected:
            # For undirected graphs only one way is stored.
            # Also copy the reverse direction.
            conn.execute(f"COPY e (target, source) FROM '{edges_path}' {loader_conf}")

    # Create undirected table
    conn.execute("CREATE TABLE u(source INT64, target INT64)")
    if undirected:
        # Just a copy of e
        conn.execute("INSERT INTO u SELECT source, target FROM e")
    else:
        # Also needs a reverse copy
        conn.execute("INSERT INTO u SELECT source, target FROM e")
        conn.execute("INSERT INTO u SELECT target, source FROM e")

def write_edges_json(conn, weighted, undirected, forward, output_file):
    if forward:
        order = "source, target"
    else:
        order = "target, source"

    properties = ""
    if weighted:
        properties = "'weight', weight"

    conn.execute(f"""
        COPY (
            SELECT
                'relationship' AS type,
                CAST(ROWID AS STRING) AS id,
                'evlp_edge' AS label,
                json_object(
                    'id', CAST(source AS STRING),
                    'labels', json_array('evlp_vertex')
                ) AS start,
                json_object(
                    'id', CAST(target AS STRING),
                    'labels', json_array('evlp_vertex')
                ) AS end,
                json_object({properties}) AS properties
            FROM e
            ORDER BY {order}
        ) TO '{output_file}' (FORMAT JSON);
    """)

def init_schema(output_dir, args):
    print("Initialize schema")
    subprocess.run([
        args.ag_schema,
        "create-graph",
        output_dir,
    ])
    subprocess.run([
        args.ag_schema,
        "create-vertex-table",
        output_dir,
        "--vertex-label=evlp_vertex",
        "--vertex-property=orig_id=U64",
    ])
    subprocess.run([
        args.ag_schema,
        "create-edge-table",
        output_dir,
        "--edge-label=evlp_edge",
        "--src-labels=evlp_vertex",
        "--trg-labels=evlp_vertex",
    ] + (["--edge-property=weight=F64"] if args.weighted else []))

def load_graph(vertices_file, edges_file, output_dir, args):
    init_schema(output_dir, args)

    print("Loading edges into DuckDB")
    if args.dbfile:
        dbfile = Path(args.dbfile)
    else:
        dbfile = output_dir / 'graph.duckdb'
    conn = duckdb.connect(dbfile)
    load_duckdb(conn, edges_file, args.weighted, args.undirected)

    fwd_path = output_dir / 'fwd.e.json'
    print("Writing forward edges..")
    write_edges_json(
        conn,
        args.weighted,
        args.undirected,
        True,
        fwd_path)

    bwd_path = output_dir / 'bwd.e.json'
    print("Writing backward edges..")
    write_edges_json(
        conn,
        args.weighted,
        args.undirected,
        False,
        bwd_path)

    print("Load vertices")
    subprocess.run([
        args.ag_load_graph,
        "--graph-format=evlp_vertex",
        vertices_file,
        output_dir,
    ])

    print("Load forward edges...")
    subprocess.run([
        args.ag_load_graph,
        "--graph-format=json",
        "--load-direction=forwards",
        fwd_path,
        output_dir,
    ])

    print("Load backward edges...")
    subprocess.run([
        args.ag_load_graph,
        "--graph-format=json",
        "--load-direction=backwards",
        bwd_path,
        output_dir,
    ])

    # Clean up
    conn.close()
    dbfile.unlink()
    fwd_path.unlink()
    bwd_path.unlink()

def hash_file(path):
    file_hash = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            file_hash.update(chunk)
    return file_hash.hexdigest()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('output_dir')
    parser.add_argument('--vertices', required=True)
    parser.add_argument('--edges', required=True)
    parser.add_argument('--cache')
    parser.add_argument('--dbfile')
    parser.add_argument('--weighted', action=argparse.BooleanOptionalAction)
    parser.add_argument('--undirected', action=argparse.BooleanOptionalAction)
    parser.add_argument('--ag-schema', default="build-release/src/tools/schema/ag-schema")
    parser.add_argument('--ag-load-graph', default="build-release/src/tools/load-graph/ag-load-graph")

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    vertices_file = Path(args.vertices)
    edges_file = Path(args.edges)

    if args.cache is None:
        cache_root = vertices_file.parent / 'cache'
    else:
        cache_root = Path(args.cache)
    cache_root.mkdir(parents=True, exist_ok=True)

    cache_key = hash_file(vertices_file) + "-" + hash_file(edges_file)
    cache_dir = cache_root / cache_key

    if not cache_dir.exists():
        load_graph(vertices_file, edges_file, cache_dir, args)

    print(f"Linking to cached graph {cache_dir}")
    output_dir.mkdir(exist_ok=True)
    for part in ['main', 'strings']:
        output_file = output_dir / part
        output_file.unlink(missing_ok=True)
        output_file.hardlink_to(cache_dir / part)
