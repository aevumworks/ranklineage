"""Native capture of four tiny checker-valid synthetic ONNX graphs."""
import hashlib
import json
import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto as T,helper as h
from onnx.reference import ReferenceEvaluator
from causal_mask_receipt import expand

def replay():
    ort.disable_telemetry_events()
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    rows=[]
    for declared in (False,True):
        plan={"values":[2,4,8],"kernel":2,"stride":2,"pads":[0,int(declared)],"ceil_mode":True,"count_include_pad":True}
        x=np.array(plan["values"],np.float32).reshape(1,1,3)
        node=h.make_node("AveragePool",["X"],["Y"],kernel_shape=[2],strides=[2],pads=plan["pads"],ceil_mode=1,count_include_pad=1)
        graph=h.make_graph([node],"pool",[h.make_tensor_value_info("X",T.FLOAT,x.shape)],[h.make_tensor_value_info("Y",T.FLOAT,[1,1,2])])
        model=h.make_model(graph,opset_imports=[h.make_opsetid("",13)],ir_version=10)
        rows.append(capture("pool-declared" if declared else "pool-ceil-only","pool",plan,model,{"X":x},opts))
    for explicit in (False,True):
        mask={"queries":2,"keys":4,"shape":[1,4],"values":[False,True,True,True]}
        plan={"mask":mask,"value_vector":[0,6,12,18]}
        wire=expand(mask) if explicit else mask
        q=np.zeros((1,1,2,1),np.float32);k=np.zeros((1,1,4,1),np.float32)
        v=np.array(plan["value_vector"],np.float32).reshape(k.shape)
        m=np.array(wire["values"],dtype=bool).reshape(wire["shape"])
        feeds={"Q":q,"K":k,"V":v,"M":m}
        node=h.make_node("Attention",list(feeds),["Y"],is_causal=1)
        graph=h.make_graph([node],"attention",[
            h.make_tensor_value_info(name,T.BOOL if name=="M" else T.FLOAT,value.shape)
            for name,value in feeds.items()],[h.make_tensor_value_info("Y",T.FLOAT,q.shape)])
        model=h.make_model(graph,opset_imports=[h.make_opsetid("",25)],ir_version=10)
        rows.append(capture("attention-explicit" if explicit else "attention-broadcast","attention",plan,model,feeds,opts))
    return {"onnx":onnx.__version__,"ort":ort.__version__,"numpy":np.__version__,"cases":rows}

def capture(label,kind,plan,model,feeds,opts):
    onnx.checker.check_model(model,full_check=True)
    raw=model.SerializeToString();outputs={}
    for engine in ("reference","cpu"):
        try:
            runner=ReferenceEvaluator(model) if engine=="reference" else ort.InferenceSession(raw,sess_options=opts,providers=["CPUExecutionProvider"])
            result=runner.run(None,feeds)[0]
        except (ValueError,RuntimeError,ort.capi.onnxruntime_pybind11_state.Fail,ort.capi.onnxruntime_pybind11_state.InvalidArgument,ort.capi.onnxruntime_pybind11_state.NotImplemented):
            outputs[engine]={"status":"unavailable"};continue
        outputs[engine]={"status":"observed","shape":list(result.shape),
                         "values":[list(float(x).as_integer_ratio()) for x in result.ravel()]}
    return {"case":label,"kind":kind,"plan":plan,"model_sha256":hashlib.sha256(raw).hexdigest(),"outputs":outputs}

if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
