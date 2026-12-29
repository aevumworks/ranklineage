"""Real 1D ONNX AveragePool checker/reference/CPU vs exact independent windows."""
import itertools,json
import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto as T,helper as h
from onnx.reference import ReferenceEvaluator
from fractions import Fraction
from average_pool_receipt import windows

def replay():
    ort.disable_telemetry_events()
    options=ort.SessionOptions()
    options.intra_op_num_threads=1; options.inter_op_num_threads=1
    options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    counts={};examples=[]
    # 2/4 kernels keep many windows exact in float32; input multiples of six
    # additionally make 3-element window means integral.
    for n,k,s in ((3,2,2),(5,2,2),(5,3,2),(6,4,3)):
      for pads,ceil,include in itertools.product(([0,0],[0,1],[1,0]),(False,True),(False,True)):
        p=dict(values=[6*(i+1) for i in range(n)],kernel=k,stride=s,pads=pads,ceil_mode=ceil,count_include_pad=include)
        expected=windows(p)
        truth=np.array([float(Fraction(x["value_numerator"],x["value_denominator"])) for x in expected],dtype=np.float32)
        pool=h.make_node("AveragePool",["X"],["Y"],kernel_shape=[k],strides=[s],pads=pads,ceil_mode=int(ceil),count_include_pad=int(include))
        m=h.make_model(h.make_graph([pool],"fixture",[h.make_tensor_value_info("X",T.FLOAT,[1,1,n])],
              [h.make_tensor_value_info("Y",T.FLOAT,[1,1,len(expected)])]),opset_imports=[h.make_opsetid("",13)],ir_version=10)
        onnx.checker.check_model(m,full_check=True)
        x=np.array(p["values"],dtype=np.float32).reshape(1,1,-1)
        for engine in ("reference","cpu"):
            y=(ReferenceEvaluator(m).run(None,{"X":x}) if engine=="reference" else
               ort.InferenceSession(m.SerializeToString(),sess_options=options,providers=["CPUExecutionProvider"]).run(None,{"X":x}))[0]
            match=y.shape==(1,1,len(truth)) and np.array_equal(y.ravel(),truth)
            count=counts.setdefault(engine,{"checked":0,"wrong":0});count["checked"]+=1;count["wrong"]+=not match
            if not match and len(examples)<10:examples.append({"engine":engine,"plan":p,"expected":truth.tolist(),"actual":y.ravel().tolist()})
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,"counts":counts,"examples":examples}
if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
