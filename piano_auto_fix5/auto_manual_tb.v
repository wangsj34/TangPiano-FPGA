`timescale 1ns/1ps
module auto_manual_tb;
reg clk=0,rx=1,s2=0;always #1 clk=~clk;wire[3:0] rows;reg[15:0] buttons=0;
wire[3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(16)) dut(.clk(clk),.rx(rx),.s2(s2),.row_out(rows),.col_in(cols));
defparam dut.keyboard.SCAN_DIV=8;defparam dut.keyboard.DEB_DIV=2;
integer a_before,a_after;
initial begin
 repeat(300)@(negedge clk); buttons=16'h8000;repeat(500)@(negedge clk);buttons=0;
 // allow automatic score to launch
 repeat(6000)@(negedge clk); a_before=dut.active;
 // press SW1 during automatic play
 buttons=16'h0001;repeat(1000)@(negedge clk);buttons=0;repeat(3000)@(negedge clk);a_after=dut.active;
 $display("auto running=%b seqheld=%h manual keys=%h active before=%0d after=%0d note0=%0d",dut.seq.running,dut.seq.held,dut.keys,a_before,a_after,dut.notes[0]);
 if(!dut.seq.running)$fatal(1,"auto did not start");
 if(dut.notes[0]!==0 && a_after<=a_before)$fatal(1,"manual note was not accepted");
 $display("PASS auto play plus manual key");$finish;
end
initial #20000000 $fatal(1,"timeout");endmodule

