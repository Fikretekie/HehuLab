import subprocess
from playwright.sync_api import sync_playwright
f=subprocess.Popen("ffmpeg -y -loglevel error -f image2pipe -framerate 30 -c:v mjpeg -i - -vf format=yuv420p -c:v libx264 -crf 17 -preset veryfast v.tmp.mp4".split(),stdin=subprocess.PIPE)
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={"width":1920,"height":1080}); g.goto("file:///tmp/ad/ad.html"); g.evaluate("document.fonts.ready"); g.wait_for_timeout(300)
    for i in range(450): g.evaluate(f"render({i/30})"); f.stdin.write(g.screenshot(type="jpeg",quality=92))
    b.close()
f.stdin.close(); assert f.wait()==0
