import ast,struct,sys
def load(f):
    b=open(f,'rb').read(); hl=struct.unpack('<H',b[8:10])[0]; h=ast.literal_eval(b[10:10+hl].decode()); d=b[10+hl:]
    fmt={'<f8':'d','<f4':'f'}[h['descr']]; n=1
    for s in h['shape']: n*=s
    v=struct.unpack('<%d%s'%(n,fmt),d[:n*struct.calcsize(fmt)]); c=h['shape'][-1]
    if h.get('fortran_order'):
        r=h['shape'][0]; return [tuple(v[j*r+i] for j in range(c)) for i in range(r)]
    return [v[i:i+c] for i in range(0,n,c)]
def save(f,P):
    import struct
    h="{'descr': '<f4', 'fortran_order': False, 'shape': (%d, 3), }"%len(P)
    h=h+' '*(118-len(h))+'\n'
    flat=[x for p in P for x in p]
    open(f,'wb').write(b'\x93NUMPY\x01\x00'+struct.pack('<H',len(h))+h.encode()+struct.pack('<%df'%len(flat),*flat))
