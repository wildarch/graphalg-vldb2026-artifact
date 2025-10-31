WITH ALGORITHM """
func WCC(graph: Matrix<s, s, bool>) -> Matrix<s, s, bool> {
    id = Vector<bool>(graph.nrows);
    id[:] = bool(true);
    label = diag(id);
    for i in graph.nrows {
        alternatives = label;
        alternatives += graph * label;
        alternatives += graph.T * label;
        label = pickAny(alternatives);
    }
    return label;
}""" CALL WCC(..)