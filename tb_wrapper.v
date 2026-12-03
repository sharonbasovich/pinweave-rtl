`timescale 1ns/1ps
`default_nettype none
module tb;
 reg clk=0, rst_n=0, ena=1;
 reg [7:0] host=0, pins=0;
 wire [7:0] resp, drive, oe;
 always #5 clk=~clk;
 tt_um_sharonbasovich_pinweave dut(host, resp, pins, drive, oe, ena, clk, rst_n);
 task h;
   input [7:0] level;
   begin
     @(negedge clk); host=level;
     repeat (4) @(negedge clk);
   end
 endtask
 task word_in;
   input [43:0] w;
   integer i;
   begin
     for (i=43; i>=0; i=i-1) begin
       h({7'b0,w[i]}); h({6'b0,1'b1,w[i]}); h({7'b0,w[i]});
     end
     h(8'h04); h(0);
   end
 endtask
 initial begin
   h(0); rst_n=1; h(0);
   if (resp !== 8'h01 || oe !== 0) $fatal(1,"reset state");
   h(8'h08); h(0);
   if (resp !== 8'h11 || oe !== 0) $fatal(1,"empty run must fault");
   h(8'h10); h(0);
   h(8'h04); h(0);
   if (resp !== 8'h11) $fatal(1,"short word must fault");
   h(8'h10); h(0);
   pins = 8'hA4;
   word_in(44'h18101810000); // drive pin 0 high and pin 7 low
   word_in(44'h3FF00000000); // sample all eight pins
   word_in(44'h60000000000);
   h(8'h08); h(0); h(0);
   if (resp !== 8'h23 || drive !== 8'h01 || oe !== 8'h81) $fatal(1,"loaded program did not run");
   h(8'h20);
   if (resp !== 8'ha4) $fatal(1,"sample path");
   word_in(44'h1ffffff0000); h(8'h08); h(0);
   if (resp !== 8'h23 || oe !== 8'h81 || drive !== 8'h01) $fatal(1,"locked program overwritten");
   h(8'h10); h(0);
   if (resp !== 8'h01 || oe !== 0) $fatal(1,"clear failed to release and unlock");
   word_in(44'h10101010000); // no HALT: one drive then invalid PC
   h(8'h08); h(0); h(0);
   if (resp !== 8'h07 || oe !== 0) $fatal(1,"out-of-range not fail safe");
   h(8'h10); h(0);
   word_in(44'h10101010000);
   word_in(44'h20000000020); // keep running long enough to test forced release
   word_in(44'h60000000000);
   h(8'h08); h(0);
   if (oe !== 8'h01 || resp !== 8'h02) $fatal(1,"running drive not observed");
   ena=0; #1;
   if (oe !== 0) $fatal(1,"deselect must release actively driven pads immediately");
   h(0); ena=1; h(0);
   if (resp !== 8'h01 || oe !== 0) $fatal(1,"reselect did not reset the loader");
   $display("PASS: host lock, load, sample, clear, and fail-safe");
   $finish;
 end
endmodule
`default_nettype wire
