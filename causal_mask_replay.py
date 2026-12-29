"""Actual checker-valid ONNX attention models, with explicit mask materialization."""
import itertools,json
from fractions import Fraction
import numpy as np
import onnx,onnxruntime as ort
from onnx import TensorProto as T,helper as h
from onnx.reference import ReferenceEvaluator
from causal_mask_receipt import expand,uniform_values

def run(q,k,shape,values,expected,engine,opts):
    x=np.zeros((1,1,q,1),np.float32);key=np.zeros((1,1,k,1),np.float32)
    v=np.arange(k,dtype=np.float32).reshape(1,1,k,1)*6
    mask=np.array(values,dtype=bool).reshape(shape)
    node=h.make_node("Attention",["Q","K","V","M"],["Y"],is_causal=1)
    m=h.make_model(h.make_graph([node],"fixture",
        [h.make_tensor_value_info("Q",T.FLOAT,x.shape),h.make_tensor_value_info("K",T.FLOAT,key.shape),
        h.make_tensor_value_info("V",T.FLOAT,v.shape),h.make_tensor_value_info("M",T.BOOL,mask.shape)],
        [h.make_tensor_value_info("Y",T.FLOAT,x.shape)]),opset_imports=[h.make_opsetid("",25)],ir_version=10)
    onnx.checker.check_model(m,full_check=True)
    feeds={"Q":x,"K":key,"V":v,"M":mask}
    try:
        y=(ReferenceEvaluator(m) if engine=="reference" else ort.InferenceSession(
            m.SerializeToString(),sess_options=opts,providers=["CPUExecutionProvider"])).run(None,feeds)[0]
    except (ValueError,RuntimeError,ort.capi.onnxruntime_pybind11_state.Fail,ort.capi.onnxruntime_pybind11_state.InvalidArgument,ort.capi.onnxruntime_pybind11_state.NotImplemented):
        return "unavailable",None
    truth=np.array([float(Fraction(*pair)) for pair in expected],dtype=np.float32)
    return ("exact" if y.shape==x.shape and np.array_equal(y.ravel(),truth) else "different"),y.ravel().tolist()

def replay():
    ort.disable_telemetry_events();opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    counts={};examples=[]
    for q,base in itertools.product((2,3),([True]*4,[False,True,True,True],[True,False,True,False])):
        k=4
        for shape in ([k],[1,k],[1,1,k],[1,1,1,k],[q,k],[1,1,q,k]):
            # Full row masks can differ per query and must not collapse into one row.
            full=len(shape)>=2 and shape[-2]==q
            values=([bool(v if i%2==0 else not v) for i in range(q) for v in base] if full else list(base))
            p={"queries":q,"keys":k,"shape":shape,"values":values}
            expected=uniform_values(p,[6*i for i in range(k)])
            materialized=expand(p)
            for engine,variant in itertools.product(("reference","cpu"),("original","explicit")):
                observed=p if variant=="original" else materialized
                status,actual=run(q,k,observed["shape"],observed["values"],expected,engine,opts)
                counts.setdefault(engine+"/"+variant,{"exact":0,"different":0,"unavailable":0})[status]+=1
                if status!="exact" and len(examples)<10:
                    examples.append({"engine":engine,"variant":variant,"plan":p,"expected":expected,"status":status,"actual":actual})
    return {"onnx":onnx.__version__,"ort":ort.__version__,"numpy":np.__version__,"counts":counts,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2,allow_nan=False))
