package io.avantgraph.graphalytics.neo4j.pregel;
import java.util.Arrays;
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
import org.neo4j.gds.config.SeedConfig;
import org.neo4j.gds.core.CypherMapWrapper;
import org.neo4j.gds.mem.MemoryEstimateDefinition;
import static org.neo4j.gds.NodeProjection.LABEL_KEY;
@PregelProcedure(name = "graphalytics.pregel.cdlp", modes = {GDSMode.STREAM, GDSMode.WRITE})
public class LabelPropagationPregel implements BidirectionalPregelComputation<LabelPropagationPregelConfig> {
    public static final String LABEL = "label";
    @Override
    public PregelSchema schema(LabelPropagationPregelConfig config) {
        return new PregelSchema.Builder()
                .add(LABEL, ValueType.LONG)
                .build();
    }
    @Override
    public MemoryEstimateDefinition estimateDefinition(boolean isAsynchronous) {
        return () -> Pregel.memoryEstimation(
                Map.of(LABEL_KEY, ValueType.LONG),
                false,
                false
        );
    }
    @Override
    public void init(BidirectionalInitContext<LabelPropagationPregelConfig> context) {
        var labelProperty = context.config().initialLabelProperty();
        context.setNodeValue(LABEL, context.nodeProperties(labelProperty).longValue(context.nodeId()));
    }
    @Override
    public void compute(BidirectionalComputeContext<LabelPropagationPregelConfig> context, Messages messages) {
        if (context.isInitialSuperstep()) {
            context.sendToNeighbors(context.longNodeValue(LABEL));
            context.sendToIncomingNeighbors(context.longNodeValue(LABEL));
            return;
        }
        if (messages == null) {
            // No neighbours
            context.voteToHalt();
            return;
        }
        long oldValue = context.longNodeValue(LABEL);
        long[] buffer = new long[context.degree() + context.incomingDegree()];
        int messageCount = 0;
        for (var message : messages) {
            buffer[messageCount++] = message.longValue();
        }
        int maxOccurences = 0;
        Arrays.sort(buffer, 0, messageCount);
        long newValue = buffer[0];
        int currentOccurences = 1;
        for (int i = 1; i < messageCount; i++) {
            if (buffer[i] == buffer[i - 1]) {
                currentOccurences++;
                if (currentOccurences > maxOccurences) {
                    maxOccurences = currentOccurences;
                    newValue = buffer[i];
                }
            } else {
                currentOccurences = 1;
            }
        }
        if (newValue != oldValue) {
            context.setNodeValue(LABEL, newValue);
        }
        context.sendToNeighbors(newValue);
        context.sendToIncomingNeighbors(newValue);
    }
}
@ValueClass
@Configuration("LabelPropagationPregelConfigImpl")
@SuppressWarnings("immutables:subtype")
public interface LabelPropagationPregelConfig extends PregelProcedureConfig, SeedConfig {
    String initialLabelProperty();
    static LabelPropagationPregelConfig of(CypherMapWrapper userInput) {
        return new LabelPropagationPregelConfigImpl(userInput);
    }
}