`default_nettype none
// Byte operands: [43:40] opcode, [39:32] mask, [31:24] value,
// [23:16] OE value, [15:0] timeout or jump target. Address 255 reserved.
module pinweave_sequencer (
 input wire clk, input wire rst_n, input wire start,
 input wire [7:0] pin_sync, input wire [43:0] instruction,
 input wire [7:0] program_len,
 output reg [7:0] pc, pad_value, pad_enable, sample_data,
 output reg sample_valid, halted,
 output reg [1:0] fault
);
 localparam OP_DRIVE = 4'd1, OP_WAIT = 4'd2, OP_SAMPLE = 4'd3,
            OP_AWAIT = 4'd4, OP_BRANCH = 4'd5, OP_HALT = 4'd6;
 wire [3:0] op = instruction[43:40];
 wire [7:0] mask = instruction[39:32], value = instruction[31:24], enables = instruction[23:16];
 wire [15:0] argument = instruction[15:0];
 reg [15:0] remaining;
 wire [15:0] counter = remaining == 16'd0 ? argument : remaining;
 // The fixed synchronous interface holds start low until the host has committed
 // and locked a coherent instruction store. Inputs are synchronized upstream.
 task release_fault;
   input [1:0] why;
   begin
     fault <= why;
     pad_value <= 8'd0;
     pad_enable <= 8'd0;
     remaining <= 16'd0;
     halted <= 1'b1;
   end
 endtask
 always @(posedge clk) begin
   if (!rst_n) begin
     pc<=0; pad_value<=0; pad_enable<=0; sample_data<=0; sample_valid<=0;
     halted<=1; fault<=0; remaining<=0;
   end else begin
     sample_valid <= 0;
     if (halted && start) begin
       pc<=0; pad_value<=0; pad_enable<=0; sample_data<=0;
       halted<=0; fault<=0; remaining<=0;
     end else if (!halted) begin
       if (pc >= program_len) release_fault(2'd1);
       else case (op)
         OP_DRIVE: begin
           pad_value <= (pad_value & ~mask) | (value & mask);
           pad_enable <= (pad_enable & ~mask) | (enables & mask);
           pc <= pc + 8'd1;
         end
         OP_WAIT: begin
           if (argument == 0) release_fault(2'd3);
           else if (counter == 16'd1) begin
             remaining <= 0;
             pc <= pc + 8'd1;
           end else remaining <= counter - 16'd1;
         end
         OP_SAMPLE: begin
           sample_data <= pin_sync & mask; sample_valid <= 1;
           pc <= pc + 8'd1;
         end
         OP_AWAIT: begin
           if (mask == 0 || argument == 0 || (value & ~mask) != 0) release_fault(2'd3);
           else if ((pin_sync & mask) == value) begin
             remaining <= 0; pc <= pc + 8'd1;
           end else if (counter == 16'd1) release_fault(2'd2);
           else remaining <= counter - 16'd1;
         end
         OP_BRANCH: begin
           if (argument >= {8'd0,program_len} || (value & ~mask) != 0) release_fault(2'd3);
           else pc <= ((sample_data & mask) == value) ? argument[7:0] : pc + 8'd1;
         end
         OP_HALT: halted <= 1;
         default: release_fault(2'd3);
       endcase
     end
   end
 end
endmodule
`default_nettype wire
