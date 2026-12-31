"""Deterministic indexing into an ordered list of finite literal parameter grids.

No enumeration of the Cartesian product is needed for a single lookup.
"""
from math import prod

def _blocks(grid):
    blocks=[grid] if isinstance(grid,dict) else grid
    if not isinstance(blocks,list): raise ValueError("grid must be a mapping or list of mappings")
    result=[]
    for block in blocks:
        if not isinstance(block,dict) or any(type(k) is not str for k in block):
            raise ValueError("each grid block must have string keys")
        axes=[]
        for key,values in sorted(block.items()):
            if not isinstance(values,list) or not values or any(type(v) not in (int,str,bool,type(None)) for v in values):
                raise ValueError("each axis must be a nonempty list of literal values")
            axes.append((key,tuple(values)))
        result.append((axes,prod(len(v) for _,v in axes)))
    return result

def grid_size(grid):
    return sum(size for _,size in _blocks(grid))

def grid_at(grid,index):
    if type(index) is not int: raise TypeError("index must be an integer")
    blocks=_blocks(grid)
    total=sum(size for _,size in blocks)
    if index<0:index+=total
    if not 0<=index<total:raise IndexError("grid index out of range")
    for axes,size in blocks:
        if index>=size:
            index-=size
            continue
        result={}
        for key,values in reversed(axes):
            index,position=divmod(index,len(values))
            result[key]=values[position]
        return {k:result[k] for k,_ in axes}
    raise AssertionError("unreachable")

def review(grid,index,observed):
    try: expected={"status":"returned","value":grid_at(grid,index)}
    except IndexError: expected={"status":"out-of-range","value":None}
    if not isinstance(observed,dict) or set(observed)!={"status","value"}:
        raise ValueError("invalid observed outcome")
    # Compare literal types as well as values, avoiding True == 1.
    def same(a,b):
        if type(a) is not type(b):return False
        if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
        return a==b
    return {"accepted":same(expected,observed),"expected":expected}
