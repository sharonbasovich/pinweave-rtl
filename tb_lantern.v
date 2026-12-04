`timescale 1ns/1ps
`default_nettype none
module tb_lantern;
  reg clk=0, rst_n=0, ena=1;
  reg [7:0] h=0;
  wire [7:0] status, outpad, oe;
  reg [43:0] program_words[0:53];
  integer ticks=0, changed=0, rises=0, falls=0, value=0, parity=0, width=0;
  reg armed=0, tracking=0, previous=0;
  tt_um_sharonbasovich_pinweave dut(
    .ui_in(h),.uo_out(status),.uio_in(8'hFE),.uio_out(outpad),.uio_oe(oe),
    .ena(ena),.clk(clk),.rst_n(rst_n)
  );
  always #5 clk=~clk;
  task host;
    input [7:0] level;
    begin
      @(negedge clk); h=level;
      repeat (4) @(negedge clk);
    end
  endtask
  always @(posedge clk) begin
    #1; ticks=ticks+1;  // after NBA; independent of host stimulus on negedge
    if (armed && !tracking && oe!==8'h00) begin
      if (oe!==8'h01 || outpad!==8'h00) $fatal(1,"unsafe initial pad state");
      tracking=1; previous=0; changed=ticks;
    end else if (armed && tracking) begin
      if (oe!==8'h01 || outpad[7:1]!==7'b0) $fatal(1,"wrong driven pad set");
      if (outpad[0]!==previous) begin
        width=ticks-changed;
        if (outpad[0]===1'b1) begin
          if ((rises==0 && width!=4) || (rises==1 && width!=3) ||
              (rises>1 && width!=2)) $fatal(1,"wrong low gap %0d",width);
          rises=rises+1;
        end else begin
          if ((falls==0 && width!=8) ||
              (falls>0 && width!=2 && width!=4)) $fatal(1,"wrong high width %0d",width);
          if (falls>0 && falls<5) value=(value<<1)|(width==4);
          if (falls==5) parity=(width==4);
          falls=falls+1;
        end
        changed=ticks; previous=outpad[0];
      end
    end
  end
  task play;
    input integer base;
    input integer expected;
    integer a,k;
    begin
      host(16); host(0);
      // CLEAR releases the pads and unlocks an idle, halted sequencer.
      if(oe!==8'h00 || status!==8'h01)
        $fatal(1,"CLEAR did not reset the loader: oe=%x status=%x",oe,status);
      for(a=base;a<base+27;a=a+1) begin
        for(k=43;k>=0;k=k-1) begin
          host({7'b0,program_words[a][k]});
          host({6'b0,1'b1,program_words[a][k]});
          host({7'b0,program_words[a][k]});
        end
        host(4); host(0);
      end
      tracking=0; rises=0; falls=0; value=0; parity=0; armed=1;
      host(8); host(0);
      repeat(70) @(negedge clk);
      if (rises!=6 || falls!=6 || value!=expected ||
          ((^{value[3:0],parity[0]})!==1'b1) ||
          status!==8'h03 || outpad!==0 || oe!==1)
        $fatal(1,"bad frame: %x %0d/%0d status %x",value,rises,falls,status);
      armed=0;
    end
  endtask
  initial begin
    $readmemh("lantern-a5.words",program_words);
    host(0); rst_n=1; host(0);
    play(0,10);
    play(27,5);
    ena=0;
    repeat(2) @(negedge clk);
    if(oe!==8'h00) $fatal(1,"deselect did not release pads");
    $display("PASS: unchanged hardware reloaded Lantern-4 A and 5; widths, odd parity, idle, and release verified");
    $finish;
  end
endmodule
`default_nettype wire
