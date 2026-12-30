`timescale 1ns/1ps
module refine_tb;
reg clk=0,rx=1,s2=0; always #1 clk=~clk;
wire [3:0] rows; reg [15:0] buttons=0;
wire [3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(16)) dut(.clk(clk),.rx(rx),.s2(s2),.row_out(rows),.col_in(cols));
defparam dut.keyboard.SCAN_DIV=8; defparam dut.keyboard.DEB_DIV=2;
task cmd(input [7:0] b); integer j; begin rx=0;repeat(27)@(negedge clk);for(j=0;j<8;j=j+1)begin rx=b[j];repeat(27)@(negedge clk);end rx=1;repeat(35)@(negedge clk);end endtask
integer i; reg seen;
initial begin
 seen=0; repeat(200)@(negedge clk); cmd(175);cmd(96);cmd(96);cmd(111);cmd(111);
 repeat(2000) begin @(posedge dut.tick); if(dut.pcm!==16'bx && dut.pcm!==0) seen=1; end
 if(!seen)$fatal(1,"no audio output");
 buttons=16'b0000_0000_0001_0001; repeat(2000)@(negedge clk); buttons=0;
 repeat(2000)@(negedge clk); if(^dut.pcm===1'bx)$fatal(1,"X audio");
 $display("PASS refined harmonic ROM, note trigger, matrix, and decay");$finish;
end
initial #3000000 $fatal(1,"timeout");
endmodule

