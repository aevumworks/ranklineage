"""Guard gradient callback shape and independently qualify a known quadratic."""
import math

def guarded_gradient(jac):
    """Check every callback, not just the initial gradient. NumPy is optional
    until used. No claim that a correctly shaped finite gradient is correct.
    """
    import numpy as np
    def run(x,*args):
        shape=np.shape(x)
        if len(shape)!=1 or not shape[0]:raise ValueError("expected nonempty vector")
        value=np.asarray(jac(x,*args))
        if value.shape!=shape or value.dtype.kind not in "iuf":
            raise ValueError("gradient must be a real vector matching x")
        out=np.array(value,dtype=np.float64,copy=True)
        if not np.isfinite(out).all():raise ValueError("nonfinite gradient")
        return out
    return run

def quadratic_receipt(x, claimed_success, reported_fun, *, tolerance=1e-10):
    """Only the known unconstrained objective f(x)=sum(x_i**2), optimum 0."""
    if type(claimed_success) is not bool or not 0<tolerance<=1e-4:
        raise ValueError("receipt policy")
    if not x or not all(type(v) in (int,float) and math.isfinite(v) for v in x):
        raise ValueError("finite vector required")
    if type(reported_fun) not in (int,float) or not math.isfinite(reported_fun):
        raise ValueError("finite objective required")
    value=math.fsum(v*v for v in x)
    return {"accepted":claimed_success and value<=tolerance and abs(reported_fun-value)<=tolerance,
            "objective_agrees":abs(reported_fun-value)<=tolerance,"known_optimum_met":value<=tolerance}
