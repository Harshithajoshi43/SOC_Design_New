# Digital VLSI SoC_design and planning
## Contents I am Harshitha and i am idiot

- [Day 1: Inception of open-source EDA, OpenLANE and Sky130 PDK](#day-1)
- [Day 2: Floorplanning, placement and library cells](#day-2)
- [Day 3: Cell design and characterization using Magic and ngspice](#day-3)
- [Day 4: Pre-layout timing analysis and clock tree synthesis](#day-4)
- [Day 5: PDN, routing and post-route timing](#day-5)

## Day 1

**Inception of open-source EDA, OpenLANE and Sky130 PDK**

<details>
<summary>Theory</summary>

### How a chip is put together
- **Package:** the black component we see on a board is a protective case. The silicon sits inside it and connects to the package pins, commonly through wire bonding.
- **Die, core and pads:** the die is the piece of silicon. Pads around its edge carry signals in and out, and the core inside them holds the logic.
- **Macros and foundry IPs:** macros are reusable blocks of digital logic. Foundry IPs (such as PLLs, ADCs and SRAM) depend on the foundry's process.

### From software to hardware
The operating system handles the application, the compiler turns its code into instructions for the target ISA (here **RISC-V**), and the assembler converts those into binary. The hardware that executes them is described in **RTL**, then taken through synthesis and physical design. `picorv32a` is the RISC-V core used in these labs.

### Open-source ASIC design
It needs three things: **RTL designs**, **EDA tools** and a **PDK** (Process Design Kit: design rules, device models, standard cell and I/O libraries). Google and SkyWater released the open-source **Sky130** (130 nm) PDK in 2020.

### OpenLANE flow (RTL to GDSII)
| Stage | What happens |
|---|---|
| Synthesis | RTL is mapped to standard cells, giving a gate-level netlist |
| Floorplanning and power planning | Die and core area, I/O pins, macros and the power network are planned |
| Placement | Global placement finds rough positions; detailed placement makes them legal |
| Clock Tree Synthesis | The clock is distributed with low skew |
| Routing | Cells are connected using the metal layers |
| Sign-off | DRC, LVS and timing analysis |

**Flop ratio** = number of D flip-flops / total number of cells. It shows how much of the design is sequential logic.

### Where each file type fits
| File | Contents |
|---|---|
| `.v` | RTL or gate-level netlist in Verilog |
| `.sdc` | Timing constraints: clock period, input and output delays |
| `.lib` | Timing and power of each standard cell |
| `.lef` | Abstract layout: cell size, pins, metal layers |
| `.def` | Placement and routing of the design at a given stage |
| `.gds` | Final layout sent for fabrication |

```mermaid
flowchart LR
  A[RTL] --> B[Synthesis] --> C[Floorplan + PDN] --> D[Placement] --> E[CTS] --> F[Routing] --> G[Sign-off] --> H[GDSII]
```

### Tools inside OpenLANE
| Task | Tool |
|---|---|
| Synthesis and technology mapping | Yosys, ABC |
| Timing analysis | OpenSTA |
| Floorplan, placement, CTS | OpenROAD |
| Detailed routing | TritonRoute |
| Layout viewing, DRC, extraction | Magic |
| LVS | Netgen |

### Design for Test
An optional stage after synthesis that makes a manufactured chip testable. Flip-flops are stitched into **scan chains**, and test patterns are generated to detect faults.

### Antenna effect
During fabrication, long metal wires can collect charge and damage the transistor gate they connect to. It is fixed by jumping to a higher metal layer or adding an **antenna diode**.

### Lab notes
| Command | Purpose |
|---|---|
| `docker` | Starts the container that has the OpenLANE tools |
| `./flow.tcl -interactive` | Runs the flow one step at a time |
| `package require openlane 0.9` | Loads the OpenLANE Tcl commands |
| `prep -design picorv32a` | Creates the run folder and merges the technology and cell LEF files |
| `run_synthesis` | Runs Yosys and ABC, followed by timing analysis |

Each run gets its own folder under `designs/picorv32a/runs/`, holding `logs`, `reports`, `results` and `tmp`.

From the synthesis report, the flop ratio is 1613 / 14876 = 0.1084, or about **10.84%**. The rest of the cells are mostly combinational logic and buffers.

</details>

<details>
  <summary>Lab</summary>
 
1. Run 'picorv32a' design synthesis using OpenLANE flow and generate necessary outputs.
Screenshots of running each commands

```
cd Desktop/work/tools/openlane_working_dir/openlane
```

```
docker
```

```
./flow.tcl -interactive
```

```
package require openlane 0.9

```

```
prep -design picorv32a
```


![Screenshot 2024-11-28 010505](https://github.com/user-attachments/assets/9b9ebfb9-2997-45c7-96e5-f8895d4e7b89)


```
run_synthesis
```
![Screenshot 2024-11-28 010750](https://github.com/user-attachments/assets/c0bc9a60-38ff-4ccf-9a24-458875dd37ef)
2. Calculate the flop ratio.
![Screenshot 2024-11-28 010807](https://github.com/user-attachments/assets/edbc7213-939d-4d5b-b304-987a2d6b538c)
![Screenshot 2024-11-28 010819](https://github.com/user-attachments/assets/8ec32558-d44a-4f8d-ab00-bd915c74422a)
  
  Calculation of Flop Ratio :
  
  Number of D Flip Flop = 1613 Total number of cells = 14876

  Calculating Flop ratio = no.of d-flipflop / total cells
  
  _Flop Ratio_ = 1613/14876 = 0.108429685

  
</details>

## Day 2

**Floorplanning, placement and library cells**

<details>
<summary>Theory</summary>

### Floorplanning
- **Utilization factor** = area occupied by the netlist / total core area. Some space is left free for buffers and routing.
- **Aspect ratio** = core height / core width. A value of 1 means a square core.
- **Pre-placed cells:** large blocks (memories, muxes and so on) are fixed before automated placement.
- **Decoupling capacitors:** placed near these blocks to supply current locally during switching.
- **Power planning:** a mesh of VDD and VSS lines reduces voltage droop and ground bounce.
- **Pin placement:** I/O pins go between the core and die edges, close to the logic they connect to.

A good floorplan keeps connected blocks close and leaves enough routing space. A bad one leads to congestion, long wires and timing failures.

### Placement
Global placement reduces total wirelength, and detailed placement then removes overlaps and aligns cells to rows. Buffers are added where long wires would degrade the signal.

### Library cells and characterization
Each standard cell goes through design (circuit, layout) and characterization, which produces timing, power and noise models (`.lib`).
- **Slew:** time a signal takes to move between two set voltage levels.
- **Propagation delay:** time between the input and output crossing their threshold points, usually 50%.

### Core utilization example
A netlist occupying 4 square units inside a core of 8 square units has a utilization of 0.5. In practice about 50% to 70% is targeted, so there is room for optimization and routing.

### Why noise margin matters
A signal is read correctly only if it stays inside the valid range:
- NMH = VOH - VIH
- NML = VIL - VOL

A voltage drop or ground bounce that pushes a signal into the undefined region can cause wrong values. Decoupling capacitors and a power mesh reduce this.

### Floorplan settings in OpenLANE
| Variable | Controls |
|---|---|
| `FP_CORE_UTIL` | Target core utilization (%) |
| `FP_ASPECT_RATIO` | Height to width ratio |
| `FP_IO_MODE` | How I/O pins are spread |
| `FP_IO_HMETAL` / `FP_IO_VMETAL` | Metal layers for the pins |

Settings in the design's `config.tcl` override the flow defaults, and PDK-specific config files override both.

### Calculating die area
The floorplan `.def` file has a `DIEAREA (x0 y0) (x1 y1)` line in database units. With 1000 units per micron:

```math
Width = \frac{x_1 - x_0}{1000}, \quad Height = \frac{y_1 - y_0}{1000}, \quad Area = Width \times Height\ (\mu m^2)
```

### What to check in Magic
- I/O pins around the boundary and the layer each one uses
- Decap cells along the edges and tap cells at regular spacing (tap cells prevent latch-up)
- Standard cells still unplaced near the origin after floorplanning
- Cells aligned in rows after placement

### Stages of placement
1. **Binding:** each netlist element is matched to a physical cell from the library.
2. **Placement:** cells are positioned to keep connected logic close.
3. **Optimization:** wirelength and capacitance are estimated, and repeaters are added.
4. **Legalization:** overlaps are removed.

The objective of global placement is lower **HPWL** (half-perimeter wirelength). The overflow value in the log should fall as it converges.

### Cell design flow
```mermaid
flowchart LR
  A[Inputs: PDK, DRC/LVS rules, SPICE models, specs] --> B[Design: circuit, layout, extraction] --> C[Outputs: CDL, GDSII, LEF, extracted netlist] --> D[Characterization: timing, power, noise]
```

Layout is planned using the **Euler path** and a **stick diagram** to share diffusion and save area.

</details>

<details>
<summary>Lab</summary>
  
``` 
run_floorplan
```
  
![Screenshot 2024-11-28 205443](https://github.com/user-attachments/assets/f32aa03b-27d1-4cd3-883c-fe745fab77f6)
  
![Screenshot 2024-11-28 210003](https://github.com/user-attachments/assets/ade4abd2-99cf-49c5-b10f-a22eb88036db)
![Screenshot 2024-11-28 2![Screenshot 2024-11-28 211601](https://github.com/user-attachments/assets/8a4758c4-d39a-4fb1-87dd-2dc6ccf87390)
10041](https://github.com/user-attachments/assets/ea276892-13f9-4599-99c6-c4545e50118a)
![Screenshot 2024-11-28 212536](https://github.com/user-attachments/assets/e5526c6f-9526-4173-b38b-aa196e5162ac)
![Screenshot 2024-11-28 213432](https://github.com/user-attachments/assets/396839ab-a57d-4f67-952e-246520396c74)

Seeing Die area
![Screenshot 2024-11-28 223040](https://github.com/user-attachments/assets/e40d4114-f139-4e86-8dc9-63dc08739594)
Steps to Open Magic

```
magic -T /home/vsduser//Desktop/work/tools/openlane_working_dir/pdks/sky130A/libs.tech/magic/sky130A.tech lef read ../../tmp/merged.lef def read picorv32a.floorplan.def &
```

![Screenshot 2024-11-28 225338](https://github.com/user-attachments/assets/25d23232-046d-4b90-8274-adbff66c4b96)
![Screenshot 2024-11-28 225645](https://github.com/user-attachments/assets/9b0785c0-7526-4d42-a2c9-b747eb0798cc)
![Screenshot 2024-11-28 230456](https://github.com/user-attachments/assets/3a0c31df-47a4-4408-998e-2e3d24b560fb)
![Screenshot 2024-11-28 230520](https://github.com/user-attachments/assets/68caf424-c5f1-4cda-be39-2facfb9de052)


</details>


## Day 3

**Cell design and characterization using Magic and ngspice**

<details>
<summary>Theory</summary>

### CMOS inverter
An inverter uses a PMOS pull-up and an NMOS pull-down. A **SPICE deck** lists the connections, component sizes, load capacitance, supply and input stimulus.
- **Switching threshold (Vm):** the point where Vin equals Vout.
- **DC analysis** gives the transfer characteristic; **transient analysis** gives rise and fall delays.

### Fabrication (16-mask CMOS process)
Substrate selection, active region creation, N-well and P-well formation, gate formation, lightly doped drain, source and drain formation, local interconnect, and higher-level metal formation.

### Extraction, simulation and DRC
The layout is opened in **Magic**, extracted to a SPICE netlist with parasitics, and simulated in **ngspice** to measure:
- Rise time: output going from 20% to 80%
- Fall time: output going from 80% to 20%
- Cell delay: 50% of input to 50% of output

**DRC** checks the layout against the foundry's rules, such as minimum width, spacing and enclosure. These rules are defined in the Magic tech file.

### Inverter behaviour
| Input | PMOS | NMOS | Output |
|---|---|---|---|
| 0 | ON | OFF | 1 |
| 1 | OFF | ON | 0 |

PMOS is usually made wider than NMOS because holes move more slowly than electrons. Increasing PMOS width shifts Vm higher and speeds up the rising output.

### Fabrication steps in detail
1. **Substrate:** a lightly doped P-type silicon wafer is chosen.
2. **Active regions:** oxide, nitride and photoresist are deposited, and field oxide is grown to isolate transistors (LOCOS).
3. **Wells:** boron forms the P-well and phosphorus the N-well, then heat drives them deeper.
4. **Gate:** the threshold voltage is adjusted by implant, a thin gate oxide is grown and polysilicon is patterned.
5. **LDD:** light doping near the gate reduces hot electron and short channel effects.
6. **Source and drain:** side wall spacers are formed, followed by heavy implants and annealing.
7. **Local interconnect:** titanium is deposited to form contacts and local wiring.
8. **Metal layers:** oxide is deposited and planarized (CMP), then contact holes, vias and metal are built layer by layer.

### Power in CMOS
- **Switching power:** charging and discharging capacitance, P = αCV²f
- **Short circuit power:** both transistors conducting briefly during a transition
- **Leakage power:** current flowing even when the circuit is idle

### Reading the simulation (3.3 V supply)
| Measurement | From | To |
|---|---|---|
| Rise time | output at 0.66 V | output at 2.64 V |
| Fall time | output at 2.64 V | output at 0.66 V |
| Rise delay | input at 1.65 V | output rising through 1.65 V |
| Fall delay | input at 1.65 V | output falling through 1.65 V |

### Useful Magic commands
| Command | Purpose |
|---|---|
| `s` | Select the area under the cursor (press again to widen) |
| `what` | Show the layer of the selection |
| `box` | Show the size of the drawn box |
| `tech load <file>` | Reload the tech file |
| `drc check` | Run DRC again |
| `drc why` | Explain the violation in the selected area |

</details>

<details>
<summary>Lab</summary>
  
```
git clone https://github.com/nickson-jose/vsdstdcelldesign
 ``` 

``` 
magic -T sky130A.tech sky130_inv.mag &
 ```
  
![Screenshot 2024-11-29 193248](https://github.com/user-attachments/assets/14b717a3-a172-4164-9f0d-8036a4b9841a)

![Screenshot 2024-11-29 193305](https://github.com/user-attachments/assets/b2983a4e-a776-4970-9381-a9f9d90ac47f)

![Screenshot 2024-11-29 193317](https://github.com/user-attachments/assets/dd3adc9e-4752-457f-8f8e-5f57296aa7fc)
Extracted the SPICE file

```
extract all
 ```

``` ext2spice cthresh 0 rthresh 0 
```

```
ext2spice
 ```

![Screenshot 2024-11-29 200843](https://github.com/user-attachments/assets/88776d55-559e-4604-8c7a-6ff890e2f812)
![Screenshot 2024-11-29 202557](https://github.com/user-attachments/assets/1ac9f862-68e6-451f-a469-b5c7c1e4fc8e)
![Screenshot 2024-11-29 203412](https://github.com/user-attachments/assets/74a8f84a-dac8-44d2-be4d-b43bbd64fcf5)
![Screenshot 2024-11-29 224130](https://github.com/user-attachments/assets/335ef237-2ccb-4873-b2e0-0d736a1166e6)

![Screenshot 2024-11-29 224609](https://github.com/user-attachments/assets/b9b00e00-c8a4-4bb5-a864-4b59d4e7a8da)

![Screenshot 2024-11-29 225015](https://github.com/user-attachments/assets/630cf2c4-49e7-4d4b-9fc4-1ef40f19daf0)

``` 
plot y vs time a
 ```

![Screenshot 2024-11-29 231631](https://github.com/user-attachments/assets/9ce104cc-a7cc-4fa9-8009-a5a0127220bb)
![Screenshot 2024-11-29 231648](https://github.com/user-attachments/assets/d665da6e-35af-4145-a26c-1d5087032ce8)
![Screenshot 2024-11-30 150815](https://github.com/user-attachments/assets/cc239838-605f-43d6-a2f3-60e990e06a1a)
![Screenshot 2024-11-30 150838](https://github.com/user-attachments/assets/c36f5b6c-b1a7-4644-89e4-32ae2dfc804a)
![Screenshot 2024-11-30 150853](https://github.com/user-attachments/assets/8de642c5-15ef-4e3f-9ec6-c80842db4414)
![Screenshot 2024-11-30 155718](https://github.com/user-attachments/assets/8a404931-864b-40e7-bbf1-5b6c3a259845)

![Screenshot 2024-11-30 155728](https://github.com/user-attachments/assets/b13ca6b8-8be3-4e3d-9038-c38b588e2d9e)
![Screenshot 2024-11-30 160544](https://github.com/user-attachments/assets/779d88cd-4e1c-4491-8a62-e11ba3484168)

![Screenshot 2024-11-30 181128](https://github.com/user-attachments/assets/d0af130e-25bf-4c80-a9f0-3bb5f8e26533)

![Screenshot 2024-11-30 233538](https://github.com/user-attachments/assets/62f5c438-c22e-4c3d-a3a4-b1d52d1bc6ba)
![Screenshot 2024-11-30 233757](https://github.com/user-attachments/assets/ce03ac75-6e53-4540-95ab-47352f89c25d)
![Screenshot 2024-12-01 000039](https://github.com/user-attachments/assets/da3da8a8-a5cb-4088-a261-762df6cab8e8)

![Screenshot 2024-12-01 001141](https://github.com/user-attachments/assets/769558ad-66b4-4dd6-892e-86698f245ce5)
![Screenshot 2024-12-01 001601](https://github.com/user-attachments/assets/4ae2638e-4aed-4858-92ed-d3430c9292ce)
![Screenshot 2024-12-01 001615](https://github.com/user-attachments/assets/1a0b2fca-25ab-4879-b705-ae72b3231252)
![Screenshot 2024-12-01 143902](https://github.com/user-attachments/assets/e91502f0-3f69-45b5-a1e0-c59cde9d8d2c)

![Screenshot 2024-12-01 144131](https://github.com/user-attachments/assets/c992ca3a-fc9f-4120-923f-8792ca574fe6)
![Screenshot 2024-12-01 153022](https://github.com/user-attachments/assets/5bc28582-b89d-4c13-9d22-a7dfed6046e5)
![Screenshot 2024-12-01 154450](https://github.com/user-attachments/assets/51bbcfe1-94a4-4ad9-9d84-a7e2a2dfbd04)
![Screenshot 2024-12-01 155254](https://github.com/user-attachments/assets/44c110f2-6e81-44aa-92ec-e93d915bfabd)
![Screenshot 2024-12-01 161450](https://github.com/user-attachments/assets/94a2718a-0015-44a0-9bb4-e450e69cf747)
![Screenshot 2024-12-01 161556](https://github.com/user-attachments/assets/235b241e-df7a-4b95-90fc-d1adf8b6d3cd)
![Screenshot 2024-12-01 161945](https://github.com/user-attachments/assets/c2256800-59ee-438d-b10d-727e7841f032)
![Screenshot 2024-12-01 164548](https://github.com/user-attachments/assets/5ad66630-bd7e-4ac8-8531-993070283e82)
![Screenshot 2024-12-01 165744](https://github.com/user-attachments/assets/ca4ab8c3-4763-40a2-9cff-0912574589f2)

![Screenshot 2024-12-01 170242](https://github.com/user-attachments/assets/38ce9451-3c40-4577-b623-1e7c033b9332)

</details>



## Day 4

**Pre-layout timing analysis and clock tree synthesis**

<details>
<summary>Theory</summary>

### LEF and custom cells
A **LEF** file holds only what place-and-route needs: cell size, pin locations and metal shapes. For a cell to fit the routing grid, its pins should lie on track intersections, its width should be an odd multiple of the horizontal track pitch and its height an odd multiple of the vertical pitch.

### Delay tables
Cell delay depends on **input slew** and **output load**. Libraries store it as lookup tables, and values in between are interpolated.

### Static Timing Analysis
- **Setup check:** data must arrive early enough before the capturing clock edge.
- **Hold check:** data must stay stable long enough after the edge.
- **Slack:** the margin on a path. Negative slack is a violation. For setup, slack = required time - arrival time.
- **WNS / TNS:** worst negative slack and total negative slack.

Violations can be reduced by upsizing or replacing cells, limiting fanout and adding buffers (timing ECO).

### Clock Tree Synthesis
CTS builds a buffered tree (for example, an H-tree) so the clock reaches all flip-flops with low **skew**. Shielding clock nets reduces crosstalk. After CTS, timing is analysed with real clock paths instead of an ideal clock.

### Track information
`tracks.info` gives the offset and pitch of each routing layer. For `li1`, the horizontal direction uses 0.23 µm offset with 0.46 µm pitch, and the vertical uses 0.17 µm offset with 0.34 µm pitch. Setting the same grid in Magic helps check that pins sit on intersections.

### Adding the custom cell to the flow
1. Save the layout with a new name and export it using `lef write`.
2. Copy the LEF and the `.lib` files to `picorv32a/src`.
3. Point `config.tcl` to the libraries and the extra LEF.
4. Run `prep` again and add the LEF with `add_lefs`.

### Synthesis settings that affect timing
| Variable | Effect |
|---|---|
| `SYNTH_STRATEGY` | Chooses whether to favour area or delay |
| `SYNTH_BUFFERING` | Allows buffers on high fanout nets |
| `SYNTH_SIZING` | Allows cells to be resized |
| `SYNTH_DRIVING_CELL` | Cell assumed to drive the inputs |
| `SYNTH_MAX_FANOUT` | Limits how many inputs one output drives |

Better timing usually costs more area.

### Timing equations
```math
Setup:\ t_{cq} + t_{comb} + t_{setup} + t_{uncertainty} \le T_{clk} + t_{skew}
```
```math
Hold:\ t_{cq} + t_{comb} \ge t_{hold} + t_{skew}
```
Here skew = capture clock arrival minus launch clock arrival.

- **Jitter** is the variation in clock edge timing, covered by the uncertainty value.
- Setup violations depend on the clock period; hold violations do not.

### Clock tree quality
- **Insertion delay (latency):** time from the clock source to a flip-flop.
- **Clock buffers** are designed to have nearly equal rise and fall times.
- **Crosstalk** can cause glitches or change delay, so clock nets are shielded.

### Timing analysis in the lab
- **Pre-layout STA** uses an ideal clock, with a `pre_sta.conf` file and an SDC file as inputs to OpenSTA.
- **Timing ECO** replaces weak cells on the worst path with stronger ones using `replace_cell`, then the netlist is written out with `write_verilog`.
- **Post-CTS STA** in OpenROAD reads the LEF, DEF, netlist, libraries and SDC, and sets the clock as propagated.
- `CTS_CLK_BUFFER_LIST` decides which buffers CTS may use, so changing it affects skew, timing and area.

</details>

<details>


<summary> Lab </summary>

Pre-layout timing analysis and Clock Tree Synthesis

```
 cd Desktop/work/tools/openlane_working_dir/openlane/vsdstdcelldesign
```
```
magic -T sky130A.tech sky130_inv.mag &
```
In tikicon window
```
help grid
```
```
help grid
```
```
grid 0.46um 0.34um 0.23um 0.17um
```


![Screenshot 2024-12-01 234324](https://github.com/user-attachments/assets/4c2131ec-fb4d-4363-9adb-3f1916142710)
```
cd Desktop/work/tools/openlane_working_dir/openlane
```
```
docker
```
```
./flow.tcl -interactive
```
```
package require openlane 0.9
```
```
prep -design picorv32a
```
```
set lefs [glob $::env(DESIGN_DIR)/src/*.lef]
```
```
add_lefs -src $lefs
```
```
run_synthesis
```
Successfully run synthesis
![Screenshot 2024-12-02 003735](https://github.com/user-attachments/assets/d22852f4-b6ed-4135-a993-378530c2ee98)

![Screenshot 2024-12-02 004035](https://github.com/user-attachments/assets/30033976-d613-41bb-bf85-968210a4585c)

![Screenshot 2024-12-02 004047](https://github.com/user-attachments/assets/c2d1c320-a155-4e6c-9408-3d9af074051a)

![Screenshot 2024-12-04 123717](https://github.com/user-attachments/assets/251da8c3-9750-4068-9cb9-d128bc81fcf7)

![Screenshot 2024-12-04 123828](https://github.com/user-attachments/assets/e0fc5eaa-1a87-40da-bbaa-7778f37a4e2e)

![Screenshot 2024-12-04 124108](https://github.com/user-attachments/assets/c6ee1b96-b0db-4782-8932-98e9f432a4d5)

![Screenshot 2024-12-04 124122](https://github.com/user-attachments/assets/b1ba1d12-5512-4a58-9885-13ce867e9a1e)

![Screenshot 2024-12-04 124130](https://github.com/user-attachments/assets/e01bb4b8-bb9e-4697-a19c-64bcbcd82f36)

![Screenshot 2024-12-04 125025](https://github.com/user-attachments/assets/435dc095-0438-4521-b6a7-cca8a4f71cd8)

![Screenshot 2024-12-04 125717](https://github.com/user-attachments/assets/b935bd35-f603-4e6d-b340-5491375d8ab7)

![Screenshot 2024-12-04 125733](https://github.com/user-attachments/assets/a37ec3de-58d2-437b-83d0-f1af22f5bbb7)

![Screenshot 2024-12-04 125750](https://github.com/user-attachments/assets/7705b0ca-6882-45fb-8846-2462c84c7dcd)

![Screenshot 2024-12-05 211941](https://github.com/user-attachments/assets/36e186d0-f504-4dcb-9a5e-45fb22adacce)

![Screenshot 2024-12-05 212222](https://github.com/user-attachments/assets/58cc74d8-dee8-47c2-b659-96200ab723ac)

![Screenshot 2024-12-05 212457](https://github.com/user-attachments/assets/5e0cf228-ed0c-436b-b5de-065f5f04147f)

![Screenshot 2024-12-05 212514](https://github.com/user-attachments/assets/cccee3ed-48ee-4108-8f29-c862916338ea)

![Screenshot 2024-12-05 212522](https://github.com/user-attachments/assets/d8b9dd40-3cbf-440b-acfa-489cbdcbc343)

![Screenshot 2024-12-05 212538](https://github.com/user-attachments/assets/dbb0c8c1-d95b-4797-a8e3-0c676271c777)

![Screenshot 2024-12-05 213446](https://github.com/user-attachments/assets/950322e4-de41-4780-8f84-54c6f8b5afad)

![Screenshot 2024-12-05 213510](https://github.com/user-attachments/assets/95034890-a16f-4e10-af33-6d246a9b5355)

![Screenshot 2024-12-06 085501](https://github.com/user-attachments/assets/1ec92176-1c8f-4560-b5aa-245be4f5b167)

![Screenshot 2024-12-06 085643](https://github.com/user-attachments/assets/0c87d7d3-d14c-451d-8108-507fae52e432)



![image](https://github.com/user-attachments/assets/6ad1fb06-935f-43a3-833b-88c3c91b975d)

![image](https://github.com/user-attachments/assets/31ec9793-c50d-4b31-8c3d-7e1cee3bd808)

![image](https://github.com/user-attachments/assets/5a391e30-72a3-48e0-b5e6-15c495f707fe)

![image](https://github.com/user-attachments/assets/a8ab443a-5610-401c-b12c-be7e0718e530)

![image](https://github.com/user-attachments/assets/fd0acea8-c439-49fc-9694-ed497dc48e1e)

![image](https://github.com/user-attachments/assets/ad479e31-c9d9-45ec-89bc-25ce4dbc02d7)

![image](https://github.com/user-attachments/assets/2f1b884d-e269-41fe-9495-87c670e35111)

![image](https://github.com/user-attachments/assets/f96ed2f3-0345-454d-af75-5e8af58ae0b4)

![image](https://github.com/user-attachments/assets/5140d878-5f37-40e2-a16a-71f14d746c11)

![image](https://github.com/user-attachments/assets/04c6c084-277a-4726-81c2-68a30305ea0b)

![image](https://github.com/user-attachments/assets/8b7f1b9f-983e-442b-9188-7213c23bef3e)

![image](https://github.com/user-attachments/assets/d18787bd-837e-44a9-8aec-9ead5cff04fc)

![image](https://github.com/user-attachments/assets/94a52268-9544-4dcd-8dd5-c92bd899aa20)

![image](https://github.com/user-attachments/assets/176423b8-310a-4461-82f1-cb18e7192a53)

![image](https://github.com/user-attachments/assets/c011fb94-4e50-4189-b8b5-16ce00ba9cf2)

![image](https://github.com/user-attachments/assets/e5aeb9b6-9ecc-4df2-bdd5-cbe472504864)

![image](https://github.com/user-attachments/assets/58173454-c6e4-442d-952b-eac77bbb857c)



</details>

## Day 5

**PDN, routing and post-route timing**

<details>
<summary>Theory</summary>

### Power Distribution Network (PDN)
The PDN carries VDD and GND from the pads through rings and straps to the standard cell rails. A well-built network limits **IR drop**.

### Routing
- **Maze routing (Lee's algorithm):** finds a shortest path between two points on a grid.
- **Global routing** (FastRoute) creates routing guides.
- **Detailed routing** (TritonRoute) lays the actual wires and vias within those guides while following DRC rules.

Sky130 has a local interconnect layer and five metal layers.

### Parasitic extraction and final timing
Routed wires add resistance and capacitance. These are extracted into a **SPEF** file and used by **OpenSTA** for post-route timing analysis. The final layout is exported as **GDSII** for fabrication.

### PDN structure
```mermaid
flowchart LR
  A[Power pads] --> B[Core rings] --> C[Vertical and horizontal straps] --> D[Standard cell rails] --> E[Cells]
```
`gen_pdn` creates this network. In the standard flow it is run after CTS in this OpenLANE version. Rail spacing matches the standard cell height (2.72 µm for `sky130_fd_sc_hd`).

- **IR drop:** voltage lost across the resistance of power wires.
- **Electromigration:** metal wearing out because of high current density.

### Global vs detailed routing
| | Global routing | Detailed routing |
|---|---|---|
| Tool | FastRoute | TritonRoute |
| Output | Routing guides | Actual wires and vias |
| Focus | Congestion | DRC-clean connections |

### TritonRoute features
- Follows the guides produced by global routing
- Routes within a layer in parallel and between layers one after another
- Uses **access points** to connect pins and layers
- Searches for low cost connections between access point clusters

### Lee's algorithm
1. Divide the routing area into a grid and mark obstacles.
2. Number cells outward from the source (1, 2, 3 and so on) until the target is reached.
3. Trace back from the target in decreasing order, preferring fewer bends.

It finds the shortest path if one exists, but uses a lot of memory and time on large designs.

### Post-route checks
1. Confirm the routing log reports zero DRC violations.
2. Extract parasitics into SPEF.
3. Run OpenSTA again with the SPEF, since wire delays are now real.
4. Verify LVS and antenna rules before writing GDSII.

</details>

<details>
  <summary>Lab</summary>
  
![image](https://github.com/user-attachments/assets/c034f45c-308d-4a58-a1c6-48ac6e9f1428)

![image](https://github.com/user-attachments/assets/b7674363-3767-4bf5-8fd1-8d25b97b6936)

![image](https://github.com/user-attachments/assets/27d40f50-602b-4461-a77e-19136085db0d)

![image](https://github.com/user-attachments/assets/4fe41fdc-5b28-4e68-b6ad-71f863a79bd1)

![image](https://github.com/user-attachments/assets/f119b2ab-eabd-415f-a221-b467f54250af)

![Screenshot 2024-12-14 005932](https://github.com/user-attachments/assets/f4e41cd7-c5bb-4164-abdc-1c9b4ab9d6e4)

![Screenshot 2024-12-14 004016](https://github.com/user-attachments/assets/0bfa740b-0153-47d4-9518-d09710572f1a)


</details>


# Acknowledgements

* [Kunal Ghosh](https://github.com/kunalg123), Co-founder, VSD Corp. Pvt. Ltd.
* [Nickson P Jose](https://github.com/nickson-jose), Physical Design Engineer, Intel Corporation.
* [R. Timothy Edwards](https://github.com/RTimothyEdwards), Senior Vice President of Analog and Design, efabless Corporation.
* Google Skywater 130 PDK
* [Fayiz ferosh](https://github.com/fayizferosh/soc-design-and-planning-nasscom-vsd), Reference repository.
* [Nahusha Karnam](https://github.com/Nahusha-Karnam/SOC_Design), Reference repository.

