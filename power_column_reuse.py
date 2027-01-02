"""Reuse exact duplicate columns only for a bounded Yeo-Johnson fit_transform."""
def transform(matrix,standardize=True):
    import numpy as np
    from sklearn.preprocessing import PowerTransformer
    if (type(matrix) is not np.ndarray or matrix.dtype!=np.dtype('float64') or matrix.ndim!=2
            or matrix.shape[0]<2 or matrix.shape[1]<1 or matrix.size>2_000_000 or type(standardize) is not bool):
        raise ValueError('bounded native float64 matrix required')
    x=np.array(matrix,order='F',copy=True)
    if np.isinf(x).any() or np.isnan(x).all(axis=0).any():
        raise ValueError('infinity or entirely missing column')
    table={};selected=[];inverse=[]
    for i,col in enumerate(x.T):
        # Exact byte keys, no rounded or approximate deduplication.
        raw=col.tobytes()
        if raw not in table:
            table[raw]=len(selected);selected.append(i)
        inverse.append(table[raw])
    unique=len(selected)
    source=x if unique==x.shape[1] else np.asfortranarray(x[:,selected])
    estimator=PowerTransformer(method='yeo-johnson',standardize=standardize,copy=True)
    y=estimator.fit_transform(source)
    lambdas=estimator.lambdas_
    if unique!=x.shape[1]:
        y=y[:,inverse];lambdas=lambdas[inverse]
    return y,lambdas,dict(columns=x.shape[1],unique=unique,avoided=x.shape[1]-unique)
