# Pregel Implementation of Graphalytics algorithms

To compile:

```bash
./gradlew shadowJar
```

Copy the resulting jar to the plugins directory of your Neo4j installation, e.g.

```bash
cp build/libs/pregel-algorithms-all.jar ~/Downloads/neo4j-community-5.16.0/plugins/
```