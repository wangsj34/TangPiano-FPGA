module test;
reg clk=0,clear=1,tick=0,cmd=0;
reg [7:0] code=0;
reg signed [15:0] dry=0;
wire signed [15:0] audio;
always #1 clk=~clk;
piano_dsp dut(clk,clear,tick,cmd,code,dry,audio);
task step;
begin
repeat(10) @(negedge clk);
if(^audio===1'bx)$fatal(1,"unknown");
tick=1;@(negedge clk);tick=0;
end endtask
task set(input [7:0] c);
begin cmd=1;code=c;@(negedge clk);cmd=0;end endtask
integer i,hits=0,late=0,peak=0;
initial begin
repeat(16)@(negedge clk);clear=0;
dry=-16384;step;if(audio!==-16384)$fatal(1,"bypass %d",audio);
set(8'he0);repeat(540)step;if(audio!==-8192)$fatal(1,"half %d",audio);
set(8'hc0);repeat(540)step;if(audio!==0)$fatal(1,"mute");
dry=0;set(255);set(31);repeat(540)step;
clear=1;step;clear=0;dry=24000;step;
if(audio!==12000)$fatal(1,"dry %d",audio);
dry=0;
for(i=1;i<=96000;i=i+1)begin
 step;
 if(i<1229&&audio!==0)$fatal(1,"early");
 if(i==1229||i==1481||i==1753||i==2017)if(audio!==3000)$fatal(1,"tap %d %d",i,audio);
 if(audio!=0)hits=hits+1;
 if(i>40000 && (audio>peak || -audio>peak))peak=audio<0 ? -audio : audio;
 if(i>80000&&audio!=0)late=late+1;
end
$display("peak after 0.85s = %d LSB, residual frames past 1.7s = %d",peak,late);
if(hits<100||late>0||peak>4)$fatal(1,"decay %d %d",hits,late);
dry=-20000;repeat(4000)step;
clear=1;step;clear=0;dry=0;
for(i=0;i<4500;i=i+1)begin step;if(audio!==0)$fatal(1,"panic");end
$display("PASS bypass volume mute taps decay clear hits=%d",hits);$finish;
end
endmodule

