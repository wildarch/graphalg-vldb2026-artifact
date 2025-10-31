package io.avantgraph.graphalytics.neo4j.pregel;
import com.carrotsearch.hppc.LongHashSet;
import com.carrotsearch.hppc.procedures.LongProcedure;
import java.util.Map;
import java.util.Optional;
import org.apache.commons.lang3.mutable.MutableDouble;
import org.immutables.value.Value;
import org.neo4j.gds.annotation.Configuration;
import org.neo4j.gds.annotation.ValueClass;
import org.neo4j.gds.api.nodeproperties.ValueType;
import org.neo4j.gds.beta.pregel.*;
import org.neo4j.gds.beta.pregel.annotation.GDSMode;
import org.neo4j.gds.beta.pregel.annotation.PregelProcedure;
import org.neo4j.gds.beta.pregel.context.ComputeContext;
import org.neo4j.gds.beta.pregel.context.InitContext;
import org.neo4j.gds.beta.pregel.context.MasterComputeContext;
import org.neo4j.gds.beta.pregel.PregelProcedureConfig;
import org.neo4j.gds.config.SeedConfig;
import org.neo4j.gds.core.CypherMapWrapper;
import org.neo4j.gds.mem.MemoryEstimateDefinition;
@PregelProcedure(name = "graphalytics.pregel.pr", modes = {GDSMode.STREAM, GDSMode.WRITE})
public class PageRankPregel implements PregelComputation<PageRankPregelConfig> {
    static final String PAGE_RANK = "pagerank";
    static final String SINK = "sink";
    private LongHashSet sinks;
    private double redistributed;
    @Override
    public PregelSchema schema(PageRankPregelConfig config) {
        return new PregelSchema.Builder()
                .add(PAGE_RANK, ValueType.DOUBLE)
                .add(SINK, ValueType.LONG)
                .build();
    }
    @Override
    public MemoryEstimateDefinition estimateDefinition(boolean isAsynchronous) {
        return () -> Pregel.memoryEstimation(
                Map.of(PAGE_RANK, ValueType.DOUBLE, SINK, ValueType.LONG),
                false,
                false
        );
    }
    @Override
    public void init(InitContext<PageRankPregelConfig> context) {
        context.setNodeValue(PAGE_RANK, 1.0 / context.nodeCount());
    }
    @Override
    public void compute(ComputeContext<PageRankPregelConfig> context, Messages messages) {
        double newRank = context.doubleNodeValue(PAGE_RANK);
        boolean sink = context.degree() == 0;
        if (context.isInitialSuperstep()) {
            if (sink) {
                context.setNodeValue(SINK, 1);
            } else {
                context.setNodeValue(SINK, 0);
            }
        } else {
            double importance = 0;
            for (var message : messages) {
                importance += message;
            }
            var dampingFactor = context.config().dampingFactor();
            var teleport = (1 - dampingFactor) / context.nodeCount();
            newRank = teleport + (dampingFactor * importance) + redistributed;
            context.setNodeValue(PAGE_RANK, newRank);
        }
        if (!sink) {
            context.sendToNeighbors(newRank / context.degree());
        }
    }
    @Override
    public boolean masterCompute(MasterComputeContext<PageRankPregelConfig> context) {
        if (context.isInitialSuperstep()) {
            sinks = new LongHashSet();
            context.forEachNode(n -> {
                if (context.longNodeValue(n, SINK) == 1) {
                    sinks.add(n);
                }
                return true;
            });
        }
        var sum = new MutableDouble();
        sinks.forEach((LongProcedure) sink -> {
            double pr = context.doubleNodeValue(sink, PAGE_RANK);
            sum.add(pr);
        });
        redistributed = (context.config().dampingFactor() / context.nodeCount()) * sum.doubleValue();
        return false;
    }
    @Override
    public Optional<Reducer> reducer() {
        return Optional.of(new Reducer.Sum());
    }
}
@ValueClass
@Configuration("PageRankPregelConfigImpl")
@SuppressWarnings("immutables:subtype")
public interface PageRankPregelConfig extends PregelProcedureConfig, SeedConfig {
    @Value.Default
    default double dampingFactor() { return 0.85; }
    static PageRankPregelConfig of(CypherMapWrapper userInput) {
        return new PageRankPregelConfigImpl(userInput);
    }
}