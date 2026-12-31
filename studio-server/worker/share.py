"""👥 Dec 25 (Fik: "if one customer: use all 4 GPUs, if two: 2 each, switching while it runs"): machines help each other.
  - every video keeps its own MAIN machine; free machines are HELPERS: they read voice parts and make AI clips for it
  - nothing is divided beforehand: before every part a machine asks "may I take this one?" (an S3 write only ONE can win)
  - a helper stops after its current part when a new customer waits (it then makes that video) or another film has fewer helpers
  - a helper that dies loses nothing: its part is made again by the main machine
S3: worker/on/<machine>.json (who does what, every 30 s) · parts_open/<job> (the film that wants help now) · parts/<job>/<run>/…"""
import json
import os
import threading
import time

FRESH = 120        # a machine that said nothing for this long is gone
MAX_HELPERS = 3    # per film
ON = os.environ.get("SHARE_GPUS", "1") != "0"


class Machines:
    """What this machine does right now, written every 30 seconds (the server counts these files too)."""

    def __init__(self, s3, bucket, prefix, me):
        self.s3, self.b, self.p, self.me = s3, bucket, prefix, me
        self.now = {"job": None, "helps": None}
        self.west, self.rate, self.lines = False, 0.0, ("queue_fast/", "queue/")  # 🏔️ (an Oregon machine says so: its price, its own line)
        self.stop = threading.Event()

    def _put(self, key, obj):
        self.s3.put_object(Bucket=self.b, Key=key, Body=json.dumps(obj, ensure_ascii=False).encode(), ContentType="application/json")

    def get(self, key):
        try:
            return json.loads(self.s3.get_object(Bucket=self.b, Key=key)["Body"].read())
        except Exception:
            return None

    def keys(self, prefix):
        out = []
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.b, Prefix=prefix):
            out += [o["Key"] for o in page.get("Contents", [])]
        return out

    def say(self, **kw):
        self.now.update(kw)
        try:
            self._put(f"{self.p}worker/on/{self.me}.json", {**self.now, "at": time.time()})
        except Exception:
            pass

    def start(self):
        self.say()

        def beat():
            while not self.stop.wait(30):
                self.say()
        threading.Thread(target=beat, daemon=True).start()

    def bye(self):
        self.stop.set()
        try:
            self.s3.delete_object(Bucket=self.b, Key=f"{self.p}worker/on/{self.me}.json")
        except Exception:
            pass

    def others(self):
        """{machine: {"job", "helps"}} of every machine that is alive (this one too)."""
        out = {}
        for k in self.keys(f"{self.p}worker/on/"):
            x = self.get(k)
            if x and time.time() - float(x.get("at", 0)) < FRESH:
                out[k.rsplit("/", 1)[-1][:-5]] = x
        return out

    def alive(self, who):
        x = self.get(f"{self.p}worker/on/{who}.json")
        return bool(x and time.time() - float(x.get("at", 0)) < FRESH)

    def waiting(self):
        """Does a customer's video wait in line?"""
        return any(self.s3.list_objects_v2(Bucket=self.b, Prefix=f"{self.p}{q}", MaxKeys=1).get("KeyCount") for q in self.lines)


class Film:
    """The parts of one film (one run of it: 🔁 Try again starts a new run)."""

    def __init__(self, machines, jid, run):
        self.m, self.jid, self.run, self.about, self.usd = machines, jid, str(run), {}, 0.0
        self.root = f"{machines.p}parts/{jid}/{run}/"
        self.door = f"{machines.p}parts_open/{jid}"

    # ---- both sides
    def take(self, kind, pid):
        """True for exactly one machine."""
        try:
            self.m.s3.put_object(Bucket=self.m.b, Key=f"{self.root}claim/{kind}/{pid}", Body=self.m.me.encode(), IfNoneMatch="*")
            return True
        except Exception as e:
            if any(x in str(e) for x in ("PreconditionFailed", "412", "ConditionalRequestConflict")):
                return False
            raise

    def taken(self, kind):
        return {k.rsplit("/", 1)[-1] for k in self.m.keys(f"{self.root}claim/{kind}/")}

    def finished(self, kind):
        return {k.rsplit("/", 1)[-1] for k in self.m.keys(f"{self.root}done/{kind}/")}

    # ---- the main machine
    def open(self, stage, **kw):
        self.about.update(kw)  # (clips to come, 🚀 Fast: said once, kept for every stage)
        self.m._put(self.door, {"run": self.run, "stage": stage, "by": self.m.me, "at": time.time(), **self.about})

    def post(self, kind, tasks, **kw):
        self.m._put(f"{self.root}todo/{kind}.json", {"tasks": tasks})
        self.open(kind, **kw)

    def close(self):
        try:
            self.m.s3.delete_object(Bucket=self.m.b, Key=self.door)
        except Exception:
            pass

    def clean(self):
        """At the end: helpers' seconds (for our cost; .usd = what they cost, each at its own price), then the parts are deleted. → (seconds, machines)
        The parts of earlier runs too (AWS took the main machine back)."""
        self.close()
        sec, who, all_ = 0, set(), self.m.keys(f"{self.m.p}parts/{self.jid}/")
        try:
            for k in all_:
                if "/cost/" not in k:
                    continue
                name, _, rate = k.rsplit("/", 1)[-1].partition("@")
                sec += int(name.split("_")[0])
                self.usd += int(name.split("_")[0]) / 3600 * float(rate or 2.24)
                who.add(name.split("_", 2)[2])
            for k in all_:
                self.m.s3.delete_object(Bucket=self.m.b, Key=k)
        except Exception:
            pass
        return sec, len(who)

    def collect(self, kind, want, fetch, limit=30 * 60, every=3):
        """Wait for the parts other machines took. want = part ids. fetch(pid, note) gets one finished part.
        → the ids that must be made here (their machine is gone, or it could not make them)."""
        left, mine, t = set(want), set(), time.time()
        while left:
            for pid in sorted(left & self.finished(kind)):
                note = self.m.get(f"{self.root}done/{kind}/{pid}") or {}
                try:
                    if not note.get("ok"):
                        raise RuntimeError(note.get("why") or "not made")
                    fetch(pid, note)
                except Exception:
                    mine.add(pid)
                left.discard(pid)
            late = time.time() - t > limit
            for pid in sorted(left):
                try:
                    who = self.m.s3.get_object(Bucket=self.m.b, Key=f"{self.root}claim/{kind}/{pid}")["Body"].read().decode()
                except Exception:
                    who = ""
                if late or not who or who == self.m.me or not self.m.alive(who):
                    if pid in self.finished(kind):
                        continue  # it came in this very moment
                    left.discard(pid)
                    mine.add(pid)
            if left:
                time.sleep(every)
        return mine

    # ---- a helper
    def todo(self, kind):
        return (self.m.get(f"{self.root}todo/{kind}.json") or {}).get("tasks") or []

    def done(self, kind, pid, file=None, **note):
        if file:
            self.m.s3.upload_file(str(file), self.m.b, f"{self.root}files/{kind}/{pid}")
        self.m._put(f"{self.root}done/{kind}/{pid}", note)

    def get_file(self, kind, pid, to):
        self.m.s3.download_file(self.m.b, f"{self.root}files/{kind}/{pid}", str(to))

    def cost(self, seconds):
        try:
            self.m.s3.put_object(Bucket=self.m.b, Key=f"{self.root}cost/{int(seconds)}_{int(time.time())}_{self.m.me}@{self.m.rate or 2.24}", Body=b"")
        except Exception:
            pass

    def still_open(self):
        d = self.m.get(self.door)
        return bool(d and d.get("run") == self.run)


def choose(machines):
    """The film this free machine should help: 🚀 Fast first, then the one with the fewest helpers. → (Film, door) or None"""
    doors = []
    on = machines.others()
    for k in machines.keys(f"{machines.p}parts_open/"):
        d = machines.get(k)
        jid = k.rsplit("/", 1)[-1]
        if not d or (d.get("west") and not machines.west and not d.get("virginia")):  # 🏔️ a film of Oregon: Virginia only helps when there is much 3D
            continue
        if not any(x.get("job") == jid for x in on.values()):  # its main machine is gone
            if time.time() - float(d.get("at", 0)) > 1800:
                machines.s3.delete_object(Bucket=machines.b, Key=k)
            continue
        n = sum(1 for w, x in on.items() if x.get("helps") == jid and w != machines.me)
        if n < MAX_HELPERS:
            doors.append((0 if d.get("fast") else 1, n, jid, d))
    if not doors:
        return None
    _, _, jid, d = sorted(doors, key=lambda x: x[:3])[0]
    return Film(machines, jid, d["run"]), d


def should_leave(machines, jid):
    """A helper asks this before every new part: does a new customer wait, or has another film 2 helpers less?"""
    if machines.waiting():
        return True
    on = machines.others()
    count = lambda j: sum(1 for x in on.values() if x.get("helps") == j)
    here = count(jid)
    open_ = [k.rsplit("/", 1)[-1] for k in machines.keys(f"{machines.p}parts_open/")]
    return any(j != jid and any(x.get("job") == j for x in on.values()) and here - count(j) >= 2 for j in open_)
