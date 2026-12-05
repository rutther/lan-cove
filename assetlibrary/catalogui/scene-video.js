// Render by frame index. Slow GPUs take longer without changing the speed of the shot.
import {Output,BufferTarget,Mp4OutputFormat,WebMOutputFormat,CanvasSource,canEncodeVideo,EncodedPacket,EncodedVideoPacketSource} from "./vendor/scene-video-codecs.js";

async function webpPacket(canvas){
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/webp",.97));
  if(blob?.type!=="image/webp")throw Error("此浏览器没有可用的视频编码器。可使用本机地址或 HTTPS 重试。");
  const bytes=new Uint8Array(await blob.arrayBuffer()),view=new DataView(bytes.buffer);
  for(let i=12;i+8<=bytes.length;){
    const size=view.getUint32(i+4,true);
    if(i+8+size>bytes.length)break;
    if(String.fromCharCode(...bytes.subarray(i,i+4))==="VP8 ")return bytes.subarray(i+8,i+8+size);
    i+=8+size+(size%2);
  }
  throw Error("当前浏览器无法生成兼容的视频帧。请通过本机地址或 HTTPS 重试。");
}

async function selectEncoder(width,height,fps){
  if(typeof VideoEncoder==="undefined")return null;
  const bitrate=Math.round(width*height*fps*.4);
  // Some desktop AVC drivers accept a 4K configuration but severely undershoot
  // its bitrate and introduce large chroma blocks. Prefer the offline software path.
  for(const hardwareAcceleration of ["prefer-software","no-preference"]){
    for(const codec of ["avc","vp9","vp8"]){
      for(const bitrateMode of ["constant","variable"]){
        const options={bitrate,bitrateMode,hardwareAcceleration,latencyMode:"quality"};
        if(await canEncodeVideo(codec,{width,height,frameRate:fps,...options}))return {codec,...options};
      }
    }
  }
  return null;
}

export async function encodeTour({view,poseAt,seconds,width,fps=30,signal,progress}){
  if(fps!==30&&fps!==60)throw Error("请选择 30 或 60 fps");
  const height=width*9/16,total=Math.max(1,Math.round(seconds*fps));
  const canvas=document.createElement("canvas");canvas.width=width;canvas.height=height;
  const context=canvas.getContext("2d",{alpha:false,colorSpace:"srgb"});
  if(!context)throw Error("无法创建视频画布");
  const encoder=await selectEncoder(width,height,fps);
  signal.throwIfAborted();
  const mp4=encoder?.codec==="avc",target=new BufferTarget();
  const output=new Output({format:mp4?new Mp4OutputFormat():new WebMOutputFormat(),target});
  const source=encoder?new CanvasSource(canvas,encoder):new EncodedVideoPacketSource("vp8");
  output.addVideoTrack(source,{frameRate:fps});
  let started=false,restore;
  try{
    await output.start();started=true;
    restore=await view.startMovie(width,height);
    for(let i=0;i<total;i++){
      signal.throwIfAborted();
      view.movieFrame(poseAt(i/Math.max(1,total-1)),context);
      if(encoder)await source.add(i/fps,1/fps);
      else{
        const packet=new EncodedPacket(await webpPacket(canvas),"key",i/fps,1/fps,i);
        await source.add(packet,i===0?{decoderConfig:{codec:"vp8",codedWidth:width,codedHeight:height}}:undefined);
      }
      progress(i+1,total);
      if(i%4===0)await new Promise(resolve=>setTimeout(resolve,0));
    }
    signal.throwIfAborted();source.close();await output.finalize();started=false;
    signal.throwIfAborted();
    const blob=new Blob([target.buffer],{type:mp4?"video/mp4":"video/webm"});
    return {blob,extension:mp4?"mp4":"webm",averageMbps:blob.size*8*fps/total/1e6};
  }finally{
    try{if(started && output.state!=="finalized")await output.cancel();}finally{restore?.();}
  }
}
