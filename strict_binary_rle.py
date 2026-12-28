"""Bounded top-down, left-right 1-indexed binary run-length validation."""
import re

TOKEN=re.compile(r"[0-9]{1,12}\Z",re.ASCII)
MAX_PIXELS=16_000_000
MAX_TEXT=2*1024*1024


def validate_shape(rle,height,width):
    if type(height) is not int or type(width) is not int or not 1<=height*width<=MAX_PIXELS or min(height,width)<1:
        raise ValueError("positive bounded raster dimensions required")
    if not isinstance(rle,str) or len(rle)>MAX_TEXT:
        raise ValueError("bounded RLE text required")


def iter_intervals(rle,height,width):
    """Yield validated intervals; the caller must exhaust the iterator."""
    validate_shape(rle,height,width)
    tokens=re.finditer(r"\S+",rle)
    previous_end=0;size=height*width
    for m in tokens:
        n=next(tokens,None)
        if n is None or not TOKEN.fullmatch(m.group()) or not TOKEN.fullmatch(n.group()):
            raise ValueError("RLE must contain complete ASCII decimal pairs")
        start,length=int(m.group()),int(n.group())
        lo=start-1;hi=lo+length
        if start<1 or length<1 or lo<previous_end or hi>size:
            raise ValueError("RLE pair outside raster, unsorted or overlapping")
        yield lo,hi
        previous_end=hi


def intervals(rle,height,width):
    return list(iter_intervals(rle,height,width))
