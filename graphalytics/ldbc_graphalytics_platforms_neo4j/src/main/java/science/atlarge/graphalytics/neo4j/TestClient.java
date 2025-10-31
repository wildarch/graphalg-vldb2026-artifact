package science.atlarge.graphalytics.neo4j;

import org.neo4j.driver.GraphDatabase;

public class TestClient {
    public static void main(String[] args) {
        System.out.println("Hello, world!");

        try (var driver = GraphDatabase.driver("bolt://localhost:7687")) {
            try (var session = driver.session()) {
                session.run("CALL gds.graph.drop('test-bfs-directed', false)");
                session.run("CALL gds.graph.project('test-bfs-directed', 'Vertex', 'EDGE')");
                session.run("CALL graphalytics.pregel.bfs.write('test-bfs-directed', { startNode: 0, maxIterations:100})");
                var result = session.run("""
                        WITH "MATCH (n) RETURN n.vertexId, n.DEPTH" as query
                        CALL apoc.export.csv.query(query, "bfs-output.csv", {delim:' ', separateHeader:true})
                        YIELD file
                        RETURN file
                        """);
                var outputFile = result.single().get("file").asString();
                System.out.println("wrote output to: " + outputFile);
            }
        }
    }
}
