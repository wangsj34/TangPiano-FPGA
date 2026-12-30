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
wire [7:0] byte_out;wire got;
uart_rx #(.BAUD(1000000)) receiver(clk,1'b1,dut.tx,byte_out,got);
integer cnt=0;
reg capture=0;
reg [7:0] buf8[0:1032];reg [7:0] checksum=0;
always @(posedge clk) if(got && capture)begin buf8[cnt]=byte_out;cnt=cnt+1;checksum=checksum^byte_out;end
initial begin
repeat(16000)@(negedge clk);


cmd("!");cmd("#");samples(10);if(dut.rec_count!=0)$fatal(1,"silence");
cmd(8'h80);samples(5);
buttons=6;samples(5);if(dut.active!==7)$fatal(1,"live mix");
cmd(8'h90);samples(4);buttons=0;samples(7);cmd("!");
samples(3);
if(dut.rec_count!=5)$fatal(1,"count %d",dut.rec_count);
if(dut.take.mem[0]!==54'h8001 || dut.take.mem[1][29:0]!=={15'd6,15'd7}||dut.take.mem[2][14:0]!==6||dut.take.mem[3][14:0]!==0)$fatal(1,"capture");
cmd("$");samples(3);
if(dut.rec_held!==1 || dut.active!==1)$fatal(1,"start %h %d",dut.rec_held,dut.frame);
samples(5);if(dut.rec_held!==7||dut.active!==7)$fatal(1,"chord");
samples(4);if(dut.rec_held!==6)$fatal(1,"release");
samples(14);if(dut.rec_play||dut.rec_held)$fatal(1,"end");
cmd("(");capture=1;cmd("~");wait(cnt==1033);
if(checksum!==0||{buf8[1],buf8[0]}!==16'hcafe||buf8[2]!==5)$fatal(1,"packet");
for(i=0;i<40;i=i+1)if(buf8[8+i]!==((dut.take.mem[i/8]>>(8*(i%8)))&255))$fatal(1,"readback %d",i);
capture=0;cmd("%");
for(i=0;i<5;i=i+1)begin
 for(n=13;n>=0;n=n-1)cmd(96+((buf8[8+i*8+n/2]>>(4*(n%2)))&15));
end
cmd("&");for(i=0;i<5;i=i+1)$display("%d %h",i,dut.take.mem[i]);cmd("$");samples(8);$display("held %h, frame %d, cnt %d pos %d",dut.rec_held,dut.frame,dut.rec_count,dut.take.pos);if(dut.rec_held!==7||dut.active!==7)$fatal(1,"restore");
cmd("!");cmd("#");cmd(8'h88);dut.take.elapsed=24'hffffff;samples(2);
if(!dut.rec_full||dut.rec_on||dut.rec_count!=2)$fatal(1,"limit");
$display("PASS combined PC and matrix, timestamps, chord, release, replay PCM, UART read/write, time limit");$finish;end
initial begin #2000000;$fatal(1,"timeout");end
endmodule

