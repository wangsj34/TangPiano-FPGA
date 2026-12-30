from pathlib import Path
s=Path('../tones8/sine.v').read_text()
old=Path('../Tang_15_rec/player.v').read_text()
tx=old[old.index('    reg [9:0] txbits'):old.index('    localparam IDLE')]
s=s[:s.index('wire panic')]+tx+"""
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
wire [14:0] s2_hit=press ? (15'b1<<next_key) : 0;
wire [14:0] manual_hit=pressed | pc_on | s2_hit;
wire [14:0] hit=manual_hit | seq_fire | rec_fire;
wire [14:0] sounding=keys[14:0] | down | rec_held | seq_held;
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
sequencer seq(clk,1'b1,tick,keys[15] && !rec_on && !rec_play,valid,code,seq_fire,seq_held,freeze,seq_run,panic_seq,ack,ans,transport);
scope monitor(clk,1'b1,valid,code,tick,freeze ? 16'd0 : audio,freeze ? 15'd0 : sounding,hit,transport,sending || send,scope_send,scope_byte,rec_on,rec_play,rec_full,rec_count,rec_data,inspect);
piano_dsp fx(clk,panic,tick && !freeze,valid,code,pcm,audio);
reg [8:0] env[0:7];
reg [5:0] elapsed[0:7];
reg [7:0] latch_note=0;
wire [5:0] interval=speed==0 ? 18 : speed==1 ? 36 : 54;
"""+s[s.index('reg [9:0] cycle'):]
s=s.replace(" if(valid && code[7:4]==4'h3)packet<={packet[11:0],code[3:0]};",'').replace(' if(tick)cycle<=0;', ' if(tick && !freeze)cycle<=0;').replace('if(tick)begin queue','if(tick && !freeze)begin queue')
s=s.replace('notes[pick]<=pitch;',"""env[pick]<=256;elapsed[pick]<=0;latch_note[pick]<=sticky[pitch];notes[pick]<=pitch;""").replace('   if(n==196607)',"""   if((!pedal && !latch_note[ch] && !sounding[note]) || env[ch]<256)begin
    if(elapsed[ch]+1'b1>=interval)begin
     elapsed[ch]<=0;
     if(env[ch]<=1)active[ch]<=0;else env[ch]<=env[ch]-1'b1;
    end else elapsed[ch]<=elapsed[ch]+1'b1;
   end
   if(n==196607)""")
s=s.replace('lut[0:4095]','lut[0:1023]').replace('"lut.hex"','"quarter.hex"').replace('wire signed [15:0] pcm=', 'assign pcm=')
s=s.replace('always @(posedge clk)begin\n // One partial',"""wire [9:0] quarter=tuned[30] ? -tuned[29:20] : tuned[29:20];
reg neg,peak;
wire signed [15:0] amplitude=peak ? 16'sd6000 : a;
reg signed [25:0] damped;
always @(posedge clk)begin
 // One partial""").replace('a<=lut[tuned[31:20]];','a<=lut[quarter];neg<=tuned[31];peak<=tuned[30] && tuned[29:20]==0;').replace('scaled<=a;',"""scaled<=neg ? -amplitude : amplitude;
 damped<=value*$signed({1'b0,env[ch]});""").replace('if(tick || panic)acc','if((tick && !freeze) || panic)acc').replace('stage==20','stage==21').replace('acc<=acc+value','acc<=acc+(damped>>>8)')
s=s[:s.index('// CRC')]+"""always @(posedge clk)begin
"""+s[s.index(' if(div==') :s.index('  frame<=pcm;')]+"""  frame<=freeze ? 0 : audio;
 end
end
endmodule
"""
Path('sine.v').write_text(s)
PY=Path('../tones8/tb.v').read_text().replace('cmd(48);cmd(48);cmd(63);cmd(63);cmd("G");','cmd(175);cmd(96);cmd(96);cmd(111);cmd(111);').replace('if(dut.pcm!==expected[i])','if(dut.audio!==expected[i] || dut.pcm!==expected[i])')
Path('tb.v').write_text(PY)
t=Path('../Tang_15_rec/rec_tb.v').read_text().replace('player #','sine #')
t=t[:t.index('reg [2:0] mode')]+t[t.index('task cmd'):]
t=t.replace('dut.boundary','dut.tick').replace('dut.ready',"1'b1").replace('dut.loaded=1;force dut.word_data=data;','').replace('dut.frame!==600','dut.active!==7').replace('dut.frame!==100','dut.active!==1')
t=t[:t.index('always @(posedge clk)if(dut.tick')]+t[t.index('task load'):]
Path('rec_tb.v').write_text(t)
