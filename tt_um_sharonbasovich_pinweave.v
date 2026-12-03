`default_nettype none
module tt_um_sharonbasovich_pinweave (
 input wire [7:0] ui_in,
 output wire [7:0] uo_out,
 input wire [7:0] uio_in,
 output wire [7:0] uio_out, uio_oe,
 input wire ena, clk, rst_n
);
 // Host: DATA[0], SHIFT[1], WRITE[2], RUN[3], CLEAR[4], READ_SAMPLE[5].
 reg [5:0] hmeta, host, prev;
 reg [7:0] pmeta, pads;
 reg [1:0] reset_sync;
 wire reset_ok = reset_sync[1];
 always @(posedge clk or negedge rst_n)
   if (!rst_n) reset_sync <= 2'b00;
   else reset_sync <= {reset_sync[0], 1'b1};

 wire active = reset_ok && ena;
 always @(posedge clk)
   if (!active) begin
     hmeta <= 0; host <= 0; prev <= 0; pmeta <= 0; pads <= 0;
   end else begin
     hmeta <= ui_in[5:0]; host <= hmeta; prev <= host;
     pmeta <= uio_in; pads <= pmeta;
   end

 reg [43:0] store [0:31];
 reg [43:0] shift_word;
 reg [5:0] nwords, nbits;
 reg locked, start, bad_load, seen;
 wire [7:0] pc, pad_value, pad_enable, sample_data;
 wire sample_valid, halted;
 wire [1:0] fault;
 wire shift_evt = host[1] && !prev[1];
 wire write_evt = host[2] && !prev[2];
 wire run_evt = host[3] && !prev[3];
 wire collision = (shift_evt && write_evt) || (shift_evt && run_evt) || (write_evt && run_evt);
 wire [43:0] instruction = store[pc[4:0]];
 wire core_reset_n = active && !host[4];

 always @(posedge clk) begin
   start <= 0;
   if (!core_reset_n) begin
     shift_word <= 0; nwords <= 0; nbits <= 0;
     locked <= 0; bad_load <= 0; seen <= 0;
   end else begin
     if (sample_valid) seen <= 1;
     if (!locked && !bad_load) begin
       if (collision) bad_load <= 1;
       else if (shift_evt) begin
         if (nbits == 6'd44) bad_load <= 1;
         else begin
           shift_word <= {shift_word[42:0], host[0]};
           nbits <= nbits + 6'd1;
         end
       end else if (write_evt) begin
         if (nbits != 6'd44 || nwords == 6'd32) bad_load <= 1;
         else begin
           store[nwords[4:0]] <= shift_word;
           nwords <= nwords + 6'd1;
           nbits <= 0;
         end
       end else if (run_evt) begin
         if (nwords == 0 || nbits != 0) bad_load <= 1;
         else begin locked <= 1; start <= 1; end
       end
     end
   end
 end

 pinweave_sequencer core (
   .clk(clk), .rst_n(core_reset_n), .start(start), .pin_sync(pads),
   .instruction(instruction), .program_len({2'b00,nwords}),
   .pc(pc), .pad_value(pad_value), .pad_enable(pad_enable),
   .sample_data(sample_data), .sample_valid(sample_valid), .halted(halted), .fault(fault)
 );

 assign uio_out = pad_value;
 assign uio_oe = (rst_n && core_reset_n && locked) ? pad_enable : 8'h00;
 assign uo_out = !active ? 8'h00 : host[5] ? sample_data :
   {2'b00, seen, bad_load, fault, locked, halted};
endmodule
`default_nettype wire
