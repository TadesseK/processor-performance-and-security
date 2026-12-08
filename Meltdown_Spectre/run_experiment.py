"""Collect Linux evidence and run two process-local controls on x86-64."""
import argparse
import csv
import datetime
import hashlib
import json
import os
import pathlib
import platform
import random
import statistics
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent

def read_status(path):
    try:
        return {"value":path.read_text().strip(), "error":None}
    except OSError as exc:
        return {"value":None, "error":f"{type(exc).__name__} (errno {exc.errno})"}

def command(args):
    return subprocess.run(args, text=True, capture_output=True, check=True).stdout

def rows_to_csv(name, rows):
    with name.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def run(out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise SystemExit("Choose a fresh output directory to preserve earlier observations.")
    cpu_path = pathlib.Path("/proc/cpuinfo")
    cpuinfo = read_status(cpu_path)
    first = (cpuinfo["value"] or "").split("\n\n")[0].splitlines()
    cpu = {k.strip():v.strip() for line in first if ":" in line for k,v in [line.split(":",1)]
           if k.strip() in ("model name","vendor_id","microcode","bugs")}
    base = pathlib.Path("/sys/devices/system/cpu/vulnerabilities")
    status = {key:read_status(base/key) for key in ("meltdown","spectre_v1","spectre_v2")}
    proc = read_status(pathlib.Path("/proc/self/status"))
    proc_fields = [s for s in (proc["value"] or "").splitlines() if s.startswith("Speculation")]
    lscpu = subprocess.run(["lscpu"], text=True, capture_output=True)
    pinned = None
    try:
        available = os.sched_getaffinity(0)
        pinned = min(available)
        os.sched_setaffinity(0, {pinned})
    except (AttributeError, OSError):
        pinned = None
    fields = {
        "utc":datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "os":platform.freedesktop_os_release().get("PRETTY_NAME","unknown"),
        "kernel":platform.release(), "machine":platform.machine(), "cpu":cpu,
        "cpuinfo_read_error":cpuinfo["error"], "status_files":status,
        "proc_status":proc_fields,"proc_status_read_error":proc["error"],
        "lscpu_exit":lscpu.returncode, "lscpu_message":lscpu.stderr.strip(),
        "gcc":command(["gcc","--version"]).splitlines()[0], "pinned_logical_cpu":pinned,
        "source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted((ROOT/"src").glob("*.c"))},
        "build_flags":{"default":["-O2"],"retpoline":["-O2","-mindirect-branch=thunk","-fcf-protection=none"]},
        "page_size_bytes":os.sysconf("SC_PAGE_SIZE"), "pair_order_seed":6385,
    }
    (out/"environment.json").write_text(json.dumps(fields,indent=2)+"\n")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        control = tmp/"page_control"
        command(["gcc","-O2",str(ROOT/"src/page_control.c"),"-o",str(control)])
        (out/"page_access.csv").write_text(command([str(control)]))
        binaries = {}
        symbols = {}
        for name, flags in fields["build_flags"].items():
            binary = tmp/name
            command(["gcc",*flags,str(ROOT/"src/public_dispatch.c"),"-o",str(binary)])
            symbols[name] = [line.split()[-1] for line in command(["nm",str(binary)]).splitlines()
                             if "__x86_indirect_thunk" in line]
            binaries[name] = binary
            command([str(binary)])  # one untimed warm-up process per binary
        (out/"compiler_evidence.json").write_text(json.dumps(symbols,indent=2)+"\n")
        order = [("default","retpoline"),("retpoline","default")]*6
        random.Random(6385).shuffle(order)
        rows, ratios = [], []
        for pair, names in enumerate(order,start=1):
            times = {}
            for position,name in enumerate(names,start=1):
                n,ns,check = map(int,command([str(binaries[name])]).strip().split(","))
                times[name] = ns
                rows.append(dict(pair=pair,position=position,build=name,calls=n,
                                 elapsed_ns=ns,ns_per_call=ns/n,checksum=check))
            ratios.append(times["retpoline"]/times["default"])
    rows_to_csv(out/"dispatch_timings.csv",rows)
    if len({row["checksum"] for row in rows}) != 1:
        raise RuntimeError("Public arithmetic checksums differ between runs.")
    samples = {k:[r["ns_per_call"] for r in rows if r["build"]==k] for k in binaries}
    page_rows = list(csv.DictReader((out/"page_access.csv").read_text().splitlines()))
    results = {
        "median_ns_per_call":{k:statistics.median(v) for k,v in samples.items()},
        "median_paired_ratio":statistics.median(ratios),
        "quartiles_paired_ratio":statistics.quantiles(ratios,n=4,method="inclusive")[::2],
        "pair_count":len(ratios), "pairs_slower":sum(v>1 for v in ratios),
        "checksum":str(rows[0]["checksum"]),
        "page_counts":{p:{o:sum(r["permission"]==p and r["outcome"]==o for r in page_rows)
                          for o in sorted({r["outcome"] for r in page_rows if r["permission"]==p})}
                       for p in ("readable","no-access")},
    }
    (out/"summary.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=pathlib.Path)
    run(cli.parse_args().out)
