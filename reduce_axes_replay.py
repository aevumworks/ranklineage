"""Actual ONNX Runtime CPU reductions with explicit empty/omitted axis semantics."""
import json
from fractions import Fraction
from reduce_axes_receipt import expected,compare

def replay():
    import onnx,onnxruntime as ort,numpy as np
    from onnx import helper,TensorProto
    rows=[]
    for shape in ([2,4],[2,2,2]):
        values=list(range(1,9));x=np.array(values,dtype=np.float32).reshape(shape)
        for operation in ("ReduceMean","ReduceSum","ReduceMax"):
            for axes in (None,[],[0],[-1]):
                for noop in (False,True):
                    for keepdims in (False,True):
                        plan=dict(shape=shape,values=values,operation=operation,axes=axes,noop=noop,keepdims=keepdims)
                        oracle=expected(**plan)
                        # Independent vectorized NumPy control over the same
                        # explicit semantics with no output declaration.
                        if not axes and noop:np_result=x
                        else:
                            axis=None if not axes else tuple(axes)
                            method={"ReduceMean":np.mean,"ReduceSum":np.sum,"ReduceMax":np.max}[operation]
                            np_result=method(x,axis=axis,keepdims=keepdims)
                        control={"shape":list(np_result.shape),"values":[str(Fraction(float(v))) for v in np_result.reshape(-1)]}
                        if not compare(plan,control)["matched"]:raise ValueError("NumPy control differs")
                        node=helper.make_node(operation,["X"] if axes is None else ["X","axes"],["Y"],keepdims=int(keepdims),noop_with_empty_axes=int(noop))
                        init=[] if axes is None else [helper.make_tensor("axes",TensorProto.INT64,[len(axes)],axes)]
                        graph=helper.make_graph([node],"fixture",[helper.make_tensor_value_info("X",TensorProto.FLOAT,shape)],
                                              [helper.make_tensor_value_info("Y",TensorProto.FLOAT,oracle["shape"])],initializer=init)
                        model=helper.make_model(graph,opset_imports=[helper.make_opsetid("",18)],ir_version=10)
                        onnx.checker.check_model(model)
                        observed=[]
                        for level in (ort.GraphOptimizationLevel.ORT_DISABLE_ALL,ort.GraphOptimizationLevel.ORT_ENABLE_ALL):
                            opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
                            opts.graph_optimization_level=level
                            s=ort.InferenceSession(model.SerializeToString(),sess_options=opts,providers=["CPUExecutionProvider"])
                            y=s.run(["Y"],{"X":x})[0]
                            capture={"shape":list(y.shape),"values":[str(Fraction(float(v))) for v in y.reshape(-1)]}
                            if not compare(plan,capture)["matched"]:raise ValueError("runtime differs: "+str(plan))
                            observed.append(capture)
                        if observed[0]!=observed[1]:raise ValueError("optimization result differs")
                        rows.append({k:v for k,v in plan.items() if k!="values"}|{"output":observed[0]})
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,"opset":18,"cases":rows,"runtime_comparisons":len(rows)*2}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
