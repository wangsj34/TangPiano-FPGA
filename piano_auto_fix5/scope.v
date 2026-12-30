// On-demand telemetry. A 1024-word ring leaves 21.8 ms before the
// oldest sample could be overwritten. One response takes ~10.5 ms.
module scope(input clk,loaded,valid,input [7:0] cmd,input boundary,
 input signed [15:0] pcm,input [14:0] held,trigger,input [15:0] transport,
 input busy,output reg strobe=0,output reg [7:0] data=0,
 input rec_on,rec_play,full,input [11:0] count,input [53:0] event_word,output [10:0] inspect);
 reg dump=0;
 reg [3:0] page=0;
 wire [10:0] offset=idx-11'd8;
 assign inspect={page,offset[9:3]};
 wire [63:0] extended={1'b0,inspect}<count ? {10'd0,event_word} : 64'd0;
 wire [7:0] rec_byte=extended[8*offset[2:0]+:8];
 reg [15:0] mem[0:1023];
 reg signed [16:0] first=0;
 reg phase=0;
 reg [9:0] wr=0,rd=0;
 reg [15:0] q;
 reg [14:0] edges=0;
 reg [63:0] header;
 reg [10:0] idx=0;
 reg [7:0] checksum=0;
 reg transfer=0,filled=0;
 wire signed [16:0] pair=first+pcm;
 always @(posedge clk)begin
    if(boundary && phase) mem[wr]<=pair[16:1];
    q<=mem[rd];
 end
 wire [7:0] octet=idx<8 ? header[7:0] : dump ? rec_byte : idx[0] ? q[15:8] : q[7:0];
 always @(posedge clk)begin
    strobe<=0;
    if(boundary)begin
       phase<=~phase;first<=pcm;
       if(phase)begin wr<=wr+1'b1;if(wr==511)filled<=1;end
    end
    edges<=edges|trigger;
    if(loaded && valid && cmd=="(")page<=0;
    if(!loaded)begin edges<=0;transfer<=0;end
    else if(valid && cmd=="~" && !transfer && !rec_play && !rec_on)begin
        header<={16'h5243,12'd0,page,3'd0,full,count,16'hcafe};
        dump<=1;idx<=0;checksum<=0;transfer<=1;
    end else if(valid && cmd=="Z" && !transfer && filled)begin
        dump<=0;header<={transport,rec_play,edges|trigger,rec_on,held,16'h5aa5};
        rd<=wr-10'd512;edges<=0;idx<=0;checksum<=0;transfer<=1;
    end else if(transfer && !busy && !strobe)begin
        strobe<=1;
        if(idx==1032)begin data<=checksum;transfer<=0;if(dump)page<=page+1'b1;end
        else begin
           data<=octet;checksum<=checksum^octet;
           idx<=idx+1'b1;
           if(idx<8)header<=header>>8;
           else if(idx[0])rd<=rd+1'b1;
        end
    end
 end
endmodule

