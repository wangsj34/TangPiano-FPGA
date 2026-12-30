`timescale 1ns/1ps
module test;
reg clk=0,rx=1,s2=0;
always #1 clk=~clk;
wire [3:0] rows;
reg [15:0] buttons=0;
wire [3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(16)) dut(.clk(clk),.rx(rx),.s2(s2),.row_out(rows),.col_in(cols));
defparam dut.keyboard.SCAN_DIV=8;
defparam dut.keyboard.DEB_DIV=2;
task cmd(input [7:0] b);
integer j;
begin rx=0;repeat(27)@(negedge clk);
for(j=0;j<8;j=j+1)begin rx=b[j];repeat(27)@(negedge clk);end
rx=1;repeat(35)@(negedge clk);end endtask
reg [15:0] expected[0:1023];
integer i;
initial begin
 $readmemh("test.hex",expected);
 repeat(200)@(negedge clk);cmd(175);cmd(96);cmd(96);cmd(111);cmd(111);
 wait(dut.active==255);
 for(i=0;i<1024;i=i+1)begin
  @(posedge dut.tick);
  if(dut.audio!==expected[i] || dut.pcm!==expected[i])$fatal(1,"frame %d got %h expected %h",i,dut.pcm,expected[i]);
 end
 cmd(142);repeat(1200)@(negedge clk);
 if(dut.notes[0]!==14 || dut.times[1]<1024)$fatal;
 cmd("!");repeat(1200)@(negedge clk);if(dut.pcm!==0)$fatal;
 buttons=21;repeat(1800)@(negedge clk);if(dut.active!==7)$fatal;
 repeat(1300)@(negedge clk);if(dut.active!==7)$fatal;
 buttons=0;s2=0;repeat(1300)@(negedge clk);if(dut.active!==7)$fatal;
 for(i=0;i<8;i=i+1)dut.times[i]=196607;
 repeat(1800)@(negedge clk);if(dut.active!==0)$fatal;
 $display("PASS 8-note mix, ninth note, stop, matrix, decay");$finish;
end
initial #3000000 $fatal;
endmodule
