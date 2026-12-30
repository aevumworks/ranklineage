"""Actual ONNX CPU Softmax version conversion versus changing only the opset."""
import json
from softmax_migration_receipt import expected,review

def replay():
    import onnx,onnxruntime as ort,numpy as np
    from onnx import helper,TensorProto
    cases=[]
    for shape in ([2,3],[2,2,3],[2,2,2,3]):
        values=[(i%7)-3 for i in range(int(np.prod(shape)))]
        x=np.array(values,dtype=np.float32).reshape(shape)
        for axis in [None,*range(len(shape)), -1]:
            p11={"shape":shape,"values":values,"axis":axis,"opset":11}
            p13={**p11,"opset":13}
            def make(opset):
                node=helper.make_node("Softmax",["X"],["Y"],**({} if axis is None else {"axis":axis}))
                g=helper.make_graph([node],"fixture",[helper.make_tensor_value_info("X",TensorProto.FLOAT,shape)],[helper.make_tensor_value_info("Y",TensorProto.FLOAT,shape)])
                return helper.make_model(g,opset_imports=[helper.make_opsetid("",opset)],ir_version=10)
            m=make(11);naive=make(13);converted=onnx.version_converter.convert_version(m,13)
            # Independent reshaped NumPy reference for version 11; axis
            # normalization on original tensor for version 13.
            for op,plan in ((11,p11),(13,p13)):
                a=expected(**plan)["effective_axis"]
                z=x.astype(np.float64)
                if op==11:z=z.reshape(int(np.prod(shape[:a])),int(np.prod(shape[a:])));aa=1
                else:aa=a
                e=np.exp(z-np.max(z,axis=aa,keepdims=True))
                ref=(e/e.sum(axis=aa,keepdims=True)).reshape(shape)
                if not review(plan,{"shape":shape,"values":ref.reshape(-1).tolist()})["matched"]:
                    raise ValueError("independent NumPy reference")
            results={}
            for name,model,plan in (("original",m,p11),("naive",naive,p13),("converted",converted,p11)):
                onnx.checker.check_model(model)
                outputs=[]
                for opt in (ort.GraphOptimizationLevel.ORT_DISABLE_ALL,ort.GraphOptimizationLevel.ORT_ENABLE_ALL):
                    o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.graph_optimization_level=opt
                    s=ort.InferenceSession(model.SerializeToString(),sess_options=o,providers=["CPUExecutionProvider"])
                    y=s.run(["Y"],{"X":x})[0]
                    capture={"shape":list(y.shape),"values":list(map(float,y.reshape(-1)))}
                    if not review(plan,capture)["matched"]:raise ValueError("runtime reference agreement")
                    outputs.append(capture)
                if max(abs(a-b) for a,b in zip(outputs[0]["values"],outputs[1]["values"]))>1e-6:
                    raise ValueError("optimization comparison")
                results[name]=outputs[0]
            err=max(abs(a-b) for a,b in zip(results["original"]["values"],results["naive"]["values"]))
            conv=max(abs(a-b) for a,b in zip(results["original"]["values"],results["converted"]["values"]))
            cases.append({"shape":shape,"axis":axis,"naive_matches_original":err<=1e-6,
                          "converted_matches_original":conv<=1e-6,
                          "naive_max_abs_difference":round(err,6),
                          "converter_nodes":[n.op_type for n in converted.graph.node]})
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,"cases":cases,
            "runtime_comparisons":len(cases)*6,"naive_changed":sum(not c["naive_matches_original"] for c in cases)}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
