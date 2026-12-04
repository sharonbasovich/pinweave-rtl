`timescale 1ns/1ps
`default_nettype none
module tb_spi;
 reg clk=0, rst_n=0;
 reg [7:0] host=0;
 wire [7:0] resp, drive, oe;
 reg [43:0] words[0:19];
 integer byte_ix, k, ticks=0, count=0, fall=0, last_rise=-1, cs_fall=-1, cs_rise=-1, last_fall=-1;
 reg armed=0, tracking=0;
 reg [2:0] prev=0;
 reg [7:0] emitted=0;
 tt_um_sharonbasovich_pinweave dut(host,resp,8'hff,drive,oe,1'b1,clk,rst_n);
 always #5 clk=~clk;
 task host_level;
   input [7:0] x;
   begin
     @(negedge clk); host=x;
     repeat (4) @(negedge clk);
   end
 endtask
 always @(negedge clk) begin
   ticks=ticks+1;
   if (armed && !tracking && oe!==8'h00) begin
     if (oe!==8'h07 || drive[2:0]!==3'b001)
       $fatal(1,"bad initial SPI pin state");
     tracking=1;
     prev=drive[2:0];
   end else if (tracking) begin
     if (oe!==8'h07) $fatal(1,"SPI direction changed");
     if (prev[0] && !drive[0]) begin
       if (cs_fall!=-1) $fatal(1,"duplicate chip select");
       cs_fall=ticks;
     end
     if (!prev[0] && drive[0]) begin
       if (cs_rise!=-1 || fall!=8 || ticks-last_fall!=1)
         $fatal(1,"invalid chip select release");
       cs_rise=ticks;
     end
     if (prev[1] != drive[1]) begin
       if (prev[0] || drive[0]) $fatal(1,"clock edge outside select");
       if (drive[1]) begin
         if (drive[2]!=prev[2] || (count==0 && ticks-cs_fall!=1) ||
             (count>0 && ticks-last_rise!=2))
           $fatal(1,"invalid rising edge timing");
         last_rise=ticks;
         emitted={emitted[6:0],drive[2]};
         count=count+1;
       end else begin
         if (ticks-last_rise!=1) $fatal(1,"wrong high pulse length");
         last_fall=ticks;
         fall=fall+1;
       end
     end
     prev=drive[2:0];
   end
 end
 initial begin
   $readmemh("spi-a5.words",words);
   host_level(0); rst_n=1; host_level(0);
   for (byte_ix=0; byte_ix<20; byte_ix=byte_ix+1) begin
     for (k=43;k>=0;k=k-1) begin
       host_level({7'b0,words[byte_ix][k]});
       host_level({6'b0,1'b1,words[byte_ix][k]});
       host_level({7'b0,words[byte_ix][k]});
     end
     host_level(4); host_level(0);
   end
   armed=1; host_level(8); host_level(0);
   repeat (24) @(negedge clk);
   if (count!=8 || fall!=8 || emitted!==8'hA5 || drive[1:0]!==2'b01 ||
       resp!==8'h03 || cs_rise==-1)
     $fatal(1,"SPI invalid: %h, %0d rising, %0d falling, status %h",
         emitted,count,fall,resp);
   $display("PASS: loaded SPI mode-0 byte A5 seen at pins on eight rising edges");
   $finish;
 end
endmodule
`default_nettype wire
