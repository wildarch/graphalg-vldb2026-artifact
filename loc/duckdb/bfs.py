import duckdb
def run(graph, start, out):
    conn = duckdb.connect()
    conn.execute(f"ATTACH '{graph}' AS g (READ_ONLY)")
    conn.execute("CREATE TABLE frontier(id INTEGER)")
    conn.execute("CREATE TABLE next(id INTEGER)")
    conn.execute("CREATE TABLE seen(id INTEGER, level INTEGER)")
    level = 0
    conn.execute(f"INSERT INTO next VALUES ({start})")
    conn.execute(f"INSERT INTO seen (SELECT id, {level} FROM next)")
    conn.execute("DELETE FROM frontier")
    conn.execute("INSERT INTO frontier (SELECT * FROM next)")
    conn.execute("DELETE FROM next")
    while True:
            level += 1
            conn.execute("""
                INSERT INTO next
                SELECT DISTINCT g.e.target
                FROM frontier
                JOIN g.e ON (g.e.source = frontier.id)
                WHERE NOT EXISTS (SELECT 1 FROM seen WHERE id = g.e.target)
            """)
            (count,) = conn.sql("SELECT COUNT(id) AS count FROM next").fetchone()
            if count == 0:
                break
            conn.execute(f"INSERT INTO seen (SELECT id, {level} FROM next)")
            conn.execute("DELETE FROM frontier")
            conn.execute("INSERT INTO frontier (SELECT * FROM next)")
            conn.execute("DELETE FROM next")
    conn.execute("""
        CREATE TABLE bfs AS
        SELECT v.id, coalesce(seen.level, 9223372036854775807) AS level
        FROM g.v
        LEFT JOIN seen ON (seen.id = v.id)
    """)
    conn.execute(f"""
        COPY (SELECT * FROM bfs ORDER BY id ASC) TO '{out}' (DELIMITER ' ', HEADER false)
    """)