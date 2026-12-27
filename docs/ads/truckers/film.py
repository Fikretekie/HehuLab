import subprocess,sys,os
from playwright.sync_api import sync_playwright
a,b_,n=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
f=subprocess.Popen(f"ffmpeg -y -loglevel error -f image2pipe -framerate 30 -c:v mjpeg -i - -vf format=yuv420p -c:v libx264 -crf 18 -preset veryfast -threads 1 {n}.tmp.mp4".split(),stdin=subprocess.PIPE)
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1920,"height":1080}); g.goto("file:///tmp/ad2/ad.html"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(400)
    for i in range(a,b_): g.evaluate(f"render({i/30})"); f.stdin.write(g.screenshot(type="jpeg",quality=92))
    b.close()
f.stdin.close(); assert f.wait()==0; os.rename(n+".tmp.mp4",n+".mp4")
