"""Native no-model-weight ONNX weighted NLL fixture with independently retained targets."""
import json
from decimal import Decimal
from fractions import Fraction
from weighted_loss_receipt import review


def run():
    import numpy as np
    import onnx
    import onnxruntime as ort
    from onnx import helper as h,TensorProto as T,numpy_helper
    from onnx.reference import ReferenceEvaluator
    ort.disable_telemetry_events()
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    x=np.array([[0.,0.,0.]]*3+[[-1.,-1.,-.5]],dtype=np.float32)
    weights=np.array([0.,1.,4.],dtype=np.float32)
    fixtures=[("A",[-100,0,1,2],slice(None)),("B",[2,1,1,2],slice(None)),
              ("C",[-100,0,0,-100],slice(None)),("zero_positive",[1,1,1],slice(0,3)),
              ("A_first",[-100,0],slice(0,2)),("A_second",[1,2],slice(2,4))]
    targets={k:t for k,t,_ in fixtures}
    rows=[]
    def plan(keys):
        return {"class_weights":["0","1","4"],"ignore_index":-100,
                "batches":[{"id":k,"shape":[len(targets[k])],"targets":targets[k]} for k in keys]}
    def observed(k,values):
        return {"id":k,"state":"returned","shape":[len(values)],"dtype":"float32",
                "values":[format(Decimal.from_float(float(v)),"f") for v in values]}
    samples={"reference":{},"cpu":{}}
    for key,t,sl in fixtures:
        xx=x[sl];tt=np.array(t,dtype=np.int64)
        for reduction in ("none","sum","mean"):
            g=h.make_graph([h.make_node("NegativeLogLikelihoodLoss",["x","t","w"],["y"],reduction=reduction,ignore_index=-100)],"fixture",
                [h.make_tensor_value_info("x",T.FLOAT,list(xx.shape)),h.make_tensor_value_info("t",T.INT64,list(tt.shape))],
                [h.make_tensor_value_info("y",T.FLOAT,list(tt.shape) if reduction=="none" else [])],
                [numpy_helper.from_array(weights,"w")])
            m=h.make_model(g,opset_imports=[h.make_opsetid("",22)],ir_version=9)
            onnx.checker.check_model(m,full_check=True)
            engines=[("reference",ReferenceEvaluator(m)),("cpu",ort.InferenceSession(m.SerializeToString(),opts,providers=["CPUExecutionProvider"]))]
            for name,engine in engines:
                output=engine.run(None,{"x":xx,"t":tt})[0]
                if output.dtype!=np.float32 or output.shape!=(tt.shape if reduction=="none" else ()):
                    raise ValueError("unexpected native shape or dtype")
                if reduction=="none":
                    samples[name][key]=observed(key,output)
                    receipt=review(plan([key]),[samples[name][key]])
                    if not receipt["matched"]:raise ValueError("invalid unreduced evidence")
                else:
                    receipt=review(plan([key]),[samples[name][key]])
                    expected=receipt["loss_sum" if reduction=="sum" else "weighted_mean"]
                    if expected is None:
                        if not np.isnan(output):raise ValueError("zero-weight mean changed convention")
                    elif abs(float(output)-float(Fraction(expected)))>1e-7:
                        raise ValueError("native reduction differs from exact oracle")
                flat=output.reshape(-1)
                rows.append({"engine":name,"fixture":key,"reduction":reduction,
                    "values":["nan" if np.isnan(v) else float(v) for v in flat],
                    "negative_zero_count":int(np.sum((flat==0)&np.signbit(flat)))})
    reports={}
    for name,data in samples.items():
        a,b,c,z=[review(plan([k]),[data[k]]) for k in ("A","B","C","zero_positive")]
        part=review(plan(["A_first","A_second"]),[data["A_first"],data["A_second"]])
        if (a["weighted_mean"],b["weighted_mean"],c["metric_state"],z["weighted_mean"],part["weighted_mean"]) != ("2/5","1/5","undefined_zero_weight","0","2/5"):
            raise ValueError("fixture denominator control")
        if [Fraction(v) for v in data["A"]["values"]]!=[Fraction(v) for v in data["B"]["values"]]:
            raise ValueError("numerical tensor identity was not reproduced")
        reports[name]={"A":a,"B":b,"C":c,"zero_positive":z,"partition_A":part}
    return {"onnx":onnx.__version__,"onnxruntime":ort.__version__,"numpy":np.__version__,"rows":rows,"receipts":reports}


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
