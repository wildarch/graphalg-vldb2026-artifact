import duckdb
def run(graph, iterations, out):
    conn = duckdb.connect()
    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")
    conn.execute("CREATE TABLE cdlp AS SELECT id, id AS label FROM g.v")
    for i in range(iterations):
        conn.execute("""
            CREATE TABLE cdlp_new AS
            SELECT id, label
            FROM (
                SELECT
                    u.source AS id,
                    cdlp.label AS label,
                    ROW_NUMBER() OVER (PARTITION BY u.source ORDER BY count(*) DESC, cdlp.label ASC) AS seqnum
                FROM g.u
                LEFT JOIN cdlp ON (cdlp.id = u.target)
                GROUP BY u.source, cdlp.label
            )
            WHERE seqnum = 1
            ORDER BY id
        """)
        conn.execute("DROP TABLE cdlp")
        conn.execute("ALTER TABLE cdlp_new RENAME TO cdlp")
    conn.execute(f"COPY (SELECT * FROM cdlp ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)")