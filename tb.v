`timescale 1ns/1ps
module tb;
 reg clk=0; always #5 clk=~clk;
 reg rst_n=0,start=0;
 reg [7:0] pin_sync=0,program_len=0;
 reg [43:0] memory [0:254];
 wire [7:0] pc,pad_value,pad_enable,sample_data;
 wire sample_valid,halted;
 wire [1:0] fault;
 wire [43:0] instr = pc<program_len ? memory[pc] : 44'd0;
 pinweave_sequencer dut(clk,rst_n,start,pin_sync,instr,program_len,pc,pad_value,
                         pad_enable,sample_data,sample_valid,halted,fault);
 integer file, count, cases, length, steps,n,epc,eout,eoe,esample,evalid,ehalt,efault;
 reg [8*8-1:0] marker;
 initial begin
   file=$fopen("oracle.vec","r");
   if(file==0) $fatal(1,"could not open oracle vectors");
   cases=0; count=0;
   while ($fscanf(file,"%s %d",marker,length)==2) begin
      if (marker != "CASE" || length<1 || length>255) $fatal(1,"bad case");
      @(negedge clk); rst_n=0; start=0; program_len=length;
      for(n=0;n<length;n=n+1)
        if($fscanf(file,"%h",memory[n])!=1) $fatal(1,"missing instruction");
      if($fscanf(file,"%s %d",marker,steps)!=2 || marker!="STEPS")
        $fatal(1,"missing steps");
      @(negedge clk); rst_n=1; start=1;
      @(negedge clk); start=0;
      for(n=0;n<steps;n=n+1) begin
        if($fscanf(file,"%h %h %h %h %h %h %h %h",
            pin_sync,epc,eout,eoe,esample,evalid,ehalt,efault)!=8) $fatal(1,"bad vector");
        @(posedge clk); #1;
        if(pc!==epc[7:0] || pad_value!==eout[7:0] || pad_enable!==eoe[7:0] ||
           sample_data!==esample[7:0] || sample_valid!==evalid[0] ||
           halted!==ehalt[0] || fault!==efault[1:0]) $fatal(1,"mismatch case=%0d step=%0d",cases,n);
        count=count+1;
        @(negedge clk);
      end
      cases=cases+1;
   end
   if(cases!=13 || count!=461) $fatal(1,"wrong fixture size (%0d cases, %0d cycles)",cases,count);
   $display("PASS: %0d cases, %0d cycle-exact samples",cases,count);
   $fclose(file);
   $finish;
 end
endmodule
