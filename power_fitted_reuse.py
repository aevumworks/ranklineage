"""Public fitted PowerTransformer reuse without merging divergent inference inputs."""
class FittedColumnReuse:
    """Bounded float64 Yeo-Johnson fit/transform adapter (not sklearn estimator API)."""
    def __init__(self,standardize=True):
        if type(standardize) is not bool:raise ValueError('explicit boolean standardize')
        self.standardize=standardize

    @staticmethod
    def _matrix(matrix,min_rows):
        import numpy as np
        if (type(matrix) is not np.ndarray or matrix.dtype!=np.dtype('float64') or matrix.ndim!=2
                or matrix.shape[0]<min_rows or matrix.shape[1]<1 or matrix.shape[1]>4096 or matrix.size>2_000_000):
            raise ValueError('bounded native float64 matrix required')
        x=np.array(matrix,order='F',copy=True)
        if np.isinf(x).any():raise ValueError('infinite value')
        return x

    def fit(self,matrix):
        import numpy as np
        from sklearn.preprocessing import PowerTransformer
        x=self._matrix(matrix,2)
        if np.isnan(x).all(axis=0).any():raise ValueError('entirely missing training column')
        index={};groups=[];inverse=[]
        for i,col in enumerate(x.T):
            key=col.tobytes()
            if key not in index:index[key]=len(groups);groups.append([])
            g=index[key];groups[g].append(i);inverse.append(g)
        representatives=[g[0] for g in groups]
        compact=np.asfortranarray(x[:,representatives])
        model=PowerTransformer(method='yeo-johnson',standardize=self.standardize,copy=True).fit(compact)
        # Commit fitted state only after all representatives are fitted.
        self._model=model;self._groups=groups;self.n_features_in_=x.shape[1]
        self.lambdas_=model.lambdas_[inverse].copy()
        self.unique_training_columns_=len(groups)
        return self

    def transform(self,matrix):
        import numpy as np
        if not hasattr(self,'_model'):raise ValueError('fit required')
        x=self._matrix(matrix,1)
        if x.shape[1]!=self.n_features_in_:raise ValueError('inference feature count differs')
        groups=[]
        # Share inference values only when both learned state (same group)
        # and current values (same bytes) are identical.
        for original in self._groups:
            seen={};variants=[]
            for i in original:
                key=x[:,i].tobytes()
                if key not in seen:seen[key]=len(variants);variants.append([])
                variants[seen[key]].append(i)
            groups.append(variants)
        rounds=max(map(len,groups))
        if rounds*len(groups)>4*self.n_features_in_:raise ValueError("unbalanced inference schedule; use ordinary estimator")
        y=np.empty(x.shape,dtype=x.dtype,order='F')
        # Each round visits all learned models through public transform;
        # repeated filler columns for smaller groups are not delivered.
        for j in range(rounds):
            columns=[(g[j] if j<len(g) else g[0])[0] for g in groups]
            block=self._model.transform(np.asfortranarray(x[:,columns]))
            for slot,g in enumerate(groups):
                if j<len(g):
                    for i in g[j]:y[:,i]=block[:,slot]
        self.last_transform_rounds_=rounds
        self.last_distinct_group_values_=sum(map(len,groups))
        return y
