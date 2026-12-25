"""Check that the local depth model runs: .venv/bin/python scripts/tests/test_depth_model.py OUTDIR"""
import cv2,time,numpy as np,scipy,PIL,resource
print('cv2',cv2.__version__,'scipy',scipy.__version__,'pillow',PIL.__version__,'numpy',np.__version__)
im=cv2.imread('assets/source/source.png')[:,:,::-1].astype(np.float32)/255
H,W=518,924
x=(cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC)-[.485,.456,.406])/[.229,.224,.225]
x=x.transpose(2,0,1)[None].astype(np.float32)
n=cv2.dnn.readNetFromONNX('models/depth-anything-v2-small/model.onnx')
t=time.time(); n.setInput(x); d=np.squeeze(n.forward())
print(d.shape,'%.1fs'%(time.time()-t),float(d.min()),float(d.max()),'finite',np.isfinite(d).all(),'peak MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
d=(d-d.min())/(d.max()-d.min())
np.save(__import__('sys').argv[1]+'/d.npy',d)
cv2.imwrite(__import__('sys').argv[1]+'/depth_test.png',cv2.resize((d*255).astype(np.uint8),(1254,706)))
