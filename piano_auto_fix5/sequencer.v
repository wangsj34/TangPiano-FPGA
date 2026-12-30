// 1024 event BRAM, 32 ticks per beat. Transport runs solely on audio frame strobes.
// Each word = 16-bit duration, reserved bit, 15-key mask. CRC16-CCITT (init FFFF).
module sequencer #(parameter PERIOD=2812500)(
 input clk,loaded,frame,key16,change_song,valid,input [7:0] code,
 output reg [14:0] fire=0,output reg [14:0] held=0,output reg paused=0,output reg running=0,
 output reg kill=0, output reg respond=0,output reg [7:0] response=0,output [15:0] view);
 reg [31:0] score[0:1023];
 reg [31:0] flash_score[0:255];
 initial $readmemh("builtin.hex",flash_score);
 reg [31:0] user_data,rom_data,shift=0;
 reg builtin_mode=1,canon=0;
 wire [31:0] data=builtin_mode ? rom_data : user_data;
 wire [7:0] rom_addr=pos[7:0]+(canon ? 8'd42 : 8'd0);

 reg [10:0] count=42;
 reg [9:0] pos=0;
 reg [7:0] snapshot=0;
 reg [2:0] n=0;
 reg [15:0] crc=16'hffff,remain=0;
 reg [22:0] phase=0;
 reg [7:0] bpm=100;
 reg [3:0] high=0;
 reg waitram=0;
 reg usable=1,writing=0,bad=0,looping=0,prev=0,launch=0;
 assign view={pos[7:0],usable,running,paused,looping,(builtin_mode ? {1'b1,canon} : 2'b01),pos[9:8]};
 wire cmd=loaded && valid;
 wire nib=cmd && code[7:4]==6;
 wire [31:0] word_in={shift[27:0],code[3:0]};
 wire [22:0] total=phase+{bpm,5'b0};
 wire toggle=(key16&&!prev)||(cmd&&code=="T");
 function [15:0] update;
   input [15:0] c;input [3:0] x;
   integer i;reg [15:0] v;
   begin
     v=c^{x,12'd0};
     for(i=0;i<4;i=i+1)v={v[14:0],1'b0}^(v[15] ? 16'h1021 : 16'd0);
     update=v;
   end
 endfunction
 always @(posedge clk) begin
   user_data<=score[pos];rom_data<=flash_score[rom_addr];
   if(writing && nib && n==7 && !count[10])score[count[9:0]]<=word_in;
 end
 always @(posedge clk) begin
   waitram<=0;prev<=key16;fire<=0;kill<=0;respond<=0;
   if(cmd && code=="?")begin
     snapshot<=pos[7:0];response<={usable,running,paused,looping,(builtin_mode ? {1'b1,canon} : 2'b01),pos[9:8]};respond<=1;
   end
   if(cmd && code=="/")begin response<=snapshot;respond<=1;end
   if(cmd && code[7:4]==3)high<=code[3:0];
   if(cmd && code[7:4]==4 && {high,code[3:0]}>=30 && {high,code[3:0]}<=240)bpm<={high,code[3:0]};
   if(cmd && code=="X")looping<=1;
   if(cmd && code=="R")looping<=0;
   if((change_song || (cmd && (code=="J" || code=="K"))) && !writing)begin
     canon<=change_song ? !canon : code=="K";
     count<=(change_song ? !canon : code=="K") ? 113 : 42;
     bpm<=(change_song ? !canon : code=="K") ? 88 : 100;
     usable<=1;builtin_mode<=1;pos<=0;held<=0;phase<=0;kill<=1;
     paused<=0;running<=1;launch<=1;waitram<=1;
   end else if(!loaded || (cmd && (code=="!"  || code=="#" || code=="$" || code=="%" || code=="W" || code=="{")))begin
     running<=0;paused<=0;launch<=0;held<=0;pos<=0;phase<=0;
     writing<=cmd && code=="{";
     if(!loaded || code=="W" || code=="{")begin
       usable<=0;count<=0;crc<=16'hffff;n<=0;bad<=0;
     end
     if(cmd && code=="{")begin kill<=1;builtin_mode<=0;end
   end else if(writing)begin
     if(nib)begin
       shift<=word_in;crc<=update(crc,code[3:0]);n<=n+1'b1;
       if(n==7)begin
         if(count[10] || word_in[31:16]==0 || word_in[15])bad<=1;
         else count<=count+1'b1;
       end
     end else if(cmd && code=="}")begin
       writing<=0;
       usable<=!bad && n==4 && crc==0 && count!=0;
       response<=(!bad && n==4 && crc==0 && count!=0) ? "Y" : "N";respond<=1;
     end
   end else if(usable && ((cmd && code=="P") || (toggle && !running)))begin
      pos<=0;phase<=0;running<=1;paused<=0;launch<=1;waitram<=1;held<=0;kill<=1;
   end else if(running && toggle)paused<=!paused;
   else if(running && !paused)begin
      if(launch && !waitram && !kill && !frame)begin
        held<=data[14:0];fire<=data[14:0];remain<=data[31:16];launch<=0;
        if(data[14:0]==0)kill<=1;
      end else if(frame && !launch)begin
        if(total>=PERIOD)begin
          phase<=total-PERIOD;
          if(remain>1)remain<=remain-1'b1;
          else if({1'b0,pos}+11'd1<count)begin pos<=pos+1'b1;launch<=1;waitram<=1;end
          else if(looping)begin pos<=0;launch<=1;waitram<=1;end
          else begin running<=0;held<=0;kill<=1;end
        end else phase<=total;
      end
   end
 end
endmodule

