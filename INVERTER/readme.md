# Custom Sky130 Inverter in PicoRV32 using OpenLANE

A custom standard cell, `sky130_harshitha_inv`, taken from a Magic layout to a placed instance inside the PicoRV32 RISC-V core.

## Cell details

| Item | Value |
|---|---|
| NMOS W/L | 0.64 / 0.23 µm (≈ 2.78) |
| PMOS W/L | 0.70 / 0.23 µm (≈ 3.04) |
| Cell size | 1.38 × 2.72 µm |
| Site | `unithd` |
| Pins | `A`, `Y`, `VPWR`, `VGND` |

## Tools

Magic (layout, DRC, extraction), ngspice (simulation), OpenLANE v0.21 / `openlane 0.9` (synthesis, floorplan, placement), SkyWater sky130A PDK.

## Process overview

```mermaid
flowchart TD
    subgraph P1 [Phase 1: Standard Cell & IP Library Generation]
        A[Cell Layout<br/>Magic / Virtuoso] --> B[DRC / LVS &<br/>Parasitic Extraction]
        B --> C[LEF Abstract & GDS Full]
        B --> D[SPICE Netlist & Simulation<br/>Ngspice / HSPICE]
        D --> E[Liberty .lib<br/>Characterization]
    end

    subgraph P2 [Phase 2: ASIC Digital Implementation RTL-to-GDSII]
        F[Liberty .lib + RTL Code Integration] --> G[Logic Synthesis<br/>Yosys / Design Compiler]
        G --> H[Floorplanning<br/>Die Area, I/O, Power Grid]
        H --> I[Placement<br/>Standard Cells + CTS + Routing]
        I --> J[Sign-Off Verification<br/>STA, DRC, LVS, Gate-Level Sim]
    end

    C -->|Physical Views| F
    E -->|Timing & Power Views| F
```


Paths used below:

```bash
OL=~/Desktop/work/tools/openlane_working_dir/openlane
PDK=~/Desktop/work/tools/openlane_working_dir/pdks
D=$OL/designs/picorv32a
```

## 1. Get the reference files

The layout starts from the inverter in the reference repository, which also provides the Magic tech file and libraries.

```bash
cd $OL
git clone https://github.com/nickson-jose/vsdstdcelldesign.git
cd vsdstdcelldesign
```

## 2. Layout

The inverter was drawn and resized in Magic as `sky130_harshitha_inv.mag`.

```bash
magic -T ./libs/sky130A.tech sky130_harshitha_inv.mag &
```

Standard cell rules followed: height 2.72 µm, width a multiple of 0.46 µm, signal pins on routing tracks, power rails at the top and bottom.

## 3. DRC check and fixes

Check in the tkcon window. `drc(full)` matters, as Magic opens in `drc(fast)`.

```tcl
drc style drc(full)
select top cell
drc check
drc catchup
drc count
drc why
```

The first check showed 73 error tiles. Causes: taps too close to the transistors, missing poly end caps, thin diffusion and li1 shapes, li1 close to the rails, and N-well spacing.

The following commands are specific to this layout.

**Round 1: taps, rails, poly end caps, notches**

```tcl
select top cell
edit
box values -0.20um -0.15um 1.50um 0.14um
erase psubdiff,psubdiffcont
box values -0.20um 2.60um 1.50um 2.90um
erase nsubdiff,nsubdiffcont
box values 0um -0.15um 1.46um 0.21um
paint locali
box values -0.20um 2.58um 1.43um 2.90um
paint locali
box values 0.49um 0.13um 0.72um 0.26um
paint poly
box values 0.49um 2.50um 0.72um 2.63um
paint poly
box values 0.70um 0.22um 1.25um 0.38um
erase locali
box values 0.70um 2.41um 1.25um 2.57um
erase locali
box values 0.10um 0.21um 0.45um 0.26um
paint locali
box values 0.10um 2.50um 0.45um 2.58um
paint locali
save sky130_harshitha_inv_fix1
```

**Round 2: fill diffusion and li1 shapes** (with `sky130_harshitha_inv_fix1.mag` open)

```tcl
select top cell
edit
box values 0.08um 1.80um 0.49um 2.50um
paint pdiff
box values 0.72um 1.80um 1.11um 2.50um
paint pdiff
box values 0.10um 0.26um 0.49um 0.90um
paint ndiff
box values 0.72um 0.26um 1.13um 0.90um
paint ndiff
box values 0.06um 1.69um 0.51um 1.86um
erase locali
box values 0.10um 1.86um 0.44um 2.58um
paint locali
box values 0.76um 1.80um 1.10um 2.41um
paint locali
box values 0.10um 0.21um 0.45um 0.85um
paint locali
box values 0.78um 0.38um 1.13um 0.90um
paint locali
save sky130_harshitha_inv_fix2
```

**Round 3: N-well, input contact, output pin**

```tcl
box values -0.20um 1.14um 1.57um 1.24um
erase nwell
box values 0.14um 1.55um 0.42um 1.61um
erase polycont
paint poly
paint locali
box values 0.88um 1.69um 1.10um 1.80um
paint locali
box values 1.29um 1.18um 1.33um 1.69um
erase locali
save sky130_harshitha_inv_fix3
```

Rename the fixed version:

```bash
cp -n sky130_harshitha_inv.mag sky130_harshitha_inv_original.mag
cp sky130_harshitha_inv_fix3.mag sky130_harshitha_inv.mag
magic -T ./libs/sky130A.tech sky130_harshitha_inv.mag &
```

**Final trim at the left cell edge**

```tcl
drc style drc(full)
select top cell
edit
box values 0.08um 0.26um 0.14um 2.50um
erase ndiff,pdiff
box values 0.06um 1.18um 0.09um 1.69um
erase locali
select top cell
drc check
drc catchup
drc why
```

**Result:** only `LU.2` and `LU.3` (distance to tap) remain on the standalone cell. Tap cells are added during floorplan.

<img width="1852" height="863" alt="image" src="https://github.com/user-attachments/assets/08641687-5d6b-4b90-ab03-7018171c1ced" />


## 4. Export LEF and GDS

LEF gives the placer the cell size and pins. GDS holds the full geometry. In tkcon:

```tcl
save sky130_harshitha_inv
lef write sky130_harshitha_inv.lef
gds write sky130_harshitha_inv.gds
```

<img width="1853" height="674" alt="image" src="https://github.com/user-attachments/assets/70318ecf-7210-40f6-8825-0f42d92c1ed4" />


## 5. SPICE extraction and simulation

In tkcon:

```tcl
extract all
ext2spice cthresh 0 rthresh 0
ext2spice
```

Keep the raw extraction, then write a netlist with PDK model names and the transistor bodies tied to the rails:

```bash
cp sky130_harshitha_inv.spice sky130_harshitha_inv_extracted_raw.spice

cat > sky130_harshitha_inv.spice << 'EOF'
* Edited from Magic extraction of sky130_harshitha_inv

.subckt sky130_harshitha_inv A Y VPWR VGND
X0 Y A VGND VGND sky130_fd_pr__nfet_01v8 ad=0.262 pd=2.10 as=0.224 ps=1.98 w=0.64 l=0.23
X1 Y A VPWR VPWR sky130_fd_pr__pfet_01v8 ad=0.273 pd=2.18 as=0.245 ps=2.10 w=0.7 l=0.23
.ends
EOF
```

The testbench `sky130_harshitha_inv_tb.spice` applies a 0 to 1.8 V pulse on `A` with a 10 fF load. Correct the two swapped measurement names (run once), then simulate:

```bash
sed -i.bak -e 's/meas tran output_low /meas tran output_when_low_in /' -e 's/meas tran output_high /meas tran output_low /' -e 's/meas tran output_when_low_in /meas tran output_high /' sky130_harshitha_inv_tb.spice
ngspice sky130_harshitha_inv_tb.spice
```

At the ngspice prompt:

```
plot v(A) v(Y)
```

`Y` should be the inverse of `A`.

<img width="1600" height="769" alt="image" src="https://github.com/user-attachments/assets/554391e4-9199-4594-a70d-08e612c9f5ce" />


## 6. Add the cell to PicoRV32

**Copy the LEF, GDS and libraries**

```bash
cp sky130_harshitha_inv.lef sky130_harshitha_inv.gds $D/src/
cp libs/sky130_fd_sc_hd__* $D/src/
```

**Rename the cell in the Liberty files**

```bash
cd $D/src
for f in typical fast slow; do
  sed -i.bak 's/cell ("sky130_vsdinv")/cell ("sky130_harshitha_inv")/' sky130_fd_sc_hd__$f.lib
done
```

**Blackbox declaration** (`sky130_harshitha_inv.v`)

```verilog
(* blackbox *)
module sky130_harshitha_inv (
    input A,
    output Y
);
endmodule
```

**Instance in `picorv32a.v`**

```verilog
(* keep *) wire custom_inv_out;
(* keep *) sky130_harshitha_inv custom_inv (
    .A(resetn),
    .Y(custom_inv_out)
);
```

Power pins are not connected in RTL.

**Lines in `config.tcl`**

```tcl
set ::env(VERILOG_FILES) [list "./designs/picorv32a/src/picorv32a.v" "./designs/picorv32a/src/sky130_harshitha_inv.v"]
set ::env(EXTRA_LEFS) [list "$::env(DESIGN_DIR)/src/sky130_harshitha_inv.lef"]
set ::env(EXTRA_GDS_FILES) [list "$::env(DESIGN_DIR)/src/sky130_harshitha_inv.gds"]
set ::env(LIB_SYNTH) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__typical.lib"
set ::env(LIB_TYPICAL) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__typical.lib"
set ::env(LIB_FASTEST) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__fast.lib"
set ::env(LIB_SLOWEST) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__slow.lib"
```

## 7. Synthesis, floorplan and placement

```bash
cd $OL
docker
```

`docker` is the lab alias that starts the OpenLANE container. Inside it:

```tcl
./flow.tcl -interactive
package require openlane 0.9
prep -design picorv32a -tag harshitha_run -overwrite
run_synthesis
init_floorplan
place_io
tap_decap_or
run_placement
```

`-overwrite` replaces any earlier results with the same tag.

## 8. Verification

```bash
cd $D/runs/harshitha_run
grep -cE '^ *sky130_harshitha_inv ' results/synthesis/*.v
grep -A3 'sky130_harshitha_inv custom_inv' results/synthesis/picorv32a.synthesis.v
grep 'MACRO sky130_harshitha_inv' tmp/merged.lef
grep ' custom_inv sky130_harshitha_inv' results/placement/picorv32a.placement.def
```

- 1622 instances of the cell in the netlist, including `custom_inv`.
- DEF entry: `custom_inv sky130_harshitha_inv + PLACED ( 211140 13600 ) N`

<img width="1857" height="151" alt="image" src="https://github.com/user-attachments/assets/96b6df98-fdd7-47f7-b2e1-220de208a718" />

<img width="1856" height="117" alt="image" src="https://github.com/user-attachments/assets/be5a2cab-41bd-465b-9e30-185518b824c5" />


## 9. View the placement in Magic

```bash
cd $D/runs/harshitha_run/results/placement
magic -T $PDK/sky130A/libs.tech/magic/sky130A.tech &
```

In tkcon:

```tcl
cd /home/vsduser/Desktop/work/tools/openlane_working_dir/openlane/designs/picorv32a/runs/harshitha_run/results/placement
lef read ../../tmp/merged.lef
def read picorv32a.placement.def
box values 211.14um 13.60um 212.52um 16.32um
findbox zoom
select cell custom_inv
expand
```

This view comes from the LEF, so it shows the outline and pins, not the transistors.

<img width="1855" height="911" alt="image" src="https://github.com/user-attachments/assets/f22f9e2c-8fea-4aa4-b9e1-26c1061d82d0" />


##  Problems faced and solutions

| Problem | Solution |
|---|---|
| DRC errors in the layout | Edited the geometry (section 3) |
| `prep` failed in `libtrim.pl` due to a locally added line | `git checkout -- scripts/libtrim.pl` |
| `VPWR`/`VGND` wired to signal nets | Removed them from the RTL instance and blackbox |
| `run_floorplan` failed: no macros found | Used `init_floorplan`, `place_io`, `tap_decap_or` |
| DEF did not load in Magic | Ran `lef read` and `def read` from tkcon |

## 10. Characterization

The delay and transition tables copied from `sky130_vsdinv` were replaced with values measured in ngspice (7 input slews x 7 loads, three corners). Scripts, values and differences are in `characterization/`.

| Rise delay, middle table point | Borrowed | Measured |
|---|---|---|
| Slow (ss, 1.6 V, 100 C) | 0.247 ns | 0.460 ns |
| Typical (tt, 1.8 V, 25 C) | 0.121 ns | 0.202 ns |
| Fast (ff, 1.95 V, -40 C) | 0.106 ns | 0.164 ns |

| Final run, WNS / TNS (ns) | Borrowed timing | Measured timing |
|---|---|---|
| Synthesis | -23.89 / -711.59 | -24.29 / -727.71 |
| After resizing | -16.40 / -373.20 | -15.80 / -363.63 |

The final run is `harshitha_char2` (`run_characterized/`), where `custom_inv` is placed at (203.78, 13.60) um.

<img width="953" height="431" alt="image" src="https://github.com/user-attachments/assets/ae91dc0a-ad3f-4c34-b705-3cf18ad5caa6" />

## Repository layout

| Folder | Contents |
|---|---|
| `cell/` | MAG, LEF, GDS |
| `spice/` | Netlists, testbench, waveform data |
| `openlane/` | `config.tcl` and RTL |
| `run/`, `run_characterized/` | First and final OpenLANE runs |
| `characterization/` | Scripts, measured values, old vs new differences |
| `images/` | Screenshots |

File paths are specific to the lab VM.

## Reference

[nickson-jose/vsdstdcelldesign](https://github.com/nickson-jose/vsdstdcelldesign)
