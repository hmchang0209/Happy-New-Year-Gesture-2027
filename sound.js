// Cue control for an optional, user-supplied soundtrack. No song is included.
window.cardScore=(()=>{
 let buffer=null,loading=null,phase='off',active=null,epoch=0,muted=false;
 const log=[];
 const record=(name)=>{log.push([name,Math.round(performance.now())]);if(log.length>36)log.shift()};
 const context=()=>typeof gearCtx==='undefined'?null:gearCtx;
 const load=()=>{
  if(!context())return;
  if(!loading)loading=Promise.resolve(decodeAsset('__SOUND_DATA__')).then(bytes=>context().decodeAudioData(bytes)).then(b=>{
   if(b.duration<26.9||b.duration>27.5){buffer={song:b,bed:b,endLoop:b,loopFrom:0,plain:true};record('decoded');start();return}
   // Blend the end of the sung phrase into the pickup. No lyric is repeated mid-word.
   const sr=b.sampleRate,overlap=Math.round(.116*sr),end=Math.round(16.77*sr),begin=Math.round(5.925*sr);
   const bed=context().createBuffer(b.numberOfChannels,end,sr);
   for(let ch=0;ch<b.numberOfChannels;ch++){
    const src=b.getChannelData(ch),dst=bed.getChannelData(ch);
    dst.set(src.subarray(0,end));
    for(let i=0;i<overlap;i++){
     const a=.5-.5*Math.cos(Math.PI*i/overlap);
     dst[end-overlap+i]=(1-a)*dst[end-overlap+i]+a*src[begin-overlap+i]
    }
   }
   const tailEnd=Math.round((b.duration-.10)*sr), blend=Math.round(1.92*sr), intro=Math.round(.72*sr);
   const endLoop=context().createBuffer(b.numberOfChannels,tailEnd,sr);
   for(let ch=0;ch<b.numberOfChannels;ch++){
    const samples=b.getChannelData(ch),out=endLoop.getChannelData(ch);
    out.set(samples.subarray(0,tailEnd));
    for(let i=0;i<blend;i++){
     const t=i/blend;
     const incoming=.5-.5*Math.cos(Math.PI*Math.min(1,t*5));
     out[tailEnd-blend+i]=samples[tailEnd-blend+i]*(1-t*t)+samples[intro+i]*incoming
    }
   }
   buffer={song:b,bed,endLoop,loopFrom:(intro+blend)/sr};record('decoded');start()
  }).catch(e=>{loading=null;record('error');console.warn('配乐加载失败',e)})
 };
 function stop(seconds){
  if(!active)return;
  const {src,gain}=active,at=context().currentTime;
  if(active.tail){
   const g=active.wet.gain;
   if(g.cancelAndHoldAtTime)g.cancelAndHoldAtTime(at);else g.cancelScheduledValues(at);
   g.linearRampToValueAtTime(0,at+seconds);active.tail.stop(at+seconds+.02)
  }
  active=null;
  if(gain.gain.cancelAndHoldAtTime)gain.gain.cancelAndHoldAtTime(at);
  else {const value=gain.gain.value;gain.gain.cancelScheduledValues(at);gain.gain.setValueAtTime(value,at)}
  gain.gain.linearRampToValueAtTime(0,at+seconds);src.stop(at+seconds+.01)
 }
 function start(){
  const ac=context();
  if(muted||!ac||!buffer||active||phase==='off'||document.hidden)return;
  if(buffer.plain){
    const src=ac.createBufferSource(),gain=ac.createGain();
    src.buffer=buffer.song;src.loop=true;src.connect(gain).connect(ac.destination);
    gain.gain.value=phase==='count'?.23:.43;active={src,gain};
    src.onended=()=>{if(active?.src===src)active=null;src.disconnect();gain.disconnect()};
    src.start();record(phase);return
  }
  const t=ac.currentTime,delta=Math.max(0,t-epoch);
  const bed=phase==='browse',count=phase==='count';
  let offset=bed?11.59:count?16.715+delta:19.135+delta;
  if(!bed&&!count&&offset>=buffer.endLoop.duration)
   offset=buffer.loopFrom+(offset-buffer.endLoop.duration)%(buffer.endLoop.duration-buffer.loopFrom);
  const length=count?19.135-offset:Infinity;
  if(length<=.13)return;
  const src=ac.createBufferSource(),gain=ac.createGain(),g=gain.gain;
  src.buffer=bed?buffer.bed:count?buffer.song:buffer.endLoop;
  if(!bed&&!count){src.loop=true;src.loopStart=buffer.loopFrom;src.loopEnd=src.buffer.duration}
  if(bed){src.loop=true;src.loopStart=5.925;src.loopEnd=src.buffer.duration}
  src.connect(gain).connect(ac.destination);
  g.setValueAtTime(0,t);
  if(bed)g.linearRampToValueAtTime(.455,t+.105);
  else if(count){
   g.linearRampToValueAtTime(.274,t+Math.min(.10,length*.3));
   g.setValueAtTime(.274,t+length*.75);g.linearRampToValueAtTime(0,t+length)
  }else{
   if(delta<3.7){
    g.linearRampToValueAtTime(.275,t+.045);g.linearRampToValueAtTime(.51,t+.42);
    g.setValueAtTime(.51,t+4.3-delta);g.linearRampToValueAtTime(.34,t+5.98-delta)
   }else g.linearRampToValueAtTime(.34,t+.14)
  }
  src.onended=()=>{if(active?.src===src&&!active.tail)active=null;src.disconnect();gain.disconnect()};
  active={src,gain};record(phase);src.start(t,offset);
  if(count){
   // A quiet decay bridges the time the hand stays closed after the last beat.
   src.stop(t+length+.01)
   if(length>.7){
    const tail=ac.createBufferSource(),wet=ac.createGain(),when=t+length-.56;
    tail.buffer=buffer.song;tail.connect(wet).connect(ac.destination);
    wet.gain.setValueAtTime(0,when);wet.gain.linearRampToValueAtTime(.19,when+.45);wet.gain.linearRampToValueAtTime(0,when+2.22);
    tail.start(when,24.89);tail.stop(when+2.22);
    active.tail=tail;active.wet=wet;
    tail.onended=()=>{tail.disconnect();wet.disconnect();if(active?.tail===tail)active=null}
   }
  }
 }
 function set(next,silent=false){
  muted=silent;
  if(buffer?.plain&&active&&!silent&&next!=='off'){phase=next;active.gain.gain.setTargetAtTime(phase==='count'?.23:.43,context().currentTime,.09);return}
  if(phase===next){if(muted)stop(.03);else start();return}
  stop(next==='off'?.033:next==='end'?.075:.21);phase=next;
  epoch=context()?.currentTime||0;
  if(next!=='off'){load();start()}else record('off')
 }
 function refresh(){
  if(document.hidden)stop(.04);else start()
 }
 document.addEventListener('visibilitychange',refresh);
 window.addEventListener('pagehide',()=>set('off'));
 return {set,preload:load,log,playing:()=>!!active}
})();
