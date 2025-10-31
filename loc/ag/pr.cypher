WITH ALGORITHM """
func withDamping(degree:int, damping:real) -> real { return cast<real>(degree) / damping; }
func PageRank(graph: Matrix<s1, s1, bool>, damping: real, iterations: int) -> Vector<s1, real> {
    teleport = (real(1.0) - damping) / cast<real>(graph.nrows);
    rdiff = real(1.0);
    d_out = reduceRows(cast<int>(graph));
    d = apply(withDamping, d_out, damping);
    connected = reduceRows(graph);
    sinks = Vector<bool>(graph.nrows);
    sinks<!connected>[:] = bool(true);
    pr = Vector<real>(graph.nrows);
    pr[:] = real(1.0) / cast<real>(graph.nrows);
    for i in int(0):iterations {
        sink_pr = Vector<real>(graph.nrows);
        sink_pr<sinks> = pr;
        redist = (damping / cast<real>(graph.nrows)) * reduce(sink_pr);
        w = pr (./) d;
        pr[:] = teleport + redist;
        pr += cast<real>(graph).T * w;
    }
    return pr;
}""" CALL PR(..)