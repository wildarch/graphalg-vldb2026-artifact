#catalog_1001_vt = #catalog.vertex_table<graph_oid=1000 oid=1001 labels=["evlp_vertex"] columns=[<name="orig_id" oid=1002 type=<"CHAR_STRING"> multiplicity=One>]>
#catalog_1003_et = #catalog.edge_table<graph_oid=1000 oid=1003 label="evlp_edge" src=#catalog_1001_vt trg=#catalog_1001_vt columns_by_src=[<name="_otherSideOffset" oid=1004 type=<"VERTEX_ID"> multiplicity=Any>, <name="_backEdgeOffset" oid=1005 type=<"U32"> multiplicity=Any>] columns_by_trg=[<name="_otherSideOffset" oid=1006 type=<"VERTEX_ID"> multiplicity=Any>, <name="_backEdgeOffset" oid=1007 type=<"U32"> multiplicity=Any>]>

#nvert = 50
#damping = #vec.value<<"F64"> (0.85)>
// 1.0 / n
#pr_init = #vec.value<<"F64"> (0.02)>
// teleport = (1 - damping) / n
#teleport = #vec.value<<"F64"> (0.003)>
// damping / n
#redist_factor = #vec.value<<"F64"> (0.017)>
// iterations - 2
#iter_lim = #vec.value<<"S64"> (12)>

module {
  exec.query [? = 2:"id", ? = 1:"val"] {
  ^bb0(%arg0: !exec<output_container <<<"VERTEX_ID">>, <<"F64">>, <<"CHAR_STRING">>>>):
    // out degree
    %out_degree = exec.alloc_vector size=#nvert <<<"S64">>>

    %0 = exec.alloc_rel <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>>
    %read0 = exec.lean_read_all_edges #catalog_1003_et
      -> %0 : <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>>
      vertex_offset_idx=<1>
      edge_offset_idx=<NO_SLOT_INDEX>
      column_idx=<[0, NO_SLOT_INDEX]>
    %expand0_rel = exec.alloc_rel <<<"VERTEX_ID">>, <<"VERTEX_ID">>>
    %expand0 = exec.expand_all %0 : <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>> -> %expand0_rel : <<<"VERTEX_ID">>, <<"VERTEX_ID">>> remap=<[1, 0]>
    %remap0_rel = exec.alloc_rel <<<"VERTEX_ID">>>
    %remap0 = exec.remap %expand0_rel : <<<"VERTEX_ID">>, <<"VERTEX_ID">>> -> %remap0_rel : <<<"VERTEX_ID">>> <[0]>

    %1 = exec.alloc_rel <<<"VERTEX_ID">>, <<"S64">>>
    exec.eval_expr
        %remap0_rel : <<<"VERTEX_ID">>>
        -> %1 : <<<"VERTEX_ID">>, <<"S64">>> {
        ^bb0(%arg:!phys.tuple<<<"VERTEX_ID">>>):
            %c1 = vec.constant_value <<"S64"> (1)>
            phys.eval_expr.return %c1 : <<"S64">>
        }

    %accum_degree = exec.vector_write
        %1 : <<<"VERTEX_ID">>, <<"S64">>>
        -> %out_degree : <<<"S64">>>
        index=<0>
        value=<1> ADD

    // read back out degree
    %2 = exec.alloc_rel <<<"VERTEX_ID">>, <<"S64">>>
    %3 = exec.vector_read_all
        %out_degree : <<<"S64">>>
        -> %2 : <<<"VERTEX_ID">>, <<"S64">>>
        index=<0>
        value=<1>
    exec.block %accum_degree blocks %3

    // add damping
    %4 = exec.alloc_rel <
        <<"VERTEX_ID">>,
        <<"S64">>,
        <<"F64">>>
    exec.eval_expr
        %2 : <<<"VERTEX_ID">>, <<"S64">>>
        -> %4 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"F64">>>
        {
        ^bb0(%arg:!phys.tuple<<<"VERTEX_ID">>, <<"S64">>>):
            %deg = phys.slot <1> %arg : !phys.tuple<<<"VERTEX_ID">>, <<"S64">>> -> <<"S64">>
            %degf = phys.sitofp %deg : <<"S64">> -> <<"F64">>
            %damping = vec.constant_value #damping
            %damped = phys.div %degf, %damping : <<"F64">>
            phys.eval_expr.return %damped : <<"F64">>
        }

    // Write back damped out degree
    %d = exec.alloc_vector size=#nvert <<<"F64">>>
    %d_write = exec.vector_write
        %4 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"F64">>>
        -> %d : <<<"F64">>>
        index=<0>
        value=<2> REPLACE

    // sinks
    %5 = exec.alloc_rel <
        <<"VERTEX_ID">>,
        <<"S64">>,
        <<"BOOLEAN">>>
    // Find vertices with out degree 0
    exec.eval_expr
        %2 : <<<"VERTEX_ID">>, <<"S64">>>
        -> %5 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"BOOLEAN">>>
        {
        ^bb0(%arg:!phys.tuple<<<"VERTEX_ID">>, <<"S64">>>):
            %deg = phys.slot <1> %arg : !phys.tuple<<<"VERTEX_ID">>, <<"S64">>> -> <<"S64">>
            %c0 = vec.constant_value <<"S64"> (0)>
            %cmp = phys.cmp EQ %deg %c0 : <<"S64">> -> <<"BOOLEAN">>
            phys.eval_expr.return %cmp : <<"BOOLEAN">>
        }
    %6 = exec.alloc_rel <
        <<"VERTEX_ID">>,
        <<"S64">>,
        <<"BOOLEAN">>>
    exec.filter
        %5 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"BOOLEAN">>>
        -> %6 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"BOOLEAN">>>
        <2>
    %sinks = exec.alloc_ht initial_capacity=64 <<<<"VERTEX_ID">>> -> <<<"U64">>>>
    %sinks_build = exec.aggregate_build_grouped
        %6 : <
            <<"VERTEX_ID">>,
            <<"S64">>,
            <<"BOOLEAN">>>
        group_by=<[0]>
        aggregators=[#phys<count output=1>]
        -> %sinks : <<<<"VERTEX_ID">>> -> <<<"U64">>>>

    // initial PR scores
    %7 = exec.alloc_rel <<<"VERTEX_ID">>>
    exec.lean_read_all_vertices #catalog_1001_vt -> %7 : <<<"VERTEX_ID">>> offset_idx=<0> column_idx=<[NO_SLOT_INDEX]>
    %8 = exec.alloc_rel <<<"VERTEX_ID">>, <<"F64">>>
    exec.eval_expr
        %7 : <<<"VERTEX_ID">>>
        -> %8 : <<<"VERTEX_ID">>, <<"F64">>> {
        ^bb0(%arg:!phys.tuple<<<"VERTEX_ID">>>):
            // 1.0 / n
            %init = vec.constant_value #pr_init
            phys.eval_expr.return %init : <<"F64">>
        }
    %pr = exec.alloc_vector size=#nvert <<<"F64">>>
    %new_pr = exec.alloc_vector size=#nvert <<<"F64">>>
    %init_fill = exec.vector_write
        %8 : <<<"VERTEX_ID">>, <<"F64">>>
        -> %pr : <<<"F64">>>
        index=<0>
        value=<1> REPLACE

    %9 = exec.alloc_rel <<<"S64">>>
    exec.read_constant_table %9 : <<<"S64">>> rows=1 [<CONSTANT #vec.type<"S64"> [1] (0)>]
    %loop_counter = exec.alloc_buffer <<<"S64">>>
    %loop_counter_init = exec.buffer_write %9 : <<<"S64">>> -> %loop_counter : <<<"S64">>>

    // BEGIN loop

    // redistributed from sinks
    // get all sinks
    %sinks_rel = exec.alloc_rel <<<"VERTEX_ID">>, <<"U64">>>
    %sinks_output = exec.aggregate_output_grouped
        %sinks : <<<<"VERTEX_ID">>> -> <<<"U64">>>>
        group_by=<[0]>
        aggregators=[#phys<count output=1>]
        -> %sinks_rel : <<<"VERTEX_ID">>, <<"U64">>>
    exec.block %sinks_build blocks %sinks_output
    // get PR per sink
    %sinks_pr = exec.alloc_rel <<<"VERTEX_ID">>, <<"U64">>, <<"F64">>>
    %label_read = exec.vector_read
        %sinks_rel : <<<"VERTEX_ID">>, <<"U64">>>
        %pr : <<<"F64">>>
        -> %sinks_pr : <<<"VERTEX_ID">>, <<"U64">>, <<"F64">>>
        index=<0>
        value=<2>
    exec.block %init_fill blocks %label_read
    // aggregate PR of all sinks
    %sinks_pr_agg = exec.aggregate_build
        %sinks_pr : <<<"VERTEX_ID">>, <<"U64">>, <<"F64">>>
        aggregators=[#phys<monoid SUM output=0 input=2 type=<"F64">>]
    %sinks_pr_agg_rel = exec.alloc_rel <<<"F64">>>
    %sinks_pr_output = exec.aggregate_output
        %sinks_pr_agg
        -> %sinks_pr_agg_rel : <<<"F64">>>
    exec.block %sinks_pr_agg blocks %sinks_pr_output

    // teleport + redist
    %teleport_redist = exec.alloc_rel <<<"F64">>, <<"F64">>>
    %teleport_redist_eval = exec.eval_expr
        %sinks_pr_agg_rel : <<<"F64">>>
        -> %teleport_redist : <<<"F64">>, <<"F64">>> {
        ^bb0(%arg:!phys.tuple<<<"F64">>>):
            // teleport + redist
            // teleport = (1 - damping) / n
            %teleport = vec.constant_value #teleport
            %sinks_pr_v = phys.slot <0> %arg : !phys.tuple<<<"F64">>> -> <<"F64">>
            // damping / n
            %redist_factor = vec.constant_value #redist_factor
            %redist = phys.mul %redist_factor, %sinks_pr_v : <<"F64">>
            %sum = phys.add %teleport, %redist : <<"F64">>
            phys.eval_expr.return %sum : <<"F64">>
        }

    // Broadcast to all positions in the vector
    %pr_range = exec.alloc_rel <<<"VERTEX_ID">>>
    %pr_range_gen = exec.lean_read_all_vertices #catalog_1001_vt -> %pr_range : <<<"VERTEX_ID">>> offset_idx=<0> column_idx=<[NO_SLOT_INDEX]>
    %teleport_redist_all = exec.alloc_rel <<<"VERTEX_ID">>, <<"F64">>>
    %teleport_redist_join = exec.nested_loop_join
        %pr_range : <<<"VERTEX_ID">>>,
        %teleport_redist : <<<"F64">>, <<"F64">>>
        -> %teleport_redist_all : <<<"VERTEX_ID">>, <<"F64">>>
        [<0 rhs=false>, <1 rhs=true>]
    // Write to vector
    %teleport_redist_write = exec.vector_write
        %teleport_redist_all : <<<"VERTEX_ID">>, <<"F64">>>
        -> %new_pr : <<<"F64">>>
        index=<0>
        value=<1> REPLACE

    // importance
    %edges_fact = exec.alloc_rel <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>>
    %edges_read = exec.lean_read_all_edges #catalog_1003_et -> %edges_fact : <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>> vertex_offset_idx=<1> edge_offset_idx=<NO_SLOT_INDEX> column_idx=<[0, NO_SLOT_INDEX]>
    %edges = exec.alloc_rel <<<"VERTEX_ID">>, <<"VERTEX_ID">>>
    %edges_expand = exec.expand_all %edges_fact : <[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>> -> %edges : <<<"VERTEX_ID">>, <<"VERTEX_ID">>> remap=<[1, 0]>

    %edges_pr = exec.alloc_rel <<<"VERTEX_ID">>, <<"VERTEX_ID">>, <<"F64">>>
    %edges_pr_read = exec.vector_read
        %edges : <<<"VERTEX_ID">>, <<"VERTEX_ID">>>
        %pr : <<<"F64">>>
        -> %edges_pr : <<<"VERTEX_ID">>, <<"VERTEX_ID">>, <<"F64">>>
        index=<0>
        value=<2>
    exec.block %init_fill blocks %edges_pr_read
    %edges_pr_d = exec.alloc_rel <
        <<"VERTEX_ID">>,
        <<"VERTEX_ID">>,
        <<"F64">>,
        <<"F64">>>
    %edges_d_read = exec.vector_read
        %edges_pr : <<<"VERTEX_ID">>, <<"VERTEX_ID">>, <<"F64">>>
        %d : <<<"F64">>>
        -> %edges_pr_d : <
            <<"VERTEX_ID">>,
            <<"VERTEX_ID">>,
            <<"F64">>,
            <<"F64">>>
        index=<0>
        value=<3>
    exec.block %d_write blocks %edges_d_read

    %new_pr_in = exec.alloc_rel <
        <<"VERTEX_ID">>,
        <<"VERTEX_ID">>,
        <<"F64">>,
        <<"F64">>,
        <<"F64">>>
    %new_pr_eval = exec.eval_expr
        %edges_pr_d : <
            <<"VERTEX_ID">>,
            <<"VERTEX_ID">>,
            <<"F64">>,
            <<"F64">>>
        -> %new_pr_in : <
            <<"VERTEX_ID">>,
            <<"VERTEX_ID">>,
            <<"F64">>,
            <<"F64">>,
            <<"F64">>>
        {
        ^bb0(%arg:!phys.tuple<
            <<"VERTEX_ID">>,
            <<"VERTEX_ID">>,
            <<"F64">>,
            <<"F64">>>):
            %pr_v = phys.slot
                <2>
                %arg : !phys.tuple<
                    <<"VERTEX_ID">>,
                    <<"VERTEX_ID">>,
                    <<"F64">>,
                    <<"F64">>>
                -> <<"F64">>
            %d_v = phys.slot
                <3>
                %arg : !phys.tuple<
                    <<"VERTEX_ID">>,
                    <<"VERTEX_ID">>,
                    <<"F64">>,
                    <<"F64">>>
                -> <<"F64">>
            %res = phys.div %pr_v, %d_v : <<"F64">>
            phys.eval_expr.return %res : <<"F64">>
        }
    %new_pr_write = exec.vector_write
        %new_pr_in : <
            <<"VERTEX_ID">>,
            <<"VERTEX_ID">>,
            <<"F64">>,
            <<"F64">>,
            <<"F64">>>
        -> %new_pr : <<<"F64">>>
        index=<1>
        value=<4> ADD
    exec.block %teleport_redist_write blocks %new_pr_write

    %pr_swap = exec.vector_swap %new_pr %pr : <<<"F64">>>
    exec.block %new_pr_write blocks %pr_swap

    // iter read
    %loop_counter_rel = exec.alloc_rel <<<"S64">>>
    %loop_counter_read = exec.buffer_read %loop_counter : <<<"S64">>> -> %loop_counter_rel : <<<"S64">>>

    // Iter break check.
    %counter_cond_rel = exec.alloc_rel <<<"S64">>, <<"BOOLEAN">>>
    %counter_cond = exec.eval_expr %loop_counter_rel : <<<"S64">>> -> %counter_cond_rel : <<<"S64">>, <<"BOOLEAN">>> {
    ^bb0(%arg1: !phys<tuple <<<"S64">>>>):
      %lim = vec.constant_value #iter_lim
      %cur = phys.slot <0> %arg1 :  <<<"S64">>> -> <<"S64">>
      %cmp = phys.cmp EQ %lim %cur : <<"S64">> -> <<"BOOLEAN">>
      phys.eval_expr.return %cmp : <<"BOOLEAN">>
    }

    // Iter increment
    %counter_inc_rel = exec.alloc_rel <<<"S64">>, <<"S64">>>
    %counter_inc = exec.eval_expr %loop_counter_rel : <<<"S64">>> -> %counter_inc_rel : <<<"S64">>, <<"S64">>> {
    ^bb0(%arg1: !phys<tuple <<<"S64">>>>):
      %c1 = vec.constant_value <<"S64"> (1)>
      %slot = phys.slot <0> %arg1 :  <<<"S64">>> -> <<"S64">>
      %add = phys.add %c1, %slot : <<"S64">>
      phys.eval_expr.return %add : <<"S64">>
    }
    %counter_new = exec.alloc_rel <<<"S64">>>
    %counter_remap = exec.remap %counter_inc_rel : <<<"S64">>, <<"S64">>> -> %counter_new : <<<"S64">>> <[1]>
    %counter_write = exec.buffer_write %counter_new : <<<"S64">>> -> %loop_counter :  <<<"S64">>>

    // END loop

    %loop = exec.loop
        %counter_cond_rel : <<<"S64">>, <<"BOOLEAN">>>
        break_slot=<1>
        reset=[
            %sinks_rel,
            %sinks_output,
            %sinks_pr,
            %label_read,
            %sinks_pr_agg,
            %sinks_pr_agg_rel,
            %sinks_pr_output,
            %teleport_redist,
            %teleport_redist_eval,
            %pr_range,
            %pr_range_gen,
            %teleport_redist_all,
            %teleport_redist_join,
            %teleport_redist_write,
            %edges_fact,
            %edges_read,
            %edges,
            %edges_expand,
            %edges_pr,
            %edges_pr_read,
            %edges_pr_d,
            %edges_d_read,
            %new_pr_in,
            %new_pr_eval,
            %new_pr_write,
            %pr_swap,
            %loop_counter_rel,
            %loop_counter_read,
            %counter_cond_rel,
            %counter_cond,
            %counter_inc_rel,
            %counter_inc,
            %counter_new,
            %counter_remap,
            %counter_write
        ]
            : !exec.relation<<<"VERTEX_ID">>, <<"U64">>> // sinks_rel
            , !exec.operator_idx // sinks_output
            , !exec.relation<<<"VERTEX_ID">>, <<"U64">>, <<"F64">>> // sinks_pr
            , !exec.operator_idx // label_read
            , !exec.operator_idx // sinks_pr_agg
            , !exec.relation<<<"F64">>> // sinks_pr_agg_rel
            , !exec.operator_idx // sinks_pr_output
            , !exec.relation<<<"F64">>, <<"F64">>> // teleport_redist
            , !exec.operator_idx // teleport_redist_eval
            , !exec.relation<<<"VERTEX_ID">>> // pr_range
            , !exec.operator_idx // pr_range_gen
            , !exec.relation<<<"VERTEX_ID">>, <<"F64">>> // teleport_redist_all
            , !exec.operator_idx // teleport_redist_join
            , !exec.operator_idx // teleport_redist_write
            , !exec.relation<[<<<"VERTEX_ID">>>], <<"VERTEX_ID">>> // edges_fact
            , !exec.operator_idx // edges_read
            , !exec.relation<<<"VERTEX_ID">>, <<"VERTEX_ID">>> // edges
            , !exec.operator_idx // edges_expand
            , !exec.relation<<<"VERTEX_ID">>, <<"VERTEX_ID">>, <<"F64">>> // edges_pr
            , !exec.operator_idx // edges_pr_read
            , !exec.relation<
                <<"VERTEX_ID">>,
                <<"VERTEX_ID">>,
                <<"F64">>,
                <<"F64">>> // edges_pr_d
            , !exec.operator_idx // edges_d_read
            , !exec.relation<
                <<"VERTEX_ID">>,
                <<"VERTEX_ID">>,
                <<"F64">>,
                <<"F64">>,
                <<"F64">>> // new_pr_in
            , !exec.operator_idx // new_pr_eval
            , !exec.operator_idx // new_pr_write
            , !exec.operator_idx // pr_swap
            , !exec.relation<<<"S64">>> // loop_counter_rel
            , !exec.operator_idx // loop_counter_read
            , !exec.relation<<<"S64">>, <<"BOOLEAN">>> // counter_cond_rel
            , !exec.operator_idx // counter_cond
            , !exec.relation<<<"S64">>, <<"S64">>> // counter_inc_rel
            , !exec.operator_idx // counter_inc
            , !exec.relation<<<"S64">>> // counter_new
            , !exec.operator_idx // counter_remap
            , !exec.operator_idx // counter_write
    exec.block %pr_swap blocks %loop
    exec.block %counter_write blocks %loop

    // read final scores.
    %final_read_out = exec.alloc_rel <<<"VERTEX_ID">>, <<"F64">>>
    %final_read = exec.vector_read_all
        %pr : <<<"F64">>>
        -> %final_read_out : <<<"VERTEX_ID">>, <<"F64">>>
        index=<0>
        value=<1>
    exec.block %loop blocks %final_read

    %final_out = exec.alloc_rel <<<"VERTEX_ID">>, <<"F64">>, <<"CHAR_STRING">>>
    exec.lean_read_vertices_by_offset
      %final_read_out : <<<"VERTEX_ID">>, <<"F64">>>
      -> %final_out : <<<"VERTEX_ID">>, <<"F64">>, <<"CHAR_STRING">>>
      #catalog_1001_vt offset_idx=<0> column_idx=<[2]>

    // Drain iter
    %final_counter = exec.alloc_rel <<<"S64">>>
    %final_counter_read = exec.buffer_read %loop_counter :  <<<"S64">>> -> %final_counter : <<<"S64">>>

    exec.block %loop blocks %final_counter_read

    // Query output
    exec.query_output
      %final_out : <<<"VERTEX_ID">>, <<"F64">>, <<"CHAR_STRING">>>
      -> %arg0 :  <<<"VERTEX_ID">>, <<"F64">>, <<"CHAR_STRING">>>
  }
}