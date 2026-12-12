#!/usr/bin/env python3
"""Consume complete lossless RGB shots early. Only 'take' touches finish.sh's output.

From the repository root:
  python3 -u blender/metal/early.py run CACHE WORK
finish.sh takes the verified result. Unavailable or stale encodes fall back to normal compositing.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time
import uuid

FRAMES, SHOTS = 5952, 62
TITLE = "taohuayuan"
Y = "792"
COLOR = "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p"
ENCODE = """-map_metadata -1 -map_chapters -1 -c:v libx264 -pix_fmt yuv420p -threads 10
-preset slow -refs 4 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -crf 14 -g 48 -force_key_frames 4
-color_primaries bt709 -color_trc bt709 -colorspace bt709
-video_track_timescale 24000 -movflags +faststart""".split()
GRAPH = f"[0:v][1:v]overlay=x=320:y={Y}:alpha=straight:format=rgb:shortest=1,{COLOR}[full]"
OVERLAY = Path("blender/lettering/overlay.mjs")
INK = Path("film/ink.js")
FF = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror"]
BSF = ["-map", "0:v:0", "-c:v", "copy", "-bsf:v", "h264_mp4toannexb"]
POLL = 2.0


def require(condition, why):
    if not condition:
        raise ValueError(why)


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fingerprint(path):
    require(path.is_file() and not path.is_symlink(), f"missing or aliased file {path}")
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def output(cmd):
    p = sp.run(cmd, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.PIPE, check=False)
    require(p.returncode == 0 and not p.stderr,
            f"{cmd[0]} failed ({p.returncode}): {p.stderr.decode(errors='replace')[:500]}")
    return p.stdout.decode().strip()


def identity(cache, work):
    cfg = work / "render.json"
    render = json.loads(cfg.read_bytes())
    require(Path(render["cache"]).resolve() == cache and render["style"] == "real"
            and render["width"] == 1920, "wrong cache, style or width")
    cuts = cache / "cuts.txt"
    for path in [cuts, work / "film.mm", work / "light.metal"]:
        require(sha(path) == render["data"][path.name], f"render receipt mismatch: {path}")
    starts = [int(t) for t in cuts.read_text().split()]
    require(len(starts) == SHOTS and starts[0] == 1 and starts[-1] <= FRAMES and
            starts == sorted(set(starts)), "invalid shot ranges")
    spans = {f"shot-{i:02}-{lo:04}-{nxt-1:04}.mp4": nxt-lo
             for i, (lo, nxt) in enumerate(zip(starts, starts[1:] + [FRAMES + 1]), 1)}
    proof = {
        "work": str(work), "cache": str(cache), "render_sha256": sha(cfg),
        "renderer": {k: render[k] for k in ("style","width","samples","shutter")},
        "cuts_sha256": sha(cuts), "frames": FRAMES, "shots": SHOTS,
        "script_sha256": sha(Path(__file__)), "ink_sha256": sha(INK), "overlay_sha256": sha(OVERLAY),
        "graph": GRAPH, "encode": ENCODE,
        "ffmpeg": output(["ffmpeg", "-version"]), "node": output(["node", "--version"]),
    }
    return proof, spans


def probe(path, count, rgb):
    # The source is x264rgb lossless, progressive CFR with no frame reordering.
    # The silent print has B frames, so its PTS must form a permutation of the grid.
    fields = ("stream=codec_name,codec_type,width,height,pix_fmt,color_range,color_space,"
              "color_transfer,color_primaries,time_base,start_pts,duration_ts,r_frame_rate,"
              "avg_frame_rate,nb_frames,has_b_frames:packet=pts,dts,duration,size,flags")
    data = json.loads(output(["ffprobe","-v","error","-show_entries",fields,"-of","json",str(path)]))
    require(len(data["streams"]) == 1, f"unexpected extra streams: {path}")
    s = data["streams"][0]
    expected = dict(codec_name="h264",codec_type="video",width=1920,height=1080,
                    time_base="1/24000",r_frame_rate="24/1",avg_frame_rate="24/1",
                    start_pts=0, duration_ts=count*1000,nb_frames=str(count))
    if rgb:
        expected.update(pix_fmt="gbrp",color_space="gbr",color_range="pc",has_b_frames=0)
    else:
        expected.update(pix_fmt="yuv420p",color_range="tv",color_space="bt709",
                        color_transfer="bt709",color_primaries="bt709")
    for key, value in expected.items():
        require(s.get(key) == value, f"{path}: {key}={s.get(key)} expected {value}")
    packets = data["packets"]
    require(len(packets) == count and "K" in packets[0]["flags"], f"missing packets or IDR: {path}")
    start = packets[0]["dts"]
    for i, packet in enumerate(packets):
        require(packet["duration"] == 1000 and packet["dts"] == start + 1000*i and
                int(packet["size"]) > 0 and not set("CD").intersection(packet["flags"]) and
                (not rgb or packet["dts"] == packet["pts"] == i*1000),
                f"{path}: invalid packet {i}")
    if not rgb:
        require(sorted(p["pts"] for p in packets) == list(range(0, count*1000, 1000)),
                "output presentation timestamps are not a complete 24 fps timeline")


def check_parts(parts, spans, records):
    bad = [p.name for p in parts.glob("shot-*.mp4")
           if not p.name.endswith(".partial.mp4") and p.name not in spans]
    require(not bad, f"unexpected extra shot names: {bad}")
    for rec in records:
        require(fingerprint(parts / rec["name"]) == rec["file"], f"changed shot {rec['name']}")


def stop(child):
    # Only ever stop our own direct child, by its Popen handle.
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=5)
        except sp.TimeoutExpired:
            child.kill()
            child.wait()


def feed(path, sink, whole):
    """Lossless Annex B packet copy. Repeated SPS/PPS match spool.py's concat demuxer."""
    piece = hashlib.sha256()
    p = sp.Popen([*FF, "-i", str(path), *BSF, "-f", "h264", "pipe:1"], stdout=sp.PIPE)
    try:
        with p.stdout:
            for block in iter(lambda: p.stdout.read(512*1024), b""):
                require(sink.write(block) == len(block), "short pipe write")
                whole.update(block)
                piece.update(block)
        require(p.wait() == 0, f"could not unwrap {path}")
        sink.flush()
        return piece.hexdigest()
    finally:
        stop(p)


def write_status(state, record):
    record["updated"] = time.time()
    tmp = state / ".status.tmp"
    tmp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(state / "status.json")


def compose(args, identity0, spans, record, tmp):
    parts = args.work / "main"
    whole = hashlib.sha256()
    consumed = set()
    # Disable implicit timing guesses from the H.264 field rate. Every packet
    # has already been checked on the original 1/24000 timebase at 1000 ticks.
    ink = sp.Popen(["node", str(OVERLAY)], stdin=sp.DEVNULL, stdout=sp.PIPE)
    enc = None
    try:
        rgba = ink.stdout.fileno()
        cmd = [*FF, "-n", "-threads", "3", "-err_detect", "explode", "-f", "h264",
               "-framerate", "24", "-r", "24", "-raw_packet_size", "131072", "-i", "pipe:0",
               "-f", "rawvideo", "-framerate", "24", "-video_size", "1280x288",
               "-pixel_format", "rgba", "-i", f"pipe:{rgba}",
               "-filter_complex", GRAPH, "-map", "[full]", "-an", *ENCODE, str(tmp)]
        record["encoder_argv"] = cmd
        enc = sp.Popen(cmd, stdin=sp.PIPE, pass_fds=(rgba,))
        ink.stdout.close()
        for i, (name,count) in enumerate(spans.items(), 1):
            target = parts / name
            record["next"] = name
            write_status(args.state, record)
            deadline = time.monotonic() + args.shot_timeout
            while not target.exists():
                require(enc.poll() is None and ink.poll() is None, "premature end of pipe")
                require(time.monotonic() < deadline, f"timed out waiting for {name}")
                time.sleep(POLL)
            check_parts(parts, spans, record["parts"])
            before = fingerprint(target)
            probe(target, count, True)
            digest = feed(target, enc.stdin, whole)
            require(digest not in consumed, f"repeated compressed shot content: {name}")
            require(fingerprint(target) == before, f"source replaced during read: {name}")
            consumed.add(digest)
            record["parts"].append(dict(name=name, frames=count, file=before, annexb_sha256=digest))
            log(f"{i:02}/{SHOTS} supplied {name} {digest[:14]}")
        enc.stdin.close()
        require(enc.wait(timeout=240) == 0, "continuous encoder failed")
        require(ink.wait(timeout=30) == 0, "lettering process failed")
    finally:
        stop(enc)
        stop(ink)
        ink.stdout.close()
    probe(tmp, FRAMES, False)
    check_parts(parts, spans, record["parts"])
    require(identity(args.cache,args.work)[0] == identity0, "inputs or recipe changed during run")
    record.update(annexb_sha256=whole.hexdigest(), silent_sha256=sha(tmp), next=None)


def run(args):
    proof, spans = identity(args.cache, args.work)
    status = args.state / "status.json"
    if status.exists():
        old = json.loads(status.read_bytes())
        if old.get("status") == "ready" and old.get("proof") == proof:
            require(args.restart, "matching completed run exists; use take, or --restart explicitly")
    token = uuid.uuid4().hex
    record = dict(status="running", run=token, started=time.time(), proof=proof, parts=[])
    write_status(args.state, record)
    tmp = args.state / (token + ".partial.mp4")
    try:
        compose(args, proof, spans, record, tmp)
        tmp.replace(args.state / (token + ".mp4"))
        record["status"] = "ready"
        write_status(args.state, record)
        log(f"ready {token} silent SHA-256 {record['silent_sha256']}")
    except BaseException as exc:
        record.update(status="failed", error=repr(exc))
        write_status(args.state, record)
        raise


def take(args):
    require(args.recipe == [TITLE,Y,COLOR,*ENCODE], "finish.sh recipe changed")
    record = json.loads((args.state / "status.json").read_bytes())
    require(record["status"] == "ready", f"no complete run ({record['status']})")
    proof, spans = identity(args.cache, args.work)
    require(record["proof"] == proof, "cache, renderer, lettering, encoder or recipe changed")
    parts = record["parts"]
    require([(p["name"],p["frames"]) for p in parts] == list(spans.items()) and
            len({p["annexb_sha256"] for p in parts}) == SHOTS, "invalid shot manifest")
    check_parts(args.work / "main", spans, parts)
    token = uuid.UUID(hex=record["run"]).hex
    source = args.state / (token + ".mp4")
    master = args.work / "main-rgb.mp4"
    before = fingerprint(master)
    # Read the *actual* official reel, not just the list of filenames. This
    # compares compressed video bytes in order without a second full decode.
    probe(master, FRAMES, True)
    h = output([*FF, "-i", str(master), *BSF, "-f", "hash", "-hash", "sha256", "pipe:1"])
    require(h == "SHA256=" + record["annexb_sha256"], "official master differs from consumed packets")
    with tempfile.TemporaryDirectory(dir=args.work, prefix=".early-install-") as d:
        staged = Path(d) / (TITLE + "-silent.mp4")
        shutil.copyfile(source, staged)
        require(sha(staged) == record["silent_sha256"], "silent file checksum mismatch")
        probe(staged, FRAMES, False)
        check_parts(args.work / "main", spans, parts)
        require(fingerprint(master) == before and identity(args.cache,args.work)[0] == proof,
                "source or recipe changed during verification")
        staged.replace(args.work / staged.name)
    log(f"verified {token} RGB {h}, silent SHA256={record['silent_sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run","take"])
    parser.add_argument("cache", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--state", type=Path, help="default: WORK/.early-subtitled")
    parser.add_argument("--wait", type=int, default=180, help="max seconds take waits on worker lock")
    parser.add_argument("--shot-timeout", type=int, default=21600, help="producer timeout per missing shot")
    parser.add_argument("--restart", action="store_true", help="start a fresh pass after prior success")
    parser.add_argument("--recipe", nargs=argparse.REMAINDER, help="literal finish.sh parameters; must be last")
    args = parser.parse_args()
    args.cache = args.cache.resolve(strict=True)
    args.work = args.work.resolve(strict=True)
    args.state = (args.state or args.work / ".early-subtitled").resolve()
    worker = args.action == "run"
    if worker:
        args.state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (args.state / "worker.lock").open("a+" if worker else "r") as lock:
        deadline = time.monotonic() + (0 if worker else args.wait)
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                require(time.monotonic() < deadline, "early worker is busy; wait limit reached")
                time.sleep(.5)
        (run if worker else take)(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Early compositor:", error, file=sys.stderr, flush=True)
        sys.exit(1)
