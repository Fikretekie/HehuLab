import sys,time,threading,http.server,functools,subprocess
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h=functools.partial(Q,directory="/tmp/rail")
s=http.server.ThreadingHTTPServer(("127.0.0.1",0),h);threading.Thread(target=s.serve_forever,daemon=True).start()
def page(p,sc=1):
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    g=b.new_page(viewport={"width":1280,"height":720},device_scale_factor=sc);g.on("console",lambda m:print("LOG",m.text[:300]) if m.type=="error" else None);g.on("pageerror",lambda e:print("ERR",e))
    g.goto(f"http://127.0.0.1:{s.server_port}/film.html");g.wait_for_function("window.ready",timeout=60000);return g
if __name__=="__main__":
    with sync_playwright() as p:
        t=time.time();g=page(p);print("load",round(time.time()-t))
        for x in sys.argv[1:]:
            t=time.time();g.evaluate(f"draw({x})");g.screenshot(path=f"/tmp/rail/s_{x}.jpg",type="jpeg",quality=88);print(x,round(time.time()-t,2))
