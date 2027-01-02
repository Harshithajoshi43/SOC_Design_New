
# Design
set ::env(DESIGN_NAME) "picorv32a"

set ::env(VERILOG_FILES) [list "./designs/picorv32a/src/picorv32a.v" "./designs/picorv32a/src/sky130_harshitha_inv.v"]
set ::env(SDC_FILE) "./designs/picorv32a/src/picorv32a.sdc"

set ::env(CLOCK_PERIOD) "5.000"
set ::env(CLOCK_PORT) "clk"

set ::env(CLOCK_NET) $::env(CLOCK_PORT)

set filename $::env(OPENLANE_ROOT)/designs/$::env(DESIGN_NAME)/$::env(PDK)_$::env(STD_CELL_LIBRARY)_config.tcl
if { [file exists $filename] == 1} {
    source $filename
}
set ::env(EXTRA_LEFS) [list "$::env(DESIGN_DIR)/src/sky130_harshitha_inv.lef"]
set ::env(EXTRA_GDS_FILES) [list "$::env(DESIGN_DIR)/src/sky130_harshitha_inv.gds"]

set ::env(LIB_SYNTH) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__typical.lib"
set ::env(LIB_TYPICAL) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__typical.lib"
set ::env(LIB_FASTEST) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__fast.lib"
set ::env(LIB_SLOWEST) "$::env(DESIGN_DIR)/src/sky130_fd_sc_hd__slow.lib"
