import sys,subprocess
from film import page
from playwright.sync_api import sync_playwright
a,b,n=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
with sync_playwright() as p:
    g=page(p);f=subprocess.Popen(f"ffmpeg -y -loglevel error -f image2pipe -framerate 30 -c:v mjpeg -i - -vf format=yuv420p -c:v libx264 -crf 18 -preset veryfast {n}.part.mp4".split(),stdin=subprocess.PIPE)
    for i in range(a,b):
        g.evaluate(f"draw({i/30})");f.stdin.write(g.screenshot(type="jpeg",quality=92))
        if i%60==0:print(n,i,flush=True)
    f.stdin.close();assert f.wait()==0
import os;os.rename(n+".part.mp4",n+".mp4");print("DONE",n)
