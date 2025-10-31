package science.atlarge.graphalytics.avantgraph.algorithms.pr;

import org.apache.commons.exec.CommandLine;
import org.apache.commons.exec.DefaultExecutor;
import org.apache.commons.exec.Executor;
import org.apache.commons.exec.PumpStreamHandler;
import org.apache.commons.exec.util.StringUtils;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import science.atlarge.graphalytics.avantgraph.AvantgraphConfiguration;
import science.atlarge.graphalytics.avantgraph.AvantgraphExecJob;
import science.atlarge.graphalytics.domain.algorithms.PageRankParameters;
import science.atlarge.graphalytics.domain.graph.Graph;
import science.atlarge.graphalytics.execution.RunSpecification;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * PageRank ag-exec job implementation for AvantGraph. This class is responsible for formatting PR-specific
 * arguments to be passed to the platform executable, and does not include the implementation of the algorithm.
 *
 * @author Daan de Graaf
 */
public final class PageRankExecJob extends AvantgraphExecJob {
    private static final Logger LOG = LogManager.getLogger();

    /**
     * Creates a new PageRankJob object with all mandatory parameters specified.
     *
     * @param platformConfig the platform configuration.
     * @param inputDir      the path to the input graph.
     */
    public PageRankExecJob(RunSpecification runSpecification, AvantgraphConfiguration platformConfig,
                           String inputDir, String outputPath, Graph benchmarkGraph) {
        super(runSpecification, platformConfig, inputDir, outputPath, benchmarkGraph);
    }

    @Override
    public Path getQueryPath(RunSpecification runSpecification) throws IOException {
        PageRankParameters params =
                (PageRankParameters) runSpecification.getBenchmarkRun().getAlgorithmParameters();
        var inputFile = platformConfig.getAlgorithmsDirectory().resolve("pr.exec.mlir");
        var inputContents = Files.readString(inputFile);
        var graph = runSpecification.getRuntimeSetup().getLoadedGraph().getFormattedGraph();
        var nvert = graph.getNumberOfVertices();
        var damping = params.getDampingFactor();
        var prInit = 1.0 / nvert;
        var teleport = (1 - damping) / nvert;
        var redistFactor = damping / nvert;
        var iterLim = params.getNumberOfIterations() - 2;

        inputContents = inputContents
                .replace("#nvert = 50", String.format("#nvert = %d", graph.getNumberOfVertices()))
                .replace("#damping = #vec.value<<\"F64\"> (0.85)>", String.format("#damping = #vec.value<<\"F64\"> (%.17f)>", damping))
                .replace("#pr_init = #vec.value<<\"F64\"> (0.02)>", String.format("#pr_init = #vec.value<<\"F64\"> (%.17f)>", prInit))
                .replace("#teleport = #vec.value<<\"F64\"> (0.003)>", String.format("#teleport = #vec.value<<\"F64\"> (%.17f)>", teleport))
                .replace("#redist_factor = #vec.value<<\"F64\"> (0.017)>", String.format("#redist_factor = #vec.value<<\"F64\"> (%.17f)>", redistFactor))
                .replace("#iter_lim = #vec.value<<\"S64\"> (12)>", String.format("#iter_lim = #vec.value<<\"S64\"> (%d)>", iterLim));
        var tmpFile = Path.of("/tmp/pr.ipr");
        Files.writeString(tmpFile, inputContents);
        return tmpFile;
    }

    @Override
    public void postProcess(String outputFile) throws IOException {
        var relabelScript = platformConfig.getAlgorithmsDirectory().resolve("pr_relabel.py");
        var commandLine = new CommandLine(relabelScript.toFile());
        commandLine.addArgument(outputFile);
        commandLine.addArgument(outputFile);

        String commandString = StringUtils.toString(commandLine.toStrings(), " ");
        LOG.info(String.format("Apply post-processing: [%s]", commandString));

        Executor executor = new DefaultExecutor();
        executor.setStreamHandler(new PumpStreamHandler(System.out, System.err));
        executor.setExitValue(0);

        if (executor.execute(commandLine) != 0) {
            throw new IllegalStateException("postprocessing failed");
        }
    }
}
