"""Offline actual ONNX nearest Resize migration. Original synthetic index images only."""
import json
from resize_legacy_receipt import review


def replay():
    import onnx,onnxruntime as ort,numpy as np
    from onnx import helper as h,TensorProto as T
    cases=[]
    for shape,scales in [([8],[.5]),([8],[.75]),([8],[1.25]),([8],[1.5]),([8],[2]),([4,6],[.75,1.5]),([4,6],[1.5,.75]),([4,6],[.75,.75]),([4,6],[1.5,1.5])]:
        x=np.arange(np.prod(shape),dtype=np.float32).reshape(shape);out=[int(d*s) for d,s in zip(shape,scales)]
        plan={'shape':shape,'scales':scales,'values':x.astype(int).flatten().tolist()}
        def model(version,explicit=False):
            nodes=[];initializers=[];rank=len(shape)
            groups=[scales] if not explicit else [[s if j==i else 1 for j in range(rank)] for i,s in enumerate(scales)]
            for i,group in enumerate(groups):
                s='S'+str(i);r='R'+str(i);src='X' if i==0 else 'Z'+str(i-1);dest='Y' if i==len(groups)-1 else 'Z'+str(i)
                initializers.append(h.make_tensor(s,T.FLOAT,[rank],group));inputs=[src,s]
                if version==11:
                    initializers.append(h.make_tensor(r,T.FLOAT,[0],[]));inputs=[src,r,s]
                attrs={'mode':'nearest'}
                if explicit:attrs.update(coordinate_transformation_mode='asymmetric',nearest_mode='ceil' if scales[i]<1 else 'floor')
                nodes.append(h.make_node('Resize',inputs,[dest],**attrs))
            return h.make_model(h.make_graph(nodes,'fixture',[h.make_tensor_value_info('X',T.FLOAT,shape)],[h.make_tensor_value_info('Y',T.FLOAT,out)],initializers),opset_imports=[h.make_opsetid('',version)],ir_version=10)
        original=model(10);converted=onnx.version_converter.convert_version(original,11);results={}
        for name,m in [('original',original),('default11',model(11)),('converted',converted),('explicit_per_axis',model(11,True))]:
            onnx.checker.check_model(m);captures=[]
            for opt in (ort.GraphOptimizationLevel.ORT_DISABLE_ALL,ort.GraphOptimizationLevel.ORT_ENABLE_ALL):
                o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1;o.graph_optimization_level=opt
                y=ort.InferenceSession(m.SerializeToString(),sess_options=o,providers=['CPUExecutionProvider']).run(None,{'X':x})[0]
                assert (y==y.astype(int)).all()
                capture={'shape':list(y.shape),'values':y.astype(int).flatten().tolist()};captures.append(capture)
            if captures[0]!=captures[1]:raise ValueError('optimization-dependent result')
            results[name]=review(plan,captures[0]);results[name]['sample']=captures[0]['values'][:12]
        # Independently compare the index roster, not just declared dimensions.
        assert results['original']['matched'] and results['explicit_per_axis']['matched']
        cases.append({'shape':shape,'scales':scales,'results':results})
    return {'onnx':onnx.__version__,'onnxruntime':ort.__version__,'numpy':np.__version__,'cases':cases,'runtime_runs':len(cases)*8,'converted_changed':sum(not c['results']['converted']['matched'] for c in cases)}
if __name__=='__main__':print(json.dumps(replay(),indent=2,sort_keys=True))
