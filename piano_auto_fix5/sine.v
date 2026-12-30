module sine #(parameter DIV=9, DEBOUNCE=405000, LONG=27000000)(input clk,rx,s2,input [3:0] col_in,output [3:0] row_out,output tx,PA_EN,output reg HP_BCK=0,output reg HP_WS=1,output reg HP_DIN=0);
assign PA_EN=1;
wire valid;
wire [7:0] code;
uart_rx #(.BAUD(1000000)) uart(clk,1'b1,rx,code,valid);
reg [3:0] div=0;
reg [4:0] slot=0;
reg [15:0] frame=0;
wire tick=div==DIV-1 && HP_BCK && slot==0;

reg [1:0] sync_key=0;
reg held=0;
reg [18:0] stable=0;
reg [25:0] hold_time=0;
reg long_sent=0,was_held=0;
wire change_song=held && !long_sent && hold_time==LONG-1;
wire tap=was_held && !held && !long_sent;
always @(posedge clk)begin
 was_held<=held;
 if(!held)begin hold_time<=0;long_sent<=0;end
 else if(change_song)long_sent<=1;
 else if(!long_sent)hold_time<=hold_time+1'b1;
end
always @(posedge clk) begin
 sync_key<={sync_key[0],s2};
 if(sync_key[1]==held) stable<=0;
 else if(stable==DEBOUNCE-1) begin held<=sync_key[1];stable<=0;end
 else stable<=stable+1'b1;
end

reg [3:0] startup=0;
reg [3:0] c1=15,c2=15;
wire [15:0] keys;
matrix_scan keyboard(clk,startup[3],c2,row_out,keys);
reg [15:0] prev=0,packet=0;
reg [14:0] pending=0,queue=0,manual_pending=0,manual_queue=0;
    reg [9:0] txbits=10'h3ff;
    reg [4:0] baud_count=0;
    reg [3:0] bits_left=0;
    assign tx=txbits[0];
    wire sending=bits_left!=0;
    reg [7:0] reply;
    reg send=0;
    wire scope_send;
    wire [7:0] scope_byte;
    wire [15:0] transport;
    always @(posedge clk) begin
        if (send || scope_send) begin
            txbits<={1'b1,(send ? reply : scope_byte),1'b0};
            bits_left<=10;
            baud_count<=26;
        end else if (sending) begin
            if (baud_count==0) begin
                txbits<={1'b1,txbits[9:1]};
                bits_left<=bits_left-1'b1;
                baud_count<=26;
            end else baud_count<=baud_count-1'b1;
        end
    end


wire [14:0] seq_fire,seq_held,rec_fire,rec_held;
wire freeze,seq_run,panic_seq,ack,rec_on,rec_play,rec_full;
wire [7:0] ans;
wire [10:0] inspect;
wire [53:0] rec_data;
wire [11:0] rec_count;
wire signed [15:0] audio,pcm;
wire panic=panic_seq || (valid && (code=="!" || code=="#" || code=="$" || code=="%"));
reg [14:0] down=0,sticky=0;
reg pedal=1;
reg [1:0] speed=1;
reg [2:0] chunks=0;
wire [14:0] pc_bit=15'd1<<code[3:0];
wire [14:0] group=(valid && chunks==1 && code[7:4]==6) ? {packet[10:0],code[3:0]} : 0;
wire [14:0] pc_on=valid && code>=128 && code<=142 ? pc_bit : group;
wire [14:0] pc_down=valid && code[7:4]==9 ? down & ~pc_bit : down | pc_on;
wire [14:0] pressed=keys[14:0]&~prev[14:0];
wire [14:0] s2_hit=15'd0;
wire [14:0] manual_hit=pressed | pc_on | s2_hit;
wire [14:0] hit=manual_hit | seq_fire | rec_fire;
wire [14:0] sounding=keys[14:0] | down | rec_held | seq_held;
wire manual_activity=|keys[14:0] | |down;
wire audio_freeze=freeze && !(manual_activity || |manual_pending || |manual_queue || |manual_active);
always @(posedge clk)begin
 send<=0;
 if(ack)begin reply<=ans;send<=1;end
 if(valid && code=="V")begin reply<="M";send<=1;end
 if(valid && code[7:1]==7'h50)pedal<=code[0];
 if(valid && code>=176 && code<=178)speed<=code[1:0];
 if(panic)begin down<=0;sticky<=0;chunks<=0;end
 else begin
  down<=pc_down;
  sticky<=(sticky & ~hit)|s2_hit;
  if(valid && code==175)chunks<=4;
  else if(valid && chunks!=0)begin
   chunks<=code[7:4]==6 ? chunks-1'b1 : 0;
   packet<={packet[11:0],code[3:0]};
  end
 end
end
recorder take(clk,1'b1,tick,valid,code,keys[14:0]|pc_down,manual_hit,inspect,rec_data,rec_count,rec_on,rec_play,rec_full,rec_fire,rec_held);
sequencer seq(clk,1'b1,tick,(keys[15] || tap) && !rec_on && !rec_play,change_song && !rec_on && !rec_play,valid,code,seq_fire,seq_held,freeze,seq_run,panic_seq,ack,ans,transport);
scope monitor(clk,1'b1,valid,code,tick,audio_freeze ? 16'd0 : audio,audio_freeze ? 15'd0 : sounding,hit,transport,sending || send,scope_send,scope_byte,rec_on,rec_play,rec_full,rec_count,rec_data,inspect);
piano_dsp fx(clk,panic,tick && !audio_freeze,valid,code,pcm,audio);
reg [8:0] env[0:7];
reg [5:0] elapsed[0:7];
reg [7:0] latch_note=0;
wire [5:0] interval=speed==0 ? 18 : speed==1 ? 36 : 54;
reg [9:0] cycle=0;
reg [7:0] active=0;
reg [7:0] manual_active=0;
reg [3:0] notes[0:7];
reg [17:0] times[0:7];
reg [15:0] seeds[0:7];
reg [2:0] oldest=0;
wire [2:0] pick=!active[0] ? 3'd0 : !active[1] ? 3'd1 : !active[2] ? 3'd2 : !active[3] ? 3'd3 : !active[4] ? 3'd4 : !active[5] ? 3'd5 : !active[6] ? 3'd6 : !active[7] ? 3'd7 : oldest;
wire [14:0] service_queue=|manual_queue ? manual_queue : queue;
 wire [3:0] pitch=service_queue[0] ? 4'd0 : service_queue[1] ? 4'd1 : service_queue[2] ? 4'd2 : service_queue[3] ? 4'd3 : service_queue[4] ? 4'd4 : service_queue[5] ? 4'd5 : service_queue[6] ? 4'd6 : service_queue[7] ? 4'd7 : service_queue[8] ? 4'd8 : service_queue[9] ? 4'd9 : service_queue[10] ? 4'd10 : service_queue[11] ? 4'd11 : service_queue[12] ? 4'd12 : service_queue[13] ? 4'd13 : 4'd14;
wire [2:0] ch=cycle[7:5]-1'b1;
wire [4:0] stage=cycle[4:0];
wire run=cycle>=32 && cycle<288;
wire [3:0] note=notes[ch];
wire [17:0] n=times[ch];
wire [15:0] rnd=seeds[ch];
always @(posedge clk)begin
 if(!startup[3])startup<=startup+1'b1;
 c1<=col_in;c2<=c1;prev<=keys;


 if(tick && !audio_freeze)cycle<=0;else if(cycle<400)cycle<=cycle+1'b1;
 if(panic)begin active<=0;manual_active<=0;queue<=0;manual_queue<=0;pending<=0;manual_pending<=0;oldest<=0;end
 else begin
  // Keep manual events in a separate priority queue so auto-play traffic cannot starve them.
  pending<=pending|(seq_fire|rec_fire);
  manual_pending<=manual_pending|manual_hit;
  if(tick && !audio_freeze)begin
   queue<=queue|pending|seq_fire|rec_fire;
   pending<=0;
   manual_queue<=manual_queue|manual_pending|manual_hit;
   manual_pending<=0;
  end else if(cycle<16 && (|manual_queue || |queue))begin
   if(|manual_queue) manual_queue<=manual_queue&(manual_queue-1'b1);
   else queue<=queue&(queue-1'b1);
   env[pick]<=256;elapsed[pick]<=0;latch_note[pick]<=sticky[pitch];notes[pick]<=pitch;times[pick]<=0;seeds[pick]<=16'hace1;
   active[pick]<=1;manual_active[pick]<=|manual_queue;oldest<=pick+1'b1;
  end else if(run && stage==25 && active[ch])begin
   if((!pedal && !latch_note[ch] && !sounding[note]) || env[ch]<256)begin
    if(elapsed[ch]+1'b1>=interval)begin
     elapsed[ch]<=0;
     if(env[ch]<=1)begin active[ch]<=0;manual_active[ch]<=0;end else env[ch]<=env[ch]-1'b1;
    end else elapsed[ch]<=elapsed[ch]+1'b1;
   end
   if(n==196607)begin active[ch]<=0;manual_active[ch]<=0;end
   times[ch]<=n+1'b1;
   seeds[ch]<={rnd[14:0],rnd[15]^rnd[13]^rnd[12]^rnd[10]};
  end
 end
end
reg signed [15:0] lut[0:1023];
initial $readmemh("quarter.hex",lut);

reg [15:0] levels[0:32767];
initial $readmemh("levels.hex",levels);

wire [3:0] voice=stage[3:0];
wire [2:0] partial=voice>=6 ? voice-6 : voice;
reg [31:0] steps[0:255];
initial $readmemh("steps.hex",steps);
reg [31:0] tuning;
wire [14:0] base=note*15'd1728+15'd2880;
wire [14:0] offset=partial*15'd288;
wire [14:0] time_index=n<32768 ? n[17:8] : 15'd96+n[17:10];
wire [14:0] addr=note==0 ? partial*15'd768+n[17:8] : base+offset+time_index;
always @(posedge clk)tuning<=steps[{note,voice}];
reg [31:0] tuned;
reg [15:0] measured;

wire signed [15:0] noise={7'd0,rnd[15:7]}-16'sd256;
wire signed [15:0] strike=n>=2048 ? 16'sd0 : noise*(16'sd4-$signed({1'b0,n[10:9]}));
always @(posedge clk)begin
 measured<=levels[addr];
 tuned<=n*tuning;
end
reg signed [15:0] a,scaled,mixed;
reg signed [16:0] factor;
reg signed [32:0] weighted;
reg signed [17:0] sum;
wire signed [32:0] rounded=(weighted+33'sd2048)>>>12;

wire [17:0] remaining=18'd196607-n;
wire [9:0] natural=n<256 ? {n[7:0],1'b0} : remaining<16384 ? remaining[14:5] : 10'd512;
reg signed [26:0] product;
wire signed [15:0] value=(product+27'sd256)>>>9;
reg signed [19:0] acc=0;
wire signed [19:0] limited=acc>24000 ? 24000+((acc-24000)>>>3) :
 acc< -24000 ? -24000+((acc+24000)>>>3) : acc;
assign pcm=limited>32767 ? 16'h7fff : limited< -32768 ? 16'h8000 : limited[15:0];
wire [9:0] quarter=tuned[30] ? -tuned[29:20] : tuned[29:20];
reg neg,peak;
wire signed [15:0] amplitude=peak ? 16'sd6000 : a;
reg signed [25:0] damped;
always @(posedge clk)begin
 // One partial per clock: tuning, phase, LUT, scale, multiply, accumulate.
 a<=lut[quarter];neg<=tuned[31];peak<=tuned[30] && tuned[29:20]==0;
 scaled<=neg ? -amplitude : amplitude;
 damped<=value*$signed({1'b0,env[ch]});
 product<=mixed*$signed({1'b0,natural});
 weighted<=scaled*factor;
 if((tick && !audio_freeze) || panic)acc<=0;
 if(run)begin
  if(stage==0)sum<=0;
  if(stage>=5 && stage<=16)sum<=sum+rounded[17:0];
  if(stage==17)mixed<=$signed(sum[16:1])+strike;
  if(stage==21 && active[ch] && !panic)acc<=acc+(damped>>>8);
 end
end
reg [15:0] m1,m2;
always @(posedge clk)begin m1<=measured;m2<=m1;factor<={1'b0,m2};end
always @(posedge clk)begin
 if(div==DIV-1)begin
  div<=0;HP_BCK<=~HP_BCK;
  if(HP_BCK)begin
   slot<=slot+1'b1;
   if(slot[3:0]==0)HP_WS<=slot[4];
   HP_DIN<=frame[4'd0-slot[3:0]];
  end
 end else div<=div+1'b1;
 if(tick)begin

  frame<=audio_freeze ? 0 : audio;
 end
end
endmodule

