// 2048 records: time in 46875 Hz frames, note-on edges, held mask.
// Final all-off record preserves duration. First note defines time zero.
module recorder(input clk,loaded,frame,valid,input [7:0] code,
 input [14:0] live,hits,input [10:0] inspect,
 output reg [53:0] data,output reg [11:0] count=0,
 output reg recording=0,output reg replay=0,output reg full=0,
 output reg [14:0] fire=0,output reg [14:0] held=0);
 reg [53:0] mem[0:2047];
 reg [23:0] elapsed=0;
 reg [14:0] prev=0;
 reg [10:0] pos=0;
 reg [1:0] waitmem=0;
 reg writing=0;
 reg [3:0] n=0;
 reg [55:0] shift=0;
 wire cmd=loaded && valid;
 wire stop=cmd && (code=="!" || code=="W" || code=="{");
 wire arm=cmd && code=="#";
 wire start=cmd && code=="$";
 wire load=cmd && code=="%";
 wire nib=cmd && code[7:4]==6;
 wire limit=count==2047 || elapsed==24'hffffff;
 wire finish=recording && (stop || limit);
 wire change=recording && !finish && ((live!=prev) || |hits);
 wire push=writing && nib && n==13 && !count[11];
 wire [10:0] addr=replay ? pos : inspect;
 wire [53:0] word=push ? {shift[49:0],code[3:0]} :
                  finish ? {elapsed,30'b0} : {elapsed,hits,live};
 always @(posedge clk) begin
    data<=mem[addr];
    if(loaded && (push || change || (finish && count!=0)))mem[count[10:0]]<=word;
 end
 always @(posedge clk) begin
    fire<=0;
    if(!loaded)begin
        replay<=0;recording<=0;held<=0;writing<=0;
    end else if(arm || load)begin
        replay<=0;held<=0;recording<=arm;count<=0;elapsed<=0;
        prev<=0;full<=0;writing<=load;n<=0;
    end else if(stop || finish)begin
        if(finish && count!=0)count<=count+1'b1;
        if(recording && limit)full<=1;
        recording<=0;replay<=0;held<=0;writing<=0;
    end else if(writing)begin
        if(nib)begin
            shift<={shift[51:0],code[3:0]};
            if(n==13)begin n<=0;if(!count[11])count<=count+1'b1;end
            else n<=n+1'b1;
        end
        if(cmd && code=="&")begin writing<=0;if(n!=0)count<=0;end
    end else if(recording)begin
        if(change)begin prev<=live;count<=count+1'b1;end
        if(frame && (count!=0 || change))elapsed<=elapsed+1'b1;
    end else if(start && count>=2)begin
        replay<=1;pos<=0;elapsed<=0;waitmem<=2;held<=0;
    end else if(replay)begin
        if(frame && elapsed!=24'hffffff)elapsed<=elapsed+1'b1;
        if(waitmem!=0)waitmem<=waitmem-1'b1;
        else if(elapsed>=data[53:30])begin
            fire<=data[29:15];held<=data[14:0];
            if({1'b0,pos}+12'd1>=count)begin replay<=0;held<=0;end
            else begin pos<=pos+1'b1;waitmem<=2;end
        end
    end
 end
endmodule
