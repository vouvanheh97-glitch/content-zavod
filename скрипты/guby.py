"""Грубая сверка губ с голосом на Маке: движение в окне рта против громкости.
  .venv/bin/python скрипты/guby.py <ролик.mp4> x0 y0 x1 y1   окно рта на первом кадре, в точках.
Над окном должно быть 190 точек лица: по ним скрипт ведёт рот. Камера или голова сильно двигаются: цифре не верь, смотри глазами и слушай."""
import sys,cv2,numpy as np,subprocess
# рот по сетке: темнота и движение в окне рта; окно рта ведём по шаблону носа
def go(v,name,box):
    c=cv2.VideoCapture(v);fps=c.get(5);F=[]
    while 1:
        ok,f=c.read()
        if not ok:break
        F.append(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32))
    x0,y0,x1,y1=box; tp=F[0][y0-190:y0-30,x0-20:x1+20].astype(np.uint8)  # нос и глаза
    M=[];last=(x0-20,y0-190)
    for g in F:
        u=g.astype(np.uint8);X,Y=last;ax,ay=max(0,X-60),max(0,Y-60);r=cv2.matchTemplate(u[ay:Y+tp.shape[0]+60,ax:X+tp.shape[1]+60],tp,cv2.TM_CCOEFF_NORMED);_,_,_,p=cv2.minMaxLoc(r);last=(ax+p[0],ay+p[1])
        a,b=last[0]+20,last[1]+190;m=g[b:b+(y1-y0),a:a+(x1-x0)];M.append(cv2.resize(m,(60,45)))
    M=np.array(M);M/=M.mean((1,2),keepdims=True);d=np.abs(np.diff(M,axis=0)).mean((1,2));d=np.r_[d[:1],d]
    s=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",v,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout,np.float32)
    n=len(d);h=16000/fps;e=np.array([np.sqrt((s[int(i*h):int((i+1)*h)]**2).mean()+1e-12) if int((i+1)*h)<=len(s) else 0 for i in range(n)])
    k=np.ones(5)/5;d=np.convolve(d,k,'same');e=np.convolve(e,k,'same');e=np.sqrt(e)
    sil=e<np.percentile(e,95)*.35
    R=[]
    for t in np.arange(-1.6,1.61,.1):
        j=int(round(t*fps));A=d[max(0,-j):n-max(0,j)];B=e[max(0,j):n-max(0,-j)];R.append((round(float(np.corrcoef(A,B)[0,1]),2),round(float(t),1)))
    print(name,'без сдвига',R[16][0],'лучшее',max(R),f"движение рта: в паузах {d[sil].mean():.4f}, в речи {d[~sil].mean():.4f}")
if __name__=="__main__": go(sys.argv[1],sys.argv[1].split("/")[-1],tuple(map(int,sys.argv[2:6])))
