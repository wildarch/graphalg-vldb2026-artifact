WITH ALGORITHM """
func isMax(v: int, max: trop_max_int) -> bool {
  return cast<trop_max_int>(v) == max * (v != zero(int));
}
func CDLP(graph: Matrix<s, s, bool>, iteration: int) -> Matrix<s, s, bool> {
    id = Vector<bool>(graph.nrows); id[:] = bool(true);
    L = diag(id);
    for i in int(0):iterations {
        step_forward = cast<int>(graph) * cast<int>(L);
        step_backward = cast<int>(graph.T) * cast<int>(L);
        step = step_forward (.+) step_backward;
        max = reduceRows(cast<trop_max_int>(step));
        b = Vector<trop_max_int>(graph.ncols);
        b[:] = one(trop_max_int);
        max_broadcast = max * b.T;
        step_max = step (.isMax) max_broadcast;
        L = pickAny(step_max);
    }
    connected = reduceRows(graph) (.+) reduceRows(graph.T);
    isolated = Vector<bool>(graph.nrows);
    isolated<!connected>[:] = bool(true);
    L = diag(isolated) (.+) L;
    return L;
}""" CALL CDLP(..)