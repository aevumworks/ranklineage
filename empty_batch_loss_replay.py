import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto as T, helper as h
from onnx.reference import ReferenceEvaluator
import json
import math
from decimal import Decimal
from fractions import Fraction
from empty_batch_loss_receipt import review
ort.disable_telemetry_events()
opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1;opts.log_severity_level=4
rows=[]
for shape in [(0,5),(0,5,3),(0,5,0),(2,5,0),(2,5),(2,5,3)]:
    target=(shape[0],*shape[2:])
    x=-np.arange(np.prod(shape),dtype=np.float32).reshape(shape)/8
    t=np.zeros(target,dtype=np.int64)
    for reduction in ("none","sum","mean"):
        expected=target if reduction=="none" else ()
        g=h.make_graph([h.make_node("NegativeLogLikelihoodLoss",["x","t"],["y"],reduction=reduction)],"fixture",
            [h.make_tensor_value_info("x",T.FLOAT,shape),h.make_tensor_value_info("t",T.INT64,target)],
            [h.make_tensor_value_info("y",T.FLOAT,expected)])
        m=h.make_model(g,opset_imports=[h.make_opsetid("",22)],ir_version=9)
        onnx.checker.check_model(m,full_check=True)
        for engine in ("reference","cpu"):
            try:
                instance=ReferenceEvaluator(m) if engine=="reference" else ort.InferenceSession(m.SerializeToString(),opts,providers=["CPUExecutionProvider"])
                got=instance.run(None,{"x":x,"t":t})[0]
                # Never coerce empty outputs or nonfinite reductions to scalar zero.
                values=got.ravel().tolist()
                values=["nan" if np.isnan(v) else "inf" if np.isposinf(v) else "-inf" if np.isneginf(v) else v for v in values]
                result={"state":"returned","shape":list(got.shape),"dtype":str(got.dtype),"values":values}
            except Exception as e:
                result={"state":"unavailable","error_type":type(e).__name__}
            rows.append(dict(input_shape=shape,target_shape=target,reduction=reduction,engine=engine,expected_shape=expected,**result))
plan={"batches":[{"id":"batch-"+str(i),"shape":list((shape[0],*shape[2:]))} for i,shape in enumerate([(0,5),(0,5,3),(0,5,0),(2,5,0),(2,5),(2,5,3)])]}
receipts={}
for engine in ("reference","cpu"):
    selected=[row for row in rows if row["engine"]==engine and row["reduction"]=="none"]
    observed=[]
    for i,row in enumerate(selected):
        item={"id":"batch-"+str(i),"state":row["state"]}
        if row["state"]=="returned":
            item.update(shape=row["shape"],dtype=row["dtype"],values=[format(Decimal.from_float(v),"f") for v in row["values"]])
        observed.append(item)
    receipts[engine]=review(plan,observed)
cpu_mean=[r["values"][0] for r in rows if r["engine"]=="cpu" and r["reduction"]=="mean"]
naive=Fraction(sum(Fraction(v) for v in cpu_mean),len(cpu_mean))
ref_empty_mean=[r for r in rows if r["engine"]=="reference" and r["reduction"]=="mean" and math.prod(r["target_shape"])==0]
cpu_empty_mean=[r for r in rows if r["engine"]=="cpu" and r["reduction"]=="mean" and math.prod(r["target_shape"])==0]
if (receipts["reference"]["matched"] or receipts["reference"]["difference_count"]!=1 or
    not receipts["cpu"]["matched"] or receipts["cpu"]["loss_mean"]!="7/8" or
    receipts["cpu"]["verified_zero_element_batches"]!=4 or naive!=Fraction(11,48) or
    sum(r.get("values")==["nan"] for r in ref_empty_mean)!=3 or
    sum(r.get("values")==[0.0] for r in cpu_empty_mean)!=4):
    raise ValueError("native empty-batch boundary changed")
print(json.dumps({"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,
                  "rows":rows,"receipts":receipts,"naive_equal_batch_mean":str(naive)},sort_keys=True,indent=2))
