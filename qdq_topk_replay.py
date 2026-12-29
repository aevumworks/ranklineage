"""Native fictional ONNX TopK/QDQ graphs. No model weights or API."""
from itertools import product
import json

from qdq_topk_receipt import expected, review


def run():
    import numpy as np
    import onnx
    from onnx import helper as h, TensorProto as T, numpy_helper
    from onnx.reference import ReferenceEvaluator
    import onnxruntime as ort
    ort.disable_telemetry_events()
    rows = list(product(range(2,11),repeat=4))
    ids = ["A","B","C","D"]
    x = np.array(rows,dtype=np.float32)/16
    nodes = [h.make_node("QuantizeLinear",["x","scale","zero"],["q"]),
             h.make_node("DequantizeLinear",["q","scale","zero"],["dq"])]
    outs = [h.make_tensor_value_info("q",T.UINT8,[None,4]),
            h.make_tensor_value_info("dq",T.FLOAT,[None,4])]
    init = [numpy_helper.from_array(np.array(.25,dtype=np.float32),"scale"),
            numpy_helper.from_array(np.array(0,dtype=np.uint8),"zero")]
    for k in (1,2,3):
        init.append(numpy_helper.from_array(np.array([k],dtype=np.int64),f"k{k}"))
        for prefix,source in (("f","x"),("q","dq")):
            nodes.append(h.make_node("TopK",[source,f"k{k}"],[f"{prefix}v{k}",f"{prefix}i{k}"],axis=1,largest=1,sorted=1))
            outs.extend([h.make_tensor_value_info(f"{prefix}v{k}",T.FLOAT,[None,k]),
                         h.make_tensor_value_info(f"{prefix}i{k}",T.INT64,[None,k])])
    graph = h.make_graph(nodes,"tiny_qdq_topk",[h.make_tensor_value_info("x",T.FLOAT,[None,4])],outs,init)
    model = h.make_model(graph,opset_imports=[h.make_opsetid("",19)],ir_version=9)
    onnx.checker.check_model(model)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    engines = [("reference",ReferenceEvaluator(model)),
               ("cpu",ort.InferenceSession(model.SerializeToString(),opts,providers=["CPUExecutionProvider"]))]
    plan = {"step_units":4,"cases":[{"scores":list(row),"ids":ids,"k":k} for k in (1,2,3) for row in rows]}
    results = []
    for name,engine in engines:
        r = dict(zip([o.name for o in outs],engine.run(None,{"x":x})))
        if r["q"].shape != (len(rows),4) or r["q"].dtype != np.uint8 or r["dq"].shape != (len(rows),4) or r["dq"].dtype != np.float32:
            raise ValueError("QDQ shape/type")
        q = np.array([expected(list(row),ids,1,4)["codes"] for row in rows],dtype=np.uint8)
        if not np.array_equal(q,r["q"]) or not np.array_equal(q.astype(np.float32)/4,r["dq"]):
            raise ValueError("QDQ values do not conform")
        observed = []
        for k in (1,2,3):
            for prefix,values in (("f",x),("q",r["dq"])):
                indices = r[f"{prefix}i{k}"]
                selected = r[f"{prefix}v{k}"]
                if (indices.shape != (len(rows),k) or indices.dtype != np.int64 or
                    selected.shape != indices.shape or selected.dtype != np.float32 or
                    np.any(indices<0) or np.any(indices>=4) or
                    not np.array_equal(selected,np.take_along_axis(values,indices,axis=1))):
                    raise ValueError("topk value/index binding")
            observed.extend({"codes":r["q"][i].tolist(),"float_ids":[ids[j] for j in r[f"fi{k}"][i]],
                "qdq_ids":[ids[j] for j in r[f"qi{k}"][i]]} for i in range(len(rows)))
        result = review(plan,observed)
        if not result["conformant"]:
            raise ValueError("native ordering differs from oracle")
        results.append({"engine":name,**result})
    example = expected([2,4,6,10],ids,1,4)
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,
            "exact_cutoff_step":example,"results":results}


if __name__ == "__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
