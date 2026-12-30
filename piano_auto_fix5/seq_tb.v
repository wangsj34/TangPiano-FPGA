module test;
reg clk=0,rx=1,s2=0;
always #1 clk=~clk;
reg [15:0] buttons=0;
wire [3:0] rows;
wire [3:0] cols=~(({4{!rows[0]}}&buttons[3:0])|({4{!rows[1]}}&buttons[7:4])|({4{!rows[2]}}&buttons[11:8])|({4{!rows[3]}}&buttons[15:12]));
sine #(.DEBOUNCE(32)) dut(.clk(clk),.rx(rx),.col_in(cols),.row_out(rows),.s2(s2));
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
integer frozen;
initial begin
repeat(16000)@(negedge clk);

load(1);samples(1);if(dut.seq.usable!==0 || dut.reply!=="N")$fatal(1,"CRC");
load(0);samples(1);if(!dut.seq.usable||dut.reply!=="Y"||dut.seq.count!=3)$fatal(1,"load");
buttons=32768;samples(8);
if(!dut.seq.running||dut.freeze||dut.active!==7)$fatal(1,"fn start %d",dut.frame);
buttons=0;samples(2);buttons=32768;samples(3);
if(!dut.freeze || dut.frame!==0)$fatal(1,"pause");
n=dut.seq.remain; frozen=dut.times[0];samples(50);
if(n!=dut.seq.remain||frozen!=dut.times[0])$fatal(1,"held");
buttons=0;samples(3);buttons=32768;samples(3);buttons=0;
if(dut.freeze||dut.times[0]<=frozen)$fatal(1,"resume");
wait(dut.seq.pos==1);samples(4);
if(dut.frame!==0)$fatal(1,"rest");
wait(dut.seq.pos==2);samples(4);
if(dut.active!==1)$fatal(1,"end note %d",dut.frame);
samples(35);if(dut.seq.running || dut.active)$fatal(1,"end");
cmd("X");cmd("P");samples(85);
if(!dut.seq.running||dut.seq.pos!=0)$fatal(1,"loop");
cmd("T");samples(3);if(!dut.freeze)$fatal(1,"T");
cmd("!");samples(3);if(dut.freeze||dut.active||!dut.seq.usable)$fatal(1,"stop");
cmd(8'h33);cmd(8'h42);cmd("P");samples(40);
if(dut.seq.pos!=0||dut.seq.bpm!=50)$fatal(1,"tempo");
$display("PASS serial CRC, chord, SW16 start pause hold resume, rest, end, loop, speed");$finish;
end
initial begin #2000000;$fatal(1,"timeout");end
endmodule
