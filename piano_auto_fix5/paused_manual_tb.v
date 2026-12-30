`timescale 1ns/1ps
module paused_manual_tb;
reg clk=0,rx=1,s2=0;always #1 clk=~clk;wire[3:0] rows;reg[15:0] buttons=0;
wire[3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(16)) dut(.clk(clk),.rx(rx),.s2(s2),.row_out(rows),.col_in(cols));defparam dut.keyboard.SCAN_DIV=8;defparam dut.keyboard.DEB_DIV=2;
task cmd(input[7:0] b);integer j;begin rx=0;repeat(27)@(negedge clk);for(j=0;j<8;j=j+1)begin rx=b[j];repeat(27)@(negedge clk);end rx=1;repeat(35)@(negedge clk);end endtask
integer a_before,a_after;initial begin repeat(300)@(negedge clk);buttons=16'h8000;repeat(500)@(negedge clk);buttons=0;repeat(5000)@(negedge clk);cmd("T");repeat(1000)@(negedge clk);if(!dut.seq.paused)$fatal(1,"not paused");a_before=dut.active;buttons=1;repeat(2000)@(negedge clk);buttons=0;a_after=dut.active;$display("paused=%b active %0d -> %0d",dut.seq.paused,a_before,a_after);if(a_after<=a_before)$fatal(1,"manual key blocked while paused");$display("PASS paused auto plus manual key");$finish;end
initial #20000000 $fatal(1,"timeout");endmodule

