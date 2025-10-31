package science.atlarge.graphalytics.avantgraph;

import org.apache.commons.exec.CommandLine;
import org.apache.commons.exec.DefaultExecutor;
import org.apache.commons.exec.Executor;
import org.apache.commons.exec.PumpStreamHandler;
import org.apache.commons.exec.util.StringUtils;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import science.atlarge.graphalytics.domain.graph.Graph;
import science.atlarge.graphalytics.execution.RunSpecification;

import java.io.IOException;
import java.nio.file.Paths;

/**
 * Base class for jobs that use ag-exec instead of the usual 'avantgraph' binary.
 *
 * @author Daan de Graaf
 */
public abstract class AvantgraphExecJob extends AvantgraphJob {
    private static final Logger LOG = LogManager.getLogger();

    public AvantgraphExecJob(RunSpecification runSpecification, AvantgraphConfiguration platformConfig, String inputDir,
                             String outputFile, Graph benchmarkGraph) {
        super(runSpecification, platformConfig, inputDir, outputFile, benchmarkGraph);
    }

    /**
     * Executes the platform job with the pre-defined parameters.
     *
     * @return the exit code
     * @throws IOException if the platform failed to run
     */
    public int execute() throws Exception {
        commandLine = new CommandLine(platformConfig.getAGExecPath().toFile());

        String inputDir = getInputDir();
        String outputFile = getOutputFile();

        commandLine.addArgument("--output-format=csv");
        commandLine.addArgument("--output-path=" + outputFile);

        commandLine.addArgument(inputDir);
        commandLine.addArgument(getQueryPath(runSpecification).toString());

        String commandString = StringUtils.toString(commandLine.toStrings(), " ");
        LOG.info(String.format("Execute benchmark job with command-line: [%s]", commandString));

        Executor executor = new DefaultExecutor();
        executor.setStreamHandler(new PumpStreamHandler(System.out, System.err));
        executor.setExitValue(0);

        ProcTimeLog.start();
        int code = executor.execute(commandLine);
        ProcTimeLog.end();

        if (code == 0) {
            postProcess(outputFile);
        }

        return code;
    }
}
