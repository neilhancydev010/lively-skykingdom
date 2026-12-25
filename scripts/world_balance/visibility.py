"""How visible each animal is. visibility.py ASSETS FRAMES OFF: rendered frames with animals against the same frames without, every tenth frame."""
import cv2,numpy as np,json,sys
Q=sys.argv[1] if len(sys.argv)>1 else 'wildlife'; fr=sys.argv[2] if len(sys.argv)>2 else 'renders/preview/phase07_75/frames'; off=sys.argv[3] if len(sys.argv)>3 else 'renders/preview/phase07_5/off'
L=np.array([.0722,.7152,.2126]); B=json.load(open(f'assets/{Q}/boxes.json'))

print('group         size px  coverage  |light diff| (0-255)  colour diff  visible in % of frames (>12/255)')
for n,(x0,y0,x1,y1) in B.items():
    A=np.load(f'assets/{Q}/seq/{n}.npy',mmap_mode='r'); r=[]
    for f in range(1,151,10):
        a=np.asarray(A[f-1][...,3],'f4'); v=cv2.imread(f'{fr}/{f:04d}.png',-1)[y0:y1,x0:x1,:3]/257.; o=cv2.imread(f'{off}/{f:04d}.png',-1)[y0:y1,x0:x1,:3]/257.
        k,lab,st,_=cv2.connectedComponentsWithStats((a>.12).astype('u1'))
        for i in range(1,k):
            m=(lab==i)&(a>.35)
            if m.sum()<2: r.append((max(st[i][2:4]),0,0,0)); continue
            r.append((max(st[i][2:4]),a[m].mean(),np.percentile(abs((v-o)@L)[m],75),np.percentile(np.abs(v-o).max(-1)[m],75)))
    r=np.array(r); print(f'{n:13s} {r[:,0].mean():5.1f}   {r[:,1].mean():.2f}      {r[:,2].mean():5.1f}               {r[:,3].mean():5.1f}        {100*(r[:,2]>12).mean():.0f}')
