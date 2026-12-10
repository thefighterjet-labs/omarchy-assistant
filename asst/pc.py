"""Exact sums, and how the computer is doing. Looks only."""
import ast, glob, json, math, operator, os, re, shutil, subprocess
from asst import controls

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
       ast.USub: operator.neg, ast.UAdd: operator.pos}
FUNCS = {"sqrt": math.sqrt, "abs": abs, "round": round, "log": math.log, "log10": math.log10, "sin": math.sin, "cos": math.cos, "tan": math.tan, "radians": math.radians, "min": min, "max": max}


def _value(n):
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return n.value
    if isinstance(n, ast.Name) and n.id in ("pi", "e"):
        return getattr(math, n.id)
    if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
        return OPS[type(n.op)](_value(n.operand))
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = _value(n.left), _value(n.right)
        if isinstance(n.op, ast.Pow) and (abs(b) > 1000 or abs(a) > 1e6):
            raise ValueError("That number is too big for me")
        return OPS[type(n.op)](a, b)
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCS and not n.keywords:
        return FUNCS[n.func.id](*map(_value, n.args))
    raise ValueError("I couldn't work out that sum. Say it another way")


def calculate(a):
    s = str(a.get("expression") or "").replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")
    s = re.sub(r"(?<=\d),(?=\d{2,3})", "", s); s = re.sub(r"(\d+(?:\.\d+)?)\s*%(?!\s*[\d(])", r"(\1/100)", s)
    try:
        v = _value(ast.parse(s[:300].strip(), mode="eval").body)
        if isinstance(v, complex) or not math.isfinite(v):
            raise ValueError("That has no answer")
    except ZeroDivisionError:
        raise ValueError("You can't divide by zero")
    except (SyntaxError, TypeError, OverflowError):
        raise ValueError("I couldn't work out that sum. Say it another way")
    return {"answer": number(v), "unit": str(a.get("unit") or "")[:30]}


def number(v):
    r = round(v, 2) if abs(v) >= 1 or v == 0 else float(f"{v:.3g}")
    return f"{int(r):,}" if r == int(r) and abs(r) < 1e15 else f"{r:,}"


def said_sum(r, a):
    u = r["unit"].strip()
    return (u + r["answer"] if u in ("₹", "$", "€", "£") else f"{r['answer']}{'%' if u == '%' else ' ' + u if u else ''}") + "."


GB = lambda b: f"{b / 1e9:.0f} GB" if b >= 1e9 else f"{b / 1e6:.0f} MB"


def disk():
    d = shutil.disk_usage(os.path.expanduser("~")); return f"Disk: {GB(d.free)} free of {GB(d.total)}, {100 * d.used / (d.used + d.free):.0f}% used."


def big_folders():
    home = os.path.expanduser("~")  # -x stays on this disk; the Windows folder is never looked into
    out = subprocess.run(["du", "-x", "-B1", "-d", "2", f"--exclude={home}/Windows", home], capture_output=True, text=True, errors="replace", timeout=60).stdout
    size = {p: int(s) for s, p in (l.split("\t", 1) for l in out.splitlines())}; total = size.pop(home, 0)
    tops = sorted((p for p in size if os.path.dirname(p) == home), key=size.get, reverse=True)[:6]; rows = []
    for p in tops:
        sub = max((q for q in size if os.path.dirname(q) == p), key=size.get, default=None)
        rows.append(f"- {os.path.basename(p)}: {GB(size[p])}" + (f", mostly {os.path.basename(sub)} with {GB(size[sub])}" if sub and size[sub] > size[p] / 2 else ""))
    return f"{disk()}\nThe home folder holds {GB(total)}. Its biggest folders:\n" + "\n".join(rows)


def performance():
    mem = {k: int(v) * 1024 for k, v in re.findall(r"^(\w+):\s+(\d+) kB", open("/proc/meminfo").read(), re.M)}
    rows = [f"Memory: {GB(mem['MemTotal'] - mem['MemAvailable'])} used of {GB(mem['MemTotal'])}. Swap used: {GB(mem['SwapTotal'] - mem['SwapFree'])}."]
    top = subprocess.run(["top", "-b", "-n", "2", "-d", "0.7", "-w", "200"], capture_output=True, text=True, timeout=10, env={**os.environ, "LC_ALL": "C"}).stdout.split("\ntop - ")[-1]
    if m := re.search(r"([\d.]+)\s*id", top):
        rows.append(f"Processor: {100 - float(m[1]):.0f}% busy.")
    cpu, ram = {}, {}
    for l in top.split("COMMAND", 1)[-1].splitlines():
        f = l.split(None, 11)
        if len(f) == 12 and f[0].isdigit() and f[11].strip() != "top":
            n = f[11].strip(); cpu[n] = cpu.get(n, 0) + float(f[8]) / os.cpu_count(); ram[n] = ram.get(n, 0) + float(f[9])
    best = lambda d: ", ".join(f"{n} {v:.0f}%" for n, v in sorted(d.items(), key=lambda x: -x[1])[:4] if v >= 1) or "nothing much"
    rows += [f"Programs using the processor most: {best(cpu)}.", f"Programs using the memory most: {best(ram)}."]
    for d in glob.glob("/sys/class/hwmon/hwmon*"):
        if open(d + "/name").read().strip() in ("k10temp", "coretemp"):
            rows.append(f"Processor temperature: {int(open(d + '/temp1_input').read()) // 1000} degrees.")
    try:
        u, t, used, total = controls.outside(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"], 8).split(", ")
        rows.append(f"Graphics card: {u}% busy, {t} degrees, {int(used) / 1024:.1f} of {int(total) / 1024:.0f} GB of its memory used.")
    except Exception as e:
        print(f"gpu status failed: {e}", flush=True)
    return "\n".join(rows)


def connections():
    w = json.loads(controls.outside(["omarchy", "network", "wifi", "status", "--json"])); b = json.loads(controls.outside(["omarchy", "bluetooth", "status", "--json"]))
    sink, level, muted = controls.volume(); out = next((k for k, v in controls.sinks().items() if v[1] == sink), "unknown")
    dev = ", ".join(str(d.get("label") or d.get("name")) for d in b.get("connected", [])) or "no device"
    return (f"Wi-Fi: {w['radio']}, " + (f"connected to {w.get('ssid')}, signal {w.get('signal')}%." if w.get("connected") else "not connected.") +
            f"\nBluetooth: {b['power']}, {dev} connected.\nSound: volume {level}%{', muted' * muted}, through {out}.\nScreen brightness: {controls.brightness()}%.")


ABOUT = {"disk_space": disk, "big_folders": big_folders, "performance": performance, "connections_and_sound": connections}


def status(a):
    return {"untrusted_content": ABOUT.get(a.get("about"), performance)()}
