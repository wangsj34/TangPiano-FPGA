`timescale 1ns/1ps
module test;
reg clk=0,rx=1,s2=0;
always #1 clk=~clk;
reg [15:0] buttons=0;
wire [3:0] rows;
wire [3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(32),.LONG(5000)) dut(.clk(clk),.rx(rx),.col_in(cols),.row_out(rows),.s2(s2));
defparam dut.keyboard.SCAN_DIV=8;
defparam dut.keyboard.DEB_DIV=2;
task cmd(input [7:0] b);
integer j;
begin
rx=0;repeat(27) @(negedge clk);
for(j=0;j<8;j=j+1)begin rx=b[j];repeat(27) @(negedge clk);end
rx=1;repeat(35) @(negedge clk);
end endtask
task samples(input integer num);
begin repeat(num)@(posedge dut.tick);repeat(230)@(negedge clk);end endtask
integer n,i;
task load(input bad);begin
cmd(123);
cmd(96);
cmd(96);
cmd(98);
cmd(96);
cmd(96);
cmd(96);
cmd(97);
cmd(101);
cmd(96);
cmd(96);
cmd(97);
cmd(96);
cmd(96);
cmd(96);
cmd(96);
cmd(96);
cmd(96);
cmd(96);
cmd(98);
cmd(96);
cmd(100);
cmd(96);
cmd(96);
cmd(96);
cmd(107);
cmd(102);
cmd(108);
cmd(96 ^ bad);
cmd(125);
end endtask
defparam dut.seq.PERIOD=3200;

reg [31:0] words[0:255];
integer played=0;
always @(negedge clk)if(|dut.seq_fire)begin
 if(dut.seq_fire!==words[played][14:0] || dut.seq.remain!==words[played][31:16])$fatal(1,"event %d",played);
 played=played+1;
end
initial begin
 $readmemh("builtin.hex",words);
 repeat(300)@(negedge clk);
 if(!dut.seq.usable || dut.seq.count!=42 || dut.seq.running)$fatal;
 s2=1;repeat(100)@(negedge clk);s2=0;samples(6);
 if(!dut.seq_run || !dut.active)$fatal;
 buttons=32768;samples(4);if(!dut.freeze)$fatal;
 buttons=0;samples(4);buttons=32768;samples(4);buttons=0;
 if(dut.freeze)$fatal;
 wait(!dut.seq_run);if(played!=42)$fatal;
 s2=1;repeat(5400)@(negedge clk);
 if(!dut.seq.canon || !dut.seq_run || dut.seq.bpm!=88)$fatal;
 s2=0;wait(!dut.seq_run);if(played!=155)$fatal;
 $display("PASS both offline scores, 155 events, S2, matrix pause resume");$finish;
end
initial #12000000 $fatal;
endmodule
