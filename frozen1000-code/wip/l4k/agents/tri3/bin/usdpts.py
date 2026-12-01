import re, sys, numpy as np
def pts(usda, name):
    s = open(usda).read(); i = s.find(f'def Mesh "{name}"'); assert i >= 0, name
    blk = s[i:]; m = re.search(r'\n\s*point3f\[\] points = \[(.*?)\]', blk, re.S)
    return np.array([[float(x) for x in t.split(',')] for t in re.findall(r'\(([^()]*)\)', m.group(1))])
