package io.avantgraph.graphalytics.neo4j.pregel;
import java.util.Map;
import org.neo4j.gds.annotation.Configuration;
import org.neo4j.gds.annotation.ValueClass;
import org.neo4j.gds.api.nodeproperties.ValueType;
import org.neo4j.gds.beta.pregel.annotation.GDSMode;
import org.neo4j.gds.beta.pregel.annotation.PregelProcedure;
import org.neo4j.gds.beta.pregel.BidirectionalPregelComputation;
import org.neo4j.gds.beta.pregel.context.ComputeContext.BidirectionalComputeContext;
import org.neo4j.gds.beta.pregel.context.InitContext.BidirectionalInitContext;
import org.neo4j.gds.beta.pregel.Messages;
import org.neo4j.gds.beta.pregel.Pregel;
import org.neo4j.gds.beta.pregel.PregelProcedureConfig;
import org.neo4j.gds.beta.pregel.PregelSchema;
import org.neo4j.gds.core.CypherMapWrapper;
import org.neo4j.gds.mem.MemoryEstimateDefinition;
@PregelProcedure(name = "graphalytics.pregel.wcc", modes = {GDSMode.STREAM, GDSMode.WRITE})
public class WeaklyConnectedComponentsPregel implements BidirectionalPregelComputation<WeaklyConnectedComponentsPregelConfig> {
    static final String LABEL = "LABEL";
    @Override
    public PregelSchema schema(WeaklyConnectedComponentsPregelConfig config) {
        return new PregelSchema.Builder().add(LABEL, ValueType.LONG).build();
    }
    @Override
    public MemoryEstimateDefinition estimateDefinition(boolean isAsynchronous) {
        return () -> Pregel.memoryEstimation(
                Map.of(LABEL, ValueType.LONG),
                reducer().isEmpty(),
                isAsynchronous
        );
    }
    @Override
    public void init(BidirectionalInitContext<WeaklyConnectedComponentsPregelConfig> context) {
        var labelProperty = context.config().initialLabelProperty();
        context.setNodeValue(LABEL, context.nodeProperties(labelProperty).longValue(context.nodeId()));
    }
    @Override
    public void compute(BidirectionalComputeContext<WeaklyConnectedComponentsPregelConfig> context, Messages messages) {
        long currentLabel = context.longNodeValue(LABEL);
        if (context.isInitialSuperstep()) {
            context.sendToNeighbors(currentLabel);
            context.sendToIncomingNeighbors(currentLabel);
            return;
        }
        for (var message : messages) {
            var neighbourLabel = message.longValue();
            if (neighbourLabel < newLabel) {
                newLabel = neighbourLabel;
            }
        }
        if (newLabel != currentLabel) {
            context.setNodeValue(LABEL, newLabel);
            context.sendToNeighbors(newLabel);
            context.sendToIncomingNeighbors(newLabel);
        } else {
            context.voteToHalt();
        }
    }
}
@ValueClass
@Configuration("WeaklyConnectedComponentsPregelConfigImpl")
@SuppressWarnings("immutables:subtype")
public interface WeaklyConnectedComponentsPregelConfig extends PregelProcedureConfig {
    String initialLabelProperty();
    static WeaklyConnectedComponentsPregelConfig of(CypherMapWrapper userInput) {
        return new WeaklyConnectedComponentsPregelConfigImpl(userInput);
    }
}