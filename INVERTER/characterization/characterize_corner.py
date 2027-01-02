#!/usr/bin/env python3
"""Delay and transition characterization of sky130_harshitha_inv (typical corner).

python3 characterize.py          measure only, print comparison, save CSV
python3 characterize.py --apply  also write the four tables into the typical .lib
"""
import os, re, shutil, subprocess, sys

HOME = os.path.expanduser("~")
TOOLS = HOME + "/Desktop/work/tools"
CELLDIR = TOOLS + "/openlane_working_dir/openlane/vsdstdcelldesign"
CORNER = sys.argv[1]
LIB = TOOLS + "/openlane_working_dir/openlane/designs/picorv32a/src/sky130_fd_sc_hd__%s.lib" % CORNER
MODELS = TOOLS + "/sky130_fd_pr_models/models/sky130.lib.spice"
CELL = "sky130_harshitha_inv"
VDD = 1.8

# Transistors and parasitics from the Magic extraction (SUB -> VGND, n-well -> VPWR)
DUT = """X0 Y A VGND VGND sky130_fd_pr__nfet_01v8 ad=0.262 pd=2.10 as=0.224 ps=1.98 w=0.64 l=0.23
X1 Y A VPWR VPWR sky130_fd_pr__pfet_01v8 ad=0.273 pd=2.18 as=0.245 ps=2.10 w=0.7 l=0.23
C0 Y VPWR 0.152f
C1 Y VPWR 0.00772f
C2 VPWR A 0.112f
C3 Y VGND 0.145f
C5 A VGND 0.0841f
C7 Y A 0.0759f
C9 Y VGND 0.152f
C11 A VGND 0.336f
"""

text = open(LIB).read()


def header(name, default):
    m = re.search(r"\b%s\s*:\s*(-?[0-9.]+)" % name, text)
    return float(m.group(1)) if m else default


derate = header("slew_derate_from_library", 1.0)
lo = header("slew_lower_threshold_pct_rise", 20.0) / 100
hi = header("slew_upper_threshold_pct_rise", 80.0) / 100

VDD = header("nom_voltage", None)
TEMP = header("nom_temperature", None)
PROC = {"slow": "ss", "fast": "ff"}[CORNER]
print(CORNER, PROC, VDD, "V", TEMP, "C", flush=True)

# Find the cell block by matching braces
start = text.index('cell ("%s")' % CELL)
depth, end = 0, None
for i in range(text.index("{", start), len(text)):
    depth += {"{": 1, "}": -1}.get(text[i], 0)
    if depth == 0:
        end = i + 1
        break
block = text[start:end]


def table(name):
    m = re.search(name + r'\s*\("[^"]*"\)\s*\{(.*?)values\((.*?)\)\s*;', block, re.S)
    nums = lambda s: [float(x) for x in re.findall(r"-?\d+\.\d+", s)]
    i1 = nums(re.search(r"index_1\((.*?)\)", m.group(1), re.S).group(1))
    i2 = nums(re.search(r"index_2\((.*?)\)", m.group(1), re.S).group(1))
    v = nums(m.group(2))
    return i1, i2, [v[r * len(i2):(r + 1) * len(i2)] for r in range(len(i1))]


NAMES = ["cell_rise", "cell_fall", "rise_transition", "fall_transition"]
slews, loads, _ = table("cell_rise")
old = {n: table(n)[2] for n in NAMES}
new = {n: [[0.0] * len(loads) for _ in slews] for n in NAMES}


def simulate(slew, load):
    ramp = slew * derate / (hi - lo)  # full 0-100% input ramp, ns
    fall_at = 2 + ramp + 20
    deck = f"""* characterization point
.lib "{MODELS}" {PROC}
.temp {TEMP}
VDD VPWR 0 DC {VDD}
VSS VGND 0 DC 0
VIN A 0 PWL(0 0 2n 0 {2 + ramp}n {VDD} {fall_at}n {VDD} {fall_at + ramp}n 0)
{DUT}CLOAD Y 0 {load}p
.tran 1p {fall_at + ramp + 20}n 0 2p
.control
run
meas tran cell_fall trig v(A) val={VDD / 2} rise=1 targ v(Y) val={VDD / 2} fall=1
meas tran cell_rise trig v(A) val={VDD / 2} fall=1 targ v(Y) val={VDD / 2} rise=1
meas tran fall_transition trig v(Y) val={VDD * hi} fall=1 targ v(Y) val={VDD * lo} fall=1
meas tran rise_transition trig v(Y) val={VDD * lo} rise=1 targ v(Y) val={VDD * hi} rise=1
quit
.endc
.end
"""
    path = os.path.join(CELLDIR, "char_%s_%s_%s.spice" % (CORNER, slew, load))
    with open(path, "w") as f:
        f.write(deck)
    p = subprocess.run(["ngspice", "-b", path], cwd=CELLDIR, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    out = {}
    for n in NAMES:
        m = re.search(r"^\s*%s\s*=\s*([-+0-9.eE]+)" % n, p.stdout, re.M | re.I)
        if not m:
            print(p.stdout[-2000:])
            sys.exit("Measurement %s failed at slew=%s load=%s" % (n, slew, load))
        ns = float(m.group(1)) * 1e9
        out[n] = ns / derate if "transition" in n else ns
    return out


from concurrent.futures import ThreadPoolExecutor
points = [(r, c) for r in range(len(slews)) for c in range(len(loads))]
with ThreadPoolExecutor(os.cpu_count()) as pool:
    results = pool.map(lambda p: simulate(slews[p[0]], loads[p[1]]), points)
    for k, ((r, c), res) in enumerate(zip(points, results), 1):
        for n in NAMES:
            new[n][r][c] = res[n]
        print("point %d of %d done" % (k, len(points)), flush=True)

with open(os.path.join(CELLDIR, CELL + "_char_%s.csv" % CORNER), "w") as f:
    f.write("table,input_slew_ns,load_pF,borrowed_ns,measured_ns\n")
    for n in NAMES:
        for r, s in enumerate(slews):
            for c, l in enumerate(loads):
                f.write(f"{n},{s},{l},{old[n][r][c]},{new[n][r][c]:.7f}\n")

print("\nMiddle point: slew %s ns, load %s pF" % (slews[3], loads[3]))
for n in NAMES:
    print("%-16s borrowed %.4f ns   yours %.4f ns" % (n, old[n][3][3], new[n][3][3]))

if "--apply" in sys.argv:
    backup = LIB + ".borrowed"
    if not os.path.exists(backup):
        shutil.copy(LIB, backup)
    for n in NAMES:
        rows = ", \\\n                        ".join(
            '"%s"' % ", ".join("%.7f" % x for x in row) for row in new[n])
        pattern = r'(%s\s*\("[^"]*"\)\s*\{.*?values\().*?(\)\s*;)' % n
        block = re.sub(pattern, lambda m: m.group(1) + rows + m.group(2), block, count=1, flags=re.S)
    with open(LIB, "w") as f:
        f.write(text[:start] + block + text[end:])
    print("\nUpdated " + LIB + "\nBackup: " + backup)
