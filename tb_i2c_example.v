`timescale 1ns/1ps
`default_nettype none
module tb_i2c;
  reg clk=0, rst_n=1;
  reg [7:0] host=0;
  wire [7:0] resp, drive, oe;
  reg [43:0] words [0:28];
  reg target_sda=0, target_scl=0;
  tri1 sda, scl;
  assign sda = oe[0] ? drive[0] : 1'bz;
  assign scl = oe[1] ? drive[1] : 1'bz;
  assign sda = target_sda ? 1'b0 : 1'bz;
  assign scl = target_scl ? 1'b0 : 1'bz;
  tt_um_sharonbasovich_pinweave dut(host,resp,{6'h3f,scl,sda},drive,oe,1'b1,clk,rst_n);
  always #5 clk=~clk;
  task host_level;
    input [7:0] x;
    begin
      @(negedge clk); host=x;
      repeat(4) @(negedge clk);
    end
  endtask
  task load_program;
    integer n, b;
    begin
      for (n=0;n<29;n=n+1) begin
        for (b=43;b>=0;b=b-1) begin
          host_level({7'b0,words[n][b]});
          host_level({6'b0,1'b1,words[n][b]});
          host_level({7'b0,words[n][b]});
        end
        host_level(4); host_level(0);
      end
    end
  endtask
  integer rises, starts, stops, waited;
  reg tracking=0, prev_sda, prev_scl, bus_sda, bus_scl, ack_bit, target_active;
  reg [7:0] payload;
  integer mode;
  // Check the physical, resolved bus just after outputs settle. The target
  // drives low only after the eight data bits and never uses a DUT state or pc.
  always @(negedge clk) begin
    #1;
    if (tracking) begin
      bus_sda=sda; bus_scl=scl;
      if ((oe & drive)!==8'h00 || oe[7:2]!==6'b0)
        $fatal(1,"unexpected pin drive in probe");
      if ((bus_sda!==1'b0 && bus_sda!==1'b1) || (bus_scl!==1'b0 && bus_scl!==1'b1))
        $fatal(1,"contention on open-drain pins");
      if (prev_scl && bus_scl) begin
        if (prev_sda && !bus_sda) starts=starts+1;
        if (!prev_sda && bus_sda) stops=stops+1;
      end
      if (!prev_scl && bus_scl) begin
        rises=rises+1;
        if (rises<=8) payload={payload[6:0],bus_sda};
        if (rises==9) ack_bit=bus_sda;
      end
      if (mode!=0 && prev_scl && !bus_scl && rises==8) begin
        target_active=1;
        target_sda=1;
        target_scl=1;
      end
      if (target_active && target_scl && !oe[1]) begin
        waited=waited+1;
        if (mode==1 && waited==3) target_scl=0;
      end
      // Release the target ACK during SCL-low before the STOP sequence.
      if (target_active && prev_scl && !bus_scl && rises==9) begin
        target_sda=0;
        target_active=0;
      end
      prev_sda=bus_sda; prev_scl=bus_scl;
    end
  end
  task run_case;
    input integer which;
    begin
      tracking=0; target_active=0; target_scl=0; target_sda=0;
      rst_n=0; host_level(0); rst_n=1; host_level(0);
      load_program;
      @(posedge clk);
      mode=which; rises=0; starts=0; stops=0; waited=0;
      payload=0; ack_bit=1'bx; prev_sda=sda; prev_scl=scl;
      tracking=1; host_level(8); host_level(0);
      repeat(80) @(posedge clk);
      #2;
      if (starts!=1 || payload!==8'hA4 || oe!==8'h00)
        $fatal(1,"probe address/start/output-release mismatch in case %0d",which);
      if (which==2) begin
        if (stops!=0 || rises!=8 || resp!==8'h0B || waited<24)
          $fatal(1,"permanent stretch did not fail safe: stop %0d edges %0d status %h wait %0d",stops,rises,resp,waited);
      end else begin
        if (stops!=1 || rises!=10 || resp!==8'h23 || {scl,sda}!==2'b11 ||
            ack_bit!==(which==0) || (which==1 && waited!=3))
          $fatal(1,"probe waveform mismatch in case %0d: stop %0d edges %0d status %h ack %b wait %0d",which,stops,rises,resp,ack_bit,waited);
        host_level(32); #2;
        if (resp!==(which==0 ? 8'h01 : 8'h00))
          $fatal(1,"captured SDA mismatch in case %0d: %h",which,resp);
      end
      tracking=0;
    end
  endtask
  initial begin
    $readmemh("i2c-52.words",words);
    run_case(0); run_case(1); run_case(2);
    $display("PASS: actual I2C pins, NACK, three-cycle ACK stretch and fail-safe timeout");
    $finish;
  end
  initial begin #1000000; $fatal(1,"I2C testbench watchdog"); end
endmodule
`default_nettype wire
