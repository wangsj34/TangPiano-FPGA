// Delay RAM uses synchronous read. First lap masked after panic or reload.
module room_line #(parameter LEN=1229)(
 input clk,clear,tick, input signed [15:0] din,output signed [15:0] tap);
 reg signed [15:0] ram[0:2047];
 reg signed [15:0] q;
 reg [10:0] ptr=0;
 reg filled=0;
 always @(posedge clk) begin
    q<=ram[ptr];
    if(tick && !clear) ram[ptr]<=din;
    if(clear) begin ptr<=0;filled<=0;end
    else if(tick) begin
       if(ptr==LEN-1) begin ptr<=0;filled<=1;end
       else ptr<=ptr+1'b1;
    end
 end
 assign tap=filled ? q : 16'sd0;
endmodule

module piano_dsp(input clk,clear,tick,cmd,input [7:0] code,
 input signed [15:0] dry, output signed [15:0] audio);
 reg [6:0] goal=64,vol=64;
 reg [5:0] target=0,wet=0;
 reg [2:0] ramp=0;
 always @(posedge clk) begin
    if(cmd && code[7:6]==2'b11) goal<=code[5:0]==63 ? 7'd64 : {1'b0,code[5:0]};
    if(cmd && code[7:5]==0) target<=code[4:0]==31 ? 6'd32 : {1'b0,code[4:0]};
    if(tick) begin
       ramp<=ramp+1'b1;
       if(ramp==0) begin
          if(vol!=goal) vol<=vol<goal ? vol+1'b1 : vol-1'b1;
          if(wet!=target) wet<=wet<target ? wet+1'b1 : wet-1'b1;
       end
    end
 end
 function signed [15:0] clip;
   input signed [31:0] x;
   begin clip=x>32767 ? 16'h7fff : x< -32768 ? 16'h8000 : x[15:0];end
 endfunction
 // Orthogonal four-line feedback matrix, 7/8 decay, lowpass damping.
 wire signed [15:0] a,b,c,d;
 reg signed [19:0] za=0,zb=0,zc=0,zd=0;
 wire signed [19:0] fa=a+za,fb=b+zb,fc=c+zc,fd=d+zd;
 always @(posedge clk) begin
    if(clear) begin za<=0;zb<=0;zc<=0;zd<=0;end
    else if(tick) begin za<=a;zb<=b;zc<=c;zd<=d;end
 end
 function signed [15:0] feed;
    input signed [19:0] v;
    input signed [15:0] src;
    reg signed [31:0] r;
    begin
       r=v*7+src*8;
       feed=clip((r+(r<0 ? 31 : 0))>>>5);
    end
 endfunction
 reg signed [19:0] h0,h1,h2,h3,tail;
 reg signed [15:0] i0,i1,i2,i3;
 always @(posedge clk) begin
    h0<=fa+fb+fc+fd;h1<=fa-fb+fc-fd;
    h2<=fa+fb-fc-fd;h3<=fa-fb-fc+fd;
    i0<=feed(h0,dry); i1<=feed(h1,dry);
    i2<=feed(h2,dry); i3<=feed(h3,dry);
    tail<=a+b+c+d;
    if(clear) begin
       h0<=0;h1<=0;h2<=0;h3<=0;
       i0<=0;i1<=0;i2<=0;i3<=0;tail<=0;
    end
 end
 room_line #(1229) l0(clk,clear,tick,i0,a);
 room_line #(1481) l1(clk,clear,tick,i1,b);
 room_line #(1753) l2(clk,clear,tick,i2,c);
 room_line #(2017) l3(clk,clear,tick,i3,d);
 reg signed [27:0] direct,room;
 reg signed [28:0] sum;
 reg signed [31:0] product;
 always @(posedge clk) begin
    direct<=dry*(8'sd64-$signed({2'b00,wet}));
    room<=tail*$signed({1'b0,wet});
    sum<=direct+room;
    product<=(sum>>>6)*$signed({1'b0,vol});
 end
 assign audio=clip(product>>>6);
endmodule

