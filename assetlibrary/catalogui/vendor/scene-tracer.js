import{$b as Tc,A as Ue,Ab as R,Ac as Vc,B as _s,Bb as tc,Bc as E,C as ta,Cb as rc,Cc as Uc,D as ra,Db as ic,Dc as Oi,E as Nr,Eb as sc,Ec as N,Fb as nc,Fc as ki,Gb as oc,Gc as Te,Hb as ac,Hc as Wc,Ib as lc,Ic as Gc,Jb as cc,Jc as jc,K as Ll,Kb as uc,Kc as Ns,L as Ni,La as Ah,Lb as fc,Lc as qc,M as Ol,Mb as dc,Mc as C,N as Er,Nb as hc,Nc as q,O as kl,Ob as mc,P as Hl,Pb as pc,Pc as Hi,Q as Ei,Qb as gc,Qc as Ye,R as K,Rb as xc,S as zl,Sb as yc,Sc as Kc,T as P,Tb as vc,U as Xt,Ub as Oe,Uc as xt,V as Br,Vb as sa,Vc as Qc,W as Vl,Wb as na,Wc as oa,X as xr,Xb as bc,Xc as Vr,Y as Lr,Yb as gt,Z as H,Za as jl,Zb as zr,_a as kr,_b as Sc,a as Ch,aa as Ul,ac as De,ba as Rs,bb as ql,bc as wc,ca as Wl,cc as G,da as $e,db as Ph,dc as As,e as pr,ea as le,ec as Ic,f as Ar,fa as Bi,fc as _c,g as Pr,ga as We,gb as Kl,gc as Rc,h as it,ha as ia,hb as Ql,hc as $c,i as Nl,ic as Dc,j as Qt,ja as Or,jb as Xl,jc as Ps,kc as Fc,lb as Xe,lc as Mc,m as ea,ma as $s,mc as Cc,n as mt,nc as Ac,o as gr,oa as Ds,oc as Pc,p as El,pa as Fs,pb as yr,pc as Nc,q as st,qa as Li,qb as Yl,qc as Ec,ra as Gl,rb as Ms,rc as Bc,sb as Se,sc as Lc,t as be,ta as xe,tb as Zl,tc as Oc,ub as At,uc as Ge,vb as Hr,vc as kc,w as Bl,wb as vr,wc as Hc,x as nt,xb as Cs,xc as ne,y as ot,yb as Jl,yc as Yt,z as pt,zb as ec,zc}from"./scene-shared-N3VTT4BQ.js";var Ur=Math.pow(2,-24),Zt=Symbol("SKIP_GENERATION"),Es={strategy:0,maxDepth:40,targetLeafSize:10,useSharedArrayBuffer:!1,setBoundingBox:!0,onProgress:null,indirect:!1,verbose:!0,range:null,[Zt]:!1};function re(o,e,t){return t.min.x=e[o],t.min.y=e[o+1],t.min.z=e[o+2],t.max.x=e[o+3],t.max.y=e[o+4],t.max.z=e[o+5],t}function zi(o){let e=-1,t=-1/0;for(let r=0;r<3;r++){let i=o[r+3]-o[r];i>t&&(t=i,e=r)}return e}function aa(o,e,t){for(let r=0;r<3;r++){let i=e[o+2*r],s=e[o+2*r+1],n=i-s,l=i+s;n<t[r]&&(t[r]=n),l>t[r+3]&&(t[r+3]=l)}}function Bs(o){let e=o[3]-o[0],t=o[4]-o[1],r=o[5]-o[2];return 2*(e*t+t*r+r*e)}function j(o,e){return e[o+15]===65535}function te(o,e){return e[o+6]}function ie(o,e){return e[o+14]}function Y(o){return o+8}function Z(o,e){let t=e[o+6];return o+t*8}function Wr(o,e){return e[o+7]}function Ls(o,e,t,r,i){let s=1/0,n=1/0,l=1/0,a=-1/0,u=-1/0,c=-1/0,f=1/0,d=1/0,h=1/0,g=-1/0,v=-1/0,x=-1/0,T=o.offset||0;for(let m=(e-T)*6,b=(e+t-T)*6;m<b;m+=6){let y=o[m+0],S=o[m+1],I=y-S,w=y+S;I<s&&(s=I),w>a&&(a=w),y<f&&(f=y),y>g&&(g=y);let D=o[m+2],F=o[m+3],_=D-F,M=D+F;_<n&&(n=_),M>u&&(u=M),D<d&&(d=D),D>v&&(v=D);let $=o[m+4],A=o[m+5],B=$-A,V=$+A;B<l&&(l=B),V>c&&(c=V),$<h&&(h=$),$>x&&(x=$)}r[0]=s,r[1]=n,r[2]=l,r[3]=a,r[4]=u,r[5]=c,i[0]=f,i[1]=d,i[2]=h,i[3]=g,i[4]=v,i[5]=x}var vt=8,ca=8,la=new Int32Array(vt),yt=new Float32Array(vt*6),Gr=new Float32Array(vt*6),at=new Float32Array(6),Os=new Float32Array(6),Jt=new Int32Array(ca),Zc=new Float32Array(ca*6);function Eh(o,e,t,r){for(let i=0;i<3;i++){let s=e[o+2*i],n=e[o+2*i+1],l=s-n,a=s+n;l<t[r+i]&&(t[r+i]=l),a>t[r+i+3]&&(t[r+i+3]=a)}}function Jc(o,e){let t=o[e+3]-o[e],r=o[e+4]-o[e+1],i=o[e+5]-o[e+2];return 2*(t*r+r*i+i*t)}function tu(o,e,t,r,i,s){let n=-1,l=0;if(s===0)n=zi(e),n!==-1&&(l=(e[n]+e[n+3])/2);else if(s===1)n=zi(o),n!==-1&&(l=Bh(t,r,i,n));else if(s===2){let a=Bs(o),u=1.25*i,c=t.offset||0,f=(r-c)*6,d=(r+i-c)*6;for(let h=0;h<3;h++){let g=e[h],T=(e[h+3]-g)/vt;if(i<ca){for(let m=0;m<i;m++){let b=f+m*6,y=t[b+2*h],S=m;for(;S>0&&t[Jt[S-1]+2*h]>y;)Jt[S]=Jt[S-1],S--;Jt[S]=b}for(let m=0;m<3;m++)at[m]=1/0,at[m+3]=-1/0,Os[m]=1/0,Os[m+3]=-1/0;for(let m=i-1;m>=0;m--)aa(Jt[m],t,Os),Zc.set(Os,m*6);for(let m=0;m<i-1;m++){aa(Jt[m],t,at);let b=t[Jt[m+1]+2*h];if(t[Jt[m]+2*h]===b)continue;let y=m+1,S=i-y,I=Bs(at)/a,w=Jc(Zc,y*6)/a,D=1+1.25*(I*y+w*S);D<u&&(n=h,u=D,l=b)}}else{for(let y=0;y<vt;y++){la[y]=0;for(let S=0;S<3;S++)yt[y*6+S]=1/0,yt[y*6+S+3]=-1/0}for(let y=f;y<d;y+=6){let w=~~((t[y+2*h]-g)/T);w>=vt&&(w=vt-1),la[w]++,Eh(y,t,yt,w*6)}let m=(vt-1)*6;for(let y=0;y<6;y++)Gr[m+y]=yt[m+y];for(let y=vt-2;y>=0;y--){let S=y*6,I=S+6;for(let w=0;w<3;w++)Gr[S+w]=Math.min(yt[S+w],Gr[I+w]),Gr[S+w+3]=Math.max(yt[S+w+3],Gr[I+w+3])}let b=0;for(let y=0;y<vt-1;y++){let S=y*6,I=la[y];if(I!==0)for(let M=0;M<3;M++)b===0?(at[M]=yt[S+M],at[M+3]=yt[S+M+3]):(at[M]=Math.min(at[M],yt[S+M]),at[M+3]=Math.max(at[M+3],yt[S+M+3]));b+=I;let w=0,D=0;b!==0&&(w=Bs(at)/a);let F=i-b;F!==0&&(D=Jc(Gr,S+6)/a);let _=1+1.25*(w*b+D*F);_<u&&(n=h,u=_,l=g+T+y*T)}}}}else typeof s=="function"?{axis:n,pos:l}=s(o,e,t,r,i,t.offset):console.warn(`BVH: Invalid build strategy value ${s} used.`);return{axis:n,pos:l}}function Bh(o,e,t,r){let i=0,s=o.offset;for(let n=e,l=e+t;n<l;n++)i+=o[(n-s)*6+r*2];return i/t}function ru(o,e,t,r,i,s){let n=r,l=r+i-1,a=s.pos,u=s.axis*2,c=t.offset||0;for(;;){for(;n<=l&&t[(n-c)*6+u]<a;)n++;for(;n<=l&&t[(l-c)*6+u]>=a;)l--;if(n<l){for(let f=0;f<e;f++){let d=o[n*e+f];o[n*e+f]=o[l*e+f],o[l*e+f]=d}for(let f=0;f<6;f++){let d=n-c,h=l-c,g=t[d*6+f];t[d*6+f]=t[h*6+f],t[h*6+f]=g}n++,l--}else return n}}var Lh=Math.pow(2,32),jr=new Float32Array(6),ks=new Float32Array(6);function Oh(o,e,t,r,i,s){let{maxDepth:n,verbose:l,targetLeafSize:a,_strictLeafSize:u=1/0,strategy:c,onProgress:f,useSharedArrayBuffer:d=!1}=i,h=o.primitiveBuffer,g=o.primitiveBufferStride,v=d?SharedArrayBuffer:ArrayBuffer,x=new v(32*Math.max(1,2*Math.ceil(r)-1)),T=new Float32Array(x),m=new Uint32Array(x),b=new Uint16Array(x),y=0,S=!1;return Ls(e,t,r,jr,ks),D(t,r,0),x.slice(0,y*32);function I(F){f&&f((F-s.offset)/s.count)}function w(F,_,M){let $=F*2;m[F+6]=_,b[$+14]=M,b[$+15]=65535,I(_+M)}function D(F,_,M){let $=y++,A=$*8;T.set(jr,A),!S&&M>=n&&(S=!0,l&&console.warn(`BVH: Max depth of ${n} reached when generating BVH. Consider increasing maxDepth.`));let B=_>u;if(_<=a&&!B||M>=n){w(A,F,_);return}let V=tu(jr,ks,e,F,_,c),J=V.axis===-1?-1:ru(h,g,e,F,_,V);if(V.axis===-1||J===F||J===F+_){if(!B){w(A,F,_);return}V.axis=Math.max(0,zi(jr)),J=F+Math.max(1,Math.floor(_/2))}m[A+7]=V.axis;let Ve=J-F;Ls(e,F,Ve,jr,ks),D(F,Ve,M+1);let Be=y-$;if(Be>Lh)throw new Error("MeshBVH: Cannot store relative child node offset greater than 32 bits.");m[A+6]=Be;let z=_-Ve;Ls(e,J,z,jr,ks),D(J,z,M+1)}}function iu(o,e){let t=o.getRootRanges(e.range),r=t[0],i=t[t.length-1],s={offset:r.offset,count:i.offset+i.count-r.offset},n=new Float32Array(6*s.count);n.offset=s.offset,o.computePrimitiveBounds(s.offset,s.count,n),o._roots=t.map(l=>Oh(o,n,l.offset,l.count,e,s))}var er=class{constructor(e){this._getNewPrimitive=e,this._primitives=[]}getPrimitive(){let e=this._primitives;return e.length===0?this._getNewPrimitive():e.pop()}releasePrimitive(e){this._primitives.push(e)}};var ua=class{constructor(){this.float32Array=null,this.uint16Array=null,this.uint32Array=null;let e=[],t=null;this.setBuffer=r=>{t&&e.push(t),t=r,this.float32Array=new Float32Array(r),this.uint16Array=new Uint16Array(r),this.uint32Array=new Uint32Array(r)},this.clearBuffer=()=>{t=null,this.float32Array=null,this.uint16Array=null,this.uint32Array=null,e.length!==0&&this.setBuffer(e.pop())}}},Q=new ua;var tr,Kr,qr=[],Hs=new er(()=>new le);function su(o,e,t,r,i,s){tr=Hs.getPrimitive(),Kr=Hs.getPrimitive(),qr.push(tr,Kr),Q.setBuffer(o._roots[e]);let n=fa(0,o.geometry,t,r,i,s);Q.clearBuffer(),Hs.releasePrimitive(tr),Hs.releasePrimitive(Kr),qr.pop(),qr.pop();let l=qr.length;return l>0&&(Kr=qr[l-1],tr=qr[l-2]),n}function fa(o,e,t,r,i=null,s=0,n=0){let{float32Array:l,uint16Array:a,uint32Array:u}=Q,c=o*2;if(j(c,a)){let d=te(o,u),h=ie(c,a);return re(o,l,tr),r(d,h,!1,n,s+o/8,tr)}else{let _=function($){let{uint16Array:A,uint32Array:B}=Q,V=$*2;for(;!j(V,A);)$=Y($),V=$*2;return te($,B)},M=function($){let{uint16Array:A,uint32Array:B}=Q,V=$*2;for(;!j(V,A);)$=Z($,B),V=$*2;return te($,B)+ie(V,A)},d=Y(o),h=Z(o,u),g=d,v=h,x,T,m,b;if(i&&(m=tr,b=Kr,re(g,l,m),re(v,l,b),x=i(m),T=i(b),T<x)){g=h,v=d;let $=x;x=T,T=$,m=b}m||(m=tr,re(g,l,m));let y=j(g*2,a),S=t(m,y,x,n+1,s+g/8),I;if(S===2){let $=_(g),B=M(g)-$;I=r($,B,!0,n+1,s+g/8,m)}else I=S&&fa(g,e,t,r,i,s,n+1);if(I)return!0;b=Kr,re(v,l,b);let w=j(v*2,a),D=t(b,w,T,n+1,s+v/8),F;if(D===2){let $=_(v),B=M(v)-$;F=r($,B,!0,n+1,s+v/8,b)}else F=D&&fa(v,e,t,r,i,s,n+1);return!!F}}var Vi=new Q.constructor,zs=new Q.constructor,rr=new er(()=>new le),Qr=new le,Xr=new le,ha=new le,ma=new le,pa=!1;function nu(o,e,t,r){if(pa)throw new Error("MeshBVH: Recursive calls to bvhcast not supported.");pa=!0;let i=o._roots,s=e._roots,n,l=0,a=0,u=new H().copy(t).invert();for(let c=0,f=i.length;c<f;c++){Vi.setBuffer(i[c]),a=0;let d=rr.getPrimitive();re(0,Vi.float32Array,d),d.applyMatrix4(u);for(let h=0,g=s.length;h<g&&(zs.setBuffer(s[h]),n=lt(0,0,t,u,r,l,a,0,0,d),zs.clearBuffer(),a+=s[h].byteLength/32,!n);h++);if(rr.releasePrimitive(d),Vi.clearBuffer(),l+=i[c].byteLength/32,n)break}return pa=!1,n}function lt(o,e,t,r,i,s=0,n=0,l=0,a=0,u=null,c=!1){let f,d;c?(f=zs,d=Vi):(f=Vi,d=zs);let h=f.float32Array,g=f.uint32Array,v=f.uint16Array,x=d.float32Array,T=d.uint32Array,m=d.uint16Array,b=o*2,y=e*2,S=j(b,v),I=j(y,m),w=!1;if(I&&S)c?w=i(te(e,T),ie(e*2,m),te(o,g),ie(o*2,v),a,n+e/8,l,s+o/8):w=i(te(o,g),ie(o*2,v),te(e,T),ie(e*2,m),l,s+o/8,a,n+e/8);else if(I){let D=rr.getPrimitive();re(e,x,D),D.applyMatrix4(t);let F=Y(o),_=Z(o,g);re(F,h,Qr),re(_,h,Xr);let M=D.intersectsBox(Qr),$=D.intersectsBox(Xr);w=M&&lt(e,F,r,t,i,n,s,a,l+1,D,!c)||$&&lt(e,_,r,t,i,n,s,a,l+1,D,!c),rr.releasePrimitive(D)}else{let D=Y(e),F=Z(e,T);re(D,x,ha),re(F,x,ma);let _=u.intersectsBox(ha),M=u.intersectsBox(ma);if(_&&M)w=lt(o,D,t,r,i,s,n,l,a+1,u,c)||lt(o,F,t,r,i,s,n,l,a+1,u,c);else if(_)if(S)w=lt(o,D,t,r,i,s,n,l,a+1,u,c);else{let $=rr.getPrimitive();$.copy(ha).applyMatrix4(t);let A=Y(o),B=Z(o,g);re(A,h,Qr),re(B,h,Xr);let V=$.intersectsBox(Qr),J=$.intersectsBox(Xr);w=V&&lt(D,A,r,t,i,n,s,a,l+1,$,!c)||J&&lt(D,B,r,t,i,n,s,a,l+1,$,!c),rr.releasePrimitive($)}else if(M)if(S)w=lt(o,F,t,r,i,s,n,l,a+1,u,c);else{let $=rr.getPrimitive();$.copy(ma).applyMatrix4(t);let A=Y(o),B=Z(o,g);re(A,h,Qr),re(B,h,Xr);let V=$.intersectsBox(Qr),J=$.intersectsBox(Xr);w=V&&lt(F,A,r,t,i,n,s,a,l+1,$,!c)||J&&lt(F,B,r,t,i,n,s,a,l+1,$,!c),rr.releasePrimitive($)}}return w}var St=new class{constructor(){let o=null,e=null,t=null,r=!1;this.root=null,this.buffer=null,this.uint32Array=null,this.uint16Array=null,this.setBVH=(s,n)=>{if(r)throw new Error("BVHTraversalHelper: cannot call setBVH during an active traversal.");this.root=n,this.buffer=o=s._roots[n],this.uint16Array=t=new Uint16Array(o),this.uint32Array=e=new Uint32Array(o)},this.reset=()=>{this.root=null,this.buffer=o=null,this.uint16Array=t=null,this.uint32Array=e=null},this.getRangeStart=s=>{let n=s*2;for(;!j(n,t);)s=Y(s),n=s*2;return te(s,e)},this.getRangeEnd=s=>{let n=s*2;for(;!j(n,t);)s=Z(s,e),n=s*2;return te(s,e)+ie(n,t)};let i=(s,n,l)=>{let a=n*2,u=j(a,t);if(!s(l,u,n)&&!u){let f=Y(n),d=Z(n,e);i(s,f,l+1),i(s,d,l+1)}};this.traverseBuffer=s=>{if(r)throw new Error("BVHTraversalHelper: cannot start a traversal during an active traversal.");r=!0;try{i(s,0,0)}finally{r=!1}},this.traverse=s=>{this.traverseBuffer((n,l,a)=>{if(l){let u=a*2,c=e[a+6],f=t[u+14];return s(n,l,new Float32Array(o,a*4,6),c,f)}else{let u=Wr(a,e);return s(n,l,new Float32Array(o,a*4,6),u)}})}}};var ou="0.10.0";var au=new le,Yr=new Float32Array(6);typeof window<"u"&&(window.__THREE_MESH_BVH__?console.warn("three-mesh-bvh: Multiple instances of three-mesh-bvh being imported."):window.__THREE_MESH_BVH__=ou);var ir=class{constructor(){this._roots=null,this.primitiveBuffer=null,this.primitiveBufferStride=null}init(e){e={...Es,...e},iu(this,e)}getRootRanges(){throw new Error("BVH: getRootRanges() not implemented")}writePrimitiveBounds(){throw new Error("BVH: writePrimitiveBounds() not implemented")}writePrimitiveRangeBounds(e,t,r,i){let s=1/0,n=1/0,l=1/0,a=-1/0,u=-1/0,c=-1/0;for(let f=e,d=e+t;f<d;f++){this.writePrimitiveBounds(f,Yr,0);let[h,g,v,x,T,m]=Yr;h<s&&(s=h),x>a&&(a=x),g<n&&(n=g),T>u&&(u=T),v<l&&(l=v),m>c&&(c=m)}return r[i+0]=s,r[i+1]=n,r[i+2]=l,r[i+3]=a,r[i+4]=u,r[i+5]=c,r}computePrimitiveBounds(e,t,r){let i=r.offset||0;for(let s=e,n=e+t;s<n;s++){this.writePrimitiveBounds(s,Yr,0);let[l,a,u,c,f,d]=Yr,h=(l+c)/2,g=(a+f)/2,v=(u+d)/2,x=(c-l)/2,T=(f-a)/2,m=(d-u)/2,b=(s-i)*6;r[b+0]=h,r[b+1]=x+(Math.abs(h)+x)*Ur,r[b+2]=g,r[b+3]=T+(Math.abs(g)+T)*Ur,r[b+4]=v,r[b+5]=m+(Math.abs(v)+m)*Ur}return r}shiftPrimitiveOffsets(e){let t=this._indirectBuffer;if(t){if(t.BYTES_PER_ELEMENT===2&&t.some(r=>r+e>=2**16)){let r=t.buffer.constructor;t=new Uint32Array(new r(4*t.length)),t.set(this._indirectBuffer),this._indirectBuffer=t}for(let r=0,i=t.length;r<i;r++)t[r]+=e}else{let r=this._roots;for(let i=0;i<r.length;i++){let s=r[i],n=new Uint32Array(s),l=new Uint16Array(s),a=s.byteLength/32;for(let u=0;u<a;u++){let c=8*u,f=2*c;j(f,l)&&(n[c+6]+=e)}}}}traverse(e,t=0){St.setBVH(this,t),St.traverse(e),St.reset()}refit(){let e=this._roots;for(let t=0,r=e.length;t<r;t++){let i=e[t],s=new Uint32Array(i),n=new Uint16Array(i),l=new Float32Array(i),a=i.byteLength/32;for(let u=a-1;u>=0;u--){let c=u*8,f=c*2;if(j(f,n)){let h=te(c,s),g=ie(f,n);this.writePrimitiveRangeBounds(h,g,Yr,0),l.set(Yr,c)}else{let h=Y(c),g=Z(c,s);for(let v=0;v<3;v++){let x=l[h+v],T=l[h+v+3],m=l[g+v],b=l[g+v+3];l[c+v]=x<m?x:m,l[c+v+3]=T>b?T:b}}}}}getBoundingBox(e){return e.makeEmpty(),this._roots.forEach(r=>{re(0,new Float32Array(r),au),e.union(au)}),e}shapecast(e){let{boundsTraverseOrder:t,intersectsBounds:r,intersectsRange:i,intersectsPrimitive:s,scratchPrimitive:n,iterate:l}=e;if(i&&s){let f=i;i=(d,h,g,v,x)=>f(d,h,g,v,x)?!0:l(d,h,this,s,g,v,n)}else i||(s?i=(f,d,h,g)=>l(f,d,this,s,h,g,n):i=(f,d,h)=>h);let a=!1,u=0,c=this._roots;for(let f=0,d=c.length;f<d;f++){let h=c[f];if(a=su(this,f,r,i,t,u),a)break;u+=h.byteLength/32}return a}bvhcast(e,t,r){let{intersectsRanges:i}=r;return nu(this,e,t,i)}};function lu(){return typeof SharedArrayBuffer<"u"}function ga(o){return o.index?o.index.count:o.attributes.position.count}function sr(o){return ga(o)/3}function Hh(o,e=ArrayBuffer){return o>65535?new Uint32Array(new e(4*o)):new Uint16Array(new e(2*o))}function cu(o,e){if(!o.index){let t=o.attributes.position.count,r=e.useSharedArrayBuffer?SharedArrayBuffer:ArrayBuffer,i=Hh(t,r);o.setIndex(new We(i,1));for(let s=0;s<t;s++)i[s]=s}}function zh(o,e,t){let r=ga(o)/t,i=e||o.drawRange,s=i.start/t,n=(i.start+i.count)/t,l=Math.max(0,s),a=Math.min(r,n)-l;return{offset:Math.floor(l),count:Math.floor(a)}}function Vh(o,e){return o.groups.map(t=>({offset:t.start/e,count:t.count/e}))}function xa(o,e,t){let r=zh(o,e,t),i=Vh(o,t);if(!i.length)return[r];let s=[],n=r.offset,l=r.offset+r.count,a=ga(o)/t,u=[];for(let d of i){let{offset:h,count:g}=d,v=h,x=isFinite(g)?g:a-h,T=h+x;v<l&&T>n&&(u.push({pos:Math.max(n,v),isStart:!0}),u.push({pos:Math.min(l,T),isStart:!1}))}u.sort((d,h)=>d.pos!==h.pos?d.pos-h.pos:d.type==="end"?-1:1);let c=0,f=null;for(let d of u){let h=d.pos;c!==0&&h!==f&&s.push({offset:f,count:h-f}),c+=d.isStart?1:-1,f=h}return s}function Uh(o,e){let t=o[o.length-1],r=t.offset+t.count>2**16,i=o.reduce((u,c)=>u+c.count,0),s=r?4:2,n=e?new SharedArrayBuffer(i*s):new ArrayBuffer(i*s),l=r?new Uint32Array(n):new Uint16Array(n),a=0;for(let u=0;u<o.length;u++){let{offset:c,count:f}=o[u];for(let d=0;d<f;d++)l[a+d]=c+d;a+=f}return l}var nr=class extends ir{get indirect(){return!!this._indirectBuffer}get primitiveStride(){return null}get primitiveBufferStride(){return this.indirect?1:this.primitiveStride}set primitiveBufferStride(e){}get primitiveBuffer(){return this.indirect?this._indirectBuffer:this.geometry.index.array}set primitiveBuffer(e){}constructor(e,t={}){if(e.isBufferGeometry){if(e.index&&e.index.isInterleavedBufferAttribute)throw new Error("BVH: InterleavedBufferAttribute is not supported for the index attribute.")}else throw new Error("BVH: Only BufferGeometries are supported.");if(t.useSharedArrayBuffer&&!lu())throw new Error("BVH: SharedArrayBuffer is not available.");super(),this.geometry=e,this.resolvePrimitiveIndex=t.indirect?r=>this._indirectBuffer[r]:r=>r,this.primitiveBuffer=null,this.primitiveBufferStride=null,this._indirectBuffer=null,t={...Es,...t},t[Zt]||this.init(t)}init(e){let{geometry:t,primitiveStride:r}=this;if(e.indirect){let i=xa(t,e.range,r),s=Uh(i,e.useSharedArrayBuffer);this._indirectBuffer=s}else cu(t,e);super.init(e),!t.boundingBox&&e.setBoundingBox&&(t.boundingBox=this.getBoundingBox(new le))}getRootRanges(e){return this.indirect?[{offset:0,count:this._indirectBuffer.length}]:xa(this.geometry,e,this.primitiveStride)}raycastObject3D(){throw new Error("BVH: raycastObject3D() not implemented")}};var je=class{constructor(){this.min=1/0,this.max=-1/0}setFromPointsField(e,t){let r=1/0,i=-1/0;for(let s=0,n=e.length;s<n;s++){let a=e[s][t];r=a<r?a:r,i=a>i?a:i}this.min=r,this.max=i}setFromPoints(e,t){let r=1/0,i=-1/0;for(let s=0,n=t.length;s<n;s++){let l=t[s],a=e.dot(l);r=a<r?a:r,i=a>i?a:i}this.min=r,this.max=i}isSeparated(e){return this.min>e.max||e.min>this.max}};je.prototype.setFromBox=(function(){let o=new P;return function(t,r){let i=r.min,s=r.max,n=1/0,l=-1/0;for(let a=0;a<=1;a++)for(let u=0;u<=1;u++)for(let c=0;c<=1;c++){o.x=i.x*a+s.x*(1-a),o.y=i.y*u+s.y*(1-u),o.z=i.z*c+s.z*(1-c);let f=t.dot(o);n=Math.min(f,n),l=Math.max(f,l)}this.min=n,this.max=l}})();var Wh=(function(){let o=new P,e=new P,t=new P;return function(i,s,n){let l=i.start,a=o,u=s.start,c=e;t.subVectors(l,u),o.subVectors(i.end,i.start),e.subVectors(s.end,s.start);let f=t.dot(c),d=c.dot(a),h=c.dot(c),g=t.dot(a),x=a.dot(a)*h-d*d,T,m;x!==0?T=(f*d-g*h)/x:T=0,m=(f+T*d)/h,n.x=T,n.y=m}})(),Ui=(function(){let o=new K,e=new P,t=new P;return function(i,s,n,l){Wh(i,s,o);let a=o.x,u=o.y;if(a>=0&&a<=1&&u>=0&&u<=1){i.at(a,n),s.at(u,l);return}else if(a>=0&&a<=1){u<0?s.at(0,l):s.at(1,l),i.closestPointToPoint(l,!0,n);return}else if(u>=0&&u<=1){a<0?i.at(0,n):i.at(1,n),s.closestPointToPoint(n,!0,l);return}else{let c;a<0?c=i.start:c=i.end;let f;u<0?f=s.start:f=s.end;let d=e,h=t;if(i.closestPointToPoint(f,!0,e),s.closestPointToPoint(c,!0,t),d.distanceToSquared(f)<=h.distanceToSquared(c)){n.copy(d),l.copy(f);return}else{n.copy(c),l.copy(h);return}}}})(),uu=(function(){let o=new P,e=new P,t=new $s,r=new Xe;return function(s,n){let{radius:l,center:a}=s,{a:u,b:c,c:f}=n;if(r.start=u,r.end=c,r.closestPointToPoint(a,!0,o).distanceTo(a)<=l||(r.start=u,r.end=f,r.closestPointToPoint(a,!0,o).distanceTo(a)<=l)||(r.start=c,r.end=f,r.closestPointToPoint(a,!0,o).distanceTo(a)<=l))return!0;let v=n.getPlane(t);if(Math.abs(v.distanceToPoint(a))<=l){let T=v.projectPoint(a,e);if(n.containsPoint(T))return!0}return!1}})();var Gh=["x","y","z"],Pt=1e-15,fu=Pt*Pt;function Ze(o){return Math.abs(o)<Pt}var ve=class extends $e{constructor(...e){super(...e),this.isExtendedTriangle=!0,this.satAxes=new Array(4).fill().map(()=>new P),this.satBounds=new Array(4).fill().map(()=>new je),this.points=[this.a,this.b,this.c],this.plane=new $s,this.isDegenerateIntoSegment=!1,this.isDegenerateIntoPoint=!1,this.degenerateSegment=new Xe,this.needsUpdate=!0}intersectsSphere(e){return uu(e,this)}update(){let e=this.a,t=this.b,r=this.c,i=this.points,s=this.satAxes,n=this.satBounds,l=s[0],a=n[0];this.getNormal(l),a.setFromPoints(l,i);let u=s[1],c=n[1];u.subVectors(e,t),c.setFromPoints(u,i);let f=s[2],d=n[2];f.subVectors(t,r),d.setFromPoints(f,i);let h=s[3],g=n[3];h.subVectors(r,e),g.setFromPoints(h,i);let v=u.length(),x=f.length(),T=h.length();this.isDegenerateIntoPoint=!1,this.isDegenerateIntoSegment=!1,v<Pt?x<Pt||T<Pt?this.isDegenerateIntoPoint=!0:(this.isDegenerateIntoSegment=!0,this.degenerateSegment.start.copy(e),this.degenerateSegment.end.copy(r)):x<Pt?T<Pt?this.isDegenerateIntoPoint=!0:(this.isDegenerateIntoSegment=!0,this.degenerateSegment.start.copy(t),this.degenerateSegment.end.copy(e)):T<Pt&&(this.isDegenerateIntoSegment=!0,this.degenerateSegment.start.copy(r),this.degenerateSegment.end.copy(t)),this.plane.setFromNormalAndCoplanarPoint(l,e),this.needsUpdate=!1}};ve.prototype.closestPointToSegment=(function(){let o=new P,e=new P,t=new Xe;return function(i,s=null,n=null){this.needsUpdate&&this.update();let{start:l,end:a}=i,u=this.points,c,f=1/0,d=this.plane.distanceToPoint(l),h=this.plane.distanceToPoint(a);if(d*h<0&&this.plane.intersectLine(i,o)!==null&&this.containsPoint(o))return s&&s.copy(o),n&&n.copy(o),0;for(let g=0;g<3;g++){let v=(g+1)%3;t.start.copy(u[g]),t.end.copy(u[v]),Ui(t,i,o,e),c=o.distanceToSquared(e),c<f&&(f=c,s&&s.copy(o),n&&n.copy(e))}return this.closestPointToPoint(l,o),c=l.distanceToSquared(o),c<f&&(f=c,s&&s.copy(o),n&&n.copy(l)),this.closestPointToPoint(a,o),c=a.distanceToSquared(o),c<f&&(f=c,s&&s.copy(o),n&&n.copy(a)),Math.sqrt(f)}})();ve.prototype.intersectsTriangle=(function(){let o=new ve,e=new je,t=new je,r=new P,i=new P,s=new P,n=new P,l=new Xe,a=new Xe,u=new P,c=new K,f=new K;function d(b,y,S,I){let w=r;!b.isDegenerateIntoPoint&&!b.isDegenerateIntoSegment?w.copy(b.plane.normal):w.copy(y.plane.normal);let D=b.satBounds,F=b.satAxes;for(let $=1;$<4;$++){let A=D[$],B=F[$];if(e.setFromPoints(B,y.points),A.isSeparated(e)||(n.copy(w).cross(B),e.setFromPoints(n,b.points),t.setFromPoints(n,y.points),e.isSeparated(t)))return!1}let _=y.satBounds,M=y.satAxes;for(let $=1;$<4;$++){let A=_[$],B=M[$];if(e.setFromPoints(B,b.points),A.isSeparated(e)||(n.crossVectors(w,B),e.setFromPoints(n,b.points),t.setFromPoints(n,y.points),e.isSeparated(t)))return!1}return S&&(I||console.warn("ExtendedTriangle.intersectsTriangle: Triangles are coplanar which does not support an output edge. Setting edge to 0, 0, 0."),S.start.set(0,0,0),S.end.set(0,0,0)),!0}function h(b,y,S,I,w,D,F,_,M,$,A){let B=F/(F-_);$.x=I+(w-I)*B,A.start.subVectors(y,b).multiplyScalar(B).add(b),B=F/(F-M),$.y=I+(D-I)*B,A.end.subVectors(S,b).multiplyScalar(B).add(b)}function g(b,y,S,I,w,D,F,_,M,$,A){if(w>0)h(b.c,b.a,b.b,I,y,S,M,F,_,$,A);else if(D>0)h(b.b,b.a,b.c,S,y,I,_,F,M,$,A);else if(_*M>0||F!=0)h(b.a,b.b,b.c,y,S,I,F,_,M,$,A);else if(_!=0)h(b.b,b.a,b.c,S,y,I,_,F,M,$,A);else if(M!=0)h(b.c,b.a,b.b,I,y,S,M,F,_,$,A);else return!0;return!1}function v(b,y,S,I){let w=y.degenerateSegment,D=b.plane.distanceToPoint(w.start),F=b.plane.distanceToPoint(w.end);return Ze(D)?Ze(F)?d(b,y,S,I):(S&&(S.start.copy(w.start),S.end.copy(w.start)),b.containsPoint(w.start)):Ze(F)?(S&&(S.start.copy(w.end),S.end.copy(w.end)),b.containsPoint(w.end)):b.plane.intersectLine(w,r)!=null?(S&&(S.start.copy(r),S.end.copy(r)),b.containsPoint(r)):!1}function x(b,y,S){let I=y.a;return Ze(b.plane.distanceToPoint(I))&&b.containsPoint(I)?(S&&(S.start.copy(I),S.end.copy(I)),!0):!1}function T(b,y,S){let I=b.degenerateSegment,w=y.a;return I.closestPointToPoint(w,!0,r),w.distanceToSquared(r)<fu?(S&&(S.start.copy(w),S.end.copy(w)),!0):!1}function m(b,y,S,I){if(b.isDegenerateIntoSegment)if(y.isDegenerateIntoSegment){let w=b.degenerateSegment,D=y.degenerateSegment,F=i,_=s;w.delta(F),D.delta(_);let M=r.subVectors(D.start,w.start),$=F.x*_.y-F.y*_.x;if(Ze($))return!1;let A=(M.x*_.y-M.y*_.x)/$,B=-(F.x*M.y-F.y*M.x)/$;if(A<0||A>1||B<0||B>1)return!1;let V=w.start.z+F.z*A,J=D.start.z+_.z*B;return Ze(V-J)?(S&&(S.start.copy(w.start).addScaledVector(F,A),S.end.copy(w.start).addScaledVector(F,A)),!0):!1}else return y.isDegenerateIntoPoint?T(b,y,S):v(y,b,S,I);else{if(b.isDegenerateIntoPoint)return y.isDegenerateIntoPoint?y.a.distanceToSquared(b.a)<fu?(S&&(S.start.copy(b.a),S.end.copy(b.a)),!0):!1:y.isDegenerateIntoSegment?T(y,b,S):x(y,b,S);if(y.isDegenerateIntoPoint)return x(b,y,S);if(y.isDegenerateIntoSegment)return v(b,y,S,I)}}return function(y,S=null,I=!1){this.needsUpdate&&this.update(),y.isExtendedTriangle?y.needsUpdate&&y.update():(o.copy(y),o.update(),y=o);let w=m(this,y,S,I);if(w!==void 0)return w;let D=this.plane,F=y.plane,_=F.distanceToPoint(this.a),M=F.distanceToPoint(this.b),$=F.distanceToPoint(this.c);Ze(_)&&(_=0),Ze(M)&&(M=0),Ze($)&&($=0);let A=_*M,B=_*$;if(A>0&&B>0)return!1;let V=D.distanceToPoint(y.a),J=D.distanceToPoint(y.b),Ve=D.distanceToPoint(y.c);Ze(V)&&(V=0),Ze(J)&&(J=0),Ze(Ve)&&(Ve=0);let Be=V*J,z=V*Ve;if(Be>0&&z>0)return!1;i.copy(D.normal),s.copy(F.normal);let ue=i.cross(s),ge=0,fe=Math.abs(ue.x),Mt=Math.abs(ue.y);Mt>fe&&(fe=Mt,ge=1),Math.abs(ue.z)>fe&&(ge=2);let Qe=Gh[ge],Ct=this.a[Qe],Le=this.b[Qe],de=this.c[Qe],Cr=y.a[Qe],Is=y.b[Qe],mr=y.c[Qe];if(g(this,Ct,Le,de,A,B,_,M,$,c,l))return d(this,y,S,I);if(g(y,Cr,Is,mr,Be,z,V,J,Ve,f,a))return d(this,y,S,I);if(c.y<c.x){let Kt=c.y;c.y=c.x,c.x=Kt,u.copy(l.start),l.start.copy(l.end),l.end.copy(u)}if(f.y<f.x){let Kt=f.y;f.y=f.x,f.x=Kt,u.copy(a.start),a.start.copy(a.end),a.end.copy(u)}return c.y<f.x||f.y<c.x?!1:(S&&(f.x>c.x?S.start.copy(a.start):S.start.copy(l.start),f.y<c.y?S.end.copy(a.end):S.end.copy(l.end)),!0)}})();ve.prototype.distanceToPoint=(function(){let o=new P;return function(t){return this.closestPointToPoint(t,o),t.distanceTo(o)}})();ve.prototype.distanceToTriangle=(function(){let o=new P,e=new P,t=["a","b","c"],r=new Xe,i=new Xe;return function(n,l=null,a=null){let u=l||a?r:null;if(this.intersectsTriangle(n,u,!0))return(l||a)&&(l&&u.getCenter(l),a&&u.getCenter(a)),0;let c=1/0;for(let f=0;f<3;f++){let d,h=t[f],g=n[h];this.closestPointToPoint(g,o),d=g.distanceToSquared(o),d<c&&(c=d,l&&l.copy(o),a&&a.copy(g));let v=this[h];n.closestPointToPoint(v,o),d=v.distanceToSquared(o),d<c&&(c=d,l&&l.copy(v),a&&a.copy(o))}for(let f=0;f<3;f++){let d=t[f],h=t[(f+1)%3];r.set(this[d],this[h]);for(let g=0;g<3;g++){let v=t[g],x=t[(g+1)%3];i.set(n[v],n[x]),Ui(r,i,o,e);let T=o.distanceToSquared(e);T<c&&(c=T,l&&l.copy(o),a&&a.copy(e))}}return Math.sqrt(c)}})();var ce=class{constructor(e,t,r){this.isOrientedBox=!0,this.min=new P,this.max=new P,this.matrix=new H,this.invMatrix=new H,this.points=new Array(8).fill().map(()=>new P),this.satAxes=new Array(3).fill().map(()=>new P),this.satBounds=new Array(3).fill().map(()=>new je),this.alignedSatBounds=new Array(3).fill().map(()=>new je),this.needsUpdate=!1,e&&this.min.copy(e),t&&this.max.copy(t),r&&this.matrix.copy(r)}set(e,t,r){this.min.copy(e),this.max.copy(t),this.matrix.copy(r),this.needsUpdate=!0}copy(e){this.min.copy(e.min),this.max.copy(e.max),this.matrix.copy(e.matrix),this.needsUpdate=!0}};ce.prototype.update=(function(){return function(){let e=this.matrix,t=this.min,r=this.max,i=this.points;for(let u=0;u<=1;u++)for(let c=0;c<=1;c++)for(let f=0;f<=1;f++){let d=1*u|2*c|4*f,h=i[d];h.x=u?r.x:t.x,h.y=c?r.y:t.y,h.z=f?r.z:t.z,h.applyMatrix4(e)}let s=this.satBounds,n=this.satAxes,l=i[0];for(let u=0;u<3;u++){let c=n[u],f=s[u],d=1<<u,h=i[d];c.subVectors(l,h),f.setFromPoints(c,i)}let a=this.alignedSatBounds;a[0].setFromPointsField(i,"x"),a[1].setFromPointsField(i,"y"),a[2].setFromPointsField(i,"z"),this.invMatrix.copy(this.matrix).invert(),this.needsUpdate=!1}})();ce.prototype.intersectsBox=(function(){let o=new je;return function(t){this.needsUpdate&&this.update();let r=t.min,i=t.max,s=this.satBounds,n=this.satAxes,l=this.alignedSatBounds;if(o.min=r.x,o.max=i.x,l[0].isSeparated(o)||(o.min=r.y,o.max=i.y,l[1].isSeparated(o))||(o.min=r.z,o.max=i.z,l[2].isSeparated(o)))return!1;for(let a=0;a<3;a++){let u=n[a],c=s[a];if(o.setFromBox(u,t),c.isSeparated(o))return!1}return!0}})();ce.prototype.intersectsTriangle=(function(){let o=new ve,e=new Array(3),t=new je,r=new je,i=new P;return function(n){this.needsUpdate&&this.update(),n.isExtendedTriangle?n.needsUpdate&&n.update():(o.copy(n),o.update(),n=o);let l=this.satBounds,a=this.satAxes;e[0]=n.a,e[1]=n.b,e[2]=n.c;for(let d=0;d<3;d++){let h=l[d],g=a[d];if(t.setFromPoints(g,e),h.isSeparated(t))return!1}let u=n.satBounds,c=n.satAxes,f=this.points;for(let d=0;d<3;d++){let h=u[d],g=c[d];if(t.setFromPoints(g,f),h.isSeparated(t))return!1}for(let d=0;d<3;d++){let h=a[d];for(let g=0;g<4;g++){let v=c[g];if(i.crossVectors(h,v),t.setFromPoints(i,e),r.setFromPoints(i,f),t.isSeparated(r))return!1}}return!0}})();ce.prototype.closestPointToPoint=(function(){return function(e,t){return this.needsUpdate&&this.update(),t.copy(e).applyMatrix4(this.invMatrix).clamp(this.min,this.max).applyMatrix4(this.matrix),t}})();ce.prototype.distanceToPoint=(function(){let o=new P;return function(t){return this.closestPointToPoint(t,o),t.distanceTo(o)}})();ce.prototype.distanceToBox=(function(){let o=["x","y","z"],e=new Array(12).fill().map(()=>new Xe),t=new Array(12).fill().map(()=>new Xe),r=new P,i=new P;return function(n,l=0,a=null,u=null){if(this.needsUpdate&&this.update(),this.intersectsBox(n))return(a||u)&&(n.getCenter(i),this.closestPointToPoint(i,r),n.clampPoint(r,i),a&&a.copy(r),u&&u.copy(i)),0;let c=l*l,f=n.min,d=n.max,h=this.points,g=1/0;for(let x=0;x<8;x++){let T=h[x];i.copy(T).clamp(f,d);let m=T.distanceToSquared(i);if(m<g&&(g=m,a&&a.copy(T),u&&u.copy(i),m<c))return Math.sqrt(m)}let v=0;for(let x=0;x<3;x++)for(let T=0;T<=1;T++)for(let m=0;m<=1;m++){let b=(x+1)%3,y=(x+2)%3,S=T<<b|m<<y,I=1<<x|T<<b|m<<y,w=h[S],D=h[I];e[v].set(w,D);let _=o[x],M=o[b],$=o[y],A=t[v],B=A.start,V=A.end;B[_]=f[_],B[M]=T?f[M]:d[M],B[$]=m?f[$]:d[$],V[_]=d[_],V[M]=T?f[M]:d[M],V[$]=m?f[$]:d[$],v++}for(let x=0;x<=1;x++)for(let T=0;T<=1;T++)for(let m=0;m<=1;m++){i.x=x?d.x:f.x,i.y=T?d.y:f.y,i.z=m?d.z:f.z,this.closestPointToPoint(i,r);let b=i.distanceToSquared(r);if(b<g&&(g=b,a&&a.copy(r),u&&u.copy(i),b<c))return Math.sqrt(b)}for(let x=0;x<12;x++){let T=e[x];for(let m=0;m<12;m++){let b=t[m];Ui(T,b,r,i);let y=r.distanceToSquared(i);if(y<g&&(g=y,a&&a.copy(r),u&&u.copy(i),y<c))return Math.sqrt(y)}}return Math.sqrt(g)}})();var ya=class extends er{constructor(){super(()=>new ve)}},Ee=new ya;var Wi=new P,va=new P;function du(o,e,t={},r=0,i=1/0){let s=r*r,n=i*i,l=1/0,a=null;if(o.shapecast({boundsTraverseOrder:c=>(Wi.copy(e).clamp(c.min,c.max),Wi.distanceToSquared(e)),intersectsBounds:(c,f,d)=>d<l&&d<n,intersectsTriangle:(c,f)=>{c.closestPointToPoint(e,Wi);let d=e.distanceToSquared(Wi);return d<l&&(va.copy(Wi),l=d,a=f),d<s}}),l===1/0)return null;let u=Math.sqrt(l);return t.point?t.point.copy(va):t.point=va.clone(),t.distance=u,t.faceIndex=a,t}var Vs=parseInt("187")>=169,jh=parseInt("187")<=161,br=new P,Sr=new P,Tr=new P,Us=new K,Ws=new K,Gs=new K,hu=new P,mu=new P,pu=new P,Gi=new P;function qh(o,e,t,r,i,s,n,l){let a;if(s===Ar?a=o.intersectTriangle(r,t,e,!0,i):a=o.intersectTriangle(e,t,r,s!==Pr,i),a===null)return null;let u=o.origin.distanceTo(i);return u<n||u>l?null:{distance:u,point:i.clone()}}function gu(o,e,t,r,i,s,n,l,a,u,c){br.fromBufferAttribute(e,s),Sr.fromBufferAttribute(e,n),Tr.fromBufferAttribute(e,l);let f=qh(o,br,Sr,Tr,Gi,a,u,c);if(f){if(r){Us.fromBufferAttribute(r,s),Ws.fromBufferAttribute(r,n),Gs.fromBufferAttribute(r,l),f.uv=new K;let h=$e.getInterpolation(Gi,br,Sr,Tr,Us,Ws,Gs,f.uv);Vs||(f.uv=h)}if(i){Us.fromBufferAttribute(i,s),Ws.fromBufferAttribute(i,n),Gs.fromBufferAttribute(i,l),f.uv1=new K;let h=$e.getInterpolation(Gi,br,Sr,Tr,Us,Ws,Gs,f.uv1);Vs||(f.uv1=h),jh&&(f.uv2=f.uv1)}if(t){hu.fromBufferAttribute(t,s),mu.fromBufferAttribute(t,n),pu.fromBufferAttribute(t,l),f.normal=new P;let h=$e.getInterpolation(Gi,br,Sr,Tr,hu,mu,pu,f.normal);f.normal.dot(o.direction)>0&&f.normal.multiplyScalar(-1),Vs||(f.normal=h)}let d={a:s,b:n,c:l,normal:new P,materialIndex:0};if($e.getNormal(br,Sr,Tr,d.normal),f.face=d,f.faceIndex=s,Vs){let h=new P;$e.getBarycoord(Gi,br,Sr,Tr,h),f.barycoord=h}}return f}function xu(o){return o&&o.isMaterial?o.side:o}function Zr(o,e,t,r,i,s,n){let l=r*3,a=l+0,u=l+1,c=l+2,{index:f,groups:d}=o;o.index&&(a=f.getX(a),u=f.getX(u),c=f.getX(c));let{position:h,normal:g,uv:v,uv1:x}=o.attributes;if(Array.isArray(e)){let T=r*3;for(let m=0,b=d.length;m<b;m++){let{start:y,count:S,materialIndex:I}=d[m];if(T>=y&&T<y+S){let w=xu(e[I]),D=gu(t,h,g,v,x,a,u,c,w,s,n);if(D)if(D.faceIndex=r,D.face.materialIndex=I,i)i.push(D);else return D}}}else{let T=xu(e),m=gu(t,h,g,v,x,a,u,c,T,s,n);if(m)if(m.faceIndex=r,m.face.materialIndex=0,i)i.push(m);else return m}return null}function oe(o,e,t,r){let i=o.a,s=o.b,n=o.c,l=e,a=e+1,u=e+2;t&&(l=t.getX(l),a=t.getX(a),u=t.getX(u)),i.x=r.getX(l),i.y=r.getY(l),i.z=r.getZ(l),s.x=r.getX(a),s.y=r.getY(a),s.z=r.getZ(a),n.x=r.getX(u),n.y=r.getY(u),n.z=r.getZ(u)}function yu(o,e,t,r,i,s,n,l){let{geometry:a,_indirectBuffer:u}=o;for(let c=r,f=r+i;c<f;c++)Zr(a,e,t,c,s,n,l)}function vu(o,e,t,r,i,s,n){let{geometry:l,_indirectBuffer:a}=o,u=1/0,c=null;for(let f=r,d=r+i;f<d;f++){let h;h=Zr(l,e,t,f,null,s,n),h&&h.distance<u&&(c=h,u=h.distance)}return c}function bu(o,e,t,r,i,s,n){let{geometry:l}=t,{index:a}=l,u=l.attributes.position;for(let c=o,f=e+o;c<f;c++){let d;if(d=c,oe(n,d*3,a,u),n.needsUpdate=!0,r(n,d,i,s))return!0}return!1}function Su(o,e=null){e&&Array.isArray(e)&&(e=new Set(e));let t=o.geometry,r=t.index?t.index.array:null,i=t.attributes.position,s,n,l,a,u=0,c=o._roots;for(let d=0,h=c.length;d<h;d++)s=c[d],n=new Uint32Array(s),l=new Uint16Array(s),a=new Float32Array(s),f(0,u),u+=s.byteLength;function f(d,h,g=!1){let v=d*2;if(j(v,l)){let x=te(d,n),T=ie(v,l),m=1/0,b=1/0,y=1/0,S=-1/0,I=-1/0,w=-1/0;for(let D=3*x,F=3*(x+T);D<F;D++){let _=r[D],M=i.getX(_),$=i.getY(_),A=i.getZ(_);M<m&&(m=M),M>S&&(S=M),$<b&&(b=$),$>I&&(I=$),A<y&&(y=A),A>w&&(w=A)}return a[d+0]!==m||a[d+1]!==b||a[d+2]!==y||a[d+3]!==S||a[d+4]!==I||a[d+5]!==w?(a[d+0]=m,a[d+1]=b,a[d+2]=y,a[d+3]=S,a[d+4]=I,a[d+5]=w,!0):!1}else{let x=Y(d),T=Z(d,n),m=g,b=!1,y=!1;if(e){if(!m){let _=x/8+h/32,M=T/8+h/32;b=e.has(_),y=e.has(M),m=!b&&!y}}else b=!0,y=!0;let S=m||b,I=m||y,w=!1;S&&(w=f(x,h,m));let D=!1;I&&(D=f(T,h,m));let F=w||D;if(F)for(let _=0;_<3;_++){let M=x+_,$=T+_,A=a[M],B=a[M+3],V=a[$],J=a[$+3];a[d+_]=A<V?A:V,a[d+_+3]=B>J?B:J}return F}}}function Fe(o,e,t,r,i){let s,n,l,a,u,c,f=1/t.direction.x,d=1/t.direction.y,h=1/t.direction.z,g=t.origin.x,v=t.origin.y,x=t.origin.z,T=e[o],m=e[o+3],b=e[o+1],y=e[o+3+1],S=e[o+2],I=e[o+3+2];return f>=0?(s=(T-g)*f,n=(m-g)*f):(s=(m-g)*f,n=(T-g)*f),d>=0?(l=(b-v)*d,a=(y-v)*d):(l=(y-v)*d,a=(b-v)*d),s>a||l>n||((l>s||isNaN(s))&&(s=l),(a<n||isNaN(n))&&(n=a),h>=0?(u=(S-x)*h,c=(I-x)*h):(u=(I-x)*h,c=(S-x)*h),s>c||u>n)?!1:((u>s||s!==s)&&(s=u),(c<n||n!==n)&&(n=c),s<=i&&n>=r)}function Tu(o,e,t,r,i,s,n,l){let{geometry:a,_indirectBuffer:u}=o;for(let c=r,f=r+i;c<f;c++){let d=u?u[c]:c;Zr(a,e,t,d,s,n,l)}}function wu(o,e,t,r,i,s,n){let{geometry:l,_indirectBuffer:a}=o,u=1/0,c=null;for(let f=r,d=r+i;f<d;f++){let h;h=Zr(l,e,t,a?a[f]:f,null,s,n),h&&h.distance<u&&(c=h,u=h.distance)}return c}function Iu(o,e,t,r,i,s,n){let{geometry:l}=t,{index:a}=l,u=l.attributes.position;for(let c=o,f=e+o;c<f;c++){let d;if(d=t.resolveTriangleIndex(c),oe(n,d*3,a,u),n.needsUpdate=!0,r(n,d,i,s))return!0}return!1}function _u(o,e,t,r,i,s,n){Q.setBuffer(o._roots[e]),Fe(0,Q.float32Array,r,s,n)&&ba(0,o,t,r,i,s,n),Q.clearBuffer()}function ba(o,e,t,r,i,s,n){let{float32Array:l,uint16Array:a,uint32Array:u}=Q,c=o*2;if(j(c,a)){let d=te(o,u),h=ie(c,a);yu(e,t,r,d,h,i,s,n)}else{let d=Y(o);Fe(d,l,r,s,n)&&ba(d,e,t,r,i,s,n);let h=Z(o,u);Fe(h,l,r,s,n)&&ba(h,e,t,r,i,s,n)}}var Kh=["x","y","z"];function Ru(o,e,t,r,i,s){Q.setBuffer(o._roots[e]);let n=null;return Fe(0,Q.float32Array,r,i,s)&&(n=Sa(0,o,t,r,i,s)),Q.clearBuffer(),n}function Sa(o,e,t,r,i,s){let{float32Array:n,uint16Array:l,uint32Array:a}=Q,u=o*2;if(j(u,l)){let f=te(o,a),d=ie(u,l);return vu(e,t,r,f,d,i,s)}else{let f=Wr(o,a),d=Kh[f],g=r.direction[d]>=0,v,x;g?(v=Y(o),x=Z(o,a)):(v=Z(o,a),x=Y(o));let m=Fe(v,n,r,i,s)?Sa(v,e,t,r,i,s):null;if(m){let S=m.point[d];if(g?S<=n[x+f]:S>=n[x+f+3])return m}let y=Fe(x,n,r,i,s)?Sa(x,e,t,r,i,s):null;return m&&y?m.distance<=y.distance?m:y:m||y||null}}var js=new le,Jr=new ve,ei=new ve,qi=new H,$u=new ce,qs=new ce;function Du(o,e,t,r){Q.setBuffer(o._roots[e]);let i=Ta(0,o,t,r);return Q.clearBuffer(),i}function Ta(o,e,t,r,i=null){let{float32Array:s,uint16Array:n,uint32Array:l}=Q,a=o*2;if(i===null&&(t.boundingBox||t.computeBoundingBox(),$u.set(t.boundingBox.min,t.boundingBox.max,r),i=$u),j(a,n)){let c=e.geometry,f=c.index,d=c.attributes.position,h=t.index,g=t.attributes.position,v=te(o,l),x=ie(a,n);if(qi.copy(r).invert(),t.boundsTree)return re(o,s,qs),qs.matrix.copy(qi),qs.needsUpdate=!0,t.boundsTree.shapecast({intersectsBounds:m=>qs.intersectsBox(m),intersectsTriangle:m=>{m.a.applyMatrix4(r),m.b.applyMatrix4(r),m.c.applyMatrix4(r),m.needsUpdate=!0;for(let b=v*3,y=(x+v)*3;b<y;b+=3)if(oe(ei,b,f,d),ei.needsUpdate=!0,m.intersectsTriangle(ei))return!0;return!1}});{let T=sr(t);for(let m=v*3,b=(x+v)*3;m<b;m+=3){oe(Jr,m,f,d),Jr.a.applyMatrix4(qi),Jr.b.applyMatrix4(qi),Jr.c.applyMatrix4(qi),Jr.needsUpdate=!0;for(let y=0,S=T*3;y<S;y+=3)if(oe(ei,y,h,g),ei.needsUpdate=!0,Jr.intersectsTriangle(ei))return!0}}}else{let c=Y(o),f=Z(o,l);return re(c,s,js),!!(i.intersectsBox(js)&&Ta(c,e,t,r,i)||(re(f,s,js),i.intersectsBox(js)&&Ta(f,e,t,r,i)))}}var Ks=new H,wa=new ce,Ki=new ce,Qh=new P,Xh=new P,Yh=new P,Zh=new P;function Fu(o,e,t,r={},i={},s=0,n=1/0){e.boundingBox||e.computeBoundingBox(),wa.set(e.boundingBox.min,e.boundingBox.max,t),wa.needsUpdate=!0;let l=o.geometry,a=l.attributes.position,u=l.index,c=e.attributes.position,f=e.index,d=Ee.getPrimitive(),h=Ee.getPrimitive(),g=Qh,v=Xh,x=null,T=null;i&&(x=Yh,T=Zh);let m=1/0,b=null,y=null;return Ks.copy(t).invert(),Ki.matrix.copy(Ks),o.shapecast({boundsTraverseOrder:S=>wa.distanceToBox(S),intersectsBounds:(S,I,w)=>w<m&&w<n?(I&&(Ki.min.copy(S.min),Ki.max.copy(S.max),Ki.needsUpdate=!0),!0):!1,intersectsRange:(S,I)=>{if(e.boundsTree)return e.boundsTree.shapecast({boundsTraverseOrder:D=>Ki.distanceToBox(D),intersectsBounds:(D,F,_)=>_<m&&_<n,intersectsRange:(D,F)=>{for(let _=D,M=D+F;_<M;_++){oe(h,3*_,f,c),h.a.applyMatrix4(t),h.b.applyMatrix4(t),h.c.applyMatrix4(t),h.needsUpdate=!0;for(let $=S,A=S+I;$<A;$++){oe(d,3*$,u,a),d.needsUpdate=!0;let B=d.distanceToTriangle(h,g,x);if(B<m&&(v.copy(g),T&&T.copy(x),m=B,b=$,y=_),B<s)return!0}}}});{let w=sr(e);for(let D=0,F=w;D<F;D++){oe(h,3*D,f,c),h.a.applyMatrix4(t),h.b.applyMatrix4(t),h.c.applyMatrix4(t),h.needsUpdate=!0;for(let _=S,M=S+I;_<M;_++){oe(d,3*_,u,a),d.needsUpdate=!0;let $=d.distanceToTriangle(h,g,x);if($<m&&(v.copy(g),T&&T.copy(x),m=$,b=_,y=D),$<s)return!0}}}}}),Ee.releasePrimitive(d),Ee.releasePrimitive(h),m===1/0?null:(r.point?r.point.copy(v):r.point=v.clone(),r.distance=m,r.faceIndex=b,i&&(i.point?i.point.copy(T):i.point=T.clone(),i.point.applyMatrix4(Ks),v.applyMatrix4(Ks),i.distance=v.sub(i.point).length(),i.faceIndex=y),r)}function Mu(o,e=null){e&&Array.isArray(e)&&(e=new Set(e));let t=o.geometry,r=t.index?t.index.array:null,i=t.attributes.position,s,n,l,a,u=0,c=o._roots;for(let d=0,h=c.length;d<h;d++)s=c[d],n=new Uint32Array(s),l=new Uint16Array(s),a=new Float32Array(s),f(0,u),u+=s.byteLength;function f(d,h,g=!1){let v=d*2;if(j(v,l)){let x=te(d,n),T=ie(v,l),m=1/0,b=1/0,y=1/0,S=-1/0,I=-1/0,w=-1/0;for(let D=x,F=x+T;D<F;D++){let _=3*o.resolveTriangleIndex(D);for(let M=0;M<3;M++){let $=_+M;$=r?r[$]:$;let A=i.getX($),B=i.getY($),V=i.getZ($);A<m&&(m=A),A>S&&(S=A),B<b&&(b=B),B>I&&(I=B),V<y&&(y=V),V>w&&(w=V)}}return a[d+0]!==m||a[d+1]!==b||a[d+2]!==y||a[d+3]!==S||a[d+4]!==I||a[d+5]!==w?(a[d+0]=m,a[d+1]=b,a[d+2]=y,a[d+3]=S,a[d+4]=I,a[d+5]=w,!0):!1}else{let x=Y(d),T=Z(d,n),m=g,b=!1,y=!1;if(e){if(!m){let _=x/8+h/32,M=T/8+h/32;b=e.has(_),y=e.has(M),m=!b&&!y}}else b=!0,y=!0;let S=m||b,I=m||y,w=!1;S&&(w=f(x,h,m));let D=!1;I&&(D=f(T,h,m));let F=w||D;if(F)for(let _=0;_<3;_++){let M=x+_,$=T+_,A=a[M],B=a[M+3],V=a[$],J=a[$+3];a[d+_]=A<V?A:V,a[d+_+3]=B>J?B:J}return F}}}function Cu(o,e,t,r,i,s,n){Q.setBuffer(o._roots[e]),Fe(0,Q.float32Array,r,s,n)&&Ia(0,o,t,r,i,s,n),Q.clearBuffer()}function Ia(o,e,t,r,i,s,n){let{float32Array:l,uint16Array:a,uint32Array:u}=Q,c=o*2;if(j(c,a)){let d=te(o,u),h=ie(c,a);Tu(e,t,r,d,h,i,s,n)}else{let d=Y(o);Fe(d,l,r,s,n)&&Ia(d,e,t,r,i,s,n);let h=Z(o,u);Fe(h,l,r,s,n)&&Ia(h,e,t,r,i,s,n)}}var Jh=["x","y","z"];function Au(o,e,t,r,i,s){Q.setBuffer(o._roots[e]);let n=null;return Fe(0,Q.float32Array,r,i,s)&&(n=_a(0,o,t,r,i,s)),Q.clearBuffer(),n}function _a(o,e,t,r,i,s){let{float32Array:n,uint16Array:l,uint32Array:a}=Q,u=o*2;if(j(u,l)){let f=te(o,a),d=ie(u,l);return wu(e,t,r,f,d,i,s)}else{let f=Wr(o,a),d=Jh[f],g=r.direction[d]>=0,v,x;g?(v=Y(o),x=Z(o,a)):(v=Z(o,a),x=Y(o));let m=Fe(v,n,r,i,s)?_a(v,e,t,r,i,s):null;if(m){let S=m.point[d];if(g?S<=n[x+f]:S>=n[x+f+3])return m}let y=Fe(x,n,r,i,s)?_a(x,e,t,r,i,s):null;return m&&y?m.distance<=y.distance?m:y:m||y||null}}var Qs=new le,ti=new ve,ri=new ve,Qi=new H,Pu=new ce,Xs=new ce;function Nu(o,e,t,r){Q.setBuffer(o._roots[e]);let i=Ra(0,o,t,r);return Q.clearBuffer(),i}function Ra(o,e,t,r,i=null){let{float32Array:s,uint16Array:n,uint32Array:l}=Q,a=o*2;if(i===null&&(t.boundingBox||t.computeBoundingBox(),Pu.set(t.boundingBox.min,t.boundingBox.max,r),i=Pu),j(a,n)){let c=e.geometry,f=c.index,d=c.attributes.position,h=t.index,g=t.attributes.position,v=te(o,l),x=ie(a,n);if(Qi.copy(r).invert(),t.boundsTree)return re(o,s,Xs),Xs.matrix.copy(Qi),Xs.needsUpdate=!0,t.boundsTree.shapecast({intersectsBounds:m=>Xs.intersectsBox(m),intersectsTriangle:m=>{m.a.applyMatrix4(r),m.b.applyMatrix4(r),m.c.applyMatrix4(r),m.needsUpdate=!0;for(let b=v,y=x+v;b<y;b++)if(oe(ri,3*e.resolveTriangleIndex(b),f,d),ri.needsUpdate=!0,m.intersectsTriangle(ri))return!0;return!1}});{let T=sr(t);for(let m=v,b=x+v;m<b;m++){let y=e.resolveTriangleIndex(m);oe(ti,3*y,f,d),ti.a.applyMatrix4(Qi),ti.b.applyMatrix4(Qi),ti.c.applyMatrix4(Qi),ti.needsUpdate=!0;for(let S=0,I=T*3;S<I;S+=3)if(oe(ri,S,h,g),ri.needsUpdate=!0,ti.intersectsTriangle(ri))return!0}}}else{let c=Y(o),f=Z(o,l);return re(c,s,Qs),!!(i.intersectsBox(Qs)&&Ra(c,e,t,r,i)||(re(f,s,Qs),i.intersectsBox(Qs)&&Ra(f,e,t,r,i)))}}var Ys=new H,$a=new ce,Xi=new ce,em=new P,tm=new P,rm=new P,im=new P;function Eu(o,e,t,r={},i={},s=0,n=1/0){e.boundingBox||e.computeBoundingBox(),$a.set(e.boundingBox.min,e.boundingBox.max,t),$a.needsUpdate=!0;let l=o.geometry,a=l.attributes.position,u=l.index,c=e.attributes.position,f=e.index,d=Ee.getPrimitive(),h=Ee.getPrimitive(),g=em,v=tm,x=null,T=null;i&&(x=rm,T=im);let m=1/0,b=null,y=null;return Ys.copy(t).invert(),Xi.matrix.copy(Ys),o.shapecast({boundsTraverseOrder:S=>$a.distanceToBox(S),intersectsBounds:(S,I,w)=>w<m&&w<n?(I&&(Xi.min.copy(S.min),Xi.max.copy(S.max),Xi.needsUpdate=!0),!0):!1,intersectsRange:(S,I)=>{if(e.boundsTree){let w=e.boundsTree;return w.shapecast({boundsTraverseOrder:D=>Xi.distanceToBox(D),intersectsBounds:(D,F,_)=>_<m&&_<n,intersectsRange:(D,F)=>{for(let _=D,M=D+F;_<M;_++){let $=w.resolveTriangleIndex(_);oe(h,3*$,f,c),h.a.applyMatrix4(t),h.b.applyMatrix4(t),h.c.applyMatrix4(t),h.needsUpdate=!0;for(let A=S,B=S+I;A<B;A++){let V=o.resolveTriangleIndex(A);oe(d,3*V,u,a),d.needsUpdate=!0;let J=d.distanceToTriangle(h,g,x);if(J<m&&(v.copy(g),T&&T.copy(x),m=J,b=A,y=_),J<s)return!0}}}})}else{let w=sr(e);for(let D=0,F=w;D<F;D++){oe(h,3*D,f,c),h.a.applyMatrix4(t),h.b.applyMatrix4(t),h.c.applyMatrix4(t),h.needsUpdate=!0;for(let _=S,M=S+I;_<M;_++){let $=o.resolveTriangleIndex(_);oe(d,3*$,u,a),d.needsUpdate=!0;let A=d.distanceToTriangle(h,g,x);if(A<m&&(v.copy(g),T&&T.copy(x),m=A,b=_,y=D),A<s)return!0}}}}}),Ee.releasePrimitive(d),Ee.releasePrimitive(h),m===1/0?null:(r.point?r.point.copy(v):r.point=v.clone(),r.distance=m,r.faceIndex=b,i&&(i.point?i.point.copy(T):i.point=T.clone(),i.point.applyMatrix4(Ys),v.applyMatrix4(Ys),i.distance=v.sub(i.point).length(),i.faceIndex=y),r)}function Da(o,e,t){return o===null?null:(o.point.applyMatrix4(e.matrixWorld),o.distance=o.point.distanceTo(t.ray.origin),o.object=e,o)}var Zs=new ce,Js=new Ds,Bu=new P,Lu=new H,Ou=new P,Fa=["getX","getY","getZ"],Nt=class o extends nr{static serialize(e,t={}){t={cloneBuffers:!0,...t};let r=e.geometry,i=e._roots,s=e._indirectBuffer,n=r.getIndex(),l={version:1,roots:null,index:null,indirectBuffer:null};return t.cloneBuffers?(l.roots=i.map(a=>a.slice()),l.index=n?n.array.slice():null,l.indirectBuffer=s?s.slice():null):(l.roots=i,l.index=n?n.array:null,l.indirectBuffer=s),l}static deserialize(e,t,r={}){r={setIndex:!0,indirect:!!e.indirectBuffer,...r};let{index:i,roots:s,indirectBuffer:n}=e;e.version||(console.warn("MeshBVH.deserialize: Serialization format has been changed and will be fixed up. It is recommended to regenerate any stored serialized data."),a(s));let l=new o(t,{...r,[Zt]:!0});if(l._roots=s,l._indirectBuffer=n||null,r.setIndex){let u=t.getIndex();if(u===null){let c=new We(e.index,1,!1);t.setIndex(c)}else u.array!==i&&(u.array.set(i),u.needsUpdate=!0)}return l;function a(u){for(let c=0;c<u.length;c++){let f=u[c],d=new Uint32Array(f),h=new Uint16Array(f);for(let g=0,v=f.byteLength/32;g<v;g++){let x=8*g,T=2*x;j(T,h)||(d[x+6]=d[x+6]/8-g)}}}}get primitiveStride(){return 3}get resolveTriangleIndex(){return this.resolvePrimitiveIndex}shiftTriangleOffsets(e){return super.shiftPrimitiveOffsets(e)}writePrimitiveBounds(e,t,r){let i=this.geometry,s=this._indirectBuffer,n=i.attributes.position,l=i.index?i.index.array:null,u=(s?s[e]:e)*3,c=u+0,f=u+1,d=u+2;l&&(c=l[c],f=l[f],d=l[d]);for(let h=0;h<3;h++){let g=n[Fa[h]](c),v=n[Fa[h]](f),x=n[Fa[h]](d),T=g;v<T&&(T=v),x<T&&(T=x);let m=g;v>m&&(m=v),x>m&&(m=x),t[r+h]=T,t[r+h+3]=m}return t}computePrimitiveBounds(e,t,r){let i=this.geometry,s=this._indirectBuffer,n=i.attributes.position,l=i.index?i.index.array:null,a=n.normalized;if(e<0||t+e-r.offset>r.length/6)throw new Error("MeshBVH: compute triangle bounds range is invalid.");let u=n.array,c=n.offset||0,f=3;n.isInterleavedBufferAttribute&&(f=n.data.stride);let d=["getX","getY","getZ"],h=r.offset;for(let g=e,v=e+t;g<v;g++){let T=(s?s[g]:g)*3,m=(g-h)*6,b=T+0,y=T+1,S=T+2;l&&(b=l[b],y=l[y],S=l[S]),a||(b=b*f+c,y=y*f+c,S=S*f+c);for(let I=0;I<3;I++){let w,D,F;a?(w=n[d[I]](b),D=n[d[I]](y),F=n[d[I]](S)):(w=u[b+I],D=u[y+I],F=u[S+I]);let _=w;D<_&&(_=D),F<_&&(_=F);let M=w;D>M&&(M=D),F>M&&(M=F);let $=(M-_)/2,A=I*2;r[m+A+0]=_+$,r[m+A+1]=$+(Math.abs(_)+$)*Ur}}return r}raycastObject3D(e,t,r=[]){let{material:i}=e;if(i===void 0)return;Lu.copy(e.matrixWorld).invert(),Js.copy(t.ray).applyMatrix4(Lu),Ou.setFromMatrixScale(e.matrixWorld),Bu.copy(Js.direction).multiply(Ou);let s=Bu.length(),n=t.near/s,l=t.far/s;if(t.firstHitOnly===!0){let a=this.raycastFirst(Js,i,n,l);a=Da(a,e,t),a&&r.push(a)}else{let a=this.raycast(Js,i,n,l);for(let u=0,c=a.length;u<c;u++){let f=Da(a[u],e,t);f&&r.push(f)}}return r}refit(e=null){return(this.indirect?Mu:Su)(this,e)}raycast(e,t=pr,r=0,i=1/0){let s=this._roots,n=[],l=this.indirect?Cu:_u;for(let a=0,u=s.length;a<u;a++)l(this,a,t,e,n,r,i);return n}raycastFirst(e,t=pr,r=0,i=1/0){let s=this._roots,n=null,l=this.indirect?Au:Ru;for(let a=0,u=s.length;a<u;a++){let c=l(this,a,t,e,r,i);c!=null&&(n==null||c.distance<n.distance)&&(n=c)}return n}intersectsGeometry(e,t){let r=!1,i=this._roots,s=this.indirect?Nu:Du;for(let n=0,l=i.length;n<l&&(r=s(this,n,e,t),!r);n++);return r}shapecast(e){let t=Ee.getPrimitive(),r=super.shapecast({...e,intersectsPrimitive:e.intersectsTriangle,scratchPrimitive:t,iterate:this.indirect?Iu:bu});return Ee.releasePrimitive(t),r}bvhcast(e,t,r){let{intersectsRanges:i,intersectsTriangles:s}=r,n=Ee.getPrimitive(),l=this.geometry.index,a=this.geometry.attributes.position,u=Ee.getPrimitive(),c=e.geometry.index,f=e.geometry.attributes.position;if(s){if(!(e instanceof o))throw new Error('MeshBVH: "intersectsTriangles" callback can only be used with another MeshBVH.');let d=(h,g,v,x,T,m,b,y)=>{for(let S=v,I=v+x;S<I;S++){let w=e.resolveTriangleIndex(S);oe(u,w*3,c,f),u.a.applyMatrix4(t),u.b.applyMatrix4(t),u.c.applyMatrix4(t),u.needsUpdate=!0;for(let D=h,F=h+g;D<F;D++){let _=this.resolveTriangleIndex(D);if(oe(n,_*3,l,a),n.needsUpdate=!0,s(n,u,_,w,T,m,b,y))return!0}}return!1};if(i){let h=i;i=function(g,v,x,T,m,b,y,S){return h(g,v,x,T,m,b,y,S)?!0:d(g,v,x,T,m,b,y,S)}}else i=d}return super.bvhcast(e,t,{intersectsRanges:i})}intersectsBox(e,t){return Zs.set(e.min,e.max,t),Zs.needsUpdate=!0,this.shapecast({intersectsBounds:r=>Zs.intersectsBox(r),intersectsTriangle:r=>Zs.intersectsTriangle(r)})}intersectsSphere(e){return this.shapecast({intersectsBounds:t=>e.intersectsBox(t),intersectsTriangle:t=>t.intersectsSphere(e)})}closestPointToGeometry(e,t,r={},i={},s=0,n=1/0){return(this.indirect?Eu:Fu)(this,e,t,r,i,s,n)}closestPointToPoint(e,t={},r=0,i=1/0){return du(this,e,t,r,i)}};function en(o,e){if(o.isInstancedMesh)for(let t=0,r=o.count;t<r;t++)e(t);else if(o.isBatchedMesh){let{instanceCount:t,maxInstanceCount:r}=o,i=0;for(let s=0;s<r&&i<t;s++)sm(o,s)&&(e(s),i++)}else e(0)}function sm(o,e){try{return o.getVisibleAt(e),!0}catch{return!1}}var ku=new P,Hu=new P,zu=new P,Et=new Ds,Vu=new H,wr=new P,Ma=new P,nm=["x","y","z"],tn=parseInt("187")>=169,om=parseInt("187")<=161,rn=new K,sn=new K,nn=new K,Uu=new P,Wu=new P,Gu=new P,Lt=class extends nr{get primitiveStride(){return 3}constructor(e,t={}){if(!e.isMesh)throw new Error("SkinnedMeshBVH: First argument must be a Mesh.");super(e.geometry,{...t,[Zt]:!0}),this.mesh=e,t[Zt]||this.init(t)}writePrimitiveBounds(e,t,r){let{mesh:i,geometry:s}=this,n=this._indirectBuffer,l=s.index?s.index.array:null,u=(n?n[e]:e)*3,c=u+0,f=u+1,d=u+2;l&&(c=l[c],f=l[f],d=l[d]),i.getVertexPosition(c,ku),i.getVertexPosition(f,Hu),i.getVertexPosition(d,zu);for(let h=0;h<3;h++){let g=nm[h],v=ku[g],x=Hu[g],T=zu[g],m=v;x<m&&(m=x),T<m&&(m=T);let b=v;x>b&&(b=x),T>b&&(b=T),t[r+h]=m,t[r+h+3]=b}return t}shapecast(e){let t=new ve;return super.shapecast({...e,intersectsPrimitive:e.intersectsTriangle,scratchPrimitive:t,iterate:am})}raycastObject3D(e,t,r=[]){let{material:i}=e;if(i===void 0)return;let{matrixWorld:s}=e,{firstHitOnly:n}=t;Vu.copy(s).invert(),Et.copy(t.ray).applyMatrix4(Vu);let l=null,a=1/0;return this.shapecast({boundsTraverseOrder:u=>u.distanceToPoint(Et.origin),intersectsBounds:u=>{if(n){if(!Et.intersectBox(u,Ma))return 0;let c;return u.containsPoint(Et.origin)?c=0:(Ma.applyMatrix4(s),c=t.ray.origin.distanceTo(Ma)),c<a?1:0}else return Et.intersectsBox(u)?1:0},intersectsTriangle:(u,c)=>{let f=null;if(i.side===pr?f=Et.intersectTriangle(u.a,u.b,u.c,!0,wr):i.side===Ar?f=Et.intersectTriangle(u.c,u.b,u.a,!0,wr):f=Et.intersectTriangle(u.a,u.b,u.c,!1,wr),!f)return;f=f.clone().applyMatrix4(s);let d=t.ray.origin.distanceTo(f);if(d>=t.near&&d<=t.far){if(n&&d>=a)return;let{geometry:h}=this,{index:g}=h,v=this.resolvePrimitiveIndex(c),x=v*3,T=x+0,m=x+1,b=x+2;g&&(T=g.array[T],m=g.array[m],b=g.array[b]);let y={distance:d,point:f.clone(),object:e,uv:null,uv1:null,normal:null,face:{a:T,b:m,c:b,normal:$e.getNormal(u.a,u.b,u.c,new P),materialIndex:0},faceIndex:v};if(tn){let D=new P;$e.getBarycoord(wr,u.a,u.b,u.c,D),y.barycoord=D}let S=h.attributes.uv,I=h.attributes.uv1,w=h.attributes.normal;if(S){rn.fromBufferAttribute(S,T),sn.fromBufferAttribute(S,m),nn.fromBufferAttribute(S,b),y.uv=new K;let D=$e.getInterpolation(wr,u.a,u.b,u.c,rn,sn,nn,y.uv);tn||(y.uv=D)}if(I){rn.fromBufferAttribute(I,T),sn.fromBufferAttribute(I,m),nn.fromBufferAttribute(I,b),y.uv1=new K;let D=$e.getInterpolation(wr,u.a,u.b,u.c,rn,sn,nn,y.uv1);tn||(y.uv1=D),om&&(y.uv2=y.uv1)}if(w){Uu.fromBufferAttribute(w,T),Wu.fromBufferAttribute(w,m),Gu.fromBufferAttribute(w,b),y.normal=new P;let D=$e.getInterpolation(wr,u.a,u.b,u.c,Uu,Wu,Gu,y.normal);y.normal.dot(Et.direction)>0&&y.normal.multiplyScalar(-1),tn||(y.normal=D)}a=y.distance,l=y,n||r.push(y)}}}),n&&l&&r.push(l),r}};function am(o,e,t,r,i,s,n){let{mesh:l,geometry:a}=t,u=a.index?a.index.array:null;for(let c=o,f=e+o;c<f;c++){let d=t.resolvePrimitiveIndex(c),h=3*d+0,g=3*d+1,v=3*d+2;if(u&&(h=u[h],g=u[g],v=u[v]),l.getVertexPosition(h,n.a),l.getVertexPosition(g,n.b),l.getVertexPosition(v,n.c),n.needsUpdate=!0,r(n,c,i,s))return!0}return!1}var on=class extends yr{static get type(){return"ProxyCallNode"}constructor(e,t){super(),this.proxyNode=e,this.params=t}setup(){return this.proxyNode.proxyNode.call(...this.params)}},Zi=class{get isNode(){return!0}get proxyNode(){let{proxyObject:e,proxyProperty:t}=this,r=t.split("."),i=e;for(let s=0,n=r.length;s<n;s++)i=i?.[r[s]];return i&&"functionNode"in i?i.functionNode:i??null}constructor(e,t=null){return this.proxyObject=t,this.proxyProperty=e,new Proxy(this,{get(r,i){if(i in r)return Reflect.get(r,i);{let s=r.proxyNode;if(!s)return;let n=Reflect.get(s,i);return typeof n=="function"?n.bind(s):n}},set(r,i,s){if(i in r)return Reflect.set(r,i,s);throw new Error("NodeProxy: Cannot set members of proxied nodes.")}})}},Me=(...o)=>new Zi(...o),ye=(...o)=>{let e=new Zi(...o),t=(...r)=>new on(e,r);return Hi.nodeProxyConstructor(t,e)},an=class extends Zi{get proxyNode(){return super.proxyNode||this.fallbackNode}constructor(e,t){super(e,null),Object.defineProperty(this,"fallbackNode",{value:t})}setup(e){return this.proxyObject=e.getContext(),this.proxyNode.setup(e)}},U=(...o)=>new an(...o),L=(...o)=>{let e=new an(...o),t=(...r)=>new on(e,r);return Hi.nodeProxyConstructor(t,e)};var Ce=new G({min:"array<f32, 3>",max:"array<f32, 3>"},"BVHBoundingBox");Ce.getLength=()=>6;var ct=new G({leftBounds:"BVHBoundingBox",rightBounds:"BVHBoundingBox",rightChildOrTriangleOffset:"uint",splitAxisOrTriangleCount:"uint",_alignment0:"uint",_alignment1:"uint"},"BVHNode");ct.getLength=()=>2*Ce.getLength()+4;var ju=new G({matrixWorld:"mat4x4f",inverseMatrixWorld:"mat4x4f",visible:"uint",indexOffset:"uint",attributesOffset:"uint",_alignment0:"uint"},"ObjectRecord"),k=new G({origin:"vec3f",direction:"vec3f",maxDist:"float"},"Ray"),or=new G({indices:"vec4u",normal:"vec3f",didHit:"bool",barycoord:"vec3f",objectIndex:"uint",side:"float",dist:"float"},"IntersectionResult"),Ji=new G({faceIndices:"vec4u",closestPoint:"vec3f",found:"bool",barycoord:"vec3f",objectIndex:"uint",faceNormal:"vec3f",side:"float",distanceSq:"float"},"PointQueryResult");var ln=64,Qu=ln/4,Ot=new xr,we=new xr,qu=[0,0,0,0];function Ku(o,e,t,r){let i=e*8;for(let s=0;s<3;s++){let n=o[i+s],l=o[i+s+3];n>l?(t[r+s]=1,t[r+s+3]=-1):(t[r+s]=n,t[r+s+3]=l)}}function Xu(o,e,t,r,i){let s=t*8;Ku(o,t+1,r,i),Ku(o,t+e[s+6],r,i+6)}function lm(o,e){let t=o?o.array:null,r=new Uint32Array(e.length*3);for(let i=0,s=e.length;i<s;i++){let n=3*i,l=3*e[i];for(let a=0;a<3;a++)r[n+a]=t?t[l+a]:l+a}return r}function Ca(o,e,t,r){let i=new Uint32Array(r),s=new Float32Array(r);o._roots.forEach(n=>{let l=new Uint16Array(n),a=new Uint32Array(n),u=new Float32Array(n);for(let c=0,f=n.byteLength/32;c<f;c++){let d=c*8,h=d*2,g=t*Qu,v=j(h,l);if(v||Xu(u,a,c,s,g),e===null){t++;continue}if(v){let x=a[d+6],T=l[h+14],{objectIndex:m,nodeOffset:b}=T===0?{objectIndex:0,nodeOffset:0}:e[x];if(m>16777215)throw new Error(`packBVHBufferUtils: object index ${m} exceeds the 24-bit TLAS leaf limit.`);i[g+12]=b,i[g+13]=4278190080|m&16777215}else i[g+12]=a[d+6],i[g+13]=a[d+7];t++}})}function Yu(o,e){return Ju(new Uint16Array(o),new Uint32Array(o),e)}function Zu(o){let e=new Uint16Array(o),t=new Uint32Array(o),r=1/0,i=0;for(let s=0,n=t.length;s<n;s+=8)j(s*2,e)&&(r=Math.min(r,t[s+6]),i+=e[s*2+14]);return{offset:i===0?0:r,count:i}}function Ju(o,e,t){if(j(t*8*2,o))return 1;let i=e[t*8+6];return i+Ju(o,e,t+i)}function Aa(o,e=0){let t=new Uint16Array(o),r=new Uint32Array(o),i=0;return s(e*8,1),i;function s(n,l){let a=n,u=n*2;if(j(u,t))i=Math.max(l,i);else{let f=Z(a,r),d=Y(a);s(d,l+1),s(f,l+1)}}}function ef(o,e,t,r,i,s){let n=new Uint16Array(s),l=new Uint32Array(s),a=new Float32Array(s),u=new Uint16Array(o),c=new Uint32Array(o),f=new Float32Array(o);for(let d=0;d<t;d++){let h=e+d,g=h*8,v=g*2,x=i*Qu,T=x*2;j(v,u)?(l[x+12]=c[g+6]+r,n[T+26]=u[v+14],n[T+27]=65535):(Xu(f,c,h,a,x),l[x+12]=c[g+6],l[x+13]=c[g+7]),i++}}function tf(o,e,t,r,i){let{geometry:s}=o,{start:n,count:l,vertexStart:a}=e;if(o.indirect){let u=lm(s.index,o._indirectBuffer);for(let c=0;c<u.length;c++)i[c+r]=u[c]-a+t}else if(s.index)for(let u=0;u<l;u++)i[u+r]=s.index.getX(u+n)-a+t;else for(let u=0;u<l;u++)i[u+r]=u+n+t}var cm={f32:{size:1,structType:"f32"},vec2f:{size:2,structType:"vec2f"},vec3f:{size:3,structType:"vec3f"},vec4f:{size:4,structType:"vec4f"},oct16:{size:1,structType:"vec4f"},"2x16float":{size:1,structType:"vec2f"},"4x16float":{size:2,structType:"vec4f"}};function rf(o){let e=[],t=0;for(let r in o){let i=o[r],s=cm[i];if(!s)throw new Error(`BVHComputeData: Unsupported attribute type "${i}" for "${r}".`);let{size:n,structType:l}=s;e.push({name:r,type:i,structType:l,offset:t,size:n}),t+=n}return{members:e,stride:t}}function sf(o,e,t,r,i,s){let{geometry:n,mesh:l=null}=o,{vertexStart:a,vertexCount:u}=e,{members:c,stride:f}=i,d=new Uint32Array(r.buffer,r.byteOffset,r.length);c.forEach(({name:h,type:g,structType:v,offset:x,size:T})=>{let m=n.attributes[h];s.getDefaultAttributeValue(h,Ot);let b=l&&(h==="position"||h==="normal"||h==="tangent");if(m&&!b&&!(v!==g)&&!m.normalized&&!m.isFloat16BufferAttribute){let{itemSize:S}=m,I=m.isInterleavedBufferAttribute?m.data.array:m.array,w=m.isInterleavedBufferAttribute?m.data.stride:S,D=m.isInterleavedBufferAttribute?m.offset:0,F=Math.min(S,T);Ot.toArray(qu);for(let _=0;_<u;_++){let M=(_+a)*w+D,$=(t+_)*f+x;for(let A=0;A<T;A++)r[$+A]=A<F?I[M+A]:qu[A]}return}for(let S=0;S<u;S++){if(m){switch(we.fromBufferAttribute(m,S+a),m.itemSize){case 1:we.y=Ot.y,we.z=Ot.z,we.w=Ot.w;break;case 2:we.z=Ot.z,we.w=Ot.w;break;case 3:we.w=Ot.w;break}b&&l.applyBoneTransform(S+a,we)}else we.copy(Ot);let I=(t+S)*f+x;if(g==="oct16")d[I]=um(we);else if(g==="2x16float")d[I]=ii(we.x)|ii(we.y)<<16;else if(g==="4x16float")d[I]=ii(we.x)|ii(we.y)<<16,d[I+1]=ii(we.z)|ii(we.w)<<16;else for(let w=0;w<T;w++)r[I+w]=we.getComponent(w)}})}function ii(o){return Bi.toHalfFloat(Math.max(-65504,Math.min(65504,o)))}function um(o){let{x:e,y:t,z:r,w:i}=o,s=Math.abs(e)+Math.abs(t)+Math.abs(r),n=s===0?0:e/s,l=s===0?0:t/s;if(r<0){let c=n;n=(1-Math.abs(l))*(c>=0?1:-1),l=(1-Math.abs(c))*(l>=0?1:-1)}let a=Math.round(Math.max(-1,Math.min(1,n))*32767),u=Math.round(Math.max(-1,Math.min(1,l))*16383);return(a&65535|(u&32767)<<16|(i<0?2147483648:0))>>>0}var Pa=class extends yr{constructor(e){super(),this.literal=e}build(){return this.literal}},es=class extends yr{constructor(e,t="property"){super(),this.node=e,this.output=t}build(e){return this.node.build(e,this.output)}};function fm(o){return o.isNode?new es(o):null}function nf(o){let e=[];for(let t of o)if(Array.isArray(t))for(let r of t){let i=fm(r);i&&e.push(i)}return e}function of(o,e){return o.map(t=>(t&&!t.isNode&&t instanceof Function&&(t=t(e)),t&&t.isNode?(t.setup(e),t.isWGSLTagCodeNode?new es(t,"inline"):new es(t)):t))}function Na(o,e,t){let r="";for(let i=0,s=o.length;i<s;i++)if(r+=o[i],i<e.length){let n=e[i];Array.isArray(n)||(typeof n=="string"||typeof n=="number"?r+=String(n):r+=n.build(t))}return r}var ts=class extends qc{static get type(){return"WGSLTagFnNode"}constructor(e,t,r="wgsl"){super("",nf(t),r),this.isWGSLTagFnNode=!0,this.tokens=e,this.args=t}setup(e){super.setup(e),this._normalizedArgs=of(this.args,e)}getNodeFunction(e){let{tokens:t,_normalizedArgs:r}=this,i=e.getDataFromNode(this),s=i.nodeFunction;if(s===void 0){let n="";for(let l=0,a=t.length;l<a;l++)if(n+=t[l],l<r.length){let u=r[l];Array.isArray(u)||(typeof u=="string"||typeof u=="number"?n+=String(u):u.isStructLayoutNode?n+=u.getNodeType(e):u.isStruct?n+=u.layout.getNodeType(e):n+="_arg"+l)}n=n.replace(/\/\/.*[\n\r]/g,""),s=e.parser.parseFunction(n),i.nodeFunction=s}return s}generate(e,t){let r=super.generate(e,t),{_normalizedArgs:i}=this,s=Na(this.tokens,i,e),{type:n}=this.getNodeFunction(e),l=e.getCodeFromNode(this,n);return l.code=s.replace(/\/\/.+[\n\r]/g,"").replace(/->\s*void/,"").trim(),r}},Ea=class extends jc{static get type(){return"WGSLTagCodeNode"}constructor(e,t,r="wgsl"){super("",nf(t),r),this.isWGSLTagCodeNode=!0,this.tokens=e,this.args=t}setup(e){super.setup(e),this._normalizedArgs=of(this.args,e)}build(e,t){return t==="inline"?Na(this.tokens,this._normalizedArgs,e):super.build(e,t)}generate(e){super.generate(e);let t=e.getCodeFromNode(this,this.getNodeType(e));return t.code=Na(this.tokens,this._normalizedArgs,e),t.code}},dm=o=>{let e=(...t)=>{if(t.length===1&&t[0]&&typeof t[0]=="object"&&!t[0].isNode){let r=t[0];for(let i in r)typeof r[i]=="string"&&(r[i]=new Pa(r[i]))}return o.call(...t)};return Hi.nodeProxyConstructor(e,o)},p=(o,...e)=>dm(new ts(o,e)),se=(o,...e)=>new Ea(o,e);var rs=new Yl(60,"uint");function af(o,e){let{name:t=`bvh_shapecast_fn_${Math.random().toString(36).substring(2,7)}`,shapeStruct:r,resultStruct:i=null,prefixFn:s=null,boundsOrderFn:n=null,intersectsBoundsFn:l,intersectRangeFn:a,transformShapeFn:u=null,transformResultFn:c=null,resetShapeFn:f=null}=e,{nodes:d,objects:h}=o.storage,g="";s&&(g=se`${s}();`);let v="";c&&(v=se`${c}( result, objectIndex );`);let x="";u&&(x=se`enterObject = ${u}( &localShape, objectIndex );`);let T="";f&&(T=se`${f}( objectIndex );`);let m="";n&&(m=se`
			let leftToRight = ${n}( localShape, splitAxis, node );
			c1 = select( rightIndex, leftIndex, leftToRight );
			c2 = select( leftIndex, rightIndex, leftToRight );
			hit1 = select( hitRight, hitLeft, leftToRight );
			hit2 = select( hitLeft, hitRight, leftToRight );
		`);let b=i?se`result: ptr<function, ${i}>`:"",y=i?"result":"",S=p`
		// fn
		fn ${t}( shape: ${r}, ${b} ) -> bool {

			${g}

			var didHit = false;

			var isTLAS = true;
			var pointer: i32 = 0;
			var stack: array<u32, ${rs}>;
			stack[ 0 ] = 0u;

			var blasDidHit: bool = false;
			var objectIndex: u32 = 0;
			var indexOffset: u32 = 0;
			var attributesOffset: u32 = 0;
			var localShape: ${r} = shape;

			// the stack depth the current cluster's BLAS drains back down to once it is complete
			var tlasReset: i32 = 0;

			loop {

				// The cluster's BLAS has drained back to its TLAS leaf. Finalize the cluster that
				// was just traversed and resume the TLAS.
				if ( ! isTLAS && tlasReset == pointer ) {

					if ( blasDidHit ) {

						blasDidHit = false;
						didHit = true;
						${v}

					}

					${T}

					objectIndex = 0;
					isTLAS = true;
					localShape = shape;

				}

				// check if we've finished all nodes on the stack (or overrun the stack)
				if ( pointer < 0 || pointer >= i32( ${rs} ) ) {

					break;

				}

				// a node's bounds were tested by its parent, so the popped node is always entered
				let nodeIndex = stack[ pointer ];
				let node = ${d}[ nodeIndex ];
				pointer = pointer - 1;

				let infoX = node.splitAxisOrTriangleCount;
				let infoY = node.rightChildOrTriangleOffset;
				let isLeaf = ( infoX & 0xffff0000u ) != 0u;

				if ( isLeaf ) {

					if ( isTLAS ) {

						// the leaf encodes the object index in the low 24 bits of infoX
						// and the cluster subtree's absolute node offset in infoY, which is pushed
						// directly as the BLAS entry node. Each TLAS leaf references one cluster.
						objectIndex = infoX & 0x00ffffffu;

						let objectRecord = ${h}[ objectIndex ];
						if ( objectRecord.visible != 0u ) {

							// Transform shape into object local space. A hook that returns false leaves
							// the shape and any per-object state untouched so the TLAS walk continues as is.
							var enterObject = true;
							localShape = shape;
							${x}

							if ( enterObject ) {

								tlasReset = pointer;
								isTLAS = false;
								blasDidHit = false;

								// where the object's geometry starts, passed to the range function
								indexOffset = objectRecord.indexOffset;
								attributesOffset = objectRecord.attributesOffset;

								pointer = pointer + 1;
								stack[ pointer ] = infoY;

							}

						}

					} else {

						let count = infoX & 0x0000ffffu;
						let offset = infoY;
						// Cast bool callbacks to u32 to preserve their existing hit / miss behavior.
						let rangeResult = u32( ${a}( localShape, offset, count, indexOffset, attributesOffset, ${y} ) );
						blasDidHit = rangeResult != ${0}u || blasDidHit;
						if ( rangeResult == ${3}u ) {

							${v}
							${T}
							return true;

						}

					}

				} else {

					// test both children here, pushing the farther one first so the nearer is popped next
					let leftIndex = nodeIndex + 1u;
					let splitAxis = infoX & 0x0000ffffu;
					let rightIndex = nodeIndex + infoY;
					let hitLeft = ${l}( localShape, node.leftBounds, ${y} ) != 0u;
					let hitRight = ${l}( localShape, node.rightBounds, ${y} ) != 0u;

					var c1 = rightIndex;
					var c2 = leftIndex;
					var hit1 = hitRight;
					var hit2 = hitLeft;
					${m}

					if ( hit2 ) {

						pointer = pointer + 1;
						stack[ pointer ] = c2;

					}

					if ( hit1 ) {

						pointer = pointer + 1;
						stack[ pointer ] = c1;

					}

				}

			}

			return didHit;

		}
	`;return S.outputType=i,S.functionName=t,S}var lf=p`
	// fn
	fn closestPointToTriangle(
		p: vec3f,
		v0: vec3f,
		v1: vec3f,
		v2: vec3f
	) -> vec3f {

		let v10 = v1 - v0;
		let v21 = v2 - v1;
		let v02 = v0 - v2;
		let p0 = p - v0;
		let p1 = p - v1;
		let p2 = p - v2;

		let nor = cross( v10, v02 );
		let q = cross( nor, p0 );
		let d = 1.0 / dot( nor, nor );
		var u = d * dot( q, v02 );
		var v = d * dot( q, v10 );
		var w = 1.0 - u - v;

		if ( u < 0.0 ) {

			w = clamp( dot( p2, v02 ) / dot( v02, v02 ), 0.0, 1.0 );
			u = 0.0;
			v = 1.0 - w;

		} else if ( v < 0.0 ) {

			u = clamp( dot( p0, v10 ) / dot( v10, v10 ), 0.0, 1.0 );
			v = 0.0;
			w = 1.0 - u;

		} else if ( w < 0.0 ) {

			v = clamp( dot( p1, v21 ) / dot( v21, v21 ), 0.0, 1.0 );
			w = 0.0;
			u = 1.0 - v;

		}

		return vec3f( w, u, v );

	}
`,Tt=p`
	// fn
	fn intersectRayTriangle( ray: ${k}, a: vec3f, b: vec3f, c: vec3f, threshold: f32 ) -> ${or} {

		const DET_EPSILON = 1e-15;

		var result: ${or};
		result.didHit = false;

		let edge1 = b - a;
		let edge2 = c - a;
		let n = cross( edge1, edge2 );

		let det = - dot( ray.direction, n );
		if ( abs( det ) < DET_EPSILON ) {

			return result;

		}

		let invdet = 1.0 / det;

		let AO = ray.origin - a;
		let DAO = cross( AO, ray.direction );

		let u = dot( edge2, DAO ) * invdet;
		if ( u < 0.0 || u > 1.0 ) {

			return result;

		}

		let v = - dot( edge1, DAO ) * invdet;
		if ( v < 0.0 || u + v > 1.0 ) {

			return result;

		}

		let t = dot( AO, n ) * invdet;
		let w = 1.0 - u - v;
		if ( t < threshold ) {

			return result;

		}

		result.didHit = true;
		result.barycoord = vec3f( w, u, v );
		result.dist = t;
		result.side = sign( det );
		result.normal = result.side * normalize( n );

		return result;

	}
`,ar=p`
	// fn
	fn ndcToCameraRay( ndc: vec2f, cameraToWorld: mat4x4f, inverseProjection: mat4x4f ) -> ${k} {

		var homogeneous = vec4f();
		var ray: ${k};

		// unproject in camera space: folding the camera translation into the inverse projection
		// loses the direction to float precision once the camera is far from the world origin
		homogeneous = inverseProjection * vec4f( ndc, 0.0, 1.0 );
		let nearPoint = homogeneous.xyz / homogeneous.w;

		// take the direction from the z = 0.5 point rather than the far plane, whose w loses
		// precision for large far / near ratios
		homogeneous = inverseProjection * vec4f( ndc, 0.5, 1.0 );
		let toMidPoint = ( cameraToWorld * vec4f( ( homogeneous.xyz / homogeneous.w ) - nearPoint, 0.0 ) ).xyz;

		homogeneous = inverseProjection * vec4f( ndc, 1.0, 1.0 );
		let toFarPlane = ( cameraToWorld * vec4f( ( homogeneous.xyz / homogeneous.w ) - nearPoint, 0.0 ) ).xyz;

		ray.origin = ( cameraToWorld * vec4f( nearPoint, 1.0 ) ).xyz;
		ray.direction = normalize( toMidPoint );
		ray.maxDist = length( toFarPlane );

		return ray;

	}
`;var cn=p`
	fn bvh_rayBoundsDistance( ray: ${k}, bounds: ${Ce} ) -> f32 {

		let boundsMin = vec3( bounds.min[0], bounds.min[1], bounds.min[2] );
		let boundsMax = vec3( bounds.max[0], bounds.max[1], bounds.max[2] );

		// Avoid 0 * infinity for rays parallel to a slab and on its boundary.
		let parallel = ray.direction == vec3f( 0.0 );
		if ( any( parallel & ( ( ray.origin < boundsMin ) | ( ray.origin > boundsMax ) ) ) ) {

			return - 1.0;

		}

		let invDir = 1.0 / select( ray.direction, vec3f( 1.0 ), parallel );
		let tMinPlane = ( boundsMin - ray.origin ) * invDir;
		let tMaxPlane = ( boundsMax - ray.origin ) * invDir;

		// parallel axes never limit the slab interval
		const FLT_MAX = 3.402823e38;
		let tMinHit = select( min( tMinPlane, tMaxPlane ), vec3f( - FLT_MAX ), parallel );
		let tMaxHit = select( max( tMinPlane, tMaxPlane ), vec3f( FLT_MAX ), parallel );

		let t0 = max( max( tMinHit.x, tMinHit.y ), tMinHit.z );
		let t1 = min( min( tMaxHit.x, tMaxHit.y ), tMaxHit.z );

		let dist = max( t0, 0.0 );
		return select( dist, - 1.0, t1 < dist );

	}
`;function cf(o){let{objects:e}=o.storage,{getTriangleIndices:t,getVertexPosition:r}=o.fns,i=Se(1).toVar("bvh_rayScalarAnyHit");return o.getShapecastFn({name:"bvh_RaycastAnyHit",shapeStruct:k,intersectsBoundsFn:p`
			fn rayIntersectsBoundsAnyHit( ray: ${k}, bounds: ${Ce} ) -> u32 {

				let dist = ${cn}( ray, bounds ) * ${i};
				return u32( dist >= 0.0 && ( ray.maxDist <= 0.0 || dist < ray.maxDist ) );

			}
		`,intersectRangeFn:p`
			fn intersectRangeAnyHit( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32 ) -> u32 {

				for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

					let indices = ${t}( ti, indexOffset );
					let a = ${r}( indices.x, attributesOffset );
					let b = ${r}( indices.y, attributesOffset );
					let c = ${r}( indices.z, attributesOffset );

					let triResult = ${Tt}( ray, a, b, c, 0.0 );
					if ( triResult.didHit && ( ray.maxDist <= 0.0 || triResult.dist * ${i} < ray.maxDist ) ) {

						return ${3}u;

					}

				}

				return ${0}u;

			}
		`,transformShapeFn:p`
			fn transformRayAnyHit( ray: ptr<function, ${k}>, objectIndex: u32 ) -> bool {

				let toLocal = ${e}[ objectIndex ].inverseMatrixWorld;
				ray.origin = ( toLocal * vec4f( ray.origin, 1.0 ) ).xyz;
				ray.direction = ( toLocal * vec4f( ray.direction, 0.0 ) ).xyz;

				let len = length( ray.direction );
				ray.direction /= len;
				${i} = 1.0 / len;
				return true;

			}
		`,resetShapeFn:p`
			fn resetRayScalarAnyHit( objectIndex: u32 ) -> void {

				${i} = 1.0;

			}
		`})}function uf(o){let{objects:e}=o.storage,{getTriangleIndices:t,getVertexPosition:r}=o.fns,i=Se(1).toVar("bvh_rayScalar");return o.getShapecastFn({name:"bvh_RaycastFirstHit",shapeStruct:k,resultStruct:or,boundsOrderFn:p`
			fn getBoundsOrder( ray: ${k}, splitAxis: u32, node: ${ct} ) -> bool {

				return ray.direction[ splitAxis ] >= 0.0;

			}
		`,intersectsBoundsFn:p`
			fn rayIntersectsBounds( ray: ${k}, bounds: ${Ce}, result: ptr<function, ${or}> ) -> u32 {

				let dist = ${cn}( ray, bounds ) * ${i};
				if ( dist < 0.0 ) {

					return 0u;

				} else if ( ray.maxDist > 0.0 && dist >= ray.maxDist ) {

					return 0u;

				} else if ( result.didHit && dist >= result.dist ) {

					return 0u;

				} else {

					return 1u;

				}

			}

		`,intersectRangeFn:p`
			fn intersectRange( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${or}> ) -> bool {

				var didHit = false;
				for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

					let indices = ${t}( ti, indexOffset );
					let a = ${r}( indices.x, attributesOffset );
					let b = ${r}( indices.y, attributesOffset );
					let c = ${r}( indices.z, attributesOffset );

					var triResult = ${Tt}( ray, a, b, c, 0.0 );
					triResult.dist *= ${i};
					if ( triResult.didHit && ( ray.maxDist <= 0.0 || triResult.dist < ray.maxDist ) && ( ! result.didHit || triResult.dist < result.dist ) ) {

						result.didHit = true;
						result.dist = triResult.dist;
						result.normal = triResult.normal;
						result.side = triResult.side;
						result.barycoord = triResult.barycoord;
						result.indices = vec4u( indices, ti );

						didHit = true;

					}

				}

				return didHit;

			}
		`,transformShapeFn:p`
			fn transformRay( ray: ptr<function, ${k}>, objectIndex: u32 ) -> bool {

				let toLocal = ${e}[ objectIndex ].inverseMatrixWorld;
				ray.origin = ( toLocal * vec4f( ray.origin, 1.0 ) ).xyz;
				ray.direction = ( toLocal * vec4f( ray.direction, 0.0 ) ).xyz;

				let len = length( ray.direction );
				ray.direction /= len;
				${i} = 1.0 / len;
				return true;

			}
		`,transformResultFn:p`
			fn transformResult( hit: ptr<function, ${or}>, objectIndex: u32 ) -> void {

				let toLocal = ${e}[ objectIndex ].inverseMatrixWorld;
				hit.normal = normalize( ( transpose( toLocal ) * vec4f( hit.normal, 0.0 ) ).xyz );
				hit.objectIndex = objectIndex;

			}
		`,resetShapeFn:p`
			fn resetRayScalar( objectIndex: u32 ) -> void {

				${i} = 1.0;

			}
		`})}function ff(o){let{fns:e,structs:t}=o,r=t.attributes.membersLayout.map(({name:i})=>`result.${i} = a0.${i} * barycoord.x + a1.${i} * barycoord.y + a2.${i} * barycoord.z;`).join(`
`);return p`
		// fn
		fn bvh_sampleTrianglePoint( barycoord: vec3f, indices: vec3u, attributesOffset: u32 ) -> ${t.attributes} {

			var result: ${t.attributes};
			var a0 = ${e.getVertex}( indices.x, attributesOffset );
			var a1 = ${e.getVertex}( indices.y, attributesOffset );
			var a2 = ${e.getVertex}( indices.z, attributesOffset );
			${r}
			return result;

		}
	`}function df(o){let{storage:e}=o;return p`
		// fn
		fn bvh_getTriangleIndices( triIndex: u32, indexOffset: u32 ) -> vec3u {

			let base = indexOffset + triIndex * 3u;
			return vec3u(
				${e.geometry}[ base ],
				${e.geometry}[ base + 1u ],
				${e.geometry}[ base + 2u ],
			);

		}
	`}function hf(o,e){let{storage:t,structs:r}=o,i=e.members.map(({name:s,type:n,offset:l,size:a})=>{let u=l,c=l+1,f=l+2,d=l+3;return n==="oct16"?`
					{
						let word = ( *attributes )[ base + ${u}u ];
						let u = unpack2x16snorm( word ).x;
						let v = max( f32( bitcast<i32>( word << 1u ) >> 17u ) / 16383.0, - 1.0 );
						var n = vec3f( u, v, 1.0 - abs( u ) - abs( v ) );
						let t = max( - n.z, 0.0 );
						n.x += select( t, - t, n.x >= 0.0 );
						n.y += select( t, - t, n.y >= 0.0 );
						result.${s} = vec4f( normalize( n ), select( 1.0, - 1.0, ( word & 0x80000000u ) != 0u ) );
					}
				`:n==="2x16float"?`
					result.${s} = unpack2x16float( ( *attributes )[ base + ${u}u ] );
				`:n==="4x16float"?`
					result.${s} = vec4f(
						unpack2x16float( ( *attributes )[ base + ${u}u ] ),
						unpack2x16float( ( *attributes )[ base + ${c}u ] ),
					);
				`:a===1?`
					result.${s} = bitcast<f32>( ( *attributes )[ base + ${u}u ] );
				`:a===2?`
					result.${s} = bitcast<vec2f>( vec2u(
						( *attributes )[ base + ${u}u ],
						( *attributes )[ base + ${c}u ],
					) );
				`:a===3?`
					result.${s} = bitcast<vec3f>( vec3u(
						( *attributes )[ base + ${u}u ],
						( *attributes )[ base + ${c}u ],
						( *attributes )[ base + ${f}u ],
					) );
				`:`
					result.${s} = bitcast<vec4f>( vec4u(
						( *attributes )[ base + ${u}u ],
						( *attributes )[ base + ${c}u ],
						( *attributes )[ base + ${f}u ],
						( *attributes )[ base + ${d}u ],
					) );
				`}).join(`
`);return p`
		// fn
		fn bvh_getVertex( index: u32, attributesOffset: u32 ) -> ${r.attributes} {

			let attributes = &${t.geometry};
			let base = attributesOffset + index * ${e.stride}u;

			var result: ${r.attributes};
			${i}
			return result;

		}
	`}function mf(o,e){let{storage:t}=o,{offset:r}=e.members.find(i=>i.name==="position");return p`
		// fn
		fn bvh_getVertexPosition( index: u32, attributesOffset: u32 ) -> vec3f {

			let base = attributesOffset + index * ${e.stride}u;
			return bitcast<vec3f>( vec3u(
				${t.geometry}[ base + ${r}u ],
				${t.geometry}[ base + ${r+1}u ],
				${t.geometry}[ base + ${r+2}u ],
			) );

		}
	`}function pf(o){let{objects:e}=o.storage,{getTriangleIndices:t,getVertexPosition:r}=o.fns,i=Jl().toVar("bvh_toWorldMat");return o.getShapecastFn({name:"bvh_ClosestPointToPoint",shapeStruct:"vec3f",resultStruct:Ji,boundsOrderFn:p`
			fn cppBoundsOrder( shape: vec3f, splitAxis: u32, node: ${ct} ) -> bool {

				let toWorld = ${i};
				let absX = abs( toWorld[ 0 ].xyz );
				let absY = abs( toWorld[ 1 ].xyz );
				let absZ = abs( toWorld[ 2 ].xyz );

				// squared distance from the point to each child's bounds in world space
				let lMin = vec3f( node.leftBounds.min[ 0 ], node.leftBounds.min[ 1 ], node.leftBounds.min[ 2 ] );
				let lMax = vec3f( node.leftBounds.max[ 0 ], node.leftBounds.max[ 1 ], node.leftBounds.max[ 2 ] );
				let lHalf = ( lMax - lMin ) * 0.5;
				let lCenter = ( toWorld * vec4f( ( lMin + lMax ) * 0.5, 1.0 ) ).xyz;
				let lExtent = absX * lHalf.x + absY * lHalf.y + absZ * lHalf.z;
				let lDelta = shape - clamp( shape, lCenter - lExtent, lCenter + lExtent );

				let rMin = vec3f( node.rightBounds.min[ 0 ], node.rightBounds.min[ 1 ], node.rightBounds.min[ 2 ] );
				let rMax = vec3f( node.rightBounds.max[ 0 ], node.rightBounds.max[ 1 ], node.rightBounds.max[ 2 ] );
				let rHalf = ( rMax - rMin ) * 0.5;
				let rCenter = ( toWorld * vec4f( ( rMin + rMax ) * 0.5, 1.0 ) ).xyz;
				let rExtent = absX * rHalf.x + absY * rHalf.y + absZ * rHalf.z;
				let rDelta = shape - clamp( shape, rCenter - rExtent, rCenter + rExtent );

				// the nearer child is traversed first
				return dot( lDelta, lDelta ) <= dot( rDelta, rDelta );

			}
		`,intersectsBoundsFn:p`
			fn cppIntersectsBounds( shape: vec3f, bounds: ${Ce}, result: ptr<function, ${Ji}> ) -> u32 {

				// return 1u;
				// we need to check this no matter what if the result has not been found yet
				if ( ! result.found ) {

					return 1u;

				}

				let toWorld = ${i};

				// transform to world space
				let bMin = vec3f( bounds.min[ 0 ], bounds.min[ 1 ], bounds.min[ 2 ] );
				let bMax = vec3f( bounds.max[ 0 ], bounds.max[ 1 ], bounds.max[ 2 ] );
				let center = ( bMin + bMax ) * 0.5;
				let halfExtent = ( bMax - bMin ) * 0.5;
				let worldCenter = ( toWorld * vec4f( center, 1.0 ) ).xyz;
				let worldHalfExtent =
					abs( toWorld[ 0 ].xyz ) * halfExtent.x +
				    abs( toWorld[ 1 ].xyz ) * halfExtent.y +
				    abs( toWorld[ 2 ].xyz ) * halfExtent.z;
				let worldMin = worldCenter - worldHalfExtent;
				let worldMax = worldCenter + worldHalfExtent;

				// intersect if the distance to the bounds is not bigger than the already found
				let d = shape - clamp( shape, worldMin, worldMax );
				return select( 0u, 1u, dot( d, d ) < result.distanceSq );

			}
		`,intersectRangeFn:p`
			fn cppIntersectsRange( shape: vec3f, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${Ji}> ) -> bool {

				var didHit = false;
				let toWorld = ${i};

				for ( var i = offset; i < offset + count; i ++ ) {

					// transform the triangle to world space
					let indices = ${t}( i, indexOffset );
					let a = ( toWorld * vec4f( ${r}( indices.x, attributesOffset ), 1.0 ) ).xyz;
					let b = ( toWorld * vec4f( ${r}( indices.y, attributesOffset ), 1.0 ) ).xyz;
					let c = ( toWorld * vec4f( ${r}( indices.z, attributesOffset ), 1.0 ) ).xyz;

					let barycoord = ${lf}( shape, a, b, c );
					let closestPoint = barycoord.x * a + barycoord.y * b + barycoord.z * c;
					let delta = shape - closestPoint;
					let distSq = dot( delta, delta );

					// copy the content over
					if ( ! result.found || distSq < result.distanceSq ) {

						let normal = normalize( cross( a - b, b - c ) );

						result.closestPoint = closestPoint;
						result.barycoord = barycoord;
						result.distanceSq = distSq;
						result.faceNormal = normal;
						result.side = sign( dot( normal, delta ) );
						result.faceIndices = vec4u( indices, i );
						result.found = true;
						didHit = true;

					}

				}

				return didHit;

			}
		`,resetShapeFn:p`
				fn cppResetShape( objectIndex: u32 ) -> void {

					// node bounds are transformed by "toWorld" during the bounds tests. Only the
					// object-local BLAS bounds need the object's world matrix - the top-level bounds
					// are already in world space - so restore identity before top-level traversal resumes.
					${i} = mat4x4f(
						1.0, 0.0, 0.0, 0.0,
						0.0, 1.0, 0.0, 0.0,
						0.0, 0.0, 1.0, 0.0,
						0.0, 0.0, 0.0, 1.0
					);

				}
			`,transformShapeFn:p`
			fn cppTransformShape( shape: ptr<function, vec3f>, objectIndex: u32 ) -> bool {

				${i} = ${e}[ objectIndex ].matrixWorld;
				return true;

			}
		`,transformResultFn:p`
			fn cppTransformResult( result: ptr<function, ${Ji}>, objectIndex: u32 ) -> void {

				result.objectIndex = objectIndex;

			}
		`})}var ss=24,La=(1<<ss)-1,xf=31-ss,hm=(1<<xf)-1,Oa=new H,ka=new le,is=new H,un=class extends ir{constructor(e,t){super(),t={getBVH:(n,l)=>{throw new Error("ClusteredBVH: getBVH callback must be provided ")},shouldCluster:n=>n.isSkinnedMesh||n.isInstancedMesh||n.isBatchedMesh,primitiveLimit:64,matrixWorld:Array.isArray(e)?new H:e.matrixWorld,includeInstances:!0,_strictLeafSize:1,...t};let r=Array.from(yf(e)),i=Math.ceil(Math.log2(r.length)),s=(1<<i)-1;this.objects=r,this.getBVH=t.getBVH,this.shouldCluster=t.shouldCluster,this.includeInstances=t.includeInstances,this.primitiveLimit=t.primitiveLimit,this.matrixWorld=t.matrixWorld,this.bvhMap=new WeakMap,this.idBits=i,this.idMask=s,this.primitiveBufferStride=2,this.init(t)}init(e){let t=0,{objects:r,bvhMap:i,matrixWorld:s,includeInstances:n}=this;Oa.copy(s).invert(),r.forEach(l=>{let a=[],u=c=>{let f=this.getBVH(l,c);a[c]=f,f&&(t+=this.shouldCluster(l)?f._roots.length:this._countRelevantLeafNodes(f))};n?en(l,u):u(0),i.set(l,a)}),this.primitiveBuffer=new Uint32Array(t*2),this._fillPrimitiveBuffer(this.primitiveBuffer),super.init(e)}getRootRanges(){return[{offset:0,count:this.primitiveBuffer.length/this.primitiveBufferStride}]}refit(...e){Oa.copy(this.matrixWorld).invert(),super.refit(...e)}writePrimitiveBounds(e,t,r){let{primitiveBuffer:i,bvhMap:s,objects:n}=this,l=i[2*e+0],a=i[2*e+1],u=n[this.getObjectId(l)],c=this.getInstanceId(l),f=s.get(u)[c],d=this.getBVHRootIndex(a),h=this.getBVHNodeIndex(a);u.isInstancedMesh||u.isBatchedMesh?(u.getMatrixAt(c,is),is.premultiply(u.matrixWorld)):is.copy(u.matrixWorld),is.premultiply(Oa),re(h,new Float32Array(f._roots[d]),ka),ka.applyMatrix4(is);let{min:g,max:v}=ka;t[r+0]=g.x,t[r+1]=g.y,t[r+2]=g.z,t[r+3]=v.x,t[r+4]=v.y,t[r+5]=v.z}getInstanceId(e){let{idMask:t,idBits:r}=this;return(e&~t)>>>r}getObjectId(e){let{idMask:t}=this;return e&t}getBVHRootIndex(e){return e>>>ss}getBVHNodeIndex(e){return(e&La)*8}_fillPrimitiveBuffer(e){let{objects:t,bvhMap:r,idBits:i,primitiveLimit:s}=this,n=0,l=(a,u,c,f)=>{if(f>La)throw new Error(`ClusteredBVH: cluster node index ${f} exceeds the ${ss}-bit packing limit and cannot be represented.`);if(c>hm)throw new Error(`ClusteredBVH: bvh root index ${c} exceeds the ${xf}-bit packing limit and cannot be represented.`);e[2*n+0]=a<<i|u,e[2*n+1]=c<<ss|f&La,n++};t.forEach((a,u)=>{r.get(a).forEach((c,f)=>{if(c)if(this.shouldCluster(a))for(let d=0,h=c._roots.length;d<h;d++)l(f,u,d,0);else gf(c,s,(d,h)=>{l(f,u,d,h/8)})})})}_countRelevantLeafNodes(e){let{primitiveLimit:t}=this,r=0;return gf(e,t,(i,s,n,l)=>{r++,l&&n>=t&&console.warn(`ClusteredBVH: a leaf node with ${n} primitives exceeds the cluster primitive limit of ${t} and cannot be subdivided further.`)}),r}};function gf(o,e,t){let r=o._roots.length;for(let i=0;i<r;i++)St.setBVH(o,i),St.traverseBuffer((s,n,l)=>{let a=St.getRangeStart(l),c=St.getRangeEnd(l)-a;return c<e||n?(t(i,l,c,n),!0):!1});St.reset()}function yf(o,e=new Set){return Array.isArray(o)?o.forEach(t=>yf(t,e)):o.traverse(t=>{t.isMesh&&e.add(t)}),e}var Ir=new H,fn=new H,vf={start:0,count:0,vertexStart:0,vertexCount:0};function mm(o){let e=o;for(;e;){if(e.visible===!1)return!1;e=e.parent}return!0}function bf(o){return o._roots.reduce((e,t)=>e+t.byteLength/32,0)}function Sf(o,e){return`${o}_${e}`}function Tf(o){if(o.isObject3D)return o;if(o.isBufferGeometry)return new Li(o);if(o instanceof nr){let e=new Li(o.geometry);return e.boundsTree=o,e}else throw new Error("BVHComputeData: Objects must be Object3D, BufferGeometry, or GeometryBVH instances.")}var dn=class{constructor(e,t={}){let{attributes:r={position:"vec4f"},autogenerateBvh:i=!0}=t;Array.isArray(e)||(e=[e]),e=e.map(Tf),this._bvhCache=new Map,this.autogenerateBvh=i,this.attributes=r,this.objects=e,this.bvh=null,this.attributeLayout=null,this.storage=new ns,this.structs=new ns({objectRecord:ju}),this.fns=new ns({sampleTrianglePoint:null,getTriangleIndices:null,getVertex:null,getVertexPosition:null},ye),this._packedObjects=[],this._updateId=0,this.fns.getTriangleIndices=df(this),this.fns.raycastFirstHit=uf(this),this.fns.raycastAnyHit=cf(this),this.fns.closestPointToPoint=pf(this)}getRootObject(){let{objects:e}=this;if(e.isObject3D)return e;Array.isArray(e)||(e=[e]),e=e.map(Tf);let t=new Ul;return t.children=e,t}getShapecastFn(e){return af(this,e)}async update(){let e=++this._updateId,t=[];if(this.getRootObject().traverse(z=>{z.isMesh&&en(z,ue=>{t.push(this.getBVH(z,ue,vf))})}),await Promise.all(t),e!==this._updateId)return;let r=this.getRootObject(),i=0;r.traverse(z=>{z.isMesh&&i++}),this.bvh=new un(r,{strategy:2,getBVH:(z,ue)=>this._getBVHSync(z,ue,vf),primitiveLimit:i<3?1/0:64}),this.dispose();let{attributes:s,structs:n,bvh:l}=this,a=[],u=[],c=new Map,f=bf(l)*ln,d=0,h=0,g=[],v=0,x=this._getTransformMap(l),{primitiveBuffer:T,primitiveBufferStride:m}=l;for(let z=0,ue=T.length;z<ue;z+=m){let ge=T[z],fe=T[z+1],Mt=l.objects[l.getObjectId(ge)],hr=l.getInstanceId(ge),Qe={start:0,count:0,vertexStart:0,vertexCount:0},Ct=this._getBVHSync(Mt,hr,Qe);if(!Ct)throw new Error("BVHComputeData: BVH not found.");let Le=a.find(Kt=>Kt.bvh===Ct);Le||(Le={index:a.length,bvh:Ct,range:Qe,indexOffset:0,attributesOffset:0},d+=Le.range.count,h+=Le.range.vertexCount,a.push(Le));let de=l.getBVHRootIndex(fe),Cr=l.getBVHNodeIndex(fe)/8,Is=`${Le.index}_${de}_${Cr}`,mr=c.get(Is);if(mr===void 0){let Kt=Yu(Ct._roots[de],Cr);mr={data:Le,root:de,node:Cr,size:Kt,base:0},c.set(Is,mr),u.push(mr),f+=Kt*ln,v=Math.max(v,Aa(Ct._roots[de],Cr))}g.push({objectIndex:x.get(Sf(ge,de)).objectIndex,subtree:mr})}if(Aa(l._roots[0])+v-1>rs.value)throw new Error("BVHComputeData: BVH depth overruns the compute stack depth.");let S=Math.max(x.size,2),I=rf(s);this.attributeLayout=I;let w=new G(Object.fromEntries(I.members.map(z=>[z.name,z.structType])),"bvh_GeometryStruct"),D=h*I.stride,F=new Uint32Array(Math.max(d+D,2)),_=new ArrayBuffer(f),M=0;a.forEach(z=>{let{bvh:ue,range:ge}=z,fe=ge.vertexCount*I.stride;z.indexOffset=M,z.attributesOffset=M+ge.count;let Mt=new Float32Array(F.buffer,z.attributesOffset*4,fe);tf(ue,ge,0,z.indexOffset,F),sf(ue,ge,0,Mt,I,this),M+=ge.count+fe});let $=bf(l);u.forEach(z=>{let{bvh:ue,range:ge}=z.data,fe=ue.indirect?0:-ge.start/3;z.base=$,ef(ue._roots[z.root],z.node,z.size,fe,$,_),$+=z.size}),g.forEach(z=>z.nodeOffset=z.subtree.base),Ca(l,g,0,_);let A=new ArrayBuffer(n.objectRecord.getLength()*S*4),B=E(new N(new Uint32Array(_),1),ct).toReadOnly().setName("bvh_nodes"),V=new N(new Uint32Array(A),1),J=E(V,n.objectRecord).toReadOnly().setName("bvh_objects"),Ve=E(new N(F,1),"uint").toReadOnly().setName("bvh_geometry");this.storage.objects=J,this.storage.nodes=B,this.storage.geometry=Ve,this.structs.attributes=w;let Be=[];x.forEach(({object:z,instanceId:ue,group:ge,objectIndex:fe})=>{Be[fe]={object:z,instanceId:ue,group:ge,data:null,primitiveRange:null}}),g.forEach(z=>{Be[z.objectIndex].data=z.subtree.data}),this._packedObjects=Be,fn.copy(l.matrixWorld).invert(),x.forEach(z=>{this.writeObjectRecord(z,fn,z.objectIndex,A)}),this.fns.getVertex=hf(this,I),this.fns.getVertexPosition=mf(this,I),this.fns.sampleTrianglePoint=ff(this),this._bvhCache.clear()}updateTransforms(){let{bvh:e,storage:t}=this;e.refit();let r=t.nodes.proxyNode.value;Ca(e,null,0,r.array.buffer),r.needsUpdate=!0;let i=t.objects.proxyNode.value,s=i.array.buffer;fn.copy(e.matrixWorld).invert(),this._getTransformMap(e).forEach(n=>{this.writeObjectRecord(n,fn,n.objectIndex,s)}),i.needsUpdate=!0}writeObjectRecord(e,t,r,i){let{structs:s}=this,n=new Float32Array(i),l=new Uint32Array(i),{object:a,instanceId:u}=e;a.isInstancedMesh||a.isBatchedMesh?(a.getMatrixAt(u,Ir),Ir.premultiply(a.matrixWorld)):Ir.copy(a.matrixWorld),Ir.premultiply(t),Ir.toArray(n,r*s.objectRecord.getLength()),Ir.invert(),Ir.toArray(n,r*s.objectRecord.getLength()+16);let c=mm(a);a.isBatchedMesh&&(c=c&&a.getVisibleAt(u)),l[r*s.objectRecord.getLength()+32]=c?1:0;let{indexOffset:f,attributesOffset:d}=this._packedObjects[r].data;l[r*s.objectRecord.getLength()+33]=f,l[r*s.objectRecord.getLength()+34]=d}getBVH(e,t,r){let{autogenerateBvh:i,_bvhCache:s}=this,n=null;if(e.boundsTree||e.isSkinnedMesh){let l=e.geometry;if(r.start=0,r.count=l.index?l.index.count:l.attributes.position.count,r.vertexStart=0,r.vertexCount=l.attributes.position.count,n=e.boundsTree||null,n===null&&i){let a=e.uuid;n=s.get(a)||new Lt(e,{strategy:2}),s.set(a,n)}}else if(e.isBatchedMesh){let l=e.getGeometryIdAt(t),a=e.getGeometryRangeAt(l);if(Object.assign(r,a),n=e.boundsTrees?.[l]||null,n===null&&i){let u=`batched_${e.geometry.uuid}_${a.start}_${a.count}`;n=s.get(u)||new Nt(e.geometry,{strategy:2,range:{...r}}),s.set(u,n)}}else{let l=e.geometry;if(r.start=0,r.count=l.index?l.index.count:l.attributes.position.count,r.vertexStart=0,r.vertexCount=l.attributes.position.count,n=e.geometry.boundsTree||null,n===null&&i){let a=l.uuid;n=s.get(a)||new Nt(l,{strategy:2}),s.set(a,n)}}return n}getObjectInfo(e,t=0,r=0){let i=this._packedObjects.findIndex(s=>s.object===e&&s.instanceId===t&&s.group===r);return i===-1?null:this._getObjectInfoAt(i)}getAllObjectInfo(){return this._packedObjects.map((e,t)=>this._getObjectInfoAt(t))}_getObjectInfoAt(e){let t=this._packedObjects[e],{object:r,instanceId:i,group:s}=t,{bvh:n,range:l,indexOffset:a,attributesOffset:u}=t.data;t.primitiveRange===null&&(t.primitiveRange=Zu(n._roots[s]));let c=n.indirect?0:-l.start/3;return{object:r,instanceId:i,group:s,objectIndex:e,indexOffset:a,attributesOffset:u,primitiveOffset:t.primitiveRange.offset+c,primitiveCount:t.primitiveRange.count}}getDefaultAttributeValue(e,t){switch(e){case"position":case"color":t.set(1,1,1,1);break;default:t.set(0,0,0,0)}return t}dispose(){this._updateId++;let{storage:e}=this;for(let t in e)e[t].value?.dispose()}_getBVHSync(e,t,r){let i=this.getBVH(e,t,r);if(i instanceof Promise)throw new Error('BVHComputeData: "getBVH" returned a promise after it was awaited.');return i}_getTransformMap(e){let{primitiveBuffer:t,primitiveBufferStride:r}=e,i=new Map;for(let s=0,n=t.length;s<n;s+=r){let l=t[s],a=e.getBVHRootIndex(t[s+1]),u=Sf(l,a);if(i.has(u))continue;let c=i.size,f=e.objects[e.getObjectId(l)],d=e.getInstanceId(l);i.set(u,{object:f,instanceId:d,compositeId:l,group:a,objectIndex:c})}return i}},ns=class{constructor(e={},t=Me){let r={};return new Proxy({...e},{get(i,s){return r[s]||(r[s]=t(s,i)),r[s]},set(i,s,n){return i[s]=n,!0}})}};var pm=new ql(-1,1,1,-1,0,1),Ha=class extends Or{constructor(){super(),this.setAttribute("position",new ia([-1,3,0,-1,-1,0,3,-1,0],3)),this.setAttribute("uv",new ia([0,2,0,0,2,0],2))}},gm=new Ha,lr=class{constructor(e){this._mesh=new Li(gm,e)}dispose(){this._mesh.geometry.dispose()}render(e){e.render(this._mesh,pm)}get material(){return this._mesh.material}set material(e){this._mesh.material=e}};var X=Ns(`

	const PI: f32 = 3.141592653589793;
	const EPSILON: f32 = 1e-5;
	const ONE_MINUS_EPSILON: f32 = 0.99999994; // the largest f32 below 1
	const MIN_ROUGHNESS: f32 = 1e-3;
	const MIN_INCIDENT_COS: f32 = 1e-3;

`),he=new G({color:"vec3f",isTransmissive:"bool",direction:"vec3f",pdf:"float"},"ScatterRecord"),si=new G({extinction:"vec3f",fogVolume:"bool",multiscatterColor:"vec3f",scatterStrength:"float",scatterAnisotropy:"float",volume:"bool"},"MaterialMedium"),za=new G({reflectance:"vec3f",transmittance:"vec3f",reflectProbability:"float"},"TransmissionFresnel"),wf=new G({color:"vec3",map:"int",metalness:"float",metalnessMap:"int",roughness:"float",roughnessMap:"int",ior:"float",transmission:"float",transmissionMap:"int",emissiveIntensity:"float",emissive:"vec3",emissiveMap:"int",normalMap:"int",normalScale:"vec2",clearcoat:"float",clearcoatMap:"int",clearcoatNormalMap:"int",clearcoatNormalScale:"vec2",clearcoatRoughness:"float",clearcoatRoughnessMap:"int",iridescenceMap:"int",iridescenceThicknessMap:"int",iridescence:"float",iridescenceIor:"float",iridescenceThicknessMinimum:"float",iridescenceThicknessMaximum:"float",diffuseRoughness:"float",dispersion:"float",specularColor:"vec3",specularColorMap:"int",specularIntensity:"float",specularIntensityMap:"int",thinWall:"int",attenuationColor:"vec3",attenuationDistance:"float",alphaMap:"int",opacity:"float",alphaTest:"float",side:"float",matte:"int",sheen:"float",sheenColor:"vec3",sheenColorMap:"int",sheenRoughness:"float",sheenRoughnessMap:"int",vertexColors:"int",flatShading:"int",transparent:"int",fogVolume:"int",anisotropy:"float",anisotropyRotation:"float",anisotropyMap:"int",bumpMap:"int",bumpScale:"float",mapTransform:"mat3",metalnessMapTransform:"mat3",roughnessMapTransform:"mat3",transmissionMapTransform:"mat3",emissiveMapTransform:"mat3",normalMapTransform:"mat3",clearcoatMapTransform:"mat3",clearcoatNormalMapTransform:"mat3",clearcoatRoughnessMapTransform:"mat3",sheenColorMapTransform:"mat3",sheenRoughnessMapTransform:"mat3",iridescenceMapTransform:"mat3",iridescenceThicknessMapTransform:"mat3",specularColorMapTransform:"mat3",specularIntensityMapTransform:"mat3",alphaMapTransform:"mat3",anisotropyMapTransform:"mat3",bumpMapTransform:"mat3",multiscatterColor:"vec3",scatterStrength:"float",scatterAnisotropy:"float",graphIndex:"int"},"Material"),me=new G({barycoord:"vec3f",objectIndex:"int",normal:"vec3f",side:"float",indices:"vec3u",dist:"float",bounce:"uint"},"HitRecord"),Je=new G({volumeParticle:"bool",faceNormal:"vec3f",frontFace:"bool",normal:"vec3f",normalBasis:"mat3x3f",normalInvBasis:"mat3x3f",eta:"f32",f0:"f32",roughness:"f32",diffuseRoughness:"f32",metalness:"f32",anisotropy:"f32",anisotropyVector:"vec2f",color:"vec3f",emission:"vec3f",opacity:"f32",matte:"bool",ior:"f32",transmission:"f32",thinWall:"bool",dispersion:"f32",clearcoatNormal:"vec3f",clearcoatBasis:"mat3x3f",clearcoatInvBasis:"mat3x3f",clearcoat:"f32",clearcoatRoughness:"f32",sheen:"f32",sheenColor:"vec3f",sheenRoughness:"f32",iridescence:"f32",iridescenceIor:"f32",iridescenceThickness:"f32",specularColor:"vec3f",specularIntensity:"f32"},"SurfaceRecord"),Va=new G({color:"vec3f",direction:"vec3f",pdf:"float"},"EnvironmentSample"),kt=new G({position:"vec3f",lightType:"int",color:"vec3f",intensity:"float",u:"vec3f",visibleToCameraRays:"int",v:"vec3f",area:"float",radius:"float",decay:"float",distance:"float",coneCos:"float",penumbraCos:"float",iesProfile:"int"},"Light"),Ie=new G({dist:"float",direction:"vec3f",pdf:"float",emission:"vec3f",lightType:"int"},"LightRecord"),ni=new G({boundsMin:"vec3f",power:"float",boundsMax:"vec3f",isLeaf:"bool",firstChildIndex:"uint",secondChildIndex:"uint",emissiveTriangleIndex:"uint"},"LightTreeNode"),Ua=new G({objectIndex:"uint",triangleIndex:"uint",leafNodeIndex:"uint",area:"float"},"EmissiveTriangle"),Wa=new G({diffuse:"float",specular:"float",transmission:"float",clearcoat:"float"},"LobeWeights"),Ga=new G({V:"vec3f",L:"vec3f",H:"vec3f",VdotH:"float"},"BxDFContext");var ke=3,xm=.02,ym=.98,If=p`

	fn isAuxSurface( surface: SurfaceRecord, scatterRec: ${he} ) -> bool {

		let isMirror = surface.roughness <= ${xm} && surface.metalness >= ${ym};
		return ! scatterRec.isTransmissive && ! isMirror;

	}

`,ja=p`

	fn unpackAuxAlbedo( packed: vec3u ) -> vec3f {

		return vec3f( unpack2x16float( packed.x ), unpack2x16float( packed.y ).x );

	}

`,qa=p`

	fn unpackAuxNormal( packed: vec3u ) -> vec3f {

		return vec3f( unpack2x16float( packed.z ), unpack2x16float( packed.y ).y );

	}

`,hn=p`

	fn blendAux( packed: vec3u, albedo: vec3f, normal: vec3f, weight: f32 ) -> vec3u {

		let meanAlbedo = mix( ${ja}( packed ), albedo, weight );
		let meanNormal = mix( ${qa}( packed ), normal * 0.5 + 0.5, weight );
		return vec3u(
			pack2x16float( meanAlbedo.rg ),
			pack2x16float( vec2f( meanAlbedo.b, meanNormal.z ) ),
			pack2x16float( meanNormal.xy ),
		);

	}

`;function ut(o=""){let e=new oa(1,1,4);return e.format=_s,e.type=ot,e.colorSpace=Br.workingColorSpace,e.name=o,e.generateMipmaps=!1,e}function et(o=""){let e=new xt(1,1);return e.format=ta,e.type=nt,e.name=o,e.generateMipmaps=!1,e}function Ht(o=""){let e=new oa(1,1,ke);return e.format=ta,e.type=nt,e.name=o,e.generateMipmaps=!1,e}var oi=C(`
	fn loadOutput( outputTarget: texture_storage_2d_array<r32float, read_write>, pixel: vec2u ) -> vec4f {

		return vec4f(
			textureLoad( outputTarget, pixel, 0 ).r,
			textureLoad( outputTarget, pixel, 1 ).r,
			textureLoad( outputTarget, pixel, 2 ).r,
			textureLoad( outputTarget, pixel, 3 ).r,
		);

	}
`),os=C(`
	fn storeOutput( outputTarget: texture_storage_2d_array<r32float, read_write>, pixel: vec2u, color: vec4f ) -> void {

		textureStore( outputTarget, pixel, 0, vec4f( color.r ) );
		textureStore( outputTarget, pixel, 1, vec4f( color.g ) );
		textureStore( outputTarget, pixel, 2, vec4f( color.b ) );
		textureStore( outputTarget, pixel, 3, vec4f( color.a ) );

	}
`);var vm=C(`
	fn loadTexel( tex: texture_2d<f32>, pixel: vec2u ) -> vec4f {

		return textureLoad( tex, pixel, 0 );

	}
`);function Rf(o,e,t){return p`
		fn ${o}( tex: ${e}, coord: vec2f, nearest: u32 ) -> vec4f {

			// Manual bilinear filtering using textureLoad to support filterable float32 textures
			// on all devices
			let size = vec2f( textureDimensions( tex ) );

			// the path tracer stores its color rows top down
			let texelCoord = vec2f( coord.x, 1.0 - coord.y ) * size;
			if ( nearest != 0u ) {

				return ${t}( tex, vec2u( clamp( vec2i( floor( texelCoord ) ), vec2i( 0 ), vec2i( size ) - 1 ) ) );

			}

			let pxCoord = texelCoord - 0.5;
			let px = vec2i( floor( pxCoord ) );
			let fr = fract( pxCoord );

			// get the four sibling samples
			let s00 = ${t}( tex, vec2u( clamp( px,                 vec2i( 0 ), vec2i( size ) - 1 ) ) );
			let s10 = ${t}( tex, vec2u( clamp( px + vec2i( 1, 0 ), vec2i( 0 ), vec2i( size ) - 1 ) ) );
			let s01 = ${t}( tex, vec2u( clamp( px + vec2i( 0, 1 ), vec2i( 0 ), vec2i( size ) - 1 ) ) );
			let s11 = ${t}( tex, vec2u( clamp( px + vec2i( 1, 1 ), vec2i( 0 ), vec2i( size ) - 1 ) ) );

			// interpolate on the x axis
			let y0 = mix( s00, s10, fr.x );
			let y1 = mix( s01, s11, fr.x );

			// then y
			return mix( y0, y1, fr.y );

		}
	`}var _f=Rf("sampleArrayTexel","texture_storage_2d_array<r32float, read_write>",oi),bm=Rf("sampleTexel","texture_2d<f32>",vm),Sm=C(`
	fn clampColor( color: vec4f, maxValue: f32, clampNegative: u32 ) -> vec4f {

		var result = color;
		if ( maxValue > 0.0 ) {

			result = min( result, vec4f( maxValue ) );

		}

		if ( clampNegative != 0u ) {

			result = max( result, vec4f( 0.0 ) );

		}

		return result;

	}
`),mn=class extends Ye{get texture(){return this._texNode.value}set texture(e){!!e.isArrayTexture!=!!this.texture.isArrayTexture&&(this.needsUpdate=!0),this._texNode.value=e,this._outputTexNode.value=e}get fromTexture(){return this._fromTexNode.value}set fromTexture(e){this._fromTexNode.value=e}get toneMapping(){return this._toneMapping.toneMapping}set toneMapping(e){this._toneMapping.setToneMapping(e)}get transition(){return this._transitionUniform.value}set transition(e){this._transitionUniform.value=e}get nearest(){return this._nearestUniform.value===1}set nearest(e){this._nearestUniform.value=e?1:0}get showPreview(){return this._showPreviewUniform.value===1}set showPreview(e){this._showPreviewUniform.value=e?1:0}get blending(){return this._blending}set blending(e){this._blending!==e&&(this._blending=e,this.needsUpdate=!0)}get maxValue(){return this._maxValueUniform.value}set maxValue(e){this._maxValueUniform.value=e}get clampNegative(){return this._clampNegativeUniform.value===1}set clampNegative(e){this._clampNegativeUniform.value=e?1:0}get exposure(){return this._toneMapping.exposureNode.value}set exposure(e){this._toneMapping.exposureNode.value=e}customProgramCacheKey(){return super.customProgramCacheKey()+(this.texture.isArrayTexture?"-output":"-rgba")}constructor(e){super();let t=ut(),r=ne(t);this._texNode=r;let i=ki(t).toReadWrite();this._outputTexNode=i;let s=ki(ut()).toReadWrite();this._fromTexNode=s;let n=gt(Ge()),l=R(1);this._transitionUniform=l;let a=R(0,"uint");this._nearestUniform=a;let u=R(0,"uint");this._showPreviewUniform=u;let c=R(0);this._maxValueUniform=c;let f=R(0,"uint");this._clampNegativeUniform=f;let d=Ms(()=>this.texture.isArrayTexture?_f(i,n,a):bm(r,n,a)),h=p`
			fn fade( color: vec4f, uv: vec2f ) -> vec4f {

				if ( ${u} == 0u ) {

					return color;

				}

				let preview = ${_f}( ${s}, uv, ${a} );
				let colorAlpha = color.a * ${l};
				return vec4f( mix( preview.rgb, color.rgb, colorAlpha ), mix( preview.a, 1.0, colorAlpha ) );

			}
		`,g=Tc(Qt,1,h(d(),n));this._toneMapping=g,this.transparent=!0,this.colorNode=Sm(vr(g.rgb,g.a),c,f),this.outputNode=vr(this.colorNode.rgb,this.colorNode.a.mul(Vc)),this.setValues(e)}};var Ka=p`
	fn debugHeatColor( t: f32 ) -> vec3f {

		let r = clamp( 1.5 - abs( 4.0 * t - 3.0 ), 0.0, 1.0 );
		let g = clamp( 1.5 - abs( 4.0 * t - 2.0 ), 0.0, 1.0 );
		let b = clamp( 1.5 - abs( 4.0 * t - 1.0 ), 0.0, 1.0 );
		return vec3f( r, g, b );

	}
`,pn=new G({tlasCount:"uint",blasCount:"uint",didHit:"bool",dist:"float"},"DebugBoundsResult");function $f(o,e){let{objects:t}=o.storage,{getTriangleIndices:r,getVertexPosition:i}=o.fns,{materials:s}=e.storage,n=R(new H),l=R(new H),a=R(1),u=R(1),c=R(0),f=R(64),d=At(0).toVar("bvh_debugBoundsLevel"),h=Se(1).toVar("bvh_debugRayScalar"),g=Se(0).toVar("bvh_debugMaterialSide"),v=p`
		fn debugGetBoundsOrder( ray: ${k}, splitAxis: u32, node: ${ct} ) -> bool {

			return ray.direction[ splitAxis ] >= 0.0;

		}
	`,x=p`
		fn debugIntersectsBounds( ray: ${k}, bounds: ${Ce}, result: ptr<function, ${pn}> ) -> u32 {

			let boundsMin = vec3( bounds.min[ 0 ], bounds.min[ 1 ], bounds.min[ 2 ] );
			let boundsMax = vec3( bounds.max[ 0 ], bounds.max[ 1 ], bounds.max[ 2 ] );

			let invDir = 1.0 / ray.direction;
			let tMinPlane = ( boundsMin - ray.origin ) * invDir;
			let tMaxPlane = ( boundsMax - ray.origin ) * invDir;

			let tMinHit = min( tMinPlane, tMaxPlane );
			let tMaxHit = max( tMinPlane, tMaxPlane );

			let t0 = max( max( tMinHit.x, tMinHit.y ), tMinHit.z );
			let t1 = min( min( tMaxHit.x, tMaxHit.y ), tMaxHit.z );

			let dist = max( t0, 0.0 );
			if ( t1 < dist ) {

				return 0u;

			} else if ( result.didHit && dist * ${h} >= result.dist ) {

				return 0u;

			}

			if ( ${d} == 1u ) {

				result.blasCount = result.blasCount + 1u;

			} else {

				result.tlasCount = result.tlasCount + 1u;

			}

			return 1u;

		}
	`,T=p`
		fn debugIntersectRange( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${pn}> ) -> bool {

			var didHit = false;
			if ( ${c} > 0.5 ) {

				for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

					let indices = ${r}( ti, indexOffset );
					let a = ${i}( indices.x, attributesOffset );
					let b = ${i}( indices.y, attributesOffset );
					let c = ${i}( indices.z, attributesOffset );

					var triResult = ${Tt}( ray, a, b, c, 0.0 );
					triResult.dist *= ${h};
					if ( triResult.didHit && ( ! result.didHit || triResult.dist < result.dist ) ) {

						// cull faces that don't match the material side
						if ( ${g} != 0.0 && triResult.side != ${g} ) {

							continue;

						}

						result.didHit = true;
						result.dist = triResult.dist;
						didHit = true;

					}

				}

			}

			return didHit;

		}
	`,m=p`
		fn debugTransformRay( ray: ptr<function, ${k}>, objectIndex: u32 ) -> bool {

			let objectInfo = ${t}[ objectIndex ];
			let toLocal = objectInfo.inverseMatrixWorld;
			ray.origin = ( toLocal * vec4f( ray.origin, 1.0 ) ).xyz;
			ray.direction = ( toLocal * vec4f( ray.direction, 0.0 ) ).xyz;

			let len = length( ray.direction );
			ray.direction = ray.direction / len;
			${h} = 1.0 / len;

			${g} = ${s}[ objectInfo.materialIndex ].side;
			${d} = 1u;
			return true;

		}
	`,b=p`
		fn debugResetLevel( objectIndex: u32 ) -> void {

			${h} = 1.0;
			${d} = 0u;

		}
	`,y=o.getShapecastFn({name:"debugBoundsCount",shapeStruct:k,resultStruct:pn,boundsOrderFn:v,intersectsBoundsFn:x,intersectRangeFn:T,transformShapeFn:m,resetShapeFn:b}),S=p`
		fn debugBounds( vUv: vec2f ) -> vec4f {

			let ndc = vUv * 2.0 - vec2f( 1.0 );
			var ray = ${ar}( ndc, ${n}, ${l} );

			// count the boxes the ray crosses, pruning those behind the nearest hit surface
			var result: ${pn};
			${y}( ray, &result );

			let tlas = select( 0u, result.tlasCount, ${a} > 0.5 );
			let blas = select( 0u, result.blasCount, ${u} > 0.5 );
			let count = tlas + blas;

			let t = clamp( f32( count ) / max( ${f}, 1.0 ), 0.0, 1.0 );

			return vec4f( ${Ka}( t ), 1.0 );

		}
	`;return S.uniforms={cameraToModelMatrix:n,inverseProjectionMatrix:l,displayTLAS:a,displayBLAS:u,stopAtSurface:c,saturationCount:f},S}var W=class{get computeNode(){return this.kernel.computeNode}get workgroupSize(){return this.kernel.workgroupSize}set needsUpdate(e){this.setWorkgroupSize(...this.workgroupSize)}constructor(e,t={}){let{workgroupSize:r=[64],context:i={}}=t;this._fn=e,this.kernel=null,this.context=i,this.setWorkgroupSize(...r)}defineUniformAccessors(e){for(let t in e){if(t in this)throw new Error(`ComputeNode: Uniform name ${t} is already defined.`);let r=e[t];r.isStorageBufferNode&&!r.name&&r.setName(`kernel_${t}`),"value"in r&&Object.defineProperty(this,t,{get(){return e[t].value},set(i){e[t].value=i}})}}setWorkgroupSize(e=64,t=1,r=1){let i=this._fn.context(this.context);return i.parameters=this._fn.parameters,this.kernel?.dispose(),this.kernel=i.computeKernel([e,t,r]),this}dispose(){this.kernel?.dispose(),this.kernel=null}getDispatchSize(e=1,t=1,r=1,i=[]){let[s,n,l]=this.workgroupSize;return i.length=3,i[0]=Math.ceil(e/s),i[1]=Math.ceil(t/n),i[2]=Math.ceil(r/l),i}};var xn={};Ch(xn,{rand1:()=>Xa,rand2:()=>Ya,rand3:()=>Za,rand4:()=>Ja,rngInit:()=>el,rngNextBounce:()=>tl});var Ff=Se(1/16777216),Tm=Ns(`

	const SOBOL_DIRECTIONS_1 = array<u32, 32>(
		0x80000000u, 0xc0000000u, 0xa0000000u, 0xf0000000u,
		0x88000000u, 0xcc000000u, 0xaa000000u, 0xff000000u,
		0x80800000u, 0xc0c00000u, 0xa0a00000u, 0xf0f00000u,
		0x88880000u, 0xcccc0000u, 0xaaaa0000u, 0xffff0000u,
		0x80008000u, 0xc000c000u, 0xa000a000u, 0xf000f000u,
		0x88008800u, 0xcc00cc00u, 0xaa00aa00u, 0xff00ff00u,
		0x80808080u, 0xc0c0c0c0u, 0xa0a0a0a0u, 0xf0f0f0f0u,
		0x88888888u, 0xccccccccu, 0xaaaaaaaau, 0xffffffffu
	);

	const SOBOL_DIRECTIONS_2 = array<u32, 32>(
		0x80000000u, 0xc0000000u, 0x60000000u, 0x90000000u,
		0xe8000000u, 0x5c000000u, 0x8e000000u, 0xc5000000u,
		0x68800000u, 0x9cc00000u, 0xee600000u, 0x55900000u,
		0x80680000u, 0xc09c0000u, 0x60ee0000u, 0x90550000u,
		0xe8808000u, 0x5cc0c000u, 0x8e606000u, 0xc5909000u,
		0x6868e800u, 0x9c9c5c00u, 0xeeee8e00u, 0x5555c500u,
		0x8000e880u, 0xc0005cc0u, 0x60008e60u, 0x9000c590u,
		0xe8006868u, 0x5c009c9cu, 0x8e00eeeeu, 0xc5005555u
	);

	const SOBOL_DIRECTIONS_3 = array<u32, 32>(
		0x80000000u, 0xc0000000u, 0x20000000u, 0x50000000u,
		0xf8000000u, 0x74000000u, 0xa2000000u, 0x93000000u,
		0xd8800000u, 0x25400000u, 0x59e00000u, 0xe6d00000u,
		0x78080000u, 0xb40c0000u, 0x82020000u, 0xc3050000u,
		0x208f8000u, 0x51474000u, 0xfbea2000u, 0x75d93000u,
		0xa0858800u, 0x914e5400u, 0xdbe79e00u, 0x25db6d00u,
		0x58800080u, 0xe54000c0u, 0x79e00020u, 0xb6d00050u,
		0x800800f8u, 0xc00c0074u, 0x200200a2u, 0x50050093u
	);

	const SOBOL_DIRECTIONS_4 = array<u32, 32>(
		0x80000000u, 0x40000000u, 0x20000000u, 0xb0000000u,
		0xf8000000u, 0xdc000000u, 0x7a000000u, 0x9d000000u,
		0x5a800000u, 0x2fc00000u, 0xa1600000u, 0xf0b00000u,
		0xda880000u, 0x6fc40000u, 0x81620000u, 0x40bb0000u,
		0x22878000u, 0xb3c9c000u, 0xfb65a000u, 0xddb2d000u,
		0x78022800u, 0x9c0b3c00u, 0x5a0fb600u, 0x2d0ddb00u,
		0xa2878080u, 0xf3c9c040u, 0xdb65a020u, 0x6db2d0b0u,
		0x800228f8u, 0x400b3cdcu, 0x200fb67au, 0xb00ddb9du
	);

`),Mf=At(0).toVar("sobolPixelIndex"),Cf=At(0).toVar("sobolPathIndex"),Qa=At(0).toVar("sobolBounceIndex"),Af=At(0).toVar("sobolGlobalSeed"),wm=C(`
	fn getMaskedSobol( index: u32, directions: array<u32, 32> ) -> u32 {

		var X = 0u;
		for ( var bit = 0u; bit < 32u; bit ++ ) {

			let mask = ( index >> bit ) & 1u;
			X ^= mask * directions[ bit ];

		}
		return X;

	}
`),Im=(o=1)=>{if(o<=0)return;let e=o>1?`vec${o}u`:"u32",t=C(`
		fn sobolReverseBits_${e}( in: ${e} ) -> ${e} {

			var x = in;
			x = ( ( ( x & ${e}( 0xaaaaaaaau ) ) >> ${e}( 1 ) ) | ( ( x & ${e}( 0x55555555u ) ) << ${e}( 1 ) ) );
			x = ( ( ( x & ${e}( 0xccccccccu ) ) >> ${e}( 2 ) ) | ( ( x & ${e}( 0x33333333u ) ) << ${e}( 2 ) ) );
			x = ( ( ( x & ${e}( 0xf0f0f0f0u ) ) >> ${e}( 4 ) ) | ( ( x & ${e}( 0x0f0f0f0fu ) ) << ${e}( 4 ) ) );
			x = ( ( ( x & ${e}( 0xff00ff00u ) ) >> ${e}( 8 ) ) | ( ( x & ${e}( 0x00ff00ffu ) ) << ${e}( 8 ) ) );
			return ( ( x >> ${e}( 16 ) ) | ( x << ${e}( 16 ) ) );

		}
	`),r=C(`
		fn sobolHashCombine_${e}( seed: u32, v: ${e} ) -> ${e} {

			return ${e}( seed ) ^ ( v + ${e}( ( seed << 6 ) + ( seed >> 2 ) ) );

		}
	`),i=C(`
		fn sobolLaineKarrasPermutation_${e}( in: ${e}, seed: ${e} ) -> ${e} {

			var x = in;
			x += seed;
			x ^= x * 0x6c50b47cu;
			x ^= x * 0xb82f1e52u;
			x ^= x * 0xc7afe638u;
			x ^= x * 0x8d22f6e6u;
			return x;

		}
	`),s=p`
		fn nestedUniformScrambleBase2_${e}( x: ${e}, seed: ${e} ) -> ${e} {

			var res = ${i}( x, seed );
			res = ${t}( res );
			return res;

		}
	`;return{reverseBits:t,hashCombine:r,lkPermutation:i,scramble:s}},zt=Array.from({length:5},(o,e)=>Im(e)),_m=o=>{let e=o>1?`vec${o}f`:"f32",t=i=>se`f32( ${zt[1].reverseBits}( ${wm}( index, ${i} ) ) & 0x00ffffffu )`,r;return o===1?r=t("SOBOL_DIRECTIONS_1"):o===2?r=se`vec2f(
			${t("SOBOL_DIRECTIONS_1")},
			${t("SOBOL_DIRECTIONS_2")},
		)`:o===3?r=se`vec3f(
			${t("SOBOL_DIRECTIONS_1")},
			${t("SOBOL_DIRECTIONS_2")},
			${t("SOBOL_DIRECTIONS_3")},
		)`:r=se`vec4f(
			${t("SOBOL_DIRECTIONS_1")},
			${t("SOBOL_DIRECTIONS_2")},
			${t("SOBOL_DIRECTIONS_3")},
			${t("SOBOL_DIRECTIONS_4")},
		)`,p`
		${[Tm]}
		fn generateSobolPoint${o}( index: u32 ) -> ${e} {

			return ${r} * ${Ff};

		}
	`},Rm=Array.from({length:5},(o,e)=>e>0?_m(e):null),Df=C(`
	fn sobolHash( in: u32 ) -> u32 {

		var x = in;
		// finalizer from murmurhash3
		x ^= x >> 16;
		x *= 0x85ebca6bu;
		x ^= x >> 13;
		x *= 0xc2b2ae35u;
		x ^= x >> 16;
		return x;

	}
`),$m=p`
	fn sobolGetSeed( effect: u32 ) -> u32 {

		return ${Df}(
			${zt[1].hashCombine}(
				${zt[1].hashCombine}(
					${zt[1].hashCombine}(
						${Df}( ${Qa} ),
						${Mf}
					),
					${Af}
				),
				effect
			)
		);

	}
`,gn=(o=1)=>{if(o<=0)return;let e=o>1?`vec${o}u`:"u32",t=o>1?`vec${o}f`:"f32",r="1u";return o===2?r="vec2( 1u, 2u )":o===3?r="vec3( 1u, 2u, 3u )":o===4&&(r="vec4( 1u, 2u, 3u, 4u )"),p`
		fn sobol${o}( effect: u32 ) -> ${t} {

			let seed = ${$m}( effect );
			let index = ${Cf};

			let shuffle_seed = ${zt[1].hashCombine}( seed, 0u );
			let shuffled_index = ${zt[1].scramble}( ${zt[1].reverseBits}( index ), shuffle_seed );
			let sobol_pt = ${Rm[o]}( shuffled_index );
			var result = ${e}( sobol_pt * 16777216.0 );

			let seed2 = ${zt[o].hashCombine}( seed, ${r} );
			result = ${zt[o].scramble}( result, seed2 );

			return ${Ff} * ${t}( result >> ${e}( 8 ) );

		}
	`},Xa=gn(1),Ya=gn(2),Za=gn(3),Ja=gn(4),el=p`
	fn sobolInit( globalSeed: u32, pixel: vec2u, pathIndex: u32, bounceIndex: u32 ) -> void {

		${Mf} = ( pixel.x << 16 ) | pixel.y;
		${Cf} = pathIndex;
		${Qa} = bounceIndex;
		${Af} = globalSeed;

	}
`,tl=p`
	fn sobolNextBounce() -> void {

		${Qa}++;

	}
`;var yn=0,vn=1,Pf=2,bn=3,Nf=4,Sn=5,Tn=6,wn=7,cr=8,ai=9,In=50,_e=L("random.rngInit",el),li=L("random.rngNextBounce",tl),ft=L("random.rand1",Xa),pe=L("random.rand2",Ya),Ef=L("random.rand3",Za),_n=L("random.rand4",Ja);var rl=C(`

	fn inverse(m: mat3x3f) -> mat3x3f {
		var adj: mat3x3f;
		adj[0][0] =   (m[1][1] * m[2][2] - m[2][1] * m[1][2]);
		adj[1][0] = - (m[1][0] * m[2][2] - m[2][0] * m[1][2]);
		adj[2][0] =   (m[1][0] * m[2][1] - m[2][0] * m[1][1]);
		adj[0][1] = - (m[0][1] * m[2][2] - m[2][1] * m[0][2]);
		adj[1][1] =   (m[0][0] * m[2][2] - m[2][0] * m[0][2]);
		adj[2][1] = - (m[0][0] * m[2][1] - m[2][0] * m[0][1]);
		adj[0][2] =   (m[0][1] * m[1][2] - m[1][1] * m[0][2]);
		adj[1][2] = - (m[0][0] * m[1][2] - m[1][0] * m[0][2]);
		adj[2][2] =   (m[0][0] * m[1][1] - m[1][0] * m[0][1]);

		let det = ( m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
			- m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
			+ m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]));

		return adj * ( 1.0 / det );
	}

`),_r=C(`

	fn getBasisFromNormal( normal: vec3f ) -> mat3x3f {

		var other: vec3f;
		if ( abs( normal.x ) > 0.5 ) {

			other = vec3f( 0.0, 1.0, 0.0 );

		} else {

			other = vec3f( 1.0, 0.0, 0.0 );

		}

		let ortho = normalize( cross( normal, other ) );
		let ortho2 = normalize( cross( normal, ortho ) );
		return mat3x3f( ortho2, ortho, normal );

	}

`),qe=C(`

	fn iorToF0( ior: f32 ) -> f32 {
		return pow( ( 1 - ior ) / ( 1 + ior ), 2 );
	}

`),Lf=C(`

	fn iorToF0General( transmittedIor: f32, incidentIor: f32 ) -> f32 {

		return pow( ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor ), 2 );

	}

`),Of=C(`

	fn iorToF0GeneralVec( transmittedIor: vec3f, incidentIor: vec3f ) -> vec3f {

		let v = ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor );
		return v * v;

	}

`),kf=C(`

	fn fresnel0ToIor( f0: vec3f ) -> vec3f {

		let sqrtF0 = sqrt( f0 );
		return ( vec3( 1.0 ) + sqrtF0 ) / ( vec3( 1.0 ) - sqrtF0 );

	}

`),wt=C(`

	fn schlickFresnel( cosine: f32, f0: f32 ) -> f32 {

		return f0 + ( 1.0 - f0 ) * pow( 1.0 - cosine, 5.0 );

	}

`),ci=C(`

	fn schlickFresnelVec( cosine: f32, f0: vec3f, f90: vec3f ) -> vec3f {

		return f0 + ( f90 - f0 ) * pow( 1.0 - cosine, 5.0 );

	}

`),$n=C(`

	fn totalInternalReflection( cosTheta: f32, eta: f32 ) -> bool {

		let sinTheta = sqrt( 1.0 - cosTheta * cosTheta );
		return eta * sinTheta > 1.0;

	}

`),Hf=C(`

	fn totalInternalReflectionVec( cosTheta: f32, eta: vec3f ) -> vec3<bool> {

		let sinTheta = sqrt( 1.0 - cosTheta * cosTheta );
		return eta * sinTheta > vec3f( 1.0 );

	}

`),Wv=C(`

	fn evaluateFresnel( cosine: f32, eta: f32, f0: vec3f, f90: vec3f ) -> vec3f {

		if ( totalInternalReflection( cosine, eta ) ) {

			return f90;

		}

		return f0 + ( f90 - f0 ) * pow( 1.0 - cosine, 5.0 );
	}

`,[$n]),Rr=C(`

	fn dielectricFresnel( cosThetaI: f32, eta: f32 ) -> f32 {

		// https://schuttejoe.github.io/post/disneybsdf/
		let ni = eta;
		let nt = 1.0;

		// Check for total internal reflection
		let sinThetaISq = 1.0 - cosThetaI * cosThetaI;
		let sinThetaTSq = eta * eta * sinThetaISq;
		if ( sinThetaTSq >= 1.0 ) {

			return 1.0;

		}

		let sinThetaT = sqrt( sinThetaTSq );
		let cosThetaT = sqrt( max( 0.0, 1.0 - sinThetaT * sinThetaT ) );
		let rParallel = ( ( nt * cosThetaI ) - ( ni * cosThetaT ) ) / ( ( nt * cosThetaI ) + ( ni * cosThetaT ) );
		let rPerpendicular = ( ( ni * cosThetaI ) - ( nt * cosThetaT ) ) / ( ( ni * cosThetaI ) + ( nt * cosThetaT ) );
		return ( rParallel * rParallel + rPerpendicular * rPerpendicular ) / 2.0;

	}

`),zf=C(`

	fn disneyFresnel( wo: vec3f, wi: vec3f, wh: vec3f, f0: f32, eta: f32, metalness: f32 ) -> f32 {

		let dotHV = dot( wo, wh );
		if ( totalInternalReflection( dotHV, eta ) ) {

			return 1.0;

		}

		let dotHL = dot( wi, wh );
		let dielectricF = dielectricFresnel( abs( dotHV ), eta );
		let metallicF = schlickFresnel( dotHL, f0 );

		return mix( dielectricF, metallicF, metalness );

	}

`,[$n,Rr,wt]),ui=C(`

	fn isTerminatingScatter( scatterRec: ScatterRecord ) -> bool {

		return scatterRec.pdf <= 0;

	}

`,[he]),Re=p`

	fn clampPathContribution( contribution: vec3f, pathDepth: u32 ) -> vec3f {

		let limit = select( ${U("clampIndirect")}, ${U("clampDirect")}, pathDepth <= 1u ) * 3.0;
		if ( limit <= 0.0 ) {

			return contribution;

		}

		let strength = dot( abs( contribution ), vec3f( 1.0 ) );
		if ( strength > limit ) {

			return contribution * ( limit / strength );

		}

		return contribution;

	}

`,Bf=C(`

	fn applyWrap( v: f32, wrapMode: i32 ) -> f32 {

		var res = v;
		if ( wrapMode == 1 ) {

			// ClampToEdge
			res = clamp( res, 0.0, 1.0 );

		} else if ( wrapMode == 2 ) {

			// MirroredRepeat
			res = 1.0 - abs( 2.0 * fract( res * 0.5 ) - 1.0 );

		} else {

			// Repeat
			res = fract( res );

		}

		return res;

	}

`),Vt=C(`

	fn offsetRayOrigin( point: vec3f, direction: vec3f, geometricNormal: vec3f ) -> vec3f {

		let normal = normalize( select( -geometricNormal, geometricNormal, dot( direction, geometricNormal ) >= 0.0 ) );
		let intScale = 256.0;
		let integerOffset = vec3i( intScale * normal );
		let pointBits = bitcast<vec3i>( point );
		let signedOffset = select( integerOffset, -integerOffset, point < vec3f( 0.0 ) );
		let offsetPoint = bitcast<vec3f>( pointBits + signedOffset );
		let origin = 1.0 / 32.0;
		let floatScale = 1.0 / 65536.0;
		return select( offsetPoint, point + floatScale * normal, abs( point ) < vec3f( origin ) );

	}

`),il=p`
	fn linearTextureLoad( tex: texture_2d<f32>, index: u32 ) -> vec4f {

		let width = textureDimensions( tex ).x;
		return textureLoad( tex, vec2u( index % width, index / width ), 0 );

	}
`,sl=p`
	fn linearTextureLoadUint( tex: texture_2d<u32>, index: u32 ) -> vec4u {

		let width = textureDimensions( tex ).x;
		return textureLoad( tex, vec2u( index % width, index / width ), 0 );

	}
`,Rn=C(`

	fn wrapTexelIndex( i: i32, size: i32, wrapMode: i32 ) -> i32 {

		if ( wrapMode == 0 ) {

			// Repeat wraps to the opposite edge
			return ( ( i % size ) + size ) % size;

		}

		// ClampToEdge and MirroredRepeat both fold back onto the edge texel
		return clamp( i, 0, size - 1 );

	}

`),Vf=(o,e="getTextureSize")=>p`

	fn ${e}( packed: i32 ) -> vec2f {

		let info = textureLoad( ${o}, vec2i( packed & 0x3FFFFF, 0 ), 0 );
		return vec2f( vec2u( info.y & 0xFFFFu, info.y >> 16u ) );

	}
`,Uf=(o,e,t="sampleTexel")=>p`

	fn ${t}( uv: vec2f, packed: i32, lod: f32 ) -> vec4f {

		let texIndex = packed & 0x3FFFFF;
		let wrapS    = ( packed >> 25 ) & 0x3;
		let wrapT    = ( packed >> 27 ) & 0x3;
		let nearest  = ( packed >> 29 ) & 0x1;
		let srgb     = ( packed >> 30 ) & 0x1;

		// look up the texture's rect and page within the atlas
		let info   = textureLoad( ${o}, vec2i( texIndex, 0 ), 0 );
		let offset = vec2f( vec2u( info.x & 0xFFFFu, info.x >> 16u ) );
		let size   = vec2f( vec2u( info.y & 0xFFFFu, info.y >> 16u ) );
		let page   = i32( info.z & 0xFFFFu );

		// wrap is applied on the logical uv first, then remapped into the tile
		let wrappedUv = vec2f(
			${Bf}( uv.x, wrapS ),
			${Bf}( uv.y, wrapT ),
		);

		if ( nearest == 1 ) {

			let tileTexel = clamp( vec2i( wrappedUv * size ), vec2i( 0 ), vec2i( size ) - vec2i( 1 ) );
			var texel = textureLoad( ${e}, vec2i( offset ) + tileTexel, page, 0 );
			if ( srgb == 1 ) {

				texel = vec4f( ${zr(De("texel.rgb","vec3"))}, texel.a );

			}

			return texel;

		} else {

			// The tile's neighbors in the atlas are unrelated textures, so hardware
			// filtering cannot supply the taps that fall outside it. Filter here instead
			// and resolve each tap through the wrap mode.
			let texelPos = wrappedUv * size - vec2f( 0.5 );
			let basePos = floor( texelPos );
			let base = vec2i( basePos );
			let f = texelPos - basePos;

			let intSize = vec2i( size );
			let x0 = ${Rn}( base.x,     intSize.x, wrapS );
			let x1 = ${Rn}( base.x + 1, intSize.x, wrapS );
			let y0 = ${Rn}( base.y,     intSize.y, wrapT );
			let y1 = ${Rn}( base.y + 1, intSize.y, wrapT );

			let tile = vec2i( offset );
			var c00 = textureLoad( ${e}, tile + vec2i( x0, y0 ), page, 0 );
			var c10 = textureLoad( ${e}, tile + vec2i( x1, y0 ), page, 0 );
			var c01 = textureLoad( ${e}, tile + vec2i( x0, y1 ), page, 0 );
			var c11 = textureLoad( ${e}, tile + vec2i( x1, y1 ), page, 0 );
			if ( srgb == 1 ) {

				c00 = vec4f( ${zr(De("c00.rgb","vec3"))}, c00.a );
				c10 = vec4f( ${zr(De("c10.rgb","vec3"))}, c10.a );
				c01 = vec4f( ${zr(De("c01.rgb","vec3"))}, c01.a );
				c11 = vec4f( ${zr(De("c11.rgb","vec3"))}, c11.a );

			}

			return mix(
				mix( c00, c10, f.x ),
				mix( c01, c11, f.x ),
				f.y,
			);

		}

	}
`;var O=o=>(e,...t)=>{let r=se(e,...t);return i=>i.getContext().shadingModel.features.isUsed(o)?r:""};var Dm=C(`

	fn sampleSphere( uv: vec2f ) -> vec3f {

		let u = ( uv.x - 0.5 ) * 2.0;
		let t = uv.y * PI * 2.0;
		let f = sqrt( 1.0 - u * u );

		return vec3f( f * cos( t ), f * sin( t ), u );

	}

`,[X]),Wf=C(`

	fn diffuseDirection( wo: vec3f, uv: vec2f ) -> vec3f {

		var lightDirection = sampleSphere( uv );
		lightDirection.z += 1.0;
		lightDirection = normalize( lightDirection );

		return lightDirection;

	}

`,[Dm]),nl=p`

	// TODO: replace the fixed clearcoat weight and "woClearcoat" with generic layers, each taking its share of the weight
	// in turn from an array of layers
	fn getLobeWeights( wo: vec3f, wi: vec3f, woClearcoat: vec3f, wh: vec3f, clearcoatIor: f32, surf: SurfaceRecord ) -> ${Wa} {

		var weights: ${Wa};
		var remaining = 1.0;

		// without clearcoat the weight keeps its zero initial value, so the lobe is never selected
		${O("CLEARCOAT")`
			let clearcoatF0 = ${qe}( clearcoatIor );
			let clearcoatFresnel = ${wt}( saturate( woClearcoat.z ), clearcoatF0 );
			weights.clearcoat = surf.clearcoat * clearcoatFresnel;
			remaining -= weights.clearcoat;
		`}

		// this specular lobe only handles the opaque portion of the specular
		let fEstimate = ${zf}( wo, wi, wh, surf.f0, surf.eta, surf.metalness );
		weights.specular = remaining * ( surf.metalness + ( 1.0 - surf.metalness ) * ( 1.0 - surf.transmission ) * fEstimate );
		remaining -= weights.specular;

		// the transmission lobe covers both the reflected and refracted halves of the transmissive portion
		weights.transmission = remaining * surf.transmission;
		remaining -= weights.transmission;

		weights.diffuse = remaining;

		return weights;

	}

`,fi=C(`

	fn equirectDirectionToUv(direction: vec3f) -> vec2f {

		// from Spherical.setFromCartesianCoords
		var uv = vec2f( atan2( direction.z, direction.x ), acos( direction.y ) );
		uv /= vec2f( 2.0 * PI, PI );

		// apply adjustments to get values in range [0, 1] and y right side up
		uv.x += 0.5;
		uv.y = 1.0 - uv.y;
		return uv;

	}

`),Gf=C(`

	fn sampleHemisphere( n: vec3f, uv: vec2f ) -> vec3f {

		// https://www.rorydriscoll.com/2009/01/07/better-sampling/
		// https://graphics.pixar.com/library/OrthonormalB/paper.pdf
		let sign = select( sign( n.z ), 1.0, n.z == 0.0 );
		let a = - 1.0 / ( sign + n.z );
		let b = n.x * n.y * a;
		let b1 = vec3( 1.0 + sign * n.x * n.x * a, sign * b, - sign * n.x );
		let b2 = vec3( b, sign + n.y * n.y * a, - n.y );

		let r = sqrt( uv.x );
		let theta = 2.0 * PI * uv.y;
		let x = r * cos( theta );
		let y = r * sin( theta );
		return x * b1 + y * b2 + sqrt( 1.0 - uv.x ) * n;

	}

`,[X]),jf=.001,di=C(`

	fn sampleHenyeyGreenstein( d: vec3f, g: f32, uv: vec2f ) -> vec3f {

		var cosTheta = 1.0 - 2.0 * uv.x;
		if ( abs( g ) > ${jf} ) {

			let sqrTerm = ( 1.0 - g * g ) / ( 1.0 - g + 2.0 * g * uv.x );
			cosTheta = clamp( ( 1.0 + g * g - sqrTerm * sqrTerm ) / ( 2.0 * g ), - 1.0, 1.0 );

		}

		// orthonormal basis around "d", from https://graphics.pixar.com/library/OrthonormalB/paper.pdf
		let sign = select( sign( d.z ), 1.0, d.z == 0.0 );
		let a = - 1.0 / ( sign + d.z );
		let b = d.x * d.y * a;
		let b1 = vec3( 1.0 + sign * d.x * d.x * a, sign * b, - sign * d.x );
		let b2 = vec3( b, sign + d.y * d.y * a, - d.y );

		let sinTheta = sqrt( max( 0.0, 1.0 - cosTheta * cosTheta ) );
		let phi = 2.0 * PI * uv.y;
		return normalize( sinTheta * cos( phi ) * b1 + sinTheta * sin( phi ) * b2 + cosTheta * d );

	}

`,[X]),hi=C(`

	fn henyeyGreensteinPdf( cosTheta: f32, g: f32 ) -> f32 {

		if ( abs( g ) <= ${jf} ) {

			return 1.0 / ( 4.0 * PI );

		}

		let denom = 1.0 + g * g - 2.0 * g * cosTheta;
		return ( 1.0 - g * g ) / ( 4.0 * PI * denom * sqrt( denom ) );

	}

`,[X]),It=C(`

	fn misHeuristic( a: f32, b: f32 ) -> f32 {

		// computed as a ratio so squaring large pdfs can't overflow to Inf / Inf
		if ( a >= b ) {

			let r = b / a;
			return 1.0 / ( 1.0 + r * r );

		}

		let r = a / b;
		return r * r / ( 1.0 + r * r );

	}

`),qf=C(`

	fn luminance( color: vec3f ) -> f32 {

		return dot( color, vec3f( 0.2126, 0.7152, 0.0722 ) );

	}

`),Kf=C(`

	fn equirectUvToDirection( uvIn: vec2f ) -> vec3f {

		// undo the adjustments applied in equirectDirectionToUv
		var uv = uvIn;
		uv.x -= 0.5;
		uv.y = 1.0 - uv.y;

		let theta = uv.x * 2.0 * PI;
		let phi = uv.y * PI;
		let sinPhi = sin( phi );

		return vec3f( sinPhi * cos( theta ), cos( phi ), sinPhi * sin( theta ) );

	}

`,[X]),Jv=C(`

	fn equirectDirectionPdf( direction: vec3f ) -> f32 {

		let uv = equirectDirectionToUv( direction );
		let theta = uv.y * PI;
		let sinTheta = sin( theta );
		if ( sinTheta == 0.0 ) {

			return 0.0;

		}

		return 1.0 / ( 2.0 * PI * PI * sinTheta );

	}

`,[X,fi]),Dn=C(`

	fn weightedAlphaBlend( prevColor: vec4f, newColor: vec4f, weight: f32 ) -> vec4f {

		let invWeight = 1.0 - weight;
		let totalAlpha = prevColor.a * invWeight + newColor.a * weight;
		var blendedColor = vec4f( 0 );
		if ( totalAlpha != 0.0 ) {

			let prevContrib = prevColor.rgb * invWeight * prevColor.a / totalAlpha;
			let resContrib = newColor.rgb * weight * newColor.a / totalAlpha;
			blendedColor = vec4f( prevContrib + resContrib, totalAlpha );

		}

		return blendedColor;

	}

`);var Fn=0,Mn=1,ol=2,al=3,ll=4,cl=5,ul=6,tt=1e30,Fm=1/65536,Mm=1e-5,mi=p`
	fn writeLightPoint( lightRec: ptr<function, ${Ie}>, rayOrigin: vec3f, lightPoint: vec3f, lightNormal: vec3f ) -> void {

		let toLight = ${Vt}( lightPoint, rayOrigin - lightPoint, lightNormal ) - rayOrigin;
		lightRec.dist = length( toLight );
		lightRec.direction = toLight / max( lightRec.dist, ${Mm} );

	}
`,Cn=C(`

	fn getShadowRay( hitPoint: vec3f, hitNormal: vec3f, lightDirection: vec3f, lightDist: f32, outRay: ptr<function, Ray> ) -> void {

		var rayStart = hitPoint;
		if ( any( hitNormal != vec3f( 0.0 ) ) ) {

			rayStart = offsetRayOrigin( hitPoint, lightDirection, hitNormal );

		}

		outRay.origin = rayStart;
		outRay.direction = lightDirection;
		outRay.maxDist = lightDist;

		// lights at infinity have no point to end at
		if ( lightDist < ${tt} ) {

			let toLight = hitPoint + lightDirection * lightDist - rayStart;
			let dist = length( toLight );
			outRay.maxDist = dist * ( 1.0 - ${Fm} );
			outRay.direction = toLight / dist;

		}

	}

`,[k,Vt]),Qf=C(`

	fn isMISWeightLight( lightType: i32 ) -> bool {

		return lightType == ${cl} ||
			lightType == ${Mn} ||
			lightType == ${Fn} ||
			lightType == ${ul};

	}

`),fl=C(`

	fn getSpotAttenuation( coneCosine: f32, penumbraCosine: f32, angleCosine: f32 ) -> f32 {

		return smoothstep( coneCosine, penumbraCosine, angleCosine );

	}

`),An=C(`

	fn getDistanceAttenuation( lightDistance: f32, cutoffDistance: f32, decayExponent: f32 ) -> f32 {

		// based upon Frostbite 3 Moving to Physically-based Rendering
		// https://seblagarde.files.wordpress.com/2015/07/course_notes_moving_frostbite_to_pbr_v32.pdf
		var distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), EPSILON );
		if ( cutoffDistance > 0.0 ) {

			let window = clamp( 1.0 - pow( lightDistance / cutoffDistance, 4.0 ), 0.0, 1.0 );
			distanceFalloff *= window * window;

		}

		return distanceFalloff;

	}

`,[X]),Xf=C(`

	fn intersectsRectangle( center: vec3f, normal: vec3f, u: vec3f, v: vec3f, rayOrigin: vec3f, rayDirection: vec3f ) -> f32 {

		let t = dot( center - rayOrigin, normal ) / dot( rayDirection, normal );
		if ( t > EPSILON ) {

			let p = rayOrigin + rayDirection * t;
			let vi = p - center;

			let a1 = dot( u, vi );
			if ( abs( a1 ) <= 0.5 ) {

				let a2 = dot( v, vi );
				if ( abs( a2 ) <= 0.5 ) {

					return t;

				}

			}

		}

		return - 1.0;

	}

`,[X]),Yf=C(`

	fn intersectsCircle( position: vec3f, normal: vec3f, u: vec3f, v: vec3f, rayOrigin: vec3f, rayDirection: vec3f ) -> f32 {

		let t = dot( position - rayOrigin, normal ) / dot( rayDirection, normal );
		if ( t > EPSILON ) {

			let hit = rayOrigin + rayDirection * t;
			let vi = hit - position;

			let a1 = dot( u, vi );
			let a2 = dot( v, vi );
			if ( length( vec2f( a1, a2 ) ) <= 0.5 ) {

				return t;

			}

		}

		return - 1.0;

	}

`,[X]),Zf=C(`

	fn randomAreaLightSample( light: Light, rayOrigin: vec3f, ruv: vec2f ) -> LightRecord {

		var randomPos = vec3f( 0.0 );
		if ( light.lightType == ${Fn} ) {

			randomPos = light.position + light.u * ( ruv.x - 0.5 ) + light.v * ( ruv.y - 0.5 );

		} else if ( light.lightType == ${Mn} ) {

			let r = 0.5 * sqrt( ruv.x );
			let theta = ruv.y * 2.0 * PI;
			randomPos = light.position + light.u * ( r * cos( theta ) ) + light.v * ( r * sin( theta ) );

		}

		let toLight = randomPos - rayOrigin;
		let lightDistSq = dot( toLight, toLight );
		let dist = sqrt( lightDistSq );
		let direction = toLight / dist;
		let lightNormal = normalize( cross( light.u, light.v ) );

		var lightRec: LightRecord;
		lightRec.lightType = light.lightType;
		lightRec.emission = light.color * light.intensity;
		writeLightPoint( &lightRec, rayOrigin, randomPos, lightNormal );

		// points behind or edge-on to the light receive no contribution
		let cosTheta = dot( direction, lightNormal );
		if ( cosTheta <= 0.0 ) {

			lightRec.pdf = 0.0;

		} else {

			lightRec.pdf = lightDistSq / ( light.area * cosTheta );

		}

		return lightRec;

	}

`,[kt,Ie,X,mi]),Jf=C(`

	fn randomSpotLightSample( light: Light, rayOrigin: vec3f, ruv: vec2f ) -> LightRecord {

		let radius = light.radius * sqrt( ruv.x );
		let theta = ruv.y * 2.0 * PI;
		let x = radius * cos( theta );
		let y = radius * sin( theta );

		let u = light.u;
		let v = light.v;
		let normal = normalize( cross( u, v ) );

		let angle = acos( light.coneCos );
		let angleTan = tan( angle );
		let startDistance = light.radius / max( angleTan, EPSILON );

		let randomPos = light.position - normal * startDistance + u * x + v * y;
		let dist = length( randomPos - rayOrigin );
		let distanceAttenuation = getDistanceAttenuation( dist, light.distance, light.decay );

		var lightRec: LightRecord;
		lightRec.lightType = light.lightType;
		writeLightPoint( &lightRec, rayOrigin, randomPos, normal );
		lightRec.emission = light.color * light.intensity * distanceAttenuation;
		lightRec.pdf = 1.0;

		return lightRec;

	}

`,[kt,Ie,X,An,mi]),ed=C(`

	fn getSpotLightNearest( light: Light, position: vec3f ) -> vec2f {

		let normal = normalize( cross( light.u, light.v ) );
		let startDistance = light.radius / max( tan( acos( light.coneCos ) ), EPSILON );
		let discCenter = light.position - normal * startDistance;

		let toPosition = position - discCenter;
		let along = dot( toPosition, - normal );
		let across = max( length( toPosition + normal * along ) - light.radius, 0.0 );
		let dist = length( vec2f( along, across ) );
		return vec2f( along / max( dist, EPSILON ), dist );

	}

`,[kt,X]);var pi=class extends G{constructor(e,t,r=[]){super(e,t),this.dependencies=r}setup(e){for(let t of this.dependencies)t.build(e);super.setup(e)}};var Cm=1e-6,Am=1e-6,Pn=.999,Ut=4,Nn=4294967295,Ae=new G({ids:`array<u32, ${Ut}>`},"MediumStack"),Pm=2*Ut,Nm=.5*tt,td={extinction:"vec3f",scatters:"uint",albedo:"vec3f",anisotropy:"float",subsurface:"uint"},Pe=new pi({stack:Ae.name,...td},"Medium",[Ae]),rd={};for(let o=0;o<Ut;o++)rd[`stack${o}`]="uint";Pe.getLength=()=>new G({...rd,...td}).getLength();var Em=p`

	fn getSingleScatterAlbedo( multiscatterAlbedo: vec3f, anisotropy: f32 ) -> vec3f {

		let a = multiscatterAlbedo;
		let s = clamp( 4.09712 + 4.20863 * a - sqrt( 9.59217 + 41.6808 * a + 17.7126 * a * a ), vec3f( 0.0 ), vec3f( 1.0 ) );
		let s2 = select( s * s, vec3f( 1.0 ), a <= vec3f( 0.0 ) );
		return ( 1.0 - s2 ) / ( 1.0 - anisotropy * s2 );

	}

`,En=L("shadingModel.fns.getMaterialMedium"),Bm=U("bvhData.fns.raycastFirstHit.outputType"),Lm=U("bvhData.fns.raycastFirstHit"),Om=0,as=1,gi=2,id=p`

	fn getMaterialExtinction( attenuationColor: vec3f, attenuationDistance: f32 ) -> vec3f {

		return - log( max( attenuationColor, vec3f( ${Cm} ) ) ) / attenuationDistance;

	}

`,ls=p`

	fn isSubsurfaceMaterial( materialIndex: u32 ) -> bool {

		let material = ${En}( materialIndex );
		return material.scatterStrength > 0.0 && any( material.multiscatterColor > vec3f( 0.0 ) ) && any( material.extinction > vec3f( 0.0 ) );

	}

`,Bn=p`

	fn getSubsurfaceMedium( materialIndex: u32 ) -> ${Pe} {

		let material = ${En}( materialIndex );
		let anisotropy = clamp( material.scatterAnisotropy, - ${Pn}, ${Pn} );

		var medium: ${Pe};
		medium.extinction = material.extinction;
		medium.albedo = ${Em}( material.multiscatterColor * material.scatterStrength, anisotropy );
		medium.anisotropy = anisotropy;
		medium.scatters = 1u;
		medium.subsurface = 1u;
		return medium;

	}

`,ur=p`

	fn addToMediumStack( stack: ptr<function, ${Ae}>, materialIndex: u32 ) -> void {

		if ( all( ${En}( materialIndex ).extinction <= vec3f( 0.0 ) ) || ${ls}( materialIndex ) ) {

			return;

		}

		for ( var i = 0u; i < ${Ut}u; i ++ ) {

			if ( stack.ids[ i ] == materialIndex ) {

				return;

			}

		}

		for ( var i = 0u; i < ${Ut}u; i ++ ) {

			if ( stack.ids[ i ] == ${Nn}u ) {

				stack.ids[ i ] = materialIndex;
				return;

			}

		}

	}

`,$r=p`

	fn removeFromMediumStack( stack: ptr<function, ${Ae}>, materialIndex: u32 ) -> void {

		for ( var i = 0u; i < ${Ut}u; i ++ ) {

			if ( stack.ids[ i ] == materialIndex ) {

				stack.ids[ i ] = ${Nn}u;

			}

		}

	}

`,cs=p`

	fn getEmptyMediumStack() -> ${Ae} {

		var stack: ${Ae};
		for ( var i = 0u; i < ${Ut}u; i ++ ) {

			stack.ids[ i ] = ${Nn}u;

		}

		return stack;

	}

`,Ln=p`

	fn getMediumStackAtPoint( point: vec3f ) -> ${Ae} {

		var ray: ${k};
		ray.origin = point;
		ray.direction = vec3f( 0.0, 0.0, 1.0 );
		ray.maxDist = 0.0;

		var stack = ${cs}();

		// the volumes entered along the ray
		var enclosed: ${Ae};
		var enclosedCount = 0u;

		// negative so a hit at the point itself counts
		var minDist = - 1.0;
		for ( var step = 0u; step < ${Pm}u && enclosedCount < ${Ut}u; step ++ ) {

			var hit: ${U("bvhData.fns.raycastVolumeHit.outputType")};
			hit.didHit = false;
			hit.minDist = minDist;
			${U("bvhData.fns.raycastVolumeHit")}( ray, &hit );
			if ( ! hit.didHit ) {

				break;

			}

			if ( hit.side < 0.0 ) {

				// exiting a volume that wasn't entered: the point is inside it
				var wasEntered = false;
				for ( var i = 0u; i < enclosedCount; i ++ ) {

					wasEntered = wasEntered || enclosed.ids[ i ] == hit.materialIndex;

				}

				if ( ! wasEntered ) {

					${ur}( &stack, hit.materialIndex );

				}

			} else {

				enclosed.ids[ enclosedCount ] = hit.materialIndex;
				enclosedCount ++;

			}

			minDist = hit.dist;

		}

		return stack;

	}

`,_t=p`

	fn getCombinedMedium( stack: ${Ae} ) -> ${Pe} {

		var extinction = vec3f( 0.0 );
		var scattering = vec3f( 0.0 );
		var maxAlbedo = vec3f( 0.0 );
		var anisotropy = 0.0;
		var anisotropyWeight = 0.0;
		var ids = stack.ids;
		for ( var i = 0u; i < ${Ut}u; i ++ ) {

			if ( ids[ i ] == ${Nn}u ) {

				continue;

			}

			let material = ${En}( ids[ i ] );
			let entryAnisotropy = clamp( material.scatterAnisotropy, - ${Pn}, ${Pn} );
			let entryExtinction = material.extinction;

			// a fog volume's color is its single scatter albedo already
			let entryAlbedo = select( vec3f( 0.0 ), material.multiscatterColor, material.fogVolume );
			let entryScattering = entryAlbedo * entryExtinction;
			let weight = dot( entryScattering, vec3f( 1.0 / 3.0 ) );
			extinction += entryExtinction;
			scattering += entryScattering;
			maxAlbedo = max( maxAlbedo, entryAlbedo );
			anisotropy += entryAnisotropy * weight;
			anisotropyWeight += weight;

		}

		// channels without extinction keep the largest albedo for the channel choice
		var medium: ${Pe};
		medium.stack = stack;
		medium.subsurface = 0u;
		medium.extinction = extinction;
		medium.albedo = select( maxAlbedo, scattering / extinction, extinction > vec3f( 0.0 ) );
		medium.anisotropy = select( 0.0, anisotropy / anisotropyWeight, anisotropyWeight > 0.0 );
		medium.scatters = select( 0u, 1u, any( medium.albedo > vec3f( 0.0 ) ) && any( extinction > vec3f( 0.0 ) ) );
		return medium;

	}

`,On=p`

	fn getShadowMediumStack(
		stack: ${Ae}, materialIndex: u32, side: f32, thinWall: bool,
		direction: vec3f, lightDirection: vec3f, normal: vec3f,
	) -> ${Ae} {

		var result = stack;
		let crossesSurface = dot( direction, normal ) * dot( lightDirection, normal ) > 0.0;
		if ( crossesSurface && ! thinWall ) {

			if ( side > 0.0 ) {

				${ur}( &result, materialIndex );

			} else {

				${$r}( &result, materialIndex );

			}

		}

		return result;

	}

`,dl=p`

	fn getFogShadowDistance( maxDist: f32 ) -> f32 {

		return select( maxDist, 0.0, maxDist >= ${Nm} );

	}

`,kn=p`

	fn getShadowMediumDepth( stack: ${Ae}, maxDist: f32 ) -> vec3f {

		return ${_t}( stack ).extinction * ${dl}( maxDist );

	}

`,Hn=p`

	fn getShadowTransmittance( depth: vec3f, occlusion: f32 ) -> vec3f {

		return ( 1.0 - occlusion ) * exp( - max( depth, vec3f( 0.0 ) ) );

	}

`,hl=p`

	fn getMediumChannelPdf( throughput: vec3f, albedo: vec3f ) -> vec3f {

		let weights = abs( throughput * albedo );
		let weightSum = weights.r + weights.g + weights.b;
		if ( weightSum > 0.0 ) {

			return weights / weightSum;

		}

		return vec3f( 1.0 / 3.0 );

	}

`,sd=p`

	fn sampleMediumDistance( medium: ${Pe}, channelPdf: vec3f, u: vec2f ) -> f32 {

		var channel = 2u;
		if ( u.x < channelPdf.r ) {

			channel = 0u;

		} else if ( u.x < channelPdf.r + channelPdf.g ) {

			channel = 1u;

		}

		// a channel with no extinction never scatters, and WGSL doesn't guarantee an infinite quotient
		let extinction = medium.extinction[ channel ];
		if ( extinction <= 0.0 ) {

			return ${tt};

		}

		return - log( 1.0 - u.y ) / extinction;

	}

`,nd=p`

	fn getMediumDistancePdf( medium: ${Pe}, dist: f32, scattered: bool ) -> vec3f {

		let transmittance = exp( - medium.extinction * dist );
		return select( transmittance, medium.extinction * transmittance, scattered );

	}

`,xi=p`

	fn sampleFogDistance( medium: ${Pe}, throughput: vec3f, u: vec2f ) -> f32 {

		if ( medium.scatters == 0u || medium.subsurface != 0u ) {

			return 0.0;

		}

		return ${sd}( medium, ${hl}( throughput, medium.albedo ), u );

	}

`,zn=p`

	fn getMediumSegmentWeight( medium: ${Pe}, throughput: vec3f, scatterDist: f32, surfaceDist: f32 ) -> vec3f {

		if ( medium.scatters == 0u ) {

			return exp( - medium.extinction * surfaceDist );

		}

		if ( scatterDist <= 0.0 ) {

			return vec3f( 1.0 );

		}

		let scattered = scatterDist < surfaceDist;
		let segmentDist = select( surfaceDist, scatterDist, scattered );
		let transmittance = exp( - medium.extinction * segmentDist );
		let distancePdf = dot( ${hl}( throughput, medium.albedo ), ${nd}( medium, segmentDist, scattered ) );
		if ( distancePdf <= 0.0 ) {

			return vec3f( 0.0 );

		}

		return select( transmittance, medium.albedo * medium.extinction * transmittance, scattered ) / distancePdf;

	}

`,Vn=p`

	fn walkMediumStep(
		medium: ${Pe}, throughput: vec3f, maxSubsurfaceBounces: u32,
		ray: ptr<function, ${k}>, hitResult: ptr<function, ${Bm}>,
		weight: ptr<function, vec3f>, subsurfaceBounces: ptr<function, u32>,
	) -> u32 {

		// only trace up to the sampled scatter event
		let channelPdf = ${hl}( throughput, medium.albedo );
		let scatterDist = ${sd}( medium, channelPdf, ${pe}( ${cr} ) );
		ray.maxDist = scatterDist;

		let didHit = ${Lm}( *ray, hitResult );
		let surfaceDist = select( ${tt}, hitResult.dist, didHit );

		let scattered = scatterDist < surfaceDist;
		let segmentDist = select( surfaceDist, scatterDist, scattered );
		let transmittance = exp( - medium.extinction * segmentDist );
		let distancePdf = dot( channelPdf, ${nd}( medium, segmentDist, scattered ) );
		if ( distancePdf <= 0.0 ) {

			return ${gi}u;

		}

		if ( ! scattered ) {

			// reaching the surface, weighted by the chance of not scattering before it
			*weight = transmittance / distancePdf;
			return ${as}u;

		}

		*weight = medium.albedo * medium.extinction * transmittance / distancePdf;
		ray.origin += ray.direction * scatterDist;
		ray.direction = ${di}( ray.direction, medium.anisotropy, ${pe}( ${ai} ) );

		// capped separately from bounces, and ends once the throughput is negligible
		*subsurfaceBounces += 1u;
		let walkThroughput = throughput * ( *weight );
		if ( *subsurfaceBounces >= maxSubsurfaceBounces || max( max( walkThroughput.r, walkThroughput.g ), walkThroughput.b ) < ${Am} ) {

			return ${gi}u;

		}

		return ${Om}u;

	}

`;var Dr=C(`

	fn ggxDirection( incidentDir: vec3f, alpha: vec2f, uv: vec2f ) -> vec3f {

		// Implementation from reference [1]
		// stretch view
		let V = normalize( vec3f( alpha * incidentDir.xy, incidentDir.z ) );

		// orthonormal basis
		var T1: vec3f;
		if ( V.z < 0.9999 ) {

			T1 = normalize( cross( V, vec3( 0.0, 0.0, 1.0 ) ) );

		} else {

			T1 = vec3( 1.0, 0.0, 0.0 );

		}

		let T2 = cross( T1, V );

		// sample point with polar coordinates (r, phi)
		let a = 1.0 / ( 1.0 + V.z );
		let r = sqrt( uv.x );
		var phi: f32;
		if ( uv.y < a ) {

			phi = uv.y / a * PI;

		} else {

			phi = PI + ( uv.y - a ) / ( 1.0 - a ) * PI;

		}

		let P1 = r * cos( phi );
		var P2 = r * sin( phi );
		if ( uv.y >= a ) {

			P2 *= V.z;

		}

		// compute normal
		var N = P1 * T1 + P2 * T2 + V * sqrt( max( 0.0, 1.0 - P1 * P1 - P2 * P2 ) );

		// unstretch
		N = normalize( vec3( alpha * N.xy, max( 0.0, N.z ) ) );

		return N;

	}

`,[X]),km=C(`

	fn ggxLambda( V: vec3f, alpha: vec2f ) -> f32 {

		let alphaT = alpha.x;
		let alphaB = alpha.y;

		// abs v.z to support transmitted rays
		let NdotV = max( abs( V.z ), MIN_INCIDENT_COS );
		let cos2 = NdotV * NdotV;
		let t = ( alphaT * alphaT * V.x * V.x + alphaB * alphaB * V.y * V.y ) / cos2;
		let numerator = - 1.0 + sqrt( 1.0 + t );
		return numerator / 2.0;

	}

`,[X]),Un=C(`

	fn ggxShadowMaskG1( V: vec3f, alpha: vec2f ) -> f32 {

		// TODO: this could be collapsed to a simpler form as an optimization
		return 1.0 / ( 1.0 + ggxLambda( V, alpha ) );

	}

`,[km]),od=C(`

	fn ggxSmithVisibility( V: vec3f, L: vec3f, alpha: vec2f ) -> f32 {

		let alphaT = alpha.x;
		let alphaB = alpha.y;

		let NdotV = max( V.z, MIN_INCIDENT_COS );
		let NdotL = max( L.z, MIN_INCIDENT_COS );

		let TdotV = V.x;
		let TdotL = L.x;

		let BdotV = V.y;
		let BdotL = L.y;

		let GGXV = NdotL * length( vec3f( alphaT * TdotV, alphaB * BdotV, NdotV ) );
		let GGXL = NdotV * length( vec3f( alphaT * TdotL, alphaB * BdotL, NdotL ) );

		return 0.5 / ( GGXV + GGXL );

	}

`,[X]),us=C(`

	fn ggxDistribution( H: vec3f, alpha: vec2f ) -> f32 {

		let alphaT = alpha.x;
		let alphaB = alpha.y;

		let NdotH = H.z;
		let TdotH = H.x;
		let BdotH = H.y;

		let a2 = alphaT * alphaB;
		let v = vec3f( alphaB * TdotH, alphaT * BdotH, a2 * NdotH );
		let v2 = dot( v, v );
		let w2 = a2 / v2;

		return a2 * w2 * w2 / PI;

	}

`,[X]),Fr=C(`

	fn ggxReflectionAdjustedPDF( V: vec3f, H: vec3f, alpha: vec2f ) -> f32 {

		let NdotV = max( V.z, MIN_INCIDENT_COS );
		let D = ggxDistribution( H, alpha );
		let G1 = ggxShadowMaskG1( V, alpha );

		return D * G1 / ( 4 * NdotV );

	}
`,[us,Un]),Wn=C(`

	fn ggxRefractionAdjustedPDF( V: vec3f, L: vec3f, H: vec3f, alpha: vec2f, eta: f32 ) -> f32 {

		let NdotV = max( V.z, MIN_INCIDENT_COS );
		let HdotV = dot( V, H );
		let HdotL = dot( L, H );
		let D = ggxDistribution( H, alpha );
		let G1 = ggxShadowMaskG1( V, alpha );

		let denom = eta * HdotV + HdotL;
		return D * G1 * abs( HdotV ) * abs( HdotL ) / ( NdotV * denom * denom );

	}
`,[us,Un]);var Hm=L("shadingModel.materialGraphs.evaluateFn"),ad=p`

	fn ensureValidReflectionNormal( n: vec3f, ng: vec3f, i: vec3f ) -> vec3f {

		// reflected ray
		let R = 2.0 * dot( n, i ) * n - i;

		let Iz = dot( i, ng );

		// reflection rays may always be at least as shallow as the incoming ray
		let threshold = min( 0.9 * Iz, 0.01 );
		if ( dot( ng, R ) >= threshold ) {

			return n;

		}

		// Form coordinate system with Ng as the Z axis and N inside the X-Z-plane.
   		// The X axis is found by normalizing the component of N that's orthogonal to Ng.
   		// The Y axis isn't actually needed.
		let orthoN = n - dot( n, ng ) * ng;
		let orthoLen = length( orthoN );
		let X = select( n, orthoN / orthoLen, orthoLen != 0.0 );

		// Calculate N.z and N.x in the local coordinate system.
		//
		// The goal of this computation is to find a N' that is rotated towards Ng just enough
   		// to lift R' above the threshold (here called t), therefore dot(R', Ng) = t.
		//
		// See the Blender implementation for a full description of the solution.
		let Ix = dot( i, X );

		let a = Ix * Ix + Iz * Iz;
		let b = 2.0 * ( a + Iz * threshold );
		let c = ( threshold + Iz ) * ( threshold + Iz );

		// only one root is valid; the sign of Ix selects it
		var Nz2: f32;
		if ( Ix < 0.0 ) {

			Nz2 = 0.25 * ( b + sqrt( max( b * b - 4.0 * a * c, 0.0 ) ) ) / a;

		} else {

			Nz2 = 0.25 * ( b - sqrt( max( b * b - 4.0 * a * c, 0.0 ) ) ) / a;

		}

		let Nx = sqrt( max( 1.0 - Nz2, 0.0 ) );
		let Nz = sqrt( max( Nz2, 0.0 ) );

		return Nx * X + Nz * ng;

	}

`,ld=p`

	fn ensureValidViewNormal( n: vec3f, ng: vec3f, view: vec3f ) -> vec3f {

		// ensure the view is at least slightly above the surface normal hemisphere
		const MIN_VIEW_COS = 1e-6;

		// if we're positive already then early out
		let c = dot( n, view );
		if ( c > MIN_VIEW_COS ) {

			return n;

		}

		// perpendicular vector to normal and view
		var perp = n - c * view;
		let perpLen = length( perp );

		// if we reach here that means that he view is nearly the opposite direction and
		// we can't derive plan to rotate on towards the view, so just use the geometry
		// normal. This could likely only really happen with a severe normal map application.
		if ( perpLen <= 1e-6 ) {

			return ng;

		}

		perp = perp / perpLen;

		// rotate the normal to be at larger than the above threshold - pythagorean
		// theorem for generating normal with threshold*view component
		return MIN_VIEW_COS * view + sqrt( 1.0 - MIN_VIEW_COS * MIN_VIEW_COS ) * perp;

	}

`,jn=3402823466e29,cd=({materialStruct:o,surfaceRecordStruct:e,attributesStruct:t,getVertex:r,objectsStorage:i,sampleTexel:s,getTextureSize:n,getUvFromChannel:l,getColor:a})=>p`
	${[X]}
	fn getSurfaceRecord(
		material: ${o},
		objectColor: vec4f,
		vertexData: ${t},
		hit: ${me},
		view: vec3f,
		blurRoughness: f32,
	) -> ${e} {

		let side = hit.side;
		let faceNormal = hit.normal;

		var surf: ${e};

		// "faceNormal" is provided on the hit side so flip it back to the geometric side
		var normal = faceNormal * side;
		if ( material.flatShading == 0 ) {

			normal = normalize( vertexData.normal.xyz );

		}

		var baseNormal = normal;
		if ( material.normalMap != -1 ) {

			// some provided tangents can be malformed (0, 0, 0) causing the normal to be degenerate
			// resulting in NaNs and slow path tracing.
			if ( length( vertexData.tangent.xyz ) > 0.0 && vertexData.tangent.w != 0.0 ) {

				// TODO: consider re-orthonormalizing against the normal here since attribute
				// interpolation could result in drift.
				let tangent = normalize( vertexData.tangent.xyz );
				let bitangent = normalize( cross( baseNormal, tangent ) * vertexData.tangent.w );
				let vTBN = mat3x3f( tangent, bitangent, baseNormal );

				let uvPrime = material.normalMapTransform * vec3( ${l}( vertexData,material.normalMap ), 1.0 );
				var texNormal = ${s}( uvPrime.xy,material.normalMap, 0 ).xyz;
				texNormal = texNormal * 2.0 - 1.0;
				texNormal = texNormal * vec3f( material.normalScale, 1.0 );
				normal = normalize( vTBN * texNormal );

			}

		} else if ( material.bumpMap != -1 ) {

			// "Bump Mapping Unparametrized Surfaces on the GPU" by Morten S. Mikkelsen, as in three.js, with the
			// triangle's edges in place of the screen-space derivatives
			// https://mmikk.github.io/papers3d/mm_sfgrad_bump.pdf
			let objectInfo = ${i}[ hit.objectIndex ];
			let a0 = ${r}( hit.indices.x, objectInfo.attributesOffset );
			let a1 = ${r}( hit.indices.y, objectInfo.attributesOffset );
			let a2 = ${r}( hit.indices.z, objectInfo.attributesOffset );

			// the triangle's edges in world space, and in the bump map's uv space
			let sigmaX = ( objectInfo.matrixWorld * vec4f( a1.position.xyz - a0.position.xyz, 0.0 ) ).xyz;
			let sigmaY = ( objectInfo.matrixWorld * vec4f( a2.position.xyz - a0.position.xyz, 0.0 ) ).xyz;
			let uv0 = ( material.bumpMapTransform * vec3f( ${l}( a0, material.bumpMap ), 1.0 ) ).xy;
			let uv1 = ( material.bumpMapTransform * vec3f( ${l}( a1, material.bumpMap ), 1.0 ) ).xy;
			let uv2 = ( material.bumpMapTransform * vec3f( ${l}( a2, material.bumpMap ), 1.0 ) ).xy;

			// the height gradient in uv space, with central differences one texel apart
			let uv = ( material.bumpMapTransform * vec3f( ${l}( vertexData, material.bumpMap ), 1.0 ) ).xy;
			let texelSize = 1.0 / ${n}( material.bumpMap );
			let dx = vec2f( texelSize.x, 0.0 );
			let dy = vec2f( 0.0, texelSize.y );
			let gradU = ( ${s}( uv + dx, material.bumpMap, 0 ).x - ${s}( uv - dx, material.bumpMap, 0 ).x ) / ( 2.0 * texelSize.x );
			let gradV = ( ${s}( uv + dy, material.bumpMap, 0 ).x - ${s}( uv - dy, material.bumpMap, 0 ).x ) / ( 2.0 * texelSize.y );

			// bumpScale is a height in local units, so it follows the object's scale along the normal
			let scale = material.bumpScale * length( ( transpose( objectInfo.matrixWorld ) * vec4f( baseNormal, 0.0 ) ).xyz );
			let dBx = scale * dot( vec2f( gradU, gradV ), uv1 - uv0 );
			let dBy = scale * dot( vec2f( gradU, gradV ), uv2 - uv0 );

			let R1 = cross( sigmaY, baseNormal );
			let R2 = cross( baseNormal, sigmaX );
			let det = dot( sigmaX, R1 );
			let grad = sign( det ) * ( dBx * R1 + dBy * R2 );
			normal = normalize( abs( det ) * baseNormal - grad );

		}

		normal *= side;

		// the object and vertex colors tint the material's color, applied after the material graphs
		var albedo = vec4( material.color, material.opacity );
		var tint = objectColor;
		if ( material.vertexColors == 1 ) {

			tint *= ${a}( vertexData );

		}

		if ( material.map != -1 ) {

			let uvPrime = material.mapTransform * vec3f( ${l}( vertexData,material.map ), 1 );
			albedo *= ${s}( uvPrime.xy,material.map, 0 );

		}

		if ( material.alphaMap != -1 ) {

			let uvPrime = material.alphaMapTransform * vec3f( ${l}( vertexData,material.alphaMap ), 1 );
			albedo.a *= ${s}( uvPrime.xy,material.alphaMap, 0 ).g;

		}

		var roughness = material.roughness;
		if ( material.roughnessMap != -1 ) {

			let uvPrime = material.roughnessMapTransform * vec3f( ${l}( vertexData,material.roughnessMap ), 1 );
			let texColor = ${s}( uvPrime.xy,material.roughnessMap, 0 );
			roughness *= texColor.g;

		}

		var metalness = material.metalness;
		if ( material.metalnessMap != -1 ) {

			let uvPrime = material.metalnessMapTransform * vec3f( ${l}( vertexData,material.metalnessMap ), 1 );
			let texColor = ${s}( uvPrime.xy,material.metalnessMap, 0 );
			metalness *= texColor.b;

		}

		var emission = material.emissiveIntensity * material.emissive;
		if ( material.emissiveMap != -1 ) {

			let uvPrime = material.emissiveMapTransform * vec3f( ${l}( vertexData,material.emissiveMap ), 1 );
			let texColor = ${s}( uvPrime.xy,material.emissiveMap, 0 );
			emission *= texColor.rgb;

		}

		${O("TRANSMISSION")`
			surf.transmission = material.transmission;
			if ( material.transmissionMap != -1 ) {

				let uvPrime = material.transmissionMapTransform * vec3f( ${l}( vertexData,material.transmissionMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.transmissionMap, 0 );
				surf.transmission *= texColor.r;

			}

			surf.thinWall = material.thinWall == 1;
			surf.dispersion = material.dispersion;
		`}

		${O("CLEARCOAT")`
			surf.clearcoat = material.clearcoat;
			if ( material.clearcoatMap != -1 ) {

				let uvPrime = material.clearcoatMapTransform * vec3f( ${l}( vertexData,material.clearcoatMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.clearcoatMap, 0 );
				surf.clearcoat *= texColor.r;

			}

			surf.clearcoatRoughness = material.clearcoatRoughness;
			if ( material.clearcoatRoughnessMap != -1 ) {

				let uvPrime = material.clearcoatRoughnessMapTransform * vec3f( ${l}( vertexData,material.clearcoatRoughnessMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.clearcoatRoughnessMap, 0 );
				surf.clearcoatRoughness *= texColor.g;

			}

			var clearcoatNormal = baseNormal;
			if ( material.clearcoatNormalMap != -1 ) {

				// some provided tangents can be malformed (0, 0, 0) causing the normal to be degenerate
				// resulting in NaNs and slow path tracing.
				if ( length( vertexData.tangent.xyz ) > 0.0 && vertexData.tangent.w != 0.0 ) {

					// TODO: consider re-orthonormalizing against the normal here since attribute
					// interpolation could result in drift.
					let tangent = normalize( vertexData.tangent.xyz );
					let bitangent = normalize( cross( baseNormal, tangent ) * vertexData.tangent.w );
					let vTBN = mat3x3f( tangent, bitangent, baseNormal );

					let uvPrime = material.clearcoatNormalMapTransform * vec3( ${l}( vertexData,material.clearcoatNormalMap ), 1.0 );
					var texNormal = ${s}( uvPrime.xy,material.clearcoatNormalMap, 0 ).xyz;
					texNormal = texNormal * 2.0 - 1.0;
					texNormal = texNormal * vec3f( material.clearcoatNormalScale, 1.0 );
					clearcoatNormal = normalize( vTBN * texNormal );

				}

			}

			surf.clearcoatNormal = clearcoatNormal * side;
		`}

		${O("SHEEN")`
			surf.sheen = material.sheen;
			surf.sheenColor = material.sheenColor;
			if ( material.sheenColorMap != -1 ) {

				let uvPrime = material.sheenColorMapTransform * vec3f( ${l}( vertexData,material.sheenColorMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.sheenColorMap, 0 );
				surf.sheenColor *= texColor.rgb;

			}

			surf.sheenRoughness = material.sheenRoughness;
			if ( material.sheenRoughnessMap != -1 ) {

				let uvPrime = material.sheenRoughnessMapTransform * vec3f( ${l}( vertexData,material.sheenRoughnessMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.sheenRoughnessMap, 0 );
				surf.sheenRoughness *= texColor.a;

			}
		`}

		// without iridescence these stay zero, so the film mix in the specular lobe drops out
		${O("IRIDESCENCE")`
			surf.iridescence = material.iridescence;
			if ( material.iridescenceMap != -1 ) {

				let uvPrime = material.iridescenceMapTransform * vec3f( ${l}( vertexData,material.iridescenceMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.iridescenceMap, 0 );
				surf.iridescence *= texColor.r;

			}

			surf.iridescenceIor = material.iridescenceIor;
			surf.iridescenceThickness = material.iridescenceThicknessMaximum;
			if ( material.iridescenceThicknessMap != -1 ) {

				let uvPrime = material.iridescenceThicknessMapTransform * vec3f( ${l}( vertexData,material.iridescenceThicknessMap ), 1 );
				let texColor = ${s}( uvPrime.xy,material.iridescenceThicknessMap, 0 );

				surf.iridescenceThickness = mix(
					material.iridescenceThicknessMinimum,
					material.iridescenceThicknessMaximum,
					texColor.g,
				);

			}
		`}

		var specularColor = material.specularColor;
		if ( material.specularColorMap != -1 ) {

			let uvPrime = material.specularColorMapTransform * vec3f( ${l}( vertexData,material.specularColorMap ), 1 );
			let texColor = ${s}( uvPrime.xy,material.specularColorMap, 0 );
			specularColor *= texColor.rgb;

		}

		var specularIntensity = material.specularIntensity;
		if ( material.specularIntensityMap != -1 ) {

			let uvPrime = material.specularIntensityMapTransform * vec3f( ${l}( vertexData,material.specularIntensityMap ), 1 );
			let texColor = ${s}( uvPrime.xy,material.specularIntensityMap, 0 );
			specularIntensity *= texColor.a;

		}

		// without anisotropy the strength stays zero and the frame follows the normal
		${O("ANISOTROPY")`
			// extract the anisotropy magnitude vector in tangent space
			surf.anisotropyVector = material.anisotropy * vec2f( cos( material.anisotropyRotation ), sin( material.anisotropyRotation ) );
			if ( material.anisotropyMap != -1 ) {

				let uvPrime = material.anisotropyMapTransform * vec3f( ${l}( vertexData,material.anisotropyMap ), 1.0 );
				let aniTex = ${s}( uvPrime.xy,material.anisotropyMap, 0 );

				// map rg encode the direction ([-1,1]), b the strength; rotate + scale by the material anisotropy.
				let mapDir = aniTex.rg * 2.0 - vec2f( 1.0 );
				let mapStr = aniTex.b;
				let mapLen = length( mapDir );
				if ( mapLen > EPSILON ) {

					surf.anisotropyVector = mat2x2f(
						surf.anisotropyVector.x, surf.anisotropyVector.y,
						- surf.anisotropyVector.y, surf.anisotropyVector.x
					) * mapStr * mapDir / mapLen;

				}

			}
		`}

		surf.volumeParticle = false;
		surf.faceNormal = faceNormal;
		surf.normal = normal;

		surf.metalness = metalness;
		surf.diffuseRoughness = material.diffuseRoughness;
		surf.color = albedo.rgb;
		surf.emission = emission;
		surf.opacity = albedo.a;
		surf.roughness = roughness;

		surf.ior = material.ior;

		surf.specularColor = specularColor;
		surf.specularIntensity = specularIntensity;

		// node material graphs replace the surface values. A point a graph discards passes through
		// TODO: build three.js' "setupDiffuseColor" in the graphs now that they can discard, so its color cascade applies
		var discarded = false;
		${O("MATERIAL_GRAPHS")`
			${Hm}( hit, vertexData, view, &surf, &discarded );
		`}

		surf.normal = ${ld}( surf.normal, faceNormal, view );
		surf.normal = ${ad}( surf.normal, faceNormal, view );

		var surfaceBasis = ${_r}( surf.normal );
		${O("ANISOTROPY")`
			// adjust the surface basis to be oriented along the anisotropic vector, after the graphs that may replace it.
			// The strength is saturated as in three.js
			let anisotropyLength = length( surf.anisotropyVector );
			surf.anisotropy = saturate( anisotropyLength );
			if ( anisotropyLength > 0.0 && length( vertexData.tangent.xyz ) > 0.0 && vertexData.tangent.w != 0.0 ) {

				let anisotropyDir = surf.anisotropyVector / anisotropyLength;

				// re-orthonormalize the tangent against the shading normal so the frame stays orthonormal -
				// normal map adjustments will cause the normal and tangent to become non-orthonormal.
				let tangent = normalize( vertexData.tangent.xyz - surf.normal * dot( surf.normal, vertexData.tangent.xyz ) );
				let bitangent = cross( surf.normal, tangent ) * vertexData.tangent.w;

				surfaceBasis = mat3x3f(
					tangent * anisotropyDir.x + bitangent * anisotropyDir.y,
					bitangent * anisotropyDir.x - tangent * anisotropyDir.y,
					surf.normal
				);

			}
		`}

		// discarded and alpha tested surfaces below the cutoff are passed, like in "getHitOpacity"
		surf.color *= tint.rgb;
		let opacity = surf.opacity * tint.a;
		let alphaTested = discarded || opacity < material.alphaTest || opacity <= 0.0;
		surf.opacity = select( select( 1.0, opacity, material.transparent != 0 ), 0.0, alphaTested );
		surf.matte = material.matte != 0;

		let minRoughness = max( MIN_ROUGHNESS, blurRoughness );
		surf.roughness = clamp( surf.roughness, minRoughness, 1.0 );
		${O("SHEEN")`
			surf.sheenRoughness = clamp( surf.sheenRoughness, minRoughness, 1.0 );
		`}

		// frontFace is used to determine transmissive properties and PDF. If no transmission is used
		// then we can just always assume this is a front face.
		surf.frontFace = side == 1.0 || surf.transmission == 0.0;
		if ( surf.thinWall || surf.frontFace ) {

			surf.eta = 1.0 / surf.ior;

		} else {

			surf.eta = surf.ior;

		}
		surf.f0 = ${qe}( surf.eta );

		// get the normal frames
		surf.normalBasis = surfaceBasis;
		surf.normalInvBasis = ${rl}( surf.normalBasis );

		// the clearcoat's normal checks, roughness clamp and frame, after the graphs as for the base surface
		${O("CLEARCOAT")`
			surf.clearcoatNormal = ${ld}( surf.clearcoatNormal, faceNormal, view );
			surf.clearcoatNormal = ${ad}( surf.clearcoatNormal, faceNormal, view );
			surf.clearcoatRoughness = clamp( surf.clearcoatRoughness, minRoughness, 1.0 );
			surf.clearcoatBasis = ${_r}( surf.clearcoatNormal );
			surf.clearcoatInvBasis = ${rl}( surf.clearcoatBasis );
		`}

		return surf;
	}

`,_b=C(`

	fn diffuseBrdf( NdotV: f32, NdotL: f32, VdotH: f32, surf: SurfaceRecord ) -> vec3f {

		// https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf
		// See equation (4)

		let fl = schlickFresnel( NdotL, 0.0 );
		let fv = schlickFresnel( NdotV, 0.0 );

		let alpha = surf.roughness * surf.roughness;
		let bias = mix( 0.0, 0.5, alpha ) - 1;
		let energyFactor = mix( 1.0, 1.0 / 1.51, alpha );

		let rr = 2.0 * alpha * VdotH * VdotH;
		let retro = rr * ( fl + fv + fl * fv * ( rr + 2.0 * bias ) );
		let fresnel = ( 1.0 + bias * fl ) * ( 1.0f + bias * fv );

		// TODO: subsurface approx?

		return energyFactor * ( surf.color / PI ) * ( retro + fresnel );

	}

`,[X,wt,Je]),Rb=C(`

	fn lambertBrdf( NdotV: f32, NdotL: f32, VdotH: f32, surf: SurfaceRecord ) -> vec3f {

		return surf.color / PI;

	}

`,[X,Je]),pl=C(`

	fn specularBrdf( V: vec3f, L: vec3f, H: vec3f, alpha: vec2f ) -> vec3f {

		let alphaT = alpha.x;
		let alphaB = alpha.y;

		let Vis = ggxSmithVisibility( V, L, alpha );
		let D = ggxDistribution( H, alpha );

		return vec3f( D * Vis );

	}

`,[od,us]),yi=C(`

	fn isMatchedIor( eta: f32 ) -> bool {

		return abs( eta - 1.0 ) < EPSILON;

	}

`,[X]),gl=C(`

	fn specularBtdf( V: vec3f, L: vec3f, H: vec3f, alpha: vec2f, eta: f32 ) -> vec3f {

		let NdotV = V.z;
		let NdotL = L.z;
		let HdotV = dot( V, H );
		let HdotL = dot( L, H );

		// Heaviside function for G term
		if ( NdotV * HdotV < 0.0 || NdotL * HdotL < 0.0 || HdotV * HdotL > 0.0 ) {

			return vec3f( 0.0 );

		}

		let G1_i = ggxShadowMaskG1( V, alpha );
		let G1_o = ggxShadowMaskG1( L, alpha );

		// separable G2 product, no height correlation
		let denom = eta * HdotV + HdotL;
		let Vis = G1_i * G1_o * abs( HdotV ) * abs( HdotL ) /
			( abs( NdotV ) * abs( NdotL ) * denom * denom );

		let F = dielectricFresnel( abs( HdotV ), eta );

		let D = ggxDistribution( H, alpha );

		return vec3f( ( 1 - F ) * D * Vis );

	}

`,[Un,us,Rr]),qn=C(`

	fn thinWallTransmissionRoughness( alpha: f32, eta: f32 ) -> f32 {

		let t = 3.4 * ( eta - 1.0 ) * ( eta - 0.5 ) * ( eta - 0.5 ) / ( eta * eta * eta );
		return saturate( alpha * sqrt( max( t, 0.0 ) ) );

	}

`),Kn=380,Qn=780,ud=`
	const WAVELENGTH_FIT_A = 21.71348444564851;
	const WAVELENGTH_FIT_X0 = 0.5554867905834258;
	const WAVELENGTH_FIT_Y0 = 0.021659159132699574;
	const WAVELENGTH_FIT_N = 0.9707633294863183;
`,Xn=C(`

	fn sampleDispersionWavelength( rand: f32 ) -> f32 {

		${ud}
		let r = WAVELENGTH_FIT_N * rand + WAVELENGTH_FIT_Y0;
		let micrometers = - log( 1.0 / r - 1.0 ) / WAVELENGTH_FIT_A + WAVELENGTH_FIT_X0;
		return clamp( 1000.0 * micrometers, ${Kn}.0, ${Qn}.0 );

	}

`),zm=C(`

	fn dispersionWavelengthPdf( wavelength: f32 ) -> f32 {

		${ud}
		let cdf = 1.0 / ( 1.0 + exp( - WAVELENGTH_FIT_A * ( wavelength / 1000.0 - WAVELENGTH_FIT_X0 ) ) );
		let range = ( ${Qn}.0 - ${Kn}.0 ) / 1000.0;
		return WAVELENGTH_FIT_A * cdf * ( 1.0 - cdf ) * range / WAVELENGTH_FIT_N;

	}

`),Vm=C(`

	fn dispersionIor( ior: f32, dispersion: f32, wavelength: f32 ) -> f32 {

		let nd = max( ior, 1.0 );
		let scale = ( nd - 1.0 ) * max( dispersion, 0.0 ) / 20.0;
		let lambda = clamp( wavelength, ${Kn}.0, ${Qn}.0 );
		return max( nd + scale * ( 523655.0 / ( lambda * lambda ) - 1.5168 ), 1.0 );

	}

`),Wt=U("shadingModel.storage.materials"),Gn=L("bvhData.fns.sampleTrianglePoint"),ds=L("shadingModel.fns.sampleTexel"),hs=L("bvhData.fns.getUvFromChannel"),Um=L("bvhData.fns.getColor"),fd=p`

	fn getHitOpacity( materialIndex: u32, objectAlpha: f32, indices: vec3u, attributesOffset: u32, barycoord: vec3f, side: f32 ) -> f32 {

		let material = &${Wt}[ materialIndex ];
		if ( side != 0.0 && material.side != 0.0 && side != material.side ) {

			return 0.0;

		}

		if ( material.transparent == 0 && material.alphaTest <= 0.0 ) {

			return 1.0;

		}

		let vertex = ${Gn}( barycoord, indices, attributesOffset );
		var opacity = material.opacity * objectAlpha;
		if ( material.vertexColors == 1 ) {

			opacity *= ${Um}( vertex ).a;

		}

		if ( material.map != - 1 ) {

			let uv = ${hs}( vertex, material.map );
			// TODO: the transform is read by index to work around a WebKit bug, which fails to compile a
			// matrix read through a storage pointer times a vector. Use "material" once it's fixed.
			let uvPrime = ${Wt}[ materialIndex ].mapTransform * vec3f( uv, 1 );
			opacity *= ${ds}( uvPrime.xy, material.map, 0 ).a;

		}

		if ( material.alphaMap != - 1 ) {

			let uv = ${hs}( vertex, material.alphaMap );
			let uvPrime = ${Wt}[ materialIndex ].alphaMapTransform * vec3f( uv, 1 );
			opacity *= ${ds}( uvPrime.xy, material.alphaMap, 0 ).g;

		}

		// alpha tested surfaces below the cutoff and fully transparent ones are passed, and opaque alpha tested
		// surfaces are fully opaque
		if ( opacity < material.alphaTest || opacity <= 0.0 ) {

			return 0.0;

		}

		return select( 1.0, opacity, material.transparent != 0 );

	}

`,dd=p`

	fn getHitTransmission( materialIndex: u32, indices: vec3u, attributesOffset: u32, barycoord: vec3f ) -> f32 {

		let material = &${Wt}[ materialIndex ];
		if ( material.transmission == 0.0 ) {

			return 0.0;

		}

		let vertex = ${Gn}( barycoord, indices, attributesOffset );
		var transmission = material.transmission;
		if ( material.transmissionMap != - 1 ) {

			// the transform is read by index, as in "getHitOpacity"
			let uv = ${hs}( vertex, material.transmissionMap );
			let uvPrime = ${Wt}[ materialIndex ].transmissionMapTransform * vec3f( uv, 1 );
			transmission *= ${ds}( uvPrime.xy, material.transmissionMap, 0 ).r;

		}

		var metalness = material.metalness;
		if ( material.metalnessMap != - 1 ) {

			let uv = ${hs}( vertex, material.metalnessMap );
			let uvPrime = ${Wt}[ materialIndex ].metalnessMapTransform * vec3f( uv, 1 );
			metalness *= ${ds}( uvPrime.xy, material.metalnessMap, 0 ).b;

		}

		return transmission * ( 1.0 - metalness );

	}

`,fs=U("bvhData.storage.objects"),Wm=L("shadingModel.fns.getSurfaceRecord"),Gm=L("shadingModel.materialGraphs.hasEmissionFn"),hd=p`

	fn getHitEmission( objectIndex: u32, indices: vec3u, barycoord: vec3f, side: f32, faceNormal: vec3f, view: vec3f ) -> vec3f {

		let materialIndex = ${fs}[ objectIndex ].materialIndex;
		let attributesOffset = ${fs}[ objectIndex ].attributesOffset;
		let material = &${Wt}[ materialIndex ];
		if ( material.side != 0.0 && side != material.side ) {

			return vec3f( 0.0 );

		}

		// an emission graph runs with the rest of the material, at the point as a hit
		// TODO: only evaluate the graph fields the emission uses rather than the full surface record
		${O("MATERIAL_GRAPHS")`
			if ( ${Gm}( material.graphIndex ) ) {

				var hit: ${me};
				hit.barycoord = barycoord;
				hit.objectIndex = i32( objectIndex );
				hit.normal = faceNormal;
				hit.side = side;
				hit.indices = indices;

				var vertexData = ${Gn}( barycoord, indices, attributesOffset );
				let matrixWorld = ${fs}[ objectIndex ].matrixWorld;
				vertexData.normal = normalize( transpose( ${fs}[ objectIndex ].inverseMatrixWorld ) * vec4f( vertexData.normal.xyz, 0.0 ) );
				vertexData.tangent = vec4f( ( matrixWorld * vec4f( vertexData.tangent.xyz, 0.0 ) ).xyz, vertexData.tangent.w );
				vertexData.position = ( matrixWorld * vec4f( vertexData.position, 1.0 ) ).xyz;

				let objectColor = ${fs}[ objectIndex ].color;
				return ${Wm}( ${Wt}[ materialIndex ], objectColor, vertexData, hit, view, 0.0 ).emission;

			}
		`}

		var emission = material.emissiveIntensity * material.emissive;
		if ( material.emissiveMap != - 1 ) {

			let vertex = ${Gn}( barycoord, indices, attributesOffset );
			let uv = ${hs}( vertex, material.emissiveMap );
			let uvPrime = ${Wt}[ materialIndex ].emissiveMapTransform * vec3f( uv, 1.0 );
			emission *= ${ds}( uvPrime.xy, material.emissiveMap, 0.0 ).rgb;

		}

		return emission;

	}

`,md=p`

	fn applyDispersion( surf: ptr<function, SurfaceRecord>, wavelength: f32 ) -> bool {

		if ( surf.dispersion <= 0.0 || surf.ior <= 1.0 || surf.transmission <= 0.0 || surf.thinWall ) {

			return false;

		}

		surf.ior = ${Vm}( surf.ior, surf.dispersion, wavelength );
		surf.eta = select( surf.ior, 1.0 / surf.ior, surf.thinWall || surf.frontFace );
		surf.f0 = ${qe}( surf.eta );
		return true;

	}

`,jm=[[.362,442,.0624,.0374],[1.056,599.8,.0264,.0323],[-.065,501.1,.049,.0382]],qm=[[.821,568.8,.0213,.0247],[.286,530.9,.0613,.0322]],Km=[[1.217,437,.0845,.0278],[.681,459,.0385,.0725]],pd=Cs(Br.spaces[Ol].fromXYZ),Qm=[2.2719377,3.4647771,3.6605261],Xm=C(`

	fn cieLobe( lambda: f32, center: f32, widthBelow: f32, widthAbove: f32 ) -> f32 {

		let t = ( lambda - center ) * select( widthAbove, widthBelow, lambda < center );
		return exp( - 0.5 * t * t );

	}

`),ml=o=>o.map(([e,t,r,i])=>`${e} * cieLobe( lambda, ${t}, ${r}, ${i} )`).join(" + "),Yn=p`

	${[Xm]}
	fn dispersionColorWeight( wavelength: f32 ) -> vec3f {

		let lambda = clamp( wavelength, ${Kn}.0, ${Qn}.0 );
		let xyz = vec3f(
			${ml(jm)},
			${ml(qm)},
			${ml(Km)},
		);

		let linearRgb = max( ${pd} * xyz, vec3f( 0.0 ) );
		return linearRgb * vec3f( ${Qm.join(", ")} ) / ${zm}( lambda );

	}

`,gd=C(`

	fn fresnelMix( VdotH: f32, f0Color: vec3f, ior: f32, eta: f32, weight: f32, base: vec3f, layer: vec3f ) -> vec3f {

		var f0 = iorToF0( ior ) * f0Color;
		f0 = min( f0, vec3f( 1.0 ) );

		// reflect all light on total internal reflection, matching the WebGL evaluateFresnel function
		var fr = vec3f( 1.0 );
		if ( ! totalInternalReflection( abs( VdotH ), eta ) ) {

			fr = schlickFresnelVec( abs( VdotH ), f0, vec3f( 1.0 ) );

		}

		let maxFr = max( max( fr.r, fr.g ), fr.b );

		return ( 1.0 - weight * maxFr ) * base + weight * fr * layer;

	}

`,[ci,qe,$n]),Ym=p`

	fn evalSensitivity( OPD: f32, shift: vec3f ) -> vec3f {

		let phase = 2.0 * ${Math.PI} * OPD * 1.0e-9;
		const val = vec3(5.4856e-13, 4.4201e-13, 5.2481e-13);
		const pos = vec3(1.6810e+06, 1.7953e+06, 2.2084e+06);
		const _var = vec3(4.3278e+09, 9.3046e+09, 6.6121e+09);

		var xyz = val * sqrt(2.0 * ${Math.PI} * _var) * cos(pos * phase + shift) * exp(-phase * phase * _var);
		xyz.x += 9.7470e-14 * sqrt(2.0 * ${Math.PI} * 4.5282e+09) * cos(2.2399e+06 * phase + shift.x) * exp(-4.5282e+09 * phase * phase);
		xyz /= 1.0685e-7;

		let rgb = ${pd} * xyz;
		return rgb;

	}

`,xl=C(`

	fn iridescentFresnel(
		cosTheta1: f32, baseF0: vec3f, iridescenceIor: f32,
		outsideIor: f32, iridescenceThickness: f32,
	) -> vec3f {

		let sinTheta2Sq = pow( outsideIor / iridescenceIor, 2.0 ) * ( 1.0 - pow( cosTheta1, 2.0 ) );
		let cosTheta2Sq = 1.0 - sinTheta2Sq;

		// Handle total internal reflection
		if ( cosTheta2Sq < 0.0 ) {

			return vec3( 1.0 );

		}

		let cosTheta2 = sqrt( cosTheta2Sq );

		// First interface: air -> iridescent thin film
		let R0 = iorToF0General( iridescenceIor, outsideIor );
		let R12 = schlickFresnel( cosTheta1, R0 );
		let R21 = R12;
		let T121 = 1.0 - R12;
		let phi12 = select( 0.0, PI, iridescenceIor < outsideIor );
		let phi21 = PI - phi12;

		// Second interface: iridescent thin film -> base material
		let baseIor = fresnel0ToIor( clamp( baseF0, vec3( 0.0 ), vec3( 0.9999 ) ) ); // guard against 1.0
		let R1 = iorToF0GeneralVec( baseIor, vec3( iridescenceIor ) );
		var R23 = schlickFresnelVec( cosTheta2, R1, vec3( 1.0 ) );

		// Handle total internal reflection at the film -> base interface
		// NOTE: Added separately from the original implementation. Is this correct?
		R23 = select( R23, vec3( 1.0 ), totalInternalReflectionVec( cosTheta2, vec3( iridescenceIor ) / baseIor ) );
		let phi23 = select( vec3( 0.0 ), vec3( PI ), baseIor < vec3( iridescenceIor ) );

		// Phase shift
		let OPD = 2.0 * iridescenceIor * iridescenceThickness * cosTheta2;
		let phi = vec3( phi21 ) + phi23;

		// Analytical integration
		// Compound terms
		let R123 = clamp( R12 * R23, vec3( 1e-5 ), vec3( 0.9999 ) );
		let r123 = sqrt( R123 );
		let Rs = T121 * T121 * R23 / ( vec3( 1.0 ) - R123 );

		// Reflectance term for m = 0 (DC term amplitude)
		let C0 = R12 + Rs;
		var I = C0;

		// Reflectance term for m > 0 (pairs of diracs)
		var Cm = Rs - T121;
		for (var m = 1; m <= 2; m += 1) {

			Cm *= r123;
			let Sm = 2.0 * evalSensitivity( f32( m ) * OPD, f32( m ) * phi );
			I += Cm * Sm;

		}

		return max( I, vec3(0.0) );

	}

`,[Lf,Of,wt,kf,Ym,Hf]),xd=(o=xl)=>p`

	fn transmissionFresnel( cosTheta: f32, surf: ${Je} ) -> ${za} {

		var result: ${za};
		let cosine = saturate( abs( cosTheta ) );
		let matchedIor = ${yi}( surf.eta );
		let airIncident = surf.thinWall || surf.frontFace;
		let dielectricFresnel = ${Rr}( cosine, surf.eta );

		// Keep matched media transparent unless a real thin-film layer is present. This avoids
		// introducing the non-physical Schlick F90 reflection produced by KHR_materials_specular
		// when the substrate itself has no IOR boundary.
		var reflectance = vec3f( 0.0 );
		if ( ! matchedIor ) {

			let specularF0 = min( surf.f0 * surf.specularColor, vec3f( 1.0 ) );
			let dielectricReflectance = select(
				vec3f( dielectricFresnel ),
				${ci}( cosine, specularF0, vec3f( 1.0 ) ),
				airIncident,
			);
			reflectance = surf.specularIntensity * dielectricReflectance;

		}

		reflectance = clamp( reflectance, vec3f( 0.0 ), vec3f( 1.0 ) );
		var transmittance = vec3f( 1.0 ) - reflectance;

		${O("IRIDESCENCE")`
			if ( surf.iridescence > 0.0 ) {

				// The media on either side of the film are air outside and the volume interior as
				// the base. Swap them on interior hits so film-interface TIR remains possible.
				let outsideIor = select( surf.ior, 1.0, airIncident );
				let filmBaseIor = select( 1.0, surf.ior, airIncident );
				let filmReflectance = clamp( ${o}(
					cosine,
					vec3f( ${qe}( filmBaseIor ) ),
					surf.iridescenceIor,
					outsideIor,
					surf.iridescenceThickness,
				), vec3f( 0.0 ), vec3f( 1.0 ) );

				reflectance = mix( reflectance, filmReflectance, surf.iridescence );
				transmittance = mix( transmittance, vec3f( 1.0 ) - filmReflectance, surf.iridescence );

			}
		`}

		result.reflectance = reflectance;
		result.transmittance = transmittance;

		// Include the base-color tint in the transmission energy, as Cycles does when it
		// computes the glass reflection probability from its two tinted coefficients.
		let reflectEnergy = dot( reflectance, vec3f( 1.0 / 3.0 ) );
		let transmissionTint = select( sqrt( surf.color ), surf.color, surf.thinWall );
		let transmitEnergy = dot( transmittance * transmissionTint, vec3f( 1.0 / 3.0 ) );
		let totalEnergy = reflectEnergy + transmitEnergy;
		result.reflectProbability = select( 0.0, reflectEnergy / max( totalEnergy, EPSILON ), totalEnergy > EPSILON );

		return result;

	}

`,yd=C(`

	fn conductorFresnel( VdotH: f32, f0: vec3f, specular: vec3f ) -> vec3f {

		return specular * schlickFresnelVec( abs( VdotH ), f0, vec3f( 1 ) );

	}

`,[ci]),vd=C(`

	fn fresnelCoat( VdotNc: f32, ior: f32, base: vec3f, layer: vec3f, weight: f32 ) -> vec3f {

		let f0 = iorToF0( ior );
		let F = schlickFresnel( abs( VdotNc ), f0 );

		return mix( base, layer, weight * F );

	}

`,[qe,wt]),bd=o=>p`

	fn albedo(
		eta: f32,
		includeFresnel: bool,
		includeRefraction: bool,
		globalId: vec3u,
		layer: u32,
	) -> void {

		// The matched-IOR limit is a unit-energy delta transmission event, so it cannot
		// be integrated with the rough BTDF below.
		if ( includeRefraction && ${yi}( eta ) ) {

			textureStore( ${o}, vec3( globalId.xy, layer ), vec4( 1.0 ) );
			return;

		}

		// sample the brdf directions in a grid pattern
		const GRID_SIZE = 64u;

		// TODO: this sampling means that energy at 0.0 & 1.0 roughness (and 0 and 90deg cos) are never
		// written to the texture due to the half texel inset, resulting in small, though possibly noticeable,
		// error in common cases.
		let dimensions = textureDimensions( ${o} ).xy;
		let uv = ( vec2f( globalId.xy ) + vec2f( 0.5 ) ) / vec2f( dimensions );

		let cosThetaO = uv.x;
		let roughness = uv.y;
		let alpha = roughness * roughness;

		let wo = vec3( sqrt( 1 - cosThetaO * cosThetaO ), 0 , cosThetaO );

		let f0 = ${qe}( eta );

		var result = 0.0;
		for ( var x = 0u; x < GRID_SIZE; x++ ) {

			for ( var y = 0u; y < GRID_SIZE; y++ ) {

				// calculate the half vector to sample
				let gridPoint = vec2f( vec2u( x, y ) ) + vec2f( 0.5 );
				let sampleUv = gridPoint / f32( GRID_SIZE );
				let wh = ${Dr}( wo, vec2( alpha ), sampleUv );

				var f = 1.0;
				if ( includeFresnel ) {

					// use the exact dielectric fresnel so the table agrees with the fresnel used
					// for lobe sampling
					f = ${Rr}( dot( wo, wh ), eta );

				}

				// air-incident reflection is evaluated with schlick in bsdfEval - only the
				// volume-incident ( TIR ) glass reflection uses the exact fresnel
				var reflectionF = f;
				if ( eta < 1.0 ) {

					reflectionF = ${wt}( dot( wo, wh ), f0 );

				}

				// reflection lobe - samples landing below the surface are lost
				let wi = - reflect( wo, wh );
				let reflectionPdf = ${Fr}( wo, wh, vec2f( alpha ) );
				if ( wi.z > 0.0 && reflectionPdf != 0.0 ) {

					let specular = ${pl}( wo, wi, wh, vec2f( alpha ) );
					result += reflectionF * specular.x * wi.z / reflectionPdf;

				}

				// refraction lobe - the btdf carries its own ( 1 - F ) fresnel weight, and
				// samples landing back above the surface are lost
				if ( includeRefraction ) {

					let wiRefract = refract( - wo, wh, eta );
					if ( wiRefract.z < 0.0 ) {

						let transmission = ${gl}( wo, wiRefract, wh, vec2f( alpha ), eta );
						let pdf = ${Wn}( wo, wiRefract, wh, vec2f( alpha ), eta );
						if ( pdf != 0.0 ) {

							result += transmission.x * abs( wiRefract.z ) / pdf;

						}

					}

				}

			}

		}

		result /= f32( GRID_SIZE * GRID_SIZE );

		textureStore( ${o}, vec3( globalId.xy, layer ), vec4( result ) );

	}

`;var Sd=xn;var Zn=0,vi=1,Jn=2,bi=2147483648,fr=1073741824,Ke=1073741823;var eo=class extends W{constructor(){let e={envInfo:{value:null},lightsInfo:{value:null},outputTarget:Te(ut()).toReadWrite(),sampleCountTarget:Te(et()).toReadWrite(),offset:R(new K),tileSize:R(new K),globalSeed:R(0,"uint"),maxBounces:R(5,"uint"),maxTransparentBounces:R(5,"uint"),maxSubsurfaceBounces:R(256,"uint"),maxFogBounces:R(0,"uint"),cameraInVolume:R(1,"uint"),misEnabled:R(1,"uint"),maxSamples:R(0,"uint"),filterGlossy:R(1),backgroundInfo:{value:null},transmissiveBackground:R(vi),accumulateAux:R(0,"uint"),auxTarget:Te(Ht()).toReadWrite(),textures:ne(new xe),textureSampler:Yt(new xe),globalId:q},t=U("bvhData.fns.raycastFirstHit.outputType"),r=L("bvhData.fns.raycastFirstHit"),i=L("bvhData.fns.raycastShadow"),s=L("bvhData.fns.sampleTrianglePoint"),n=L("shadingModel.fns.getSurfaceRecord"),l=L("bvhData.fns.getCameraRay"),a=L("shadingModel.fns.bsdfSample"),u=L("shadingModel.fns.bsdfEvalPdf"),c=L("shadingModel.fns.getMaterialMedium"),f=L("shadingModel.fns.applyDispersion"),d=L("shadingModel.fns.isAuxSurface"),h=L("shadingModel.fns.isMatte"),g=U("shadingModel.storage.materials"),v=U("bvhData.storage.objects"),x=Me("envInfo.value.getTotalSum",e),T=Me("envInfo.value.intensityNode",e),m=Me("envInfo.value.sampleColor",e),b=Me("envInfo.value.getDirPdf",e),y=Me("backgroundInfo.value.sampleColor",e),S=ye("lightsInfo.value.getDirectLight",e),I=ye("lightsInfo.value.getLightHits",e),w=ye("lightsInfo.value.getEnvironmentPdf",e),D=ye("lightsInfo.value.getEmissiveHitWeight",e),F=ye("lightsInfo.value.sampleLight",e),_=p`
			fn getLightContribution(
				lightRec: ${Ie}, evalColor: vec3f, evalPdf: f32, hitPoint: vec3f, hitNormal: vec3f, stack: ${Ae},
				throughput: vec3f, bounce: u32, maxBounces: u32,
			) -> vec3f {

				if ( evalPdf <= 0.0 ) {

					return vec3f( 0.0 );

				}

				// the shadow ray toward the light
				var shadowRay: ${k};
				${Cn}( hitPoint, hitNormal, lightRec.direction, lightRec.dist, &shadowRay );
				let mediumDepth = ${kn}( stack, shadowRay.maxDist );

				// opaque occlusion, and the light let through by the partially transparent surfaces and the volumes passed
				var shadowHit: ${t};
				let occluded = ${i}( shadowRay, &shadowHit );
				let transmittance = ${Hn}( mediumDepth + shadowHit.fogDepth, shadowHit.occlusion );
				if ( occluded ) {

					return vec3f( 0.0 );

				}

				return ${S}(
					lightRec.pdf, lightRec.emission, lightRec.lightType, evalColor, evalPdf,
					transmittance, shadowHit.skippedOcclusion, throughput, bounce + 1u, maxBounces,
				);

			}
		`,M=p`

			fn compute(

				// indices and target
				globalId: vec3u,

				// tiles
				offset: vec2u,
				tileSize: vec2u,

				// settings
				globalSeed: u32,
				maxBounces: u32,
				maxTransparentBounces: u32,
				maxSubsurfaceBounces: u32,
				maxFogBounces: u32,
				cameraInVolume: u32,
				misEnabled: u32,
				maxSamples: u32,
				filterGlossy: f32,

				transmissiveBackground: u32,
				accumulateAux: u32,

			) -> void {

				// make sure we don't bleed over the edge of our tile
				if ( globalId.x >= tileSize.x || globalId.y >= tileSize.y ) {

					return;

				}

				// to screen coordinates
				let indexUV = offset + globalId.xy;
				let targetDimensions = textureDimensions( ${e.outputTarget} );
				if ( indexUV.x >= targetDimensions.x || indexUV.y >= targetDimensions.y ) {

					return;

				}

				// skip the pixel once it has hit the sample limit
				let sampleCount = textureLoad( ${e.sampleCountTarget}, indexUV ).r & ${Ke}u;
				if ( maxSamples != 0u && sampleCount >= maxSamples ) {

					return;

				}

				// the sample count indexes the pixel's sequence, as in the wavefront, and the global seed gives each render its own
				${_e}( globalSeed, indexUV.xy, sampleCount, 0 );

				// scene ray
				var ray: ${k};
				if ( ! ${l}( indexUV, ${pe}( ${yn} ), vec2f( targetDimensions ), &ray ) ) {

					// a declined pixel never takes a sample, so with a cap it counts as finished
					if ( maxSamples != 0u ) {

						textureStore( ${e.sampleCountTarget}, indexUV, vec4( maxSamples ) );

					}

					return;

				}

				ray.direction = normalize( ray.direction );

				// CameraRayKernel
				// path state
				var resultColor = vec4f( 0, 0, 0, 1 );
				var throughputColor = vec3f( 1.0 );
				var scatterPdf = 1.0;
				var minPdf = 1.0;
				var isFullyTransmissive = true;

				// alpha pass throughs move the traversal start, "rayStart" along the ray, and keep the origin for MIS
				var alphaDepth = 0u;
				var rayStart = 0.0;
				var maxDist = ray.maxDist;
				var traceOrigin = ray.origin;

				// negative until the first dispersive hit applies its weight
				${O("TRANSMISSION")`
					var dispersionWavelength = - ${Xn}( ${ft}( ${wn} ) );
				`}

				// scatter events in subsurface walks and fog, counted apart from bounces
				var subsurfaceBounces = 0u;
				var fogBounces = 0u;

				// set after a subsurface scatter, where no light is sampled
				var mediumScattered = false;

				// CameraMediumKernel
				// the medium the camera ray starts in
				var cameraStack = ${cs}();
				if ( cameraInVolume != 0u ) {

					cameraStack = ${Ln}( ray.origin );

				}

				var medium = ${_t}( cameraStack );

				// added last, a camera miss overwrites the pixel with the background
				var lightHitColor = vec3f( 0.0 );
				var cameraHitLight = false;

				// the denoiser's albedo and normal, from the first scatter, or the last mirror or transmission hit
				var auxFound = false;
				var auxAlbedo = vec3f( 0.0 );
				var auxNormal = vec3f( 0.0 );

				for ( var bounce = 0u; bounce < maxBounces; bounce ++ ) {

					// TraceRayKernel
					// trace the queued segment, in fog up to a sampled scatter distance as "queueRay" does
					var traceRay = Ray( traceOrigin, ray.direction, 0.0 );
					// the records declared in this loop are initialized explicitly: Chrome on Linux keeps a struct's values from the
					// previous iteration instead of zeroing it, and a stale hit would cull every surface farther than it
					var hitResult = ${t}();
					var didHitSurface = false;
					var scatterDist = 0.0;
					if ( medium.subsurface == 0u ) {

						${O("FOG")`
							scatterDist = ${xi}( medium, throughputColor, ${pe}( ${cr} ) );
						`}
						traceRay.maxDist = select( maxDist, select( scatterDist, min( maxDist, scatterDist ), maxDist > 0.0 ), scatterDist > 0.0 );
						didHitSurface = ${r}( traceRay, &hitResult );

					}

					// SubsurfaceKernel
					// walk a path inside a subsurface medium, scatter by scatter, until it reaches a surface or ends
					if ( medium.subsurface != 0u ) {

						var isWalkTerminated = false;
						loop {

							var stepWeight = vec3f( 0.0 );
							let walkStep = ${Vn}(
								medium, throughputColor, maxSubsurfaceBounces,
								&traceRay, &hitResult, &stepWeight, &subsurfaceBounces,
							);
							throughputColor *= stepWeight;

							if ( walkStep == ${as}u ) {

								didHitSurface = hitResult.didHit;
								break;

							} else if ( walkStep == ${gi}u ) {

								isWalkTerminated = true;
								break;

							}

							mediumScattered = true;
							isFullyTransmissive = false;
							${li}();

						}

						if ( isWalkTerminated ) {

							break;

						}

						// the walk ends with a segment from its last scatter
						ray.origin = traceRay.origin;
						ray.direction = traceRay.direction;
						rayStart = 0.0;
						traceOrigin = ray.origin;

					}

					// LogicKernel
					let surfaceDist = select( ${tt}, hitResult.dist, didHitSurface );

					// the segment's medium weight. In fog it scatters at its sampled distance unless a surface is nearer
					throughputColor *= ${zn}( medium, throughputColor, scatterDist, surfaceDist );
					var segmentDist = surfaceDist;
					var didHit = didHitSurface;
					${O("FOG")`
						let isFogScatter = scatterDist > 0.0 && scatterDist < surfaceDist;
						segmentDist = select( surfaceDist, scatterDist, isFogScatter );
						didHit = didHitSurface || isFogScatter;
					`}

					// MIS against the light sampling at the previous vertex. None for camera segments or subsurface scatters
					let isMISWeighted = misEnabled != 0u && bounce > 0u && ! mediumScattered;

					// area lights crossed along the segment
					let segmentLightHits = ${I}( ray.origin, ray.direction, rayStart, rayStart + segmentDist, throughputColor, scatterPdf, isMISWeighted, bounce );
					lightHitColor += segmentLightHits.rgb;
					cameraHitLight = cameraHitLight || ( bounce == 0u && segmentLightHits.a > 0.0 );

					// next event estimation. The vertex below evaluates the bsdf or phase function toward the light. A fog
					// scatter has no surface, its position is measured along the ray from the origin
					var position = traceOrigin + ray.direction * segmentDist;
					${O("FOG")`
						if ( isFogScatter ) {

							position = ray.origin + ray.direction * ( rayStart + scatterDist );

						}
					`}

					// the MIS weight of the hit's emission against sampling it as a light from the previous vertex
					var emissionWeight = 1.0;
					if ( isMISWeighted && didHitSurface ) {

						emissionWeight = ${D}( ray.origin, position, hitResult.normal, hitResult.objectIndex, hitResult.indices.w, scatterPdf );

					}

					var lightRec = ${Ie}();
					if ( didHit ) {

						if ( misEnabled != 0u ) {

							lightRec = ${F}( position, ${_n}( ${Sn} ) );

						}

					} else {

						// escaped: the environment, or the background for camera segments and fully transmissive paths
						if ( bounce > 0u && ! isFullyTransmissive ) {

							var misWeight = 1.0;
							if ( isMISWeighted ) {

								// weighted against the light sampling choosing the environment
								let envPdf = ${w}( ray.origin, ray.direction );
								misWeight = select( 1.0, ${It}( scatterPdf, envPdf ), envPdf > 0.0 );

							}

							let environment = ${m}( ray.direction ).rgb * throughputColor * misWeight;
							let environmentLight = ${Re}( environment, bounce );
							resultColor += vec4f( environmentLight, 0.0 );

						} else {

							// the background, blended by the transmissive background mode
							let rng = ${pe}( ${vn} );
							let bg = ${y}( ray.direction, rng );
							if ( bounce == 0u ) {

								// camera ray
								let background = ${Re}( bg.a * bg.rgb, bounce );
								resultColor = vec4f( background, bg.a );

							} else {

								// seen through transmissive surfaces
								let env = ${m}( ray.direction );
								let avg = saturate( dot( throughputColor, vec3f( 1.0 / 3.0 ) ) );
								let transparency = ( 1.0 - bg.a ) * avg;

								var misWeight = 1.0;
								if ( misEnabled != 0u && ${x}() > 0.0 && ${T} > 0.0 ) {

									let envPdf = ${b}( ray.direction );
									misWeight = ${It}( scatterPdf, envPdf );

								}

								if ( transmissiveBackground == ${Zn}u ) {

									// display the env map through transmissive surfaces
									let background = ${Re}( env.rgb * throughputColor * misWeight, bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0,
									);

								} else if ( transmissiveBackground == ${Jn}u ) {

									// fade the background by the throughput color average
									let background = ${Re}( bg.a * bg.rgb * throughputColor * misWeight, bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0 - transparency,
									);

								} else {

									// fade the background by the throughput color average, mixing in env lighting
									var light = mix( env.rgb, bg.rgb, bg.a ) * misWeight;
									let background = ${Re}( light * throughputColor, bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0 - transparency,
									);

								}

							}

						}

						break;

					}

					// MaterialKernel
					// the vertex: its light evaluation, next direction, and where the bounce and shadow rays start. The shadow
					// ray leaves the hit point, offset off the surface along its normal, which stays zero in fog
					var scatterRec = ${he}();
					var lightEvalColor = vec3f( 0.0 );
					var lightEvalPdf = 0.0;
					var bounceOrigin = position;
					var shadowHitPoint = position;
					var shadowHitNormal = vec3f( 0.0 );
					var shadowStack = medium.stack;
					var keepsScatterPdf = false;
					var emission = vec3f( 0.0 );
					var isTerminated = false;

					// the hit as staged by the wavefront. A fog scatter has no surface
					var hit = ${me}();
					hit.bounce = bounce;

					// without fog the surface branch below is a plain block
					${O("FOG")`
						if ( isFogScatter ) {

							// a fog scatter. The phase function is its own pdf. Out of fog bounces the path ends here
							lightEvalPdf = ${hi}( dot( ray.direction, lightRec.direction ), medium.anisotropy );
							lightEvalColor = vec3f( lightEvalPdf );
							scatterRec.direction = ${di}( ray.direction, medium.anisotropy, ${pe}( ${ai} ) );
							scatterRec.pdf = ${hi}( dot( ray.direction, scatterRec.direction ), medium.anisotropy );
							scatterRec.color = vec3f( scatterRec.pdf );
							isTerminated = fogBounces >= maxFogBounces;
							isFullyTransmissive = false;
							fogBounces ++;

						} else
					`} {

						hit.barycoord = hitResult.barycoord;
						hit.objectIndex = i32( hitResult.objectIndex );
						hit.normal = hitResult.normal;
						hit.side = hitResult.side;
						hit.indices = hitResult.indices.xyz;
						hit.dist = hitResult.dist;

						// whole structs, not pointer aliases, which Safari fails to compile
						let objectInfo = ${v}[ hit.objectIndex ];
						let materialInfo = ${g}[ objectInfo.materialIndex ];

						var vertexData = ${s}( hit.barycoord, hit.indices, objectInfo.attributesOffset );
						vertexData.normal = normalize( transpose( objectInfo.inverseMatrixWorld ) * vec4f( vertexData.normal.xyz, 0.0 ) );
						vertexData.tangent = vec4f( ( objectInfo.matrixWorld * vec4f( vertexData.tangent.xyz, 0.0 ) ).xyz, vertexData.tangent.w );
						vertexData.position = ( objectInfo.matrixWorld * vec4f( vertexData.position, 1.0 ) ).xyz;

						let view = - ray.direction;

						// blur glossy surfaces after low pdf bounces, Cycles' filter glossy
						let blurRoughness = sqrt( clamp( 1.0 - filterGlossy * minPdf, 0.0, 1.0 ) ) * 0.5;

						var surface = ${n}( materialInfo, objectInfo.color, vertexData, hit, view, blurRoughness );
						let materialMedium = ${c}( objectInfo.materialIndex );

						// a matte surface hit by the camera renders transparent. Lights passed stay, added after the loop
						let isMatte = ${h}( surface ) && hit.bounce == 0u;
						if ( isMatte ) {

							resultColor = vec4f( 0.0 );
							break;

						}

						// pass through partially transparent surfaces by chance, and fog boundaries always, advancing the
						// alpha depth but not the bounce
						let passesThrough = ${O("FOG")`materialMedium.fogVolume ||`} ${ft}( ${In} ) > surface.opacity;
						if ( passesThrough ) {

							// out of transparent bounces
							if ( alphaDepth >= maxTransparentBounces ) {

								break;

							}

							${O("FOG")`
								if ( materialMedium.fogVolume ) {

									var stack = medium.stack;
									if ( hit.side > 0.0 ) {

										${ur}( &stack, objectInfo.materialIndex );

									} else {

										${$r}( &stack, objectInfo.materialIndex );

									}

									medium = ${_t}( stack );

								}
							`}

							// restart the traversal past the surface. The ray keeps its origin
							traceOrigin = ${Vt}( vertexData.position.xyz, ray.direction, hit.normal );
							maxDist = max( maxDist - hit.dist, 0.0 );
							rayStart += hit.dist;
							alphaDepth ++;
							${li}();
							bounce --;
							continue;

						}

						// dispersion, with the hero wavelength's weight applied at the first dispersive hit
						${O("TRANSMISSION")`
							let wavelength = abs( dispersionWavelength );
							if ( ${f}( &surface, wavelength ) && dispersionWavelength < 0.0 ) {

								dispersionWavelength = wavelength;
								throughputColor *= ${Yn}( wavelength );

							}
						`}

						// emission, gathered below
						emission = surface.emission * emissionWeight;

						// the previous vertex's light sample already passed a surface hidden from shadow rays, so this one
						// skips lights behind it. Camera rays have no previous light sample
						let isShadowHidden = isMISWeighted && objectInfo.visibleToShadowRays == 0u;
						if ( isShadowHidden && dot( lightRec.direction, hit.normal ) < 0.0 ) {

							lightRec.pdf = 0.0;

						}

						// evaluate the bsdf toward the light. The pdf is 0 without NEE
						if ( lightRec.pdf > 0.0 ) {

							let evalRec = ${u}( hit, surface, view, lightRec.direction );
							lightEvalColor = evalRec.color;
							lightEvalPdf = evalRec.pdf;
							shadowHitPoint = vertexData.position.xyz;
							shadowHitNormal = hit.normal;
							shadowStack = ${On}(
								medium.stack, objectInfo.materialIndex, hit.side, ! materialMedium.volume,
								ray.direction, lightRec.direction, hit.normal,
							);

						}

						// sample the next bounce direction
						scatterRec = ${a}( hit, surface, view );

						// the denoiser's albedo and normal, from the first scatter
						if ( ! auxFound ) {

							auxFound = ${d}( surface, scatterRec );
							auxAlbedo = saturate( throughputColor * surface.color );
							auxNormal = surface.normal;

						}

						isTerminated = all( scatterRec.color == vec3f( 0.0 ) ) || ${ui}( scatterRec );
						isFullyTransmissive = isFullyTransmissive && scatterRec.isTransmissive;

						// transmitting through a surface hidden from shadow rays keeps the previous vertex's pdf for MIS, like
						// an alpha pass through
						keepsScatterPdf = isShadowHidden && scatterRec.isTransmissive;

						// track the smallest pdf seen along the path for the glossy filter
						minPdf = min( minPdf, scatterRec.pdf );

						// refracting through a volume's surface enters or exits it
						if ( scatterRec.isTransmissive && materialMedium.volume ) {

							var stack = medium.stack;
							if ( hit.side > 0.0 ) {

								${ur}( &stack, objectInfo.materialIndex );

							} else {

								${$r}( &stack, objectInfo.materialIndex );

							}

							// a subsurface volume isn't on the stack, refracting into one starts a walk through it
							medium = ${_t}( stack );
							if ( hit.side > 0.0 && ${ls}( objectInfo.materialIndex ) ) {

								medium = ${Bn}( objectInfo.materialIndex );
								medium.stack = stack;

							}

						}

						bounceOrigin = ${Vt}( vertexData.position.xyz, scatterRec.direction, hit.normal );

					}

					// finished paths skip the bounce but still gather the vertex's light below
					let newBounce = hit.bounce + 1u;
					isTerminated = isTerminated || newBounce >= maxBounces;

					// Russian roulette from the second vertex on, as in Cycles' path_state_continuation_probability
					if ( ! isTerminated && hit.bounce >= 1u ) {

						let rrThroughput = throughputColor * scatterRec.color / scatterRec.pdf;
						let rrProb = saturate( sqrt( max( max( rrThroughput.r, rrThroughput.g ), rrThroughput.b ) ) );
						isTerminated = rrProb <= 0.0 || ${ft}( ${Tn} ) > rrProb;
						if ( ! isTerminated ) {

							// fold the survival boost into the scatter color
							scatterRec.color /= rrProb;

						}

					}

					// LogicKernel, resolving the vertex on its next pass
					// the vertex's light sample and emission, with the pre-scatter throughput, clamped at the segment's depth
					if ( lightRec.pdf > 0.0 ) {

						let directLight = ${_}( lightRec, lightEvalColor, lightEvalPdf, shadowHitPoint, shadowHitNormal, shadowStack, throughputColor, bounce, maxBounces );
						resultColor += vec4f( directLight, 0.0 );

					}

					resultColor += vec4f( ${Re}( throughputColor * emission, bounce ), 0.0 );

					if ( isTerminated ) {

						break;

					}

					// apply the scatter across the next segment
					throughputColor *= scatterRec.color / scatterRec.pdf;
					scatterPdf = select( scatterRec.pdf, scatterPdf, keepsScatterPdf );
					mediumScattered = false;
					if ( all( throughputColor == vec3f( 0.0 ) ) ) {

						break;

					}

					// MaterialKernel
					// the next segment starts at the bounce origin
					ray.origin = bounceOrigin;
					ray.direction = scatterRec.direction;
					rayStart = 0.0;
					maxDist = 0.0;
					traceOrigin = ray.origin;

					${li}();

				}

				// visible lights are opaque against a transparent background
				resultColor += vec4f( lightHitColor, 0.0 );
				if ( cameraHitLight ) {

					resultColor.a = 1.0;

				}

				let nextSampleCount = sampleCount + 1;
				// store the color rows top down to match a rasterized render target
				let colorIndex = vec2u( indexUV.x, targetDimensions.y - 1u - indexUV.y );

				// the color is updated in place
				let prevColor = ${oi}( ${e.outputTarget}, colorIndex );
				let blendedColor = ${Dn}( prevColor, resultColor, 1.0 / f32( nextSampleCount ) );
				textureStore( ${e.sampleCountTarget}, indexUV, vec4( ${fr}u | nextSampleCount ) );
				${os}( ${e.outputTarget}, colorIndex, blendedColor );

				// the auxiliary images are blended the same way, in the same row order
				if ( accumulateAux != 0u ) {

					var auxPacked: vec3u;
					for ( var layer = 0u; layer < ${ke}u; layer ++ ) {

						auxPacked[ layer ] = textureLoad( ${e.auxTarget}, colorIndex, layer ).r;

					}

					auxPacked = ${hn}( auxPacked, auxAlbedo, auxNormal, 1.0 / f32( nextSampleCount ) );
					for ( var layer = 0u; layer < ${ke}u; layer ++ ) {

						textureStore( ${e.auxTarget}, colorIndex, layer, vec4u( auxPacked[ layer ] ) );

					}

				}

			}`;super(M(e)),this.defineUniformAccessors(e)}};var Si=class extends W{constructor(){let e={globalId:q,outputTarget:Te(new xt(1,1)).toWriteOnly()},t=()=>e.outputTarget.value.isArrayTexture?"globalId.xy, globalId.z":"globalId.xy",r=p`
			fn compute( globalId: vec3u ) -> void {

				textureStore( ${e.outputTarget}, ${t}, vec4( 0, 0, 0, 0 ) );

			}
		`;super(r(e)),this.defineUniformAccessors({target:e.outputTarget})}};var Td=0,wd=1,Id=2,_d=3,Rd=4,$d=5,yl=6,Dd=4294967296,Fd=new G({minSamples:{type:"uint",atomic:!0},maxSamples:{type:"uint",atomic:!0},totalLo:{type:"uint",atomic:!0},totalHi:{type:"uint",atomic:!0},pixelCount:{type:"uint",atomic:!0},finishedCount:{type:"uint",atomic:!0}},"SampleCounters"),to=class extends W{constructor(){let e={counters:E(new N(1,1),Fd)},t=p`
			fn compute() -> void {

				atomicStore( &${e.counters}[ 0 ].minSamples, 0xFFFFFFFFu );
				atomicStore( &${e.counters}[ 0 ].maxSamples, 0u );
				atomicStore( &${e.counters}[ 0 ].totalLo, 0u );
				atomicStore( &${e.counters}[ 0 ].totalHi, 0u );
				atomicStore( &${e.counters}[ 0 ].pixelCount, 0u );
				atomicStore( &${e.counters}[ 0 ].finishedCount, 0u );

			}
		`;super(t(e)),this.defineUniformAccessors(e)}},ro=class extends W{constructor(){let e={globalId:q,maxSamples:R(0,"uint"),counters:E(new N(1,1),Fd),sampleCountTarget:Te(new xt(1,1)).toReadOnly()},t=p`
			fn compute( globalId: vec3u, maxSamples: u32 ) -> void {

				let targetDimensions = textureDimensions( ${e.sampleCountTarget} );
				if ( globalId.x >= targetDimensions.x || globalId.y >= targetDimensions.y ) {

					return;

				}

				// pixels without a camera ray aren't part of the image, so skip rather than count zero
				let combinedField = textureLoad( ${e.sampleCountTarget}, globalId.xy ).r;
				if ( ( combinedField & ${fr}u ) == 0u ) {

					return;

				}

				let samples = combinedField & ${Ke}u;

				atomicMin( &${e.counters}[ 0 ].minSamples, samples );
				atomicMax( &${e.counters}[ 0 ].maxSamples, samples );
				atomicAdd( &${e.counters}[ 0 ].pixelCount, 1u );

				if ( maxSamples != 0u && samples >= maxSamples ) {

					atomicAdd( &${e.counters}[ 0 ].finishedCount, 1u );

				}

				// the sum overflowed if it came out smaller than the value already there, so carry
				// the wrap into "totalHi"
				let previousTotal = atomicAdd( &${e.counters}[ 0 ].totalLo, samples );
				if ( previousTotal + samples < previousTotal ) {

					atomicAdd( &${e.counters}[ 0 ].totalHi, 1u );

				}

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var Zm=0,Md=1,Ti=class{constructor(e){this.renderer=e,this.maxBounces=15,this.frameBudget=25e4,this.maxTransparentBounces=15,this.maxSubsurfaceBounces=256,this.maxFogBounces=0,this.lowResMode=!1,this.stableNoise=!0,this.cameraInVolume=!0,this.clampDirect=R(0),this.clampIndirect=R(10),this.maxSamples=0,this.compiling=!1,this.timing={count:0,frameTime:0,frameBudget:0,frameWork:0},this._renderTask=null,this._compileState=new WeakMap,this._timestampUIDs=null,this._timingFrame=!1,this.gpuTimer=void 0?new(void 0)(e):null,this.outputTarget=ut("Output"),this.sampleCountTarget=et("Sample Count"),this.sampleCountClearKernel=new Si().setWorkgroupSize(8,8,1),this.outputTargetClearKernel=new Si().setWorkgroupSize(8,8,1),this.auxTargetClearKernel=new Si().setWorkgroupSize(8,8,1),this.auxTarget=null,this._auxPlaceholder=Ht(),this.sampleCountersStorage=new N(new Uint32Array(yl),yl),this.sampleCountersStorage.name="Sample Counters",this.primeSampleCountersKernel=new to().setWorkgroupSize(1,1,1),this.tallySampleCountsKernel=new ro().setWorkgroupSize(8,8,1),this._samplesPromise=null}setAccumulateAux(e){if(!!this.auxTarget!==e){if(this.auxTarget?.dispose(),this.auxTarget=null,e){let{width:t,height:r}=this.outputTarget;this.auxTarget=Ht("Auxiliary Images"),this.auxTarget.setSize(t,r,ke)}this.reset()}}setRandom(e){}setBVHData(e){}setTextures(e){}setShadingModel(e){}setCameraUniforms(e){}setFilterGlossy(e){}setClamping(e,t){this.clampDirect.value=e,this.clampIndirect.value=t,this.reset()}setLightsInfo(e){}setBackgroundInfo(e){}compileKernels(e){let{renderer:t,_compileState:r}=this;if(!t.compileComputeAsync||this._renderTask)return;let i=e.map(n=>n.kernel),s=i.filter(n=>!r.has(n));this.compiling&&s.length>0&&(s.forEach(n=>r.set(n,Zm)),t.compileComputeAsync(s).catch(()=>{}).finally(()=>{s.forEach(n=>r.set(n,Md))})),this.compiling=i.some(n=>r.get(n)!==Md)}rebuild(){this._renderTask=null}setSize(e,t){e=Math.ceil(e),t=Math.ceil(t);let{width:r,height:i}=this.outputTarget;return r===e&&i===t?!1:(this.outputTarget.dispose(),this.sampleCountTarget.dispose(),this.outputTarget=this.outputTarget.clone(),this.sampleCountTarget=this.sampleCountTarget.clone(),this.outputTarget.setSize(e,t,this.outputTarget.depth),this.sampleCountTarget.setSize(e,t),this.auxTarget?.setSize(e,t,ke),this.reset(),!0)}getSize(e){let{width:t,height:r}=this.outputTarget;return e.x=t,e.y=r,e}getPreviewPixelBudget(){return this.frameBudget}update(){let{renderer:e}=this;if(!e.initialized)return;this._renderTask||(this._renderTask=this.createRenderTask());let{gpuTimer:t}=this,r=this.canMeasureFrameTime()&&!this._timingFrame;this._timestampUIDs=r?[]:null,r&&t&&t.begin();let i=this._renderTask.next().value,s=r&&t?t.end():null;if(r&&this._timestampUIDs.length>0){let n=t?s.then(l=>l?l.delta:null):this._readTimestamps(this._timestampUIDs);this._measureFrameTime(n,i)}this._timestampUIDs=null}canMeasureFrameTime(){let{renderer:e}=this;return this.gpuTimer?e.hasFeature("timestamp-query"):e.backend.trackTimestamp}dispatch(e,t){let{renderer:r}=this;r.compute(e.kernel,t),this._timestampUIDs?.push(r.backend.getTimestampUID(e.kernel))}async _measureFrameTime(e,t){let{timing:r,frameBudget:i}=this;this._timingFrame=!0;let s=await e;this._timingFrame=!1,s!==null&&(r.frameTime=s,r.frameBudget=i,r.frameWork=t,r.count++)}async _readTimestamps(e){let{renderer:t}=this,{backend:r}=t;return await t.resolveTimestampsAsync(kl.COMPUTE),e.every(i=>r.hasTimestampQuery(i))?e.reduce((i,s)=>i+r.getTimestamp(s),0):null}*createRenderTask(){}getSampleCountsAsync(){if(this._samplesPromise===null){let e=this._measureSampleCounts().finally(()=>{this._samplesPromise===e&&(this._samplesPromise=null)});this._samplesPromise=e}return this._samplesPromise}async _measureSampleCounts(){let{renderer:e,sampleCountTarget:t,sampleCountersStorage:r,primeSampleCountersKernel:i,tallySampleCountsKernel:s}=this;if(!e.initialized||this.lowResMode)return{min:0,max:0,avg:0,finished:0,unfinishedPixels:1/0};i.counters=r,e.compute(i.kernel,[1,1,1]),s.counters=r,s.sampleCountTarget=t,s.maxSamples=this.maxSamples,e.compute(s.kernel,s.getDispatchSize(t.width,t.height));let n=await e.getArrayBufferAsync(r),l=new Uint32Array(n),a=l[Rd];if(a===0)return{min:0,max:0,avg:0,finished:0,unfinishedPixels:1/0};let u=l[_d]*Dd+l[Id],c=l[$d];return{min:l[Td],max:l[wd],avg:u/a,finished:c/a,unfinishedPixels:a-c}}reset(){let{renderer:e,outputTargetClearKernel:t,sampleCountClearKernel:r,outputTarget:i,sampleCountTarget:s}=this;if(!e.initialized)return;let{width:n,height:l,depth:a}=i,u=t.getDispatchSize(n,l);if(t.target=i,e.compute(t.kernel,t.getDispatchSize(n,l,a)),r.target=s,e.compute(r.kernel,u),this.auxTarget){let{auxTargetClearKernel:c}=this;c.target=this.auxTarget,e.compute(c.kernel,c.getDispatchSize(n,l,ke))}this._renderTask=null,this._samplesPromise=null}dispose(){this.outputTarget.dispose(),this.sampleCountTarget.dispose(),this.sampleCountClearKernel.dispose(),this.outputTargetClearKernel.dispose(),this.auxTargetClearKernel.dispose(),this.auxTarget?.dispose(),this._auxPlaceholder.dispose(),this.sampleCountersStorage.dispose(),this.primeSampleCountersKernel.dispose(),this.tallySampleCountsKernel.dispose(),this._renderTask=null}};var dt=new K,io=class extends Ti{constructor(e){super(e),this.kernel=new eo().setWorkgroupSize(8,8,1),this.kernel.context.clampDirect=this.clampDirect,this.kernel.context.clampIndirect=this.clampIndirect}setBVHData(e){this.kernel.context.bvhData=e,this.rebuild()}rebuild(){super.rebuild(),this.kernel.needsUpdate=!0,this.reset()}setRandom(e){this.kernel.context.random=e,this.rebuild()}setShadingModel(e){this.kernel.context.shadingModel=e,this.rebuild()}setCameraUniforms(e){this.kernel.context.camera=e,this.rebuild()}setFilterGlossy(e){this.kernel.filterGlossy=e===0?jn:1/e,this.reset()}setLightsInfo(e){this.kernel.lightsInfo=e,this.kernel.envInfo=e.envInfo,this.rebuild()}setMultipleImportanceSampling(e){this.kernel.misEnabled=e?1:0,this.reset()}setBackgroundInfo(e){this.kernel.backgroundInfo=e,this.rebuild()}setTransmissiveBackground(e){this.kernel.transmissiveBackground=e,this.reset()}compileKernels(){super.compileKernels([this.kernel])}*createRenderTask(){let{kernel:e,maxBounces:t,maxTransparentBounces:r,maxSubsurfaceBounces:i,maxFogBounces:s,cameraInVolume:n,outputTarget:l,sampleCountTarget:a,lowResMode:u}=this,c=new K;e.outputTarget=l,e.sampleCountTarget=a,e.maxBounces=t,e.maxTransparentBounces=r,e.maxSubsurfaceBounces=i,e.maxFogBounces=s,e.cameraInVolume=Number(n),e.globalSeed=this.stableNoise?0:e.globalSeed+1;let f=0,d=0,h=0;for(;;){if(e.maxSamples=this.maxSamples,e.auxTarget=this.auxTarget??this._auxPlaceholder,e.accumulateAux=this.auxTarget?1:0,this.maxSamples!==0&&f>=this.maxSamples){yield h,d=0,h=0;continue}this.getSize(dt);let g=Math.sqrt(this.frameBudget),v=u||dt.x*dt.y<=this.frameBudget;c.x=v?1:Math.ceil(dt.x/g),c.y=v?1:Math.ceil(dt.y/g);let x=e.tileSize;this.getSize(x).divide(c).ceil(),c.x=Math.ceil(dt.x/x.x),c.y=Math.ceil(dt.y/x.y);let T=c.x*c.y,m=e.getDispatchSize(x.x,x.y),b=1;T===1&&!u&&(b=Math.max(1,Math.floor(this.frameBudget/(dt.x*dt.y))));for(let y=0;y<c.x;y++)for(let S=0;S<c.y;S++){e.offset.set(y,S).multiply(x),this.dispatch(e,m);let I=Math.min(x.x,dt.x-e.offset.x),w=Math.min(x.y,dt.y-e.offset.y);h+=I*w,d++,d>=b&&(yield h,d=0,h=0)}f++}}dispose(){super.dispose(),this.kernel.dispose()}};var Cd={throughputColor:"vec3f",sampleIndex:"uint",resultColor:"vec4f",emission:"vec3f",scatterPdf:"float",scatterColor:"vec3f",minPdf:"float",origin:"vec3f",isFullyTransmissive:"uint",direction:"vec3f",pixelIndex:"uint",lightDirection:"vec3f",lightPdf:"float",lightEmission:"vec3f",lightDist:"float",lightEvalColor:"vec3f",lightEvalPdf:"float",rayIntersectionIndex:"int",shadowRayIntersectionIndex:"int",lightType:"int",misPdf:"float",alphaDepth:"uint",rayStart:"float",maxDist:"float",dispersionWavelength:"float",auxAlbedo:"uint",auxNormal:"uint",subsurfaceBounces:"uint",fogBounces:"uint",walkPending:"uint",mediumScattered:"uint",fogScatter:"uint",cameraHitLight:"uint",scatterDist:"float",emissionWeight:"float"},ae=new pi({hit:me.name,...Cd,medium:Pe.name},"RayData",[me,Pe]),Jm=new G(Cd).getLength();ae.getLength=()=>me.getLength()+Jm+Pe.getLength();var He=new G({origin:"vec3f",pixelIndex:"uint",direction:"vec3f",rngIndex:"uint",sampleIndex:"uint",maxDist:"float",_alignment0:"uint",_alignment1:"uint",mediumDepth:"vec3f"},"TraceQueuedRay"),dr=new G({barycoord:"vec3f",objectIndex:"int",position:"vec3f",dist:"float",normal:"vec3f",side:"float",indices:"vec4u"},"TraceResult"),wi=new G({transmittance:"vec3f",objectIndex:"int",skippedOcclusion:"float"},"ShadowTraceResult"),Rt=0,Ii=1,so=2,_i=0,Mr=1,rt=new G({frontCount:{type:"uint",atomic:!0},backCount:{type:"uint",atomic:!0},frontCursor:{type:"uint",atomic:!0},backCursor:{type:"uint",atomic:!0},minSamples:{type:"uint",atomic:!0},maxSamples:{type:"uint",atomic:!0},sampleCountMidpoint:{type:"uint",atomic:!0}},"PixelQueueInfo"),Gt=4294967295;var no=class extends W{constructor(){let e={rayDataStorage:E(new N(1,1),ae),pixelQueue:E(new N(1,1),"uint"),pixelQueueInfo:E(new N(1,1),rt),targetDimensions:R(new K),frameBudget:R(0,"uint"),globalId:q},t=p`
			fn compute( targetDimensions: vec2u, frameBudget: u32, globalId: vec3u ) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let pixelQueue = &${e.pixelQueue};

				if ( globalId.x >= targetDimensions.x || globalId.y >= targetDimensions.y ) {

					return;

				}

				let rayCount = min( frameBudget, arrayLength( rayDataStorage ) );
				let pixelIndex = globalId.x + globalId.y * targetDimensions.x;
				if ( pixelIndex < rayCount ) {

					rayDataStorage[ pixelIndex ].pixelIndex = ${Gt}u;
					rayDataStorage[ pixelIndex ].resultColor = vec4f( 0.0 );
					rayDataStorage[ pixelIndex ].throughputColor = vec3f( 0.0 );
					rayDataStorage[ pixelIndex ].hit.objectIndex = - 1;
					rayDataStorage[ pixelIndex ].alphaDepth = 0u;
					rayDataStorage[ pixelIndex ].rayIntersectionIndex = - 1;
					rayDataStorage[ pixelIndex ].shadowRayIntersectionIndex = - 1;

				}

				let queueIndex = atomicAdd( &${e.pixelQueueInfo}[ 0 ].frontCount, 1u );
				pixelQueue[ queueIndex ] = ( globalId.x << 16 ) | globalId.y;

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var oo=class extends W{constructor(){let e={envInfo:{value:null},backgroundInfo:{value:null},lightsInfo:{value:null},outputTarget:Te(ut()).toReadWrite(),sampleCountTarget:Te(et()).toReadWrite(),auxTarget:Te(Ht()).toReadWrite(),globalSeed:R(0,"uint"),misEnabled:R(1,"uint"),rayCount:R(0,"uint"),maxBounces:R(5,"uint"),transmissiveBackground:R(vi),accumulateAux:R(0,"uint"),lowResMode:R(0,"uint"),rayDataStorage:E(new N(1,1),ae),rayIntersectionsStorage:E(new N(1,1),dr),shadowRayIntersectionsStorage:E(new N(1,1),wi),globalId:q},t=Me("envInfo.value.getTotalSum",e),r=Me("envInfo.value.intensityNode",e),i=Me("envInfo.value.sampleColor",e),s=Me("envInfo.value.getDirPdf",e),n=Me("backgroundInfo.value.sampleColor",e),l=ye("lightsInfo.value.getDirectLight",e),a=ye("lightsInfo.value.getLightHits",e),u=ye("lightsInfo.value.getEnvironmentPdf",e),c=ye("lightsInfo.value.getEmissiveHitWeight",e),f=ye("lightsInfo.value.sampleLight",e),d=p`

			fn compute(
				// settings
				globalSeed: u32,
				misEnabled: u32,
				rayCount: u32,
				maxBounces: u32,
				transmissiveBackground: u32,
				accumulateAux: u32,
				lowResMode: u32,

				globalId: vec3u
			) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let rayIntersectionsStorage = &${e.rayIntersectionsStorage};
				let shadowRayIntersectionsStorage = &${e.shadowRayIntersectionsStorage};

				// bound by "rayCount" rather than the pool length. See MaterialKernel
				let index = globalId.x;
				if ( index >= rayCount ) {

					return;

				}

				// skip slots that have never spawned a ray
				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let input = ${e.rayDataStorage}[ index ];
				if ( input.rayIntersectionIndex < 0 ) {

					return;

				}

				let indexUV = vec2u( input.pixelIndex >> 16, input.pixelIndex & 0xFFFF );
				${_e}( globalSeed, indexUV, input.sampleIndex, input.hit.bounce + input.alphaDepth + input.subsurfaceBounces );

				var resultColor = input.resultColor;
				var throughputColor = input.throughputColor;

				// added last, since a camera ray miss overwrites the pixel with the background
				var lightHitColor = vec3f( 0.0 );
				var cameraHitLight = input.cameraHitLight != 0u;

				// resolve the previous surface's NEE shadow ray (pre-scatter throughput). The index
				// is negative when no shadow ray was enqueued last frame
				if ( input.shadowRayIntersectionIndex >= 0 && input.lightPdf > 0.0 ) {

					let shadowHit = ${e.shadowRayIntersectionsStorage}[ u32( input.shadowRayIntersectionIndex ) ];
					let occluded = shadowHit.objectIndex >= 0;
					if ( ! occluded ) {

						let directLight = ${l}(
							input.lightPdf, input.lightEmission, input.lightType, input.lightEvalColor, input.lightEvalPdf,
							shadowHit.transmittance, shadowHit.skippedOcclusion, throughputColor, input.hit.bounce, maxBounces,
						);
						resultColor += vec4f( directLight, 0.0 );

					}

				}

				// emission gathered at the previous surface (pre-scatter throughput). Found light clamps
				// at the depth of the segment that found it, as in Cycles, so one less than the current
				let emission = ${Re}( throughputColor * input.emission, max( input.hit.bounce, 1u ) - 1u );
				resultColor += vec4f( emission, 0.0 );

				// reconstruct the scatter record staged by MaterialKernel
				var scatterRec: ${he};
				scatterRec.color = input.scatterColor;
				scatterRec.pdf = input.scatterPdf;

				// the bounce limit, russian roulette, and terminating scatter checks all ran in
				// MaterialKernel, which stages a zeroed pdf and skips the bounce trace when they fire
				var isTerminated = all( throughputColor == vec3f( 0.0 ) ) || input.hit.bounce >= maxBounces || ${ui}( scatterRec );

				// apply the scatter across the traced segment, including the weight of a medium walk
				if ( ! isTerminated ) {

					throughputColor *= scatterRec.color / scatterRec.pdf;

				}

				let isWalking = ! isTerminated && input.walkPending != 0u;
				if ( isWalking ) {

					// the walk hasn't reached a surface yet, so there's no hit to stage. Clear what was
					// resolved and let SubsurfaceKernel accumulate the walk's weight
					rayDataStorage[ index ].emission = vec3f( 0.0 );
					rayDataStorage[ index ].lightPdf = 0.0;
					rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
					rayDataStorage[ index ].scatterColor = vec3f( 1.0 );
					rayDataStorage[ index ].scatterPdf = 1.0;

				} else if ( ! isTerminated ) {

					let hitResult = ${e.rayIntersectionsStorage}[ u32( input.rayIntersectionIndex ) ];
					let didHitSurface = hitResult.objectIndex >= 0;
					let surfaceDist = select( ${tt}, hitResult.dist, didHitSurface );

					// the segment's medium weight. In fog it scatters at its sampled distance unless a surface is nearer, a
					// vertex staged like a surface hit
					throughputColor *= ${zn}( input.medium, throughputColor, input.scatterDist, surfaceDist );
					var segmentDist = surfaceDist;
					var didHit = didHitSurface;
					${O("FOG")`
						let isFogScatter = input.scatterDist > 0.0 && input.scatterDist < surfaceDist;
						segmentDist = select( surfaceDist, input.scatterDist, isFogScatter );
						didHit = didHitSurface || isFogScatter;
					`}

					// MIS weights against the light sampling at the vertex this segment left. Camera segments have none,
					// and neither do scatter events in a subsurface walk
					let isMISWeighted = misEnabled != 0u && input.hit.bounce > 0u && input.mediumScattered == 0u;

					// forward hits on area lights along the traced segment, which starts "rayStart" along the ray
					let segmentLightHits = ${a}( input.origin, input.direction, input.rayStart, input.rayStart + segmentDist, throughputColor, input.misPdf, isMISWeighted, input.hit.bounce );
					lightHitColor += segmentLightHits.rgb;
					cameraHitLight = cameraHitLight || ( input.hit.bounce == 0u && segmentLightHits.a > 0.0 );

					if ( didHit ) {

						// stage the hit for MaterialKernel
						rayDataStorage[ index ].hit.barycoord = hitResult.barycoord;
						rayDataStorage[ index ].hit.normal = hitResult.normal;
						rayDataStorage[ index ].hit.side = hitResult.side;
						rayDataStorage[ index ].hit.indices = hitResult.indices.xyz;
						rayDataStorage[ index ].hit.dist = hitResult.dist;
						${O("FOG")`
							rayDataStorage[ index ].fogScatter = select( 0u, 1u, isFogScatter );
						`}

						// a fog scatter has no object, and is staged at "origin". Any non-negative index keeps the slot from
						// being respawned, and MaterialKernel handles the scatter before reading the object
						var position = hitResult.position;
						rayDataStorage[ index ].hit.objectIndex = max( hitResult.objectIndex, 0 );
						${O("FOG")`
							if ( isFogScatter ) {

								position = input.origin + input.direction * ( input.rayStart + input.scatterDist );
								rayDataStorage[ index ].origin = position;

							}
						`}

						// the MIS weight of the hit's emission against sampling it as a light from the previous vertex
						var emissionWeight = 1.0;
						if ( isMISWeighted && didHitSurface ) {

							emissionWeight = ${c}( input.origin, position, hitResult.normal, u32( hitResult.objectIndex ), hitResult.indices.w, input.misPdf );

						}

						rayDataStorage[ index ].emissionWeight = emissionWeight;

						// next event estimation: choose one light or the environment by its estimated
						// contribution. MaterialKernel evaluates the bsdf, or the phase function at a scatter
						// event in fog, and enqueues the shadow ray
						var lightPdf = 0.0;
						if ( misEnabled != 0u ) {

							let lightRec = ${f}( position, ${_n}( ${Sn} ) );
							if ( lightRec.pdf > 0.0 ) {

								lightPdf = lightRec.pdf;
								rayDataStorage[ index ].lightDirection = lightRec.direction;
								rayDataStorage[ index ].lightEmission = lightRec.emission;
								rayDataStorage[ index ].lightDist = lightRec.dist;
								rayDataStorage[ index ].lightType = lightRec.lightType;

							}

						}

						rayDataStorage[ index ].lightPdf = lightPdf;

					} else {

						// the segment escaped the scene: gather the environment for opaque paths, or
						// the background for camera segments and fully transmissive paths
						if ( input.hit.bounce > 0u && input.isFullyTransmissive == 0u ) {

							var misWeight = 1.0;
							if ( isMISWeighted ) {

								// weighted against the light sampling choosing the environment
								let envPdf = ${u}( input.origin, input.direction );
								misWeight = select( 1.0, ${It}( input.misPdf, envPdf ), envPdf > 0.0 );

							}

							let environment = ${i}( input.direction ).rgb * throughputColor * misWeight;
							let environmentLight = ${Re}( environment, input.hit.bounce );
							resultColor += vec4f( environmentLight, 0.0 );

						} else {

							// hit the background
							// support multiple transparent background blending techniques
							let rng = ${pe}( ${vn} );
							let bg = ${n}( input.direction, rng );
							if ( input.hit.bounce == 0u ) {

								// sample the background directly if this is the primary ray
								let background = ${Re}( bg.a * bg.rgb, input.hit.bounce );
								resultColor = vec4f( background, bg.a );

							} else {

								// transmissive ray handling
								let env = ${i}( input.direction );
								let avg = saturate( dot( throughputColor, vec3f( 1.0 / 3.0 ) ) );
								let transparency = ( 1.0 - bg.a ) * avg;

								var misWeight = 1.0;
								if ( misEnabled != 0u && ${t}() > 0.0 && ${r} > 0.0 ) {

									let envPdf = ${s}( input.direction );
									misWeight = ${It}( input.misPdf, envPdf );

								}

								if ( transmissiveBackground == ${Zn}u ) {

									// display the env map through transmissive surfaces
									let background = ${Re}( env.rgb * throughputColor * misWeight, input.hit.bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0,
									);

								} else if ( transmissiveBackground == ${Jn}u ) {

									// fade the background by the throughput color average
									let background = ${Re}( bg.a * bg.rgb * throughputColor * misWeight, input.hit.bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0 - transparency,
									);

								} else {

									// fade the background by the throughput color average, mixing in env lighting
									var light = mix( env.rgb, bg.rgb, bg.a ) * misWeight;
									let background = ${Re}( light * throughputColor, input.hit.bounce );
									resultColor = vec4f(
										resultColor.rgb + background,
										1.0 - transparency,
									);

								}

							}

						}

						isTerminated = true;

					}

				}

				// visible lights are opaque against a transparent background
				resultColor += vec4f( lightHitColor, 0.0 );
				if ( cameraHitLight ) {

					resultColor.a = 1.0;

				}

				// the color rows are stored top down to match a rasterized render target
				let colorIndex = vec2u( indexUV.x, textureDimensions( ${e.outputTarget} ).y - 1u - indexUV.y );
				let storedSamples = textureLoad( ${e.sampleCountTarget}, indexUV ).r & ${Ke}u;

				if ( isTerminated ) {

					// blend the finished sample into the output and free the slot for a new camera ray
					// the color is updated in place
					let sampleCount = storedSamples + 1;
					let prevColor = ${oi}( ${e.outputTarget}, colorIndex );
					let blendedColor = ${Dn}( prevColor, resultColor, 1.0 / f32( sampleCount ) );
					textureStore( ${e.sampleCountTarget}, indexUV, vec4( ${fr}u | sampleCount ) );
					${os}( ${e.outputTarget}, colorIndex, blendedColor );

					// the auxiliary images are blended the same way, in the same row order
					if ( accumulateAux != 0u ) {

						var auxPacked: vec3u;
						for ( var layer = 0u; layer < ${ke}u; layer ++ ) {

							auxPacked[ layer ] = textureLoad( ${e.auxTarget}, colorIndex, layer ).r;

						}

						let albedo = unpack4x8unorm( input.auxAlbedo ).rgb;
						let normal = unpack4x8snorm( input.auxNormal ).xyz;
						auxPacked = ${hn}( auxPacked, albedo, normal, 1.0 / f32( sampleCount ) );
						for ( var layer = 0u; layer < ${ke}u; layer ++ ) {

							textureStore( ${e.auxTarget}, colorIndex, layer, vec4u( auxPacked[ layer ] ) );

						}

					}

					rayDataStorage[ index ].hit.objectIndex = - 1;
					rayDataStorage[ index ].pixelIndex = ${Gt}u;

				} else {

					// the low res preview shows the path so far, which the first sample overwrites
					if ( lowResMode != 0u && storedSamples == 0u ) {

						${os}( ${e.outputTarget}, colorIndex, resultColor );

					}

					rayDataStorage[ index ].resultColor = resultColor;
					rayDataStorage[ index ].throughputColor = throughputColor;
					rayDataStorage[ index ].cameraHitLight = select( 0u, 1u, cameraHitLight );

				}

			}
		`;super(d(e)),this.defineUniformAccessors(e)}};var ao=class extends W{constructor(){let e={globalSeed:R(0,"uint"),rayCount:R(0,"uint"),filterGlossy:R(1),maxTransparentBounces:R(5,"uint"),maxBounces:R(5,"uint"),maxFogBounces:R(0,"uint"),rayDataStorage:E(new N(1,1),ae),rayQueue:E(new N(1,1),He),shadowRayQueue:E(new N(1,1),He),queueCounters:E(new N(1,1),"uint").toAtomic(),materialSortIndices:E(new N(1,1),"uint").toReadOnly(),globalId:q},t=L("bvhData.fns.sampleTrianglePoint"),r=L("shadingModel.fns.getSurfaceRecord"),i=L("shadingModel.fns.bsdfSample"),s=L("shadingModel.fns.bsdfEvalPdf"),n=L("shadingModel.fns.getMaterialMedium"),l=L("shadingModel.fns.applyDispersion"),a=L("shadingModel.fns.isAuxSurface"),u=L("shadingModel.fns.isMatte"),c=U("shadingModel.storage.materials"),f=U("bvhData.storage.objects"),d=p`
			fn queueShadowRay( input: ${ae}, hitPoint: vec3f, hitNormal: vec3f, stack: ${Ae} ) -> i32 {

				var shadowRay: ${k};
				${Cn}( hitPoint, hitNormal, input.lightDirection, input.lightDist, &shadowRay );

				var queuedRay: ${He};
				queuedRay.origin = shadowRay.origin;
				queuedRay.direction = shadowRay.direction;
				queuedRay.maxDist = shadowRay.maxDist;
				queuedRay.pixelIndex = input.pixelIndex;
				queuedRay.rngIndex = input.hit.bounce + input.alphaDepth + input.subsurfaceBounces;
				queuedRay.sampleIndex = input.sampleIndex;
				queuedRay.mediumDepth = ${kn}( stack, queuedRay.maxDist );

				let shadowIndex = atomicAdd( &${e.queueCounters}[ ${Ii}u ], 1u );
				${e.shadowRayQueue}[ shadowIndex ] = queuedRay;
				return i32( shadowIndex );

			}
		`,h=p`
			fn queueRay(
				index: u32, input: ${ae}, origin: vec3f, direction: vec3f, rngIndex: u32, maxDist: f32,
				medium: ${Pe}, throughput: vec3f,
			) -> void {

				let indexUV = vec2u( input.pixelIndex >> 16, input.pixelIndex & 0xFFFF );
				${_e}( ${e.globalSeed}, indexUV, input.sampleIndex, rngIndex );
				var scatterDist = 0.0;
				${O("FOG")`
					scatterDist = ${xi}( medium, throughput, ${pe}( ${cr} ) );
				`}

				var queuedRay: ${He};
				queuedRay.origin = origin;
				queuedRay.direction = direction;
				queuedRay.pixelIndex = input.pixelIndex;
				queuedRay.rngIndex = rngIndex;
				queuedRay.sampleIndex = input.sampleIndex;
				queuedRay.maxDist = select( maxDist, select( scatterDist, min( maxDist, scatterDist ), maxDist > 0.0 ), scatterDist > 0.0 );

				let rayIndex = atomicAdd( &${e.queueCounters}[ ${Rt}u ], 1u );
				${e.rayQueue}[ rayIndex ] = queuedRay;
				${e.rayDataStorage}[ index ].rayIntersectionIndex = i32( rayIndex );
				${e.rayDataStorage}[ index ].scatterDist = scatterDist;

			}
		`,g=p`

			fn compute(
				globalSeed: u32,
				rayCount: u32,
				filterGlossy: f32,
				maxTransparentBounces: u32,
				maxBounces: u32,
				maxFogBounces: u32,

				globalId: vec3u
			) -> void {

				let rayDataStorage = &${e.rayDataStorage};

				// bound by "rayCount" rather than the pool length. The dispatch rounds up to the
				// workgroup size and those extra slots hold a zeroed pixel index
				var index = globalId.x;
				if ( index >= rayCount ) {

					return;

				}

				${O("MATERIAL_GRAPHS")`
					// read the slots in their sorted order
					index = ${e.materialSortIndices}[ index ];
				`}

				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let input = ${e.rayDataStorage}[ index ];
				if ( input.hit.objectIndex >= 0 && input.walkPending == 0u ) {

					// evaluate the vertex staged by LogicKernel. Paths still walking a medium have none, and
					// CameraRayKernel starts new paths in the free slots
					let indexUV = vec2u( input.pixelIndex >> 16, input.pixelIndex & 0xFFFF );
					${_e}( globalSeed, indexUV, input.sampleIndex, input.hit.bounce + input.alphaDepth + input.subsurfaceBounces );

					// the medium the path is in, which the bsdf sample may enter or exit
					var medium = input.medium;
					var throughputColor = input.throughputColor;

					// The vertex's next direction, its evaluation toward the light LogicKernel selected, and where the
					// bounce and shadow rays start. The shadow ray leaves the hit point, offset off the surface along its
					// normal, which stays zero in fog
					var scatterRec: ${he};
					var lightEvalColor = vec3f( 0.0 );
					var lightEvalPdf = 0.0;
					var bounceOrigin = input.origin;
					var shadowHitPoint = input.origin;
					var shadowHitNormal = vec3f( 0.0 );
					var shadowStack = medium.stack;
					var emission = vec3f( 0.0 );
					var minPdf = input.minPdf;
					var isFullyTransmissive = 0u;
					var keepsScatterPdf = false;
					var fogBounces = input.fogBounces;
					var isTerminated = false;

					// without fog the surface branch below is a plain block
					${O("FOG")`
						if ( input.fogScatter != 0u ) {

							// A scatter event in fog, staged at "origin" by LogicKernel. The phase function is its own pdf, so a
							// sample's weight is one. Out of fog bounces the path ends here, keeping the light sampled at it
							lightEvalPdf = ${hi}( dot( input.direction, input.lightDirection ), medium.anisotropy );
							lightEvalColor = vec3f( lightEvalPdf );
							scatterRec.direction = ${di}( input.direction, medium.anisotropy, ${pe}( ${ai} ) );
							scatterRec.pdf = ${hi}( dot( input.direction, scatterRec.direction ), medium.anisotropy );
							scatterRec.color = vec3f( scatterRec.pdf );
							isTerminated = fogBounces >= maxFogBounces;
							fogBounces ++;

						} else
					`} {

						let objectInfo = ${f}[ u32( input.hit.objectIndex ) ];
						let materialInfo = ${c}[ objectInfo.materialIndex ];

						var vertexData = ${t}( input.hit.barycoord, input.hit.indices, objectInfo.attributesOffset );
						vertexData.normal = normalize( transpose( objectInfo.inverseMatrixWorld ) * vec4f( vertexData.normal.xyz, 0.0 ) );
						vertexData.tangent = vec4f( ( objectInfo.matrixWorld * vec4f( vertexData.tangent.xyz, 0.0 ) ).xyz, vertexData.tangent.w );
						vertexData.position = ( objectInfo.matrixWorld * vec4f( vertexData.position, 1.0 ) ).xyz;

						let view = - input.direction;

						// blur glossy surfaces after low-probability bounces to suppress fireflies,
						// from the Cycles "filter glossy" approach in integrator/surface_shader.h
						let blurRoughness = sqrt( clamp( 1.0 - filterGlossy * input.minPdf, 0.0, 1.0 ) ) * 0.5;

						var surface = ${r}( materialInfo, objectInfo.color, vertexData, input.hit, view, blurRoughness );
						let materialMedium = ${n}( objectInfo.materialIndex );

						// a matte surface hit by the camera ray renders as a fully transparent, behind the lights its
						// segment passed, which stay opaque: at this point the result holds only those light hits
						let isMatte = ${u}( surface ) && input.hit.bounce == 0u;
						if ( isMatte ) {

							rayDataStorage[ index ].resultColor = vec4f( input.resultColor.rgb, select( 0.0, 1.0, input.cameraHitLight != 0u ) );
							rayDataStorage[ index ].throughputColor = vec3f( 0.0 );
							rayDataStorage[ index ].emission = vec3f( 0.0 );
							rayDataStorage[ index ].lightPdf = 0.0;
							rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
							return;

						}

						// Stochastically pass through partially transparent surfaces by re-enqueueing
						// the ray at the hit point, advancing the alpha depth but not the bounce count. A
						// fog volume's boundary is always passed, entering or leaving its volume
						let passesThrough = ${O("FOG")`materialMedium.fogVolume ||`} ${ft}( ${In} ) > surface.opacity;
						if ( passesThrough ) {

							// out of transparent bounces, so stop rather than shading a surface that
							// should be invisible. A zeroed throughput terminates in LogicKernel.
							if ( input.alphaDepth >= maxTransparentBounces ) {

								rayDataStorage[ index ].throughputColor = vec3f( 0.0 );
								rayDataStorage[ index ].emission = vec3f( 0.0 );
								rayDataStorage[ index ].lightPdf = 0.0;
								rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
								return;

							}

							${O("FOG")`
								if ( materialMedium.fogVolume ) {

									var stack = medium.stack;
									if ( input.hit.side > 0.0 ) {

										${ur}( &stack, objectInfo.materialIndex );

									} else {

										${$r}( &stack, objectInfo.materialIndex );

									}

									// a whole struct is written to the buffer, not through the pointer alias, which Safari fails to compile
									medium = ${_t}( stack );
									${e.rayDataStorage}[ index ].medium = medium;

								}
							`}

							let alphaOrigin = ${Vt}( vertexData.position.xyz, input.direction, input.hit.normal );
							if ( medium.subsurface != 0u ) {

								// inside a medium, SubsurfaceKernel walks on past the surface, from the surface. No fog
								// distance is sampled for a walked segment
								rayDataStorage[ index ].walkPending = 1u;
								rayDataStorage[ index ].origin = alphaOrigin;
								rayDataStorage[ index ].rayStart = 0.0;
								rayDataStorage[ index ].scatterDist = 0.0;

							} else {

								// the origin advanced to the hit point, so the remaining budget shrinks by the distance already
								// traced. The ray keeps its origin, and only the queued traversal starts past the surface
								let maxDist = max( input.maxDist - input.hit.dist, 0.0 );
								${h}(
									index, input, alphaOrigin, input.direction, input.hit.bounce + input.alphaDepth + 1u + input.subsurfaceBounces,
									maxDist, medium, throughputColor,
								);
								rayDataStorage[ index ].rayStart = input.rayStart + input.hit.dist;
								rayDataStorage[ index ].maxDist = maxDist;

							}

							// the surface is skipped, so no scatter or emission is staged for LogicKernel.
							// "pdf" is left alone so the previous scatter still weights the forward MIS,
							// and "bsdf" matches it so applying the scatter leaves the throughput as is.
							rayDataStorage[ index ].alphaDepth = input.alphaDepth + 1u;
							rayDataStorage[ index ].emission = vec3f( 0.0 );
							rayDataStorage[ index ].scatterColor = vec3f( input.scatterPdf );
							rayDataStorage[ index ].lightPdf = 0.0;
							rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
							return;

						}

						// apply the hero wavelength to dispersive surfaces, folding the spectral weight
						// into the throughput at the path's first dispersive interaction
						${O("TRANSMISSION")`
							let wavelength = abs( input.dispersionWavelength );
							if ( ${l}( &surface, wavelength ) && input.dispersionWavelength < 0.0 ) {

								rayDataStorage[ index ].dispersionWavelength = wavelength;
								throughputColor *= ${Yn}( wavelength );
								rayDataStorage[ index ].throughputColor = throughputColor;

							}
						`}

						// emission, resolved by LogicKernel
						emission = surface.emission * input.emissionWeight;

						// the previous vertex's light sample already passed a surface hidden from shadow rays, so this one
						// skips lights behind it. Camera rays have no previous light sample
						let isMISWeighted = input.hit.bounce > 0u && input.mediumScattered == 0u;
						let isShadowHidden = isMISWeighted && objectInfo.visibleToShadowRays == 0u;
						let skipsLight = isShadowHidden && dot( input.lightDirection, input.hit.normal ) < 0.0;

						// evaluate the bsdf toward the light LogicKernel selected. The light pdf is 0 if NEE is disabled
						if ( input.lightPdf > 0.0 && ! skipsLight ) {

							let evalRec = ${s}( input.hit, surface, view, input.lightDirection );
							lightEvalColor = evalRec.color;
							lightEvalPdf = evalRec.pdf;
							shadowHitPoint = vertexData.position.xyz;
							shadowHitNormal = input.hit.normal;
							shadowStack = ${On}(
								medium.stack, objectInfo.materialIndex, input.hit.side, ! materialMedium.volume,
								input.direction, input.lightDirection, input.hit.normal,
							);

						}

						// sample the next bounce direction
						scatterRec = ${i}( input.hit, surface, view );

						// The first surface the path scatters off fills the denoiser's auxiliary images. Until one is
						// found the last mirror or transmission hit stands in, for paths that reach the environment.
						// The albedo is tinted by the throughput of the surfaces looked past to reach it. The packed
						// albedo's alpha marks the surface found
						let auxFound = unpack4x8unorm( input.auxAlbedo ).a != 0.0;
						if ( ! auxFound ) {

							let isAuxSurface = ${a}( surface, scatterRec );
							let auxAlbedo = saturate( throughputColor * surface.color );
							rayDataStorage[ index ].auxAlbedo = pack4x8unorm( vec4f( auxAlbedo, select( 0.0, 1.0, isAuxSurface ) ) );
							rayDataStorage[ index ].auxNormal = pack4x8snorm( vec4f( surface.normal, 0.0 ) );

						}

						isTerminated = all( scatterRec.color == vec3f( 0.0 ) ) || ${ui}( scatterRec );
						isFullyTransmissive = input.isFullyTransmissive & select( 0u, 1u, scatterRec.isTransmissive );

						// transmitting through a surface hidden from shadow rays keeps the previous vertex's pdf for MIS, like
						// an alpha pass through
						keepsScatterPdf = isShadowHidden && scatterRec.isTransmissive;

						// track the smallest pdf seen along the path for the glossy filter
						minPdf = min( input.minPdf, scatterRec.pdf );

						// refracting through a volume's surface enters or exits it
						if ( scatterRec.isTransmissive && materialMedium.volume ) {

							var stack = medium.stack;
							if ( input.hit.side > 0.0 ) {

								${ur}( &stack, objectInfo.materialIndex );

							} else {

								${$r}( &stack, objectInfo.materialIndex );

							}

							// a subsurface volume isn't on the stack, refracting into one starts a walk through it
							medium = ${_t}( stack );
							if ( input.hit.side > 0.0 && ${ls}( objectInfo.materialIndex ) ) {

								medium = ${Bn}( objectInfo.materialIndex );
								medium.stack = stack;

							}

							// a whole struct is written to the buffer, not through the pointer alias, which Safari fails to compile
							${e.rayDataStorage}[ index ].medium = medium;

						}

						bounceOrigin = ${Vt}( vertexData.position.xyz, scatterRec.direction, input.hit.normal );

					}

					// decide termination now so finished paths skip the bounce trace entirely - a
					// zeroed pdf reads as a terminating scatter in LogicKernel, which still resolves
					// the vertex's emission and NEE before freeing the slot
					let newBounce = input.hit.bounce + 1u;
					isTerminated = isTerminated || newBounce >= maxBounces;

					// Russian roulette from the second vertex on, as in Cycles' path_state_continuation_probability
					if ( ! isTerminated && input.hit.bounce >= 1u ) {

						let rrThroughput = throughputColor * scatterRec.color / scatterRec.pdf;
						let rrProb = saturate( sqrt( max( max( rrThroughput.r, rrThroughput.g ), rrThroughput.b ) ) );
						isTerminated = rrProb <= 0.0 || ${ft}( ${Tn} ) > rrProb;
						if ( ! isTerminated ) {

							// fold the survival boost into the scatter color so LogicKernel's
							// throughput update applies it without a separate division
							scatterRec.color /= rrProb;

						}

					}

					// Write the ray storage content here since things like the emissive value is read
					// in the logic kernel on the subsequent frame.
					rayDataStorage[ index ].scatterColor = scatterRec.color;
					rayDataStorage[ index ].scatterPdf = select( scatterRec.pdf, 0.0, isTerminated );
					rayDataStorage[ index ].misPdf = select( scatterRec.pdf, input.misPdf, keepsScatterPdf );
					rayDataStorage[ index ].minPdf = minPdf;
					rayDataStorage[ index ].isFullyTransmissive = isFullyTransmissive;
					rayDataStorage[ index ].emission = emission;
					rayDataStorage[ index ].hit.bounce = newBounce;
					rayDataStorage[ index ].fogBounces = fogBounces;
					rayDataStorage[ index ].mediumScattered = 0u;
					rayDataStorage[ index ].fogScatter = 0u;

					// the NEE shadow ray below still resolves the vertex's direct light, so only
					// the bounce segment is skipped for finished paths. Inside a medium, SubsurfaceKernel walks it
					if ( ! isTerminated ) {

						rayDataStorage[ index ].origin = bounceOrigin;
						rayDataStorage[ index ].direction = scatterRec.direction;
						rayDataStorage[ index ].rayStart = 0.0;
						rayDataStorage[ index ].maxDist = 0.0;
						if ( medium.subsurface != 0u ) {

							// no fog distance is sampled for a walked segment
							rayDataStorage[ index ].walkPending = 1u;
							rayDataStorage[ index ].scatterDist = 0.0;

						} else {

							${h}(
								index, input, bounceOrigin, scatterRec.direction, newBounce + input.alphaDepth + input.subsurfaceBounces,
								0.0, medium, throughputColor * scatterRec.color / scatterRec.pdf,
							);

						}

					}

					// enqueue the shadow ray toward the light LogicKernel selected
					if ( input.lightPdf > 0.0 && lightEvalPdf > 0.0 ) {

						rayDataStorage[ index ].lightEvalColor = lightEvalColor;
						rayDataStorage[ index ].lightEvalPdf = lightEvalPdf;
						rayDataStorage[ index ].shadowRayIntersectionIndex = ${d}( input, shadowHitPoint, shadowHitNormal, shadowStack );

					} else {

						rayDataStorage[ index ].lightPdf = 0.0;
						rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;

					}

				}

			}
		`;super(g(e)),this.defineUniformAccessors(e)}};var Ri=class extends W{constructor(e={}){let{pass:t="count"}=e,r={rayCount:R(0,"uint"),keyCount:R(1,"uint"),rayDataStorage:E(new N(1,1),ae).toReadOnly(),materialSortOffsets:E(new N(1,1),"uint").toAtomic(),materialSortIndices:E(new N(1,1),"uint"),globalId:q},i=U("bvhData.storage.objects"),s=U("shadingModel.storage.materials"),n=se`

			var position = 0u;
			for ( var key = 0u; key < keyCount; key ++ ) {

				let count = atomicLoad( &${r.materialSortOffsets}[ key ] );
				atomicStore( &${r.materialSortOffsets}[ key ], position );
				position += count;

			}

		`,l=se`

			let rayDataStorage = &${r.rayDataStorage};
			let index = globalId.x;
			if ( index >= rayCount ) {

				return;

			}

			var key = 0u;
			let objectIndex = rayDataStorage[ index ].hit.objectIndex;
			if ( objectIndex >= 0 && rayDataStorage[ index ].walkPending == 0u && rayDataStorage[ index ].fogScatter == 0u ) {

				let materialIndex = ${i}[ u32( objectIndex ) ].materialIndex;
				key = u32( ${s}[ materialIndex ].graphIndex + 1 );

			}

			${t==="write"?se`

				let position = atomicAdd( &${r.materialSortOffsets}[ key ], 1u );
				${r.materialSortIndices}[ position ] = index;

			`:se`

				atomicAdd( &${r.materialSortOffsets}[ key ], 1u );

			`}

		`,a=p`

			fn compute( rayCount: u32, keyCount: u32, globalId: vec3u ) -> void {

				${t==="offsets"?n:l}

			}
		`;super(a(r)),this.defineUniformAccessors(r)}};var lo=class extends W{constructor(){let e={globalSeed:R(0,"uint"),rayQueue:E(new N(1,1),He),queueCounters:E(new N(1,1),"uint"),rayIntersectionsStorage:E(new N(1,1),dr),globalId:q},t=U("bvhData.fns.raycastFirstHit.outputType"),r=U("bvhData.fns.raycastFirstHit"),i=p`

			fn compute( globalSeed: u32, globalId: vec3u ) -> void {

				let rayQueue = &${e.rayQueue};
				let queueCounters = &${e.queueCounters};
				let rayIntersectionsStorage = &${e.rayIntersectionsStorage};

				let index = globalId.x;
				if ( index >= queueCounters[ ${Rt}u ] ) {

					return;

				}

				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let queuedRay = ${e.rayQueue}[ index ];
				let indexUV = vec2u( queuedRay.pixelIndex >> 16, queuedRay.pixelIndex & 0xFFFF );
				${_e}( globalSeed, indexUV, queuedRay.sampleIndex, queuedRay.rngIndex );

				let ray = Ray( queuedRay.origin, queuedRay.direction, queuedRay.maxDist );
				var hitResult: ${t};
				if ( ${r}( ray, &hitResult ) ) {

					rayIntersectionsStorage[ index ].barycoord = hitResult.barycoord;
					rayIntersectionsStorage[ index ].objectIndex = i32( hitResult.objectIndex );
					rayIntersectionsStorage[ index ].position = ray.origin + ray.direction * hitResult.dist;
					rayIntersectionsStorage[ index ].dist = hitResult.dist;
					rayIntersectionsStorage[ index ].normal = hitResult.normal.xyz;
					rayIntersectionsStorage[ index ].side = hitResult.side;
					rayIntersectionsStorage[ index ].indices = hitResult.indices;

				} else {

					rayIntersectionsStorage[ index ].objectIndex = - 1;

				}

			}
		`;super(i(e)),this.defineUniformAccessors(e)}};var co=class extends W{constructor(){let e={globalSeed:R(0,"uint"),shadowRayQueue:E(new N(1,1),He),queueCounters:E(new N(1,1),"uint"),shadowRayIntersectionsStorage:E(new N(1,1),wi),globalId:q},t=U("bvhData.fns.raycastFirstHit.outputType"),r=U("bvhData.fns.raycastShadow"),i=p`

			fn compute( globalSeed: u32, globalId: vec3u ) -> void {

				let shadowRayQueue = &${e.shadowRayQueue};
				let queueCounters = &${e.queueCounters};
				let shadowRayIntersectionsStorage = &${e.shadowRayIntersectionsStorage};

				let index = globalId.x;
				if ( index >= queueCounters[ ${Ii}u ] ) {

					return;

				}

				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let queuedRay = ${e.shadowRayQueue}[ index ];
				let indexUV = vec2u( queuedRay.pixelIndex >> 16, queuedRay.pixelIndex & 0xFFFF );
				${_e}( globalSeed, indexUV, queuedRay.sampleIndex, queuedRay.rngIndex );

				let ray = Ray( queuedRay.origin, queuedRay.direction, queuedRay.maxDist );
				var hitResult: ${t};
				let occluded = ${r}( ray, &hitResult );
				shadowRayIntersectionsStorage[ index ].objectIndex = select( - 1, i32( hitResult.objectIndex ), occluded );
				shadowRayIntersectionsStorage[ index ].skippedOcclusion = hitResult.skippedOcclusion;
				shadowRayIntersectionsStorage[ index ].transmittance = ${Hn}( queuedRay.mediumDepth + hitResult.fogDepth, hitResult.occlusion );

			}
		`;super(i(e)),this.defineUniformAccessors(e)}};var uo=class extends W{constructor(){let e={globalSeed:R(0,"uint"),maxSubsurfaceBounces:R(256,"uint"),stepsPerPass:R(16,"uint"),rayCount:R(0,"uint"),rayDataStorage:E(new N(1,1),ae),mediumQueue:E(new N(1,1),"uint"),rayIntersectionsStorage:E(new N(1,1),dr),globalId:q},t=U("bvhData.fns.raycastFirstHit.outputType"),r=p`

			fn compute( globalSeed: u32, maxSubsurfaceBounces: u32, stepsPerPass: u32, rayCount: u32, globalId: vec3u ) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let mediumQueue = &${e.mediumQueue};
				let rayIntersectionsStorage = &${e.rayIntersectionsStorage};

				if ( globalId.x >= mediumQueue[ ${_i}u ] ) {

					return;

				}

				let index = mediumQueue[ ${Mr}u + globalId.x ];
				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let input = ${e.rayDataStorage}[ index ];
				let medium = input.medium;

				let indexUV = vec2u( input.pixelIndex >> 16, input.pixelIndex & 0xFFFF );
				${_e}( globalSeed, indexUV, input.sampleIndex, input.hit.bounce + input.alphaDepth + input.subsurfaceBounces );

				var ray = Ray( input.origin, input.direction, 0.0 );
				var hitResult: ${t};
				var weight = input.scatterColor;
				var subsurfaceBounces = input.subsurfaceBounces;
				var hasScattered = false;
				var isFinished = false;
				var isTerminated = false;

				for ( var i = 0u; i < stepsPerPass; i ++ ) {

					var stepWeight = vec3f( 0.0 );
					let walkStep = ${Vn}(
						medium, input.throughputColor * weight / input.scatterPdf, maxSubsurfaceBounces,
						&ray, &hitResult, &stepWeight, &subsurfaceBounces,
					);
					weight *= stepWeight;

					if ( walkStep == ${as}u ) {

						// The hit fills the ray results from the back, by the walk's medium queue position, while the
						// traced rays fill them from the front. A path slot walking a medium queued no ray this round,
						// so the two ranges never exceed the slot count or overlap
						let resultIndex = rayCount - 1u - globalId.x;
						rayIntersectionsStorage[ resultIndex ].barycoord = hitResult.barycoord;
						// a walk that leaves without hitting anything is a miss, as in the trace kernel
						rayIntersectionsStorage[ resultIndex ].objectIndex = select( - 1, i32( hitResult.objectIndex ), hitResult.didHit );
						rayIntersectionsStorage[ resultIndex ].position = ray.origin + ray.direction * hitResult.dist;
						rayIntersectionsStorage[ resultIndex ].dist = hitResult.dist;
						rayIntersectionsStorage[ resultIndex ].normal = hitResult.normal.xyz;
						rayIntersectionsStorage[ resultIndex ].side = hitResult.side;
						rayIntersectionsStorage[ resultIndex ].indices = hitResult.indices;
						rayDataStorage[ index ].rayIntersectionIndex = i32( resultIndex );

						isFinished = true;
						break;

					} else if ( walkStep == ${gi}u ) {

						isTerminated = true;
						break;

					}

					hasScattered = true;
					${li}();

				}

				// a zeroed pdf terminates the path in LogicKernel
				rayDataStorage[ index ].scatterColor = weight;
				rayDataStorage[ index ].scatterPdf = select( input.scatterPdf, 0.0, isTerminated );
				rayDataStorage[ index ].origin = ray.origin;
				rayDataStorage[ index ].direction = ray.direction;
				rayDataStorage[ index ].subsurfaceBounces = subsurfaceBounces;
				rayDataStorage[ index ].walkPending = select( 1u, 0u, isFinished || isTerminated );
				if ( hasScattered ) {

					rayDataStorage[ index ].mediumScattered = 1u;
					rayDataStorage[ index ].isFullyTransmissive = 0u;

				}

			}
		`;super(r(e)),this.defineUniformAccessors(e)}};var fo=class extends W{constructor(){let e={rayCount:R(0,"uint"),rayDataStorage:E(new N(1,1),ae).toReadOnly(),mediumQueue:E(new N(1,1),"uint").toAtomic(),globalId:q},t=p`

			fn compute( rayCount: u32, globalId: vec3u ) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let mediumQueue = &${e.mediumQueue};

				let index = globalId.x;
				if ( index >= rayCount ) {

					return;

				}

				if ( rayDataStorage[ index ].walkPending != 0u && rayDataStorage[ index ].hit.objectIndex >= 0 ) {

					let queueIndex = atomicAdd( &mediumQueue[ ${_i}u ], 1u );
					atomicStore( &mediumQueue[ ${Mr}u + queueIndex ], index );

				}

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var ep=4,ho=class extends W{constructor(){let e={globalSeed:R(0,"uint"),targetDimensions:R(new K),maxSamples:R(0,"uint"),rayCount:R(0,"uint"),sampleCountTarget:Te(et()).toReadWrite(),rayDataStorage:E(new N(1,1),ae),pixelQueue:E(new N(1,1),"uint"),pixelQueueInfo:E(new N(1,1),rt),globalId:q},t=L("bvhData.fns.getCameraRay"),r=p`

			fn compute(
				globalSeed: u32,
				targetDimensions: vec2u,
				maxSamples: u32,
				rayCount: u32,

				globalId: vec3u
			) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let pixelQueue = &${e.pixelQueue};

				// bound by "rayCount" rather than the pool length. The dispatch rounds up to the
				// workgroup size and those extra slots hold a zeroed pixel index
				let index = globalId.x;
				if ( index >= rayCount ) {

					return;

				}

				// whole structs are read from the buffer, not the pointer alias, which Safari fails to compile
				let input = ${e.rayDataStorage}[ index ];
				if ( input.hit.objectIndex >= 0 ) {

					return;

				}

				// pop from the front of the queue, then the back, until a pixel takes a sample
				let frontCount = atomicLoad( &${e.pixelQueueInfo}[ 0 ].frontCount );
				let backCount = atomicLoad( &${e.pixelQueueInfo}[ 0 ].backCount );

				var pixelIndex = 0u;
				var indexUV = vec2u( 0u );
				var samples = 0u;
				var ray: ${k};
				var hasPixel = false;
				for ( var attempt = 0u; attempt < ${ep}u; attempt ++ ) {

					var queueIndex = atomicAdd( &${e.pixelQueueInfo}[ 0 ].frontCursor, 1u );
					if ( queueIndex >= frontCount ) {

						let backIndex = atomicAdd( &${e.pixelQueueInfo}[ 0 ].backCursor, 1u );
						if ( backIndex >= backCount ) {

							break;

						}

						queueIndex = arrayLength( pixelQueue ) - 1u - backIndex;

					}

					pixelIndex = pixelQueue[ queueIndex ];
					indexUV = vec2u( pixelIndex >> 16, pixelIndex & 0xFFFF );

					// skip the pixel if it has hit the sample limit
					let combinedField = textureLoad( ${e.sampleCountTarget}, indexUV ).r;
					samples = ( ${Ke}u & combinedField );
					if ( maxSamples != 0u && samples >= maxSamples ) {

						continue;

					}

					${_e}( globalSeed, indexUV, samples, 0 );

					if ( ${t}( indexUV, ${pe}( ${yn} ), vec2f( targetDimensions ), &ray ) ) {

						hasPixel = true;
						break;

					}

					// the camera declined the pixel. With a sample cap the pixel counts as finished, since it
					// will never take a sample
					// TODO: mark declined pixels with their own flag rather than a fake sample count, and let the
					// camera say whether a pixel is declined for good or only for this sample
					if ( maxSamples != 0u ) {

						textureStore( ${e.sampleCountTarget}, indexUV, vec4( ( combinedField & ~${Ke}u ) | maxSamples ) );

					}

				}

				// nothing to sample this round, so the slot stays idle
				if ( ! hasPixel ) {

					rayDataStorage[ index ].pixelIndex = ${Gt}u;
					rayDataStorage[ index ].rayIntersectionIndex = - 1;
					rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
					return;

				}

				ray.direction = normalize( ray.direction );

				rayDataStorage[ index ].origin = ray.origin;
				rayDataStorage[ index ].direction = ray.direction;
				rayDataStorage[ index ].pixelIndex = pixelIndex;
				rayDataStorage[ index ].sampleIndex = samples;
				rayDataStorage[ index ].hit.bounce = 0u;
				rayDataStorage[ index ].throughputColor = vec3f( 1.0 );
				rayDataStorage[ index ].resultColor = vec4f( 0.0, 0.0, 0.0, 1.0 );
				rayDataStorage[ index ].scatterColor = vec3f( 1.0 );
				rayDataStorage[ index ].scatterPdf = 1.0;
				rayDataStorage[ index ].minPdf = 1.0;
				rayDataStorage[ index ].isFullyTransmissive = 1u;
				rayDataStorage[ index ].emission = vec3f( 0.0 );
				rayDataStorage[ index ].lightPdf = 0.0;
				rayDataStorage[ index ].alphaDepth = 0u;
				rayDataStorage[ index ].rayStart = 0.0;
				rayDataStorage[ index ].maxDist = ray.maxDist;
				rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;
				rayDataStorage[ index ].dispersionWavelength = - ${Xn}( ${ft}( ${wn} ) );
				rayDataStorage[ index ].auxAlbedo = 0u;
				rayDataStorage[ index ].auxNormal = 0u;
				rayDataStorage[ index ].subsurfaceBounces = 0u;
				rayDataStorage[ index ].fogBounces = 0u;
				rayDataStorage[ index ].walkPending = 0u;
				rayDataStorage[ index ].mediumScattered = 0u;
				rayDataStorage[ index ].fogScatter = 0u;
				rayDataStorage[ index ].cameraHitLight = 0u;

				// marks the slot as spawned this round. CameraMediumKernel replaces it with the ray's queue index
				rayDataStorage[ index ].rayIntersectionIndex = 0;

				// write the active params & dispatched flag
				textureStore( ${e.sampleCountTarget}, indexUV, vec4( ${bi}u | ${fr}u | samples ) );

			}
		`;super(r(e)),this.defineUniformAccessors(e)}};var mo=class extends W{constructor(){let e={globalSeed:R(0,"uint"),rayCount:R(0,"uint"),cameraInVolume:R(1,"uint"),rayDataStorage:E(new N(1,1),ae),rayQueue:E(new N(1,1),He),queueCounters:E(new N(1,1),"uint").toAtomic(),globalId:q},t=p`

			fn compute( globalSeed: u32, rayCount: u32, cameraInVolume: u32, globalId: vec3u ) -> void {

				let rayDataStorage = &${e.rayDataStorage};
				let rayQueue = &${e.rayQueue};
				let queueCounters = &${e.queueCounters};

				let index = globalId.x;
				if ( index >= rayCount ) {

					return;

				}

				// only camera rays spawned this round. Whole structs are read from the buffer, not the pointer alias,
				// which Safari fails to compile
				let input = ${e.rayDataStorage}[ index ];
				if ( input.hit.objectIndex >= 0 || input.rayIntersectionIndex < 0 ) {

					return;

				}

				// the medium the camera ray starts in
				var cameraStack = ${cs}();
				if ( cameraInVolume != 0u ) {

					cameraStack = ${Ln}( input.origin );

				}

				// a whole struct is written to the buffer, not through the pointer alias, which Safari fails to compile
				let medium = ${_t}( cameraStack );
				${e.rayDataStorage}[ index ].medium = medium;

				let indexUV = vec2u( input.pixelIndex >> 16, input.pixelIndex & 0xFFFF );
				${_e}( globalSeed, indexUV, input.sampleIndex, 0u );
				var scatterDist = 0.0;
				${O("FOG")`
					scatterDist = ${xi}( medium, input.throughputColor, ${pe}( ${cr} ) );
				`}
				rayDataStorage[ index ].scatterDist = scatterDist;

				let rayIndex = atomicAdd( &queueCounters[ ${Rt}u ], 1u );
				rayQueue[ rayIndex ].origin = input.origin;
				rayQueue[ rayIndex ].direction = input.direction;
				rayQueue[ rayIndex ].pixelIndex = input.pixelIndex;
				rayQueue[ rayIndex ].rngIndex = 0u;
				rayQueue[ rayIndex ].sampleIndex = input.sampleIndex;
				rayQueue[ rayIndex ].maxDist = select( input.maxDist, select( scatterDist, min( input.maxDist, scatterDist ), input.maxDist > 0.0 ), scatterDist > 0.0 );
				rayDataStorage[ index ].rayIntersectionIndex = i32( rayIndex );

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var $i=class extends W{constructor(e=Rt,t=64){let r={queueCounters:E(new N(1,1),"uint").toAtomic(),outputDispatch:E(new Vr(3,1),"u32").setName("outputDispatch")},i=p`
			fn compute() -> void {

				let queueCounters = &${r.queueCounters};
				let outputDispatch = &${r.outputDispatch};

				let queueLength = atomicLoad( &queueCounters[ ${e}u ] );
				outputDispatch[ 0 ] = ( queueLength + ${t-1}u ) / ${t}u;
				outputDispatch[ 1 ] = 1u;
				outputDispatch[ 2 ] = 1u;

			}
		`;super(i(r)),this.defineUniformAccessors(r)}};var po=class extends W{constructor(){let e={rayDataStorage:E(new N(1,1),ae),sampleCountTarget:Te(et()).toReadWrite(),start:R(0,"uint"),end:R(0,"uint"),addingSlots:R(0,"uint"),globalId:q},t=p`
			fn compute( start: u32, end: u32, addingSlots: u32, globalId: vec3u ) -> void {

				let rayDataStorage = &${e.rayDataStorage};

				let index = start + globalId.x;
				if ( index >= end ) {

					return;

				}

				if ( addingSlots == 0u ) {

					// the path is discarded, so the pixel is no longer active
					let pixelIndex = rayDataStorage[ index ].pixelIndex;
					if ( pixelIndex != ${Gt}u ) {

						let indexUV = vec2u( pixelIndex >> 16, pixelIndex & 0xFFFF );
						let combinedField = textureLoad( ${e.sampleCountTarget}, indexUV ).r;
						textureStore( ${e.sampleCountTarget}, indexUV, vec4( combinedField & ~${bi}u ) );

					}

				} else {

					rayDataStorage[ index ].pixelIndex = ${Gt}u;
					rayDataStorage[ index ].resultColor = vec4f( 0.0 );
					rayDataStorage[ index ].throughputColor = vec3f( 0.0 );
					rayDataStorage[ index ].hit.objectIndex = - 1;
					rayDataStorage[ index ].alphaDepth = 0u;
					rayDataStorage[ index ].rayIntersectionIndex = - 1;
					rayDataStorage[ index ].shadowRayIntersectionIndex = - 1;

				}

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var go=class extends W{constructor(e=8){let t={targetDimensions:R(new K),pixelQueueInfo:E(new N(1,1),rt),outputDispatch:E(new Vr(3,1),"u32").setName("outputDispatch")},r=p`
			fn compute( targetDimensions: vec2u ) -> void {

				let outputDispatch = &${t.outputDispatch};

				let frontCount = atomicLoad( &${t.pixelQueueInfo}[ 0 ].frontCount );
				let backCount = atomicLoad( &${t.pixelQueueInfo}[ 0 ].backCount );
				let frontCursor = atomicLoad( &${t.pixelQueueInfo}[ 0 ].frontCursor );
				let backCursor = atomicLoad( &${t.pixelQueueInfo}[ 0 ].backCursor );
				let isPassComplete = frontCursor >= frontCount && backCursor >= backCount;

				let groups = ( targetDimensions + vec2u( ${e-1}u ) ) / ${e}u;
				outputDispatch[ 0 ] = select( 0u, groups.x, isPassComplete );
				outputDispatch[ 1 ] = select( 0u, groups.y, isPassComplete );
				outputDispatch[ 2 ] = 1u;

				if ( isPassComplete ) {

					// split at the middle of the sample range the last rebuild recorded, if any
					let minSamples = atomicLoad( &${t.pixelQueueInfo}[ 0 ].minSamples );
					let maxSamples = atomicLoad( &${t.pixelQueueInfo}[ 0 ].maxSamples );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].sampleCountMidpoint, select( ( minSamples + maxSamples ) / 2u, 0u, minSamples > maxSamples ) );

					atomicStore( &${t.pixelQueueInfo}[ 0 ].frontCount, 0u );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].backCount, 0u );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].frontCursor, 0u );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].backCursor, 0u );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].minSamples, 0xFFFFFFFFu );
					atomicStore( &${t.pixelQueueInfo}[ 0 ].maxSamples, 0u );

				}

			}
		`;super(r(t)),this.defineUniformAccessors(t)}};var xo=class extends W{constructor(){let e={maxSamples:R(0,"uint"),targetDimensions:R(new K),sampleCountTarget:Te(et()).toReadOnly(),pixelQueue:E(new N(1,1),"uint"),pixelQueueInfo:E(new N(1,1),rt),globalId:q},t=p`
			fn compute( maxSamples: u32, targetDimensions: vec2u, globalId: vec3u ) -> void {

				let uv = globalId.xy;
				if ( uv.x >= targetDimensions.x || uv.y >= targetDimensions.y ) {

					return;

				}

				let combinedField = textureLoad( ${e.sampleCountTarget}, uv ).r;
				let samples = combinedField & ${Ke}u;
				let isActive = ( combinedField & ${bi}u ) != 0u;
				let isFinished = maxSamples != 0u && samples >= maxSamples;
				if ( isActive || isFinished ) {

					return;

				}

				// TODO: the midpoint comes from the previous rebuild's sample range, a pass late. Measuring the range
				// before the rebuild needs another full resolution pass
				var queueIndex: u32;
				if ( samples <= atomicLoad( &${e.pixelQueueInfo}[ 0 ].sampleCountMidpoint ) ) {

					queueIndex = atomicAdd( &${e.pixelQueueInfo}[ 0 ].frontCount, 1u );

				} else {

					queueIndex = arrayLength( &${e.pixelQueue} ) - 1u - atomicAdd( &${e.pixelQueueInfo}[ 0 ].backCount, 1u );

				}

				${e.pixelQueue}[ queueIndex ] = ( uv.x << 16 ) | uv.y;

				// checked first so most threads skip the atomics
				if ( samples < atomicLoad( &${e.pixelQueueInfo}[ 0 ].minSamples ) ) {

					atomicMin( &${e.pixelQueueInfo}[ 0 ].minSamples, samples );

				}

				if ( samples > atomicLoad( &${e.pixelQueueInfo}[ 0 ].maxSamples ) ) {

					atomicMax( &${e.pixelQueueInfo}[ 0 ].maxSamples, samples );

				}

			}
		`;super(t(e)),this.defineUniformAccessors(e)}};var yo=class extends W{constructor(e={}){let{type:t="u32"}=e,r={globalId:q,outputTarget:E(new Vr(1,1),t)},i=p`
			fn compute( globalId: vec3u ) -> void {

				${r.outputTarget}[ globalId.x ] = 0;

			}
		`;super(i(r)),this.defineUniformAccessors({target:r.outputTarget})}};var vo=class extends W{constructor(e){let t={source:E(new N(1,1),e).toReadOnly(),target:E(new N(1,1),e),count:R(0,"uint"),globalId:q},r=p`
			fn compute( count: u32, globalId: vec3u ) -> void {

				let index = globalId.x;
				if ( index >= count ) {

					return;

				}

				${t.target}[ index ] = ${t.source}[ index ];

			}
		`;super(r(t)),this.defineUniformAccessors(t)}};var tp=134217728,Ad=Math.floor(tp/(ae.getLength()*4)),rp=5,ip=32,sp=250,ms=class extends Ti{constructor(e){super(e),this.globalSeed=0,this.mediumStepsPerPass=16,this.rayCount=0,this.rayDataStorage=null,this.rayQueue=null,this.shadowRayQueue=null,this.queueCounters=new N(new Uint32Array(so),1),this.queueCounters.name="Queue Counters",this.materialSortIndices=null,this.materialSortOffsets=null,this.rayIntersectionsStorage=null,this.shadowRayIntersectionsStorage=null,this.mediumQueue=null,this.pixelQueue=null,this.pixelQueueInfo=new N(new Uint32Array(rt.getLength()),rt.getLength()),this.pixelQueueInfo.name="Pixel Queue Info",this.populatePixelIndicesKernel=new no().setWorkgroupSize(8,8,1),this.logicKernel=new oo().setWorkgroupSize(64,1,1),this.materialKernel=new ao().setWorkgroupSize(64,1,1),this.countSortKeysKernel=new Ri({pass:"count"}).setWorkgroupSize(64,1,1),this.sortKeyOffsetsKernel=new Ri({pass:"offsets"}).setWorkgroupSize(1,1,1),this.writeSortedIndicesKernel=new Ri({pass:"write"}).setWorkgroupSize(64,1,1),this.traceRayKernel=new lo().setWorkgroupSize(64,1,1),this.traceShadowRayKernel=new co().setWorkgroupSize(64,1,1),this.subsurfaceKernel=new uo().setWorkgroupSize(64,1,1),this.queueMediumWalksKernel=new fo().setWorkgroupSize(64,1,1),this.cameraRayKernel=new ho().setWorkgroupSize(64,1,1),this.cameraMediumKernel=new mo().setWorkgroupSize(64,1,1),this.rayDispatchConverter=new $i(Rt).setWorkgroupSize(1,1,1),this.shadowDispatchConverter=new $i(Ii).setWorkgroupSize(1,1,1),this.mediumDispatchConverter=new $i(_i).setWorkgroupSize(1,1,1),this.resetSlotsKernel=new po().setWorkgroupSize(64,1,1),this.copyRayDataKernel=new vo(ae).setWorkgroupSize(64,1,1),this.pixelQueueRebuildDispatchKernel=new go(8).setWorkgroupSize(1,1,1),this.rebuildPixelQueueKernel=new xo().setWorkgroupSize(8,8,1),this.cameraRayKernel.pixelQueueInfo=this.pixelQueueInfo,this.populatePixelIndicesKernel.pixelQueueInfo=this.pixelQueueInfo,this.pixelQueueRebuildDispatchKernel.pixelQueueInfo=this.pixelQueueInfo,this.rebuildPixelQueueKernel.pixelQueueInfo=this.pixelQueueInfo,this.logicKernel.context.clampDirect=this.clampDirect,this.logicKernel.context.clampIndirect=this.clampIndirect,this.zeroDispatchKernel=new yo().setWorkgroupSize(1,1,1)}setBVHData(e){this.materialKernel.context.bvhData=e,this.countSortKeysKernel.context.bvhData=e,this.writeSortedIndicesKernel.context.bvhData=e,this.traceRayKernel.context.bvhData=e,this.traceShadowRayKernel.context.bvhData=e,this.subsurfaceKernel.context.bvhData=e,this.cameraRayKernel.context.bvhData=e,this.cameraMediumKernel.context.bvhData=e,this.logicKernel.context.bvhData=e,this.rebuild()}rebuild(){super.rebuild(),this.logicKernel.needsUpdate=!0,this.materialKernel.needsUpdate=!0,this.countSortKeysKernel.needsUpdate=!0,this.writeSortedIndicesKernel.needsUpdate=!0,this.traceRayKernel.needsUpdate=!0,this.traceShadowRayKernel.needsUpdate=!0,this.subsurfaceKernel.needsUpdate=!0,this.cameraRayKernel.needsUpdate=!0,this.cameraMediumKernel.needsUpdate=!0,this.reset()}setRandom(e){this.logicKernel.context.random=e,this.materialKernel.context.random=e,this.cameraRayKernel.context.random=e,this.traceRayKernel.context.random=e,this.traceShadowRayKernel.context.random=e,this.subsurfaceKernel.context.random=e,this.cameraMediumKernel.context.random=e,this.rebuild()}setShadingModel(e){this.logicKernel.context.shadingModel=e,this.materialKernel.context.shadingModel=e,this.countSortKeysKernel.context.shadingModel=e,this.writeSortedIndicesKernel.context.shadingModel=e,this.traceRayKernel.context.shadingModel=e,this.traceShadowRayKernel.context.shadingModel=e,this.subsurfaceKernel.context.shadingModel=e,this.cameraMediumKernel.context.shadingModel=e,this.logicKernel.context.shadingModel=e,this.rebuild()}setCameraUniforms(e){this.logicKernel.context.camera=e,this.materialKernel.context.camera=e,this.traceRayKernel.context.camera=e,this.traceShadowRayKernel.context.camera=e,this.subsurfaceKernel.context.camera=e,this.cameraMediumKernel.context.camera=e,this.rebuild()}setFilterGlossy(e){this.materialKernel.filterGlossy=e===0?jn:1/e,this.reset()}setTransmissiveBackground(e){this.logicKernel.transmissiveBackground=e,this.reset()}setLightsInfo(e){this.logicKernel.lightsInfo=e,this.logicKernel.envInfo=e.envInfo,this.rebuild()}setMultipleImportanceSampling(e){this.logicKernel.misEnabled=e?1:0,this.reset()}setBackgroundInfo(e){this.logicKernel.backgroundInfo=e,this.rebuild()}dispose(){super.dispose(),this.rayDataStorage?.dispose(),this.rayQueue?.dispose(),this.shadowRayQueue?.dispose(),this.queueCounters.dispose(),this.materialSortIndices?.dispose(),this.materialSortOffsets?.dispose(),this.rayIntersectionsStorage?.dispose(),this.shadowRayIntersectionsStorage?.dispose(),this.mediumQueue?.dispose(),this.pixelQueue?.dispose(),this.pixelQueueInfo.dispose(),this.rayDispatchConverter.outputDispatch.dispose(),this.shadowDispatchConverter.outputDispatch.dispose(),this.mediumDispatchConverter.outputDispatch.dispose(),this.pixelQueueRebuildDispatchKernel.outputDispatch.dispose(),this.populatePixelIndicesKernel.dispose(),this.logicKernel.dispose(),this.materialKernel.dispose(),this.countSortKeysKernel.dispose(),this.sortKeyOffsetsKernel.dispose(),this.writeSortedIndicesKernel.dispose(),this.traceRayKernel.dispose(),this.traceShadowRayKernel.dispose(),this.subsurfaceKernel.dispose(),this.queueMediumWalksKernel.dispose(),this.cameraRayKernel.dispose(),this.cameraMediumKernel.dispose(),this.rayDispatchConverter.dispose(),this.shadowDispatchConverter.dispose(),this.mediumDispatchConverter.dispose(),this.resetSlotsKernel.dispose(),this.copyRayDataKernel.dispose(),this.zeroDispatchKernel.dispose(),this.pixelQueueRebuildDispatchKernel.dispose(),this.rebuildPixelQueueKernel.dispose()}_updatePixelQueue(e,t){let r=Math.max(e*t,1),i=this.pixelQueue?this.pixelQueue.array.length:0;(i<r||i!==r&&!this.lowResMode)&&(this.pixelQueue?.dispose(),this.pixelQueue=new N(new Float32Array(r),r),this.pixelQueue.name="Pixel Queue",this.cameraRayKernel.pixelQueue=this.pixelQueue,this.populatePixelIndicesKernel.pixelQueue=this.pixelQueue,this.rebuildPixelQueueKernel.pixelQueue=this.pixelQueue)}_resizePool(e,t){let{resetSlotsKernel:r,copyRayDataKernel:i}=this,s=this.rayCount,n=Math.min(s,t),l=Math.min(e,t);r.sampleCountTarget=this.sampleCountTarget,l<n&&(r.rayDataStorage=this.rayDataStorage,r.start=l,r.end=n,r.addingSlots=!1,this.dispatch(r,r.getDispatchSize(n-l,1,1)));let a=new N(e,ae.getLength());a.name="Ray Data";let u=new N(e,He.getLength());u.name="Ray Queue";let c=new N(e,He.getLength());c.name="Shadow Ray Queue";let f=new N(e,dr.getLength());f.name="Ray Intersections";let d=new N(e,wi.getLength());d.name="Shadow Ray Intersections";let h=new N(new Uint32Array(e),e);h.name="Material Sort Indices";let g=Mr+e,v=new N(new Uint32Array(g),g);v.name="Medium Queue";let x=Math.min(e,s);x>0&&(i.source=this.rayDataStorage,i.target=a,i.count=x,this.dispatch(i,i.getDispatchSize(x,1,1))),this.rayDataStorage?.dispose(),this.rayQueue?.dispose(),this.shadowRayQueue?.dispose(),this.materialSortIndices?.dispose(),this.rayIntersectionsStorage?.dispose(),this.shadowRayIntersectionsStorage?.dispose(),this.mediumQueue?.dispose(),this.rayDataStorage=a,this.rayQueue=u,this.shadowRayQueue=c,this.materialSortIndices=h,this.rayIntersectionsStorage=f,this.shadowRayIntersectionsStorage=d,this.mediumQueue=v,this.rayCount=e,l>n&&(r.rayDataStorage=a,r.start=n,r.end=l,r.addingSlots=!0,this.dispatch(r,r.getDispatchSize(l-n,1,1)))}_getRequestedSlotCount(e){let t=Math.max(1,Math.floor(this.frameBudget)),r=2**Math.ceil(Math.log2(Math.max(e,1)));return Math.min(Ad,t,r)}_getPreviewIterations(){return Math.max(1,Math.min(this.maxBounces,rp))}getPreviewPixelBudget(){return Math.min(this.frameBudget/this._getPreviewIterations(),Ad)}_applyBudget(e,t){let r=this._getRequestedSlotCount(t);r!==this.rayCount&&this._resizePool(r,e)}compileKernels(){super.compileKernels([this.logicKernel,this.materialKernel,this.countSortKeysKernel,this.sortKeyOffsetsKernel,this.writeSortedIndicesKernel,this.traceRayKernel,this.traceShadowRayKernel,this.subsurfaceKernel,this.queueMediumWalksKernel,this.cameraRayKernel,this.cameraMediumKernel,this.rayDispatchConverter,this.shadowDispatchConverter,this.mediumDispatchConverter,this.zeroDispatchKernel,this.populatePixelIndicesKernel,this.resetSlotsKernel,this.copyRayDataKernel,this.pixelQueueRebuildDispatchKernel,this.rebuildPixelQueueKernel])}*createRenderTask(){let{maxTransparentBounces:e,logicKernel:t,materialKernel:r,countSortKeysKernel:i,sortKeyOffsetsKernel:s,writeSortedIndicesKernel:n,traceRayKernel:l,traceShadowRayKernel:a,subsurfaceKernel:u,queueMediumWalksKernel:c,cameraRayKernel:f,cameraMediumKernel:d,rayDispatchConverter:h,shadowDispatchConverter:g,mediumDispatchConverter:v,zeroDispatchKernel:x,populatePixelIndicesKernel:T,pixelQueueRebuildDispatchKernel:m,rebuildPixelQueueKernel:b}=this,y=new K;this.getSize(y),this._updatePixelQueue(y.x,y.y);let S=y.x*y.y;this._applyBudget(S,1/0),x.target=this.queueCounters,this.dispatch(x,[so]),x.target=this.pixelQueueInfo,this.dispatch(x,[rt.getLength()]),T.rayDataStorage=this.rayDataStorage,T.pixelQueue=this.pixelQueue,T.frameBudget=Math.min(this.rayCount,S),T.targetDimensions.copy(y),this.dispatch(T,T.getDispatchSize(y.x,y.y,1)),this.globalSeed=this.stableNoise?0:this.globalSeed+1,t.globalSeed=this.globalSeed,r.globalSeed=this.globalSeed,f.globalSeed=this.globalSeed,l.globalSeed=this.globalSeed,a.globalSeed=this.globalSeed,u.globalSeed=this.globalSeed,d.globalSeed=this.globalSeed;let{shadingModel:I}=r.context,w=I.features.isUsed("MATERIAL_GRAPHS"),D=I.features.isUsed("SUBSURFACE"),F=w?I.materialGraphs.graphs.length+1:0;w&&(!this.materialSortOffsets||this.materialSortOffsets.count!==F)&&(this.materialSortOffsets?.dispose(),this.materialSortOffsets=new N(new Uint32Array(F),1),this.materialSortOffsets.name="Material Sort Offsets");let _=1/0,M=-1/0;for(;;){let $=Math.max(1,Math.min(this.rayCount,S,_)),A=this.lowResMode?this._getPreviewIterations():1,B=Math.round(this.frameBudget/$),V=Math.min(ip,Math.max(A,B)),J=0;for(let Be=0;Be<V;Be++){J+=$,t.outputTarget=this.outputTarget,t.sampleCountTarget=this.sampleCountTarget,t.auxTarget=this.auxTarget??this._auxPlaceholder,t.accumulateAux=this.auxTarget?1:0,t.lowResMode=this.lowResMode?1:0,t.rayDataStorage=this.rayDataStorage,t.rayIntersectionsStorage=this.rayIntersectionsStorage,t.shadowRayIntersectionsStorage=this.shadowRayIntersectionsStorage,t.maxBounces=this.maxBounces,t.rayCount=Math.min(this.rayCount,S),this.dispatch(t,t.getDispatchSize(t.rayCount,1,1)),this._applyBudget(S,_);let{rayDataStorage:z,rayQueue:ue,shadowRayQueue:ge,queueCounters:fe,materialSortIndices:Mt,materialSortOffsets:hr,rayIntersectionsStorage:Qe,shadowRayIntersectionsStorage:Ct,mediumQueue:Le}=this,de=Math.min(this.rayCount,S);x.target=fe,this.dispatch(x,[so]),D&&(x.target=Le,this.dispatch(x,[Mr])),w&&(x.target=hr,this.dispatch(x,[F]),i.rayDataStorage=z,i.materialSortOffsets=hr,i.rayCount=de,this.dispatch(i,i.getDispatchSize(de,1,1)),s.materialSortOffsets=hr,s.keyCount=F,this.dispatch(s,[1,1,1]),n.rayDataStorage=z,n.materialSortOffsets=hr,n.materialSortIndices=Mt,n.rayCount=de,this.dispatch(n,n.getDispatchSize(de,1,1))),r.rayDataStorage=z,r.rayQueue=ue,r.shadowRayQueue=ge,r.queueCounters=fe,r.materialSortIndices=Mt,r.rayCount=de,r.maxTransparentBounces=e,r.maxBounces=this.maxBounces,r.maxFogBounces=this.maxFogBounces,this.dispatch(r,r.getDispatchSize(de,1,1)),m.targetDimensions.copy(y),this.dispatch(m,[1,1,1]),b.pixelQueue=this.pixelQueue,b.sampleCountTarget=this.sampleCountTarget,b.maxSamples=this.maxSamples,b.targetDimensions.copy(y),this.dispatch(b,m.outputDispatch),f.rayDataStorage=z,f.pixelQueue=this.pixelQueue,f.sampleCountTarget=this.sampleCountTarget,f.maxSamples=this.maxSamples,f.rayCount=de,f.targetDimensions.copy(y),this.dispatch(f,f.getDispatchSize(de,1,1)),d.rayDataStorage=z,d.rayQueue=ue,d.queueCounters=fe,d.rayCount=de,d.cameraInVolume=Number(this.cameraInVolume),this.dispatch(d,d.getDispatchSize(de,1,1)),h.queueCounters=fe,this.dispatch(h,[1,1,1]),l.rayQueue=ue,l.queueCounters=fe,l.rayIntersectionsStorage=Qe,this.dispatch(l,h.outputDispatch),g.queueCounters=fe,this.dispatch(g,[1,1,1]),a.shadowRayQueue=ge,a.queueCounters=fe,a.shadowRayIntersectionsStorage=Ct,this.dispatch(a,g.outputDispatch),D&&(c.rayDataStorage=z,c.mediumQueue=Le,c.rayCount=de,this.dispatch(c,c.getDispatchSize(de,1,1)),v.queueCounters=Le,this.dispatch(v,[1,1,1]),u.rayDataStorage=z,u.mediumQueue=Le,u.rayIntersectionsStorage=Qe,u.rayCount=de,u.maxSubsurfaceBounces=this.maxSubsurfaceBounces,u.stepsPerPass=this.mediumStepsPerPass,this.dispatch(u,v.outputDispatch))}let Ve=performance.now();Ve-M>=sp&&(M=Ve,this.getSampleCountsAsync().then(Be=>{_=Be.unfinishedPixels})),yield J}}};function np(o,e){return o.uuid<e.uuid?1:o.uuid>e.uuid?-1:0}function Di(o){return`${o.source.uuid}:${o.source.version}:${o.colorSpace}`}function Pd(o){let e=[];return o.traverseVisible(t=>{(t.isRectAreaLight||t.isSpotLight||t.isPointLight||t.isDirectionalLight||t.isSunLight)&&e.push(t)}),e.sort(np)}var Nd=new Rs,Ed=new Xt;function op(o,e,t,r){if(o[e].x+t>r)return-1;let s=t,n=0,l=e;for(;s>0;){if(l>=o.length)return-1;n=Math.max(n,o[l].y),s-=o[l].width,l++}return n}function ap(o,e,t,r){let i=e+r,s=[],n=!1;for(let l=0;l<o.length;l++){let a=o[l],u=a.x+a.width;u<=e?s.push(a):a.x>=i?(n||(s.push({x:e,y:t,width:r}),n=!0),s.push(a)):(n||(s.push({x:e,y:t,width:r}),n=!0),u>i&&s.push({x:i,y:a.y,width:u-i}))}n||s.push({x:e,y:t,width:r}),o.length=0;for(let l=0;l<s.length;l++){let a=s[l],u=o[o.length-1];u&&u.y===a.y&&u.x+u.width===a.x?u.width+=a.width:o.push(a)}}function Bd(o,e,t,r,i){let s=1/0,n=0,l=-1;for(let a=0;a<o.length;a++){let u=op(o,a,e,r);u>=0&&u+t<=i&&u<s&&(s=u,n=o[a].x,l=a)}return l===-1?null:(ap(o,n,s+t,e),{x:n,y:s})}var Fi=class{get width(){return this.renderTarget.width}get height(){return this.renderTarget.height}get pageCount(){return this.renderTarget.depth}get texture(){return this.renderTarget.texture}constructor(e={},t=""){this.renderTarget=new Lr(1,1,{depthBuffer:!1,depth:1,...e}),this.texture.isArrayTexture=!0,this.textureInfo=new xe(new Uint32Array(4),1,1,Nr,nt),this.textureInfoNode=ne(this.textureInfo),this.sampleTexel=Uf(this.textureInfoNode,ne(this.texture),`sample${t}Texel`),this.getTextureSize=Vf(this.textureInfoNode,`get${t}TextureSize`),this.hashes=[],this.placements=[],this.quadMesh=new Oi(new Fs),this.quadMesh.material.blending=it,this.srgbMap=ne(new Vl),this.srgbQuadMesh=new Oi(new Ye),this.srgbQuadMesh.material.blending=it,this.srgbQuadMesh.material.colorNode=vr(Sc(this.srgbMap.rgb),this.srgbMap.a)}setTextures(e,t){let r=t.map((f,d)=>d);if(r.sort((f,d)=>t[f].source.uuid<t[d].source.uuid?-1:1),t=r.map(f=>t[f]),this._hashesMatch(t)){this._buildCallerTextureInfo(r);return}let i=t.reduce((f,d)=>Math.max(f,d.width,d.height),1);i=Math.min(e.backend.device.limits.maxTextureDimension2D,i);let s=i,n=i,{renderTarget:l}=this,{placements:a,pageCount:u}=this._packTextures(t,s,n);l.setSize(s,n,u),this.texture.isArrayTexture=!0,this._renderTextures(e,t,a),this.placements=a;let c=new Array(t.length);for(let f=0,d=t.length;f<d;f++){let h=Di(t[f]);c[f]=h}this.hashes=c,this._buildCallerTextureInfo(r)}_buildCallerTextureInfo(e){let t=new Array(e.length);for(let r=0,i=e.length;r<i;r++)t[e[r]]=this.placements[r];this._buildTextureInfo(t)}dispose(){this.renderTarget.dispose(),this.textureInfo.dispose(),this.quadMesh.material.dispose(),this.srgbQuadMesh.material.dispose()}_hashesMatch(e){let t=this.hashes;if(t.length!==e.length)return!1;for(let r=0,i=e.length;r<i;r++)if(t[r]!==Di(e[r]))return!1;return!0}_packTextures(e,t,r){let i=[];for(let a=0,u=e.length;a<u;a++){let c=e[a];i.push({index:a,w:Math.min(c.width,t),h:Math.min(c.height,r)})}let s=i.sort((a,u)=>u.h-a.h),n=new Array(e.length),l=[];for(let a=0,u=s.length;a<u;a++){let c=s[a],f=null,d=-1;for(let h=0;h<l.length;h++)if(f=Bd(l[h],c.w,c.h,t,r),f){d=h;break}if(!f){let h=[{x:0,y:0,width:t}];f=Bd(h,c.w,c.h,t,r),l.push(h),d=l.length-1}n[c.index]={x:f.x,y:f.y,w:c.w,h:c.h,page:d}}return{placements:n,pageCount:Math.max(l.length,1)}}_buildTextureInfo(e){let t=Math.max(e.length,1);this.textureInfo.image.width!==t&&(this.textureInfo.dispose(),this.textureInfo=new xe(new Uint32Array(t*4),t,1,Nr,nt),this.textureInfoNode.value=this.textureInfo);let r=this.textureInfo,{data:i}=r.image;for(let s=0,n=e.length;s<n;s++){let{x:l,y:a,w:u,h:c,page:f}=e[s];i[s*4+0]=l&65535|(a&65535)<<16,i[s*4+1]=u&65535|(c&65535)<<16,i[s*4+2]=f&65535}r.needsUpdate=!0}_renderTextures(e,t,r){let{quadMesh:i,srgbQuadMesh:s,srgbMap:n,renderTarget:l,width:a,height:u}=this,c=e.getRenderTarget(),f=e.toneMapping,d=e.autoClear,h=e.getScissorTest(),g=e.getClearAlpha();e.getClearColor(Nd),e.toneMapping=Qt,e.autoClear=!1,e.setScissorTest(!0),e.setClearColor(0,0);for(let v=0,x=l.depth;v<x;v++)l.viewport.set(0,0,a,u),l.scissor.set(0,0,a,u),e.setRenderTarget(l,v),e.clear();for(let v=0,x=t.length;v<x;v++){let{x:T,y:m,w:b,h:y,page:S}=r[v],I=t[v];if(l.viewport.set(T,m,b,y),l.scissor.set(T,m,b,y),e.setRenderTarget(l,S),I.isRenderTargetTexture){let w=I.matrixAutoUpdate;Ed.copy(I.matrix),I.matrix.identity(),I.matrixAutoUpdate=!1,I.colorSpace===Ni?(n.value=I,s.render(e)):(i.material.map=I,i.render(e)),I.matrixAutoUpdate=w,I.matrix.copy(Ed)}else{let w=I.clone();w.matrixAutoUpdate=!1,w.matrix.identity(),w.colorSpace===Ni&&(w.colorSpace=Ll),i.material.map=w,i.render(e),w.dispose()}}l.viewport.set(0,0,a,u),l.scissor.set(0,0,a,u),i.material.map=null,n.value=null,e.setClearColor(Nd,g),e.setScissorTest(h),e.autoClear=d,e.setRenderTarget(c),e.toneMapping=f}};var ps=p`
	fn readCdf( cdf: texture_2d<f32>, i: u32 ) -> f32 {

		let width = textureDimensions( cdf ).x;
		return textureLoad( cdf, vec2u( i % width, i / width ), 0 ).r;

	}
`,bl=p`
	fn searchCdf( cdf: texture_2d<f32>, r: f32, offset: u32, count: u32, fraction: ptr<function, f32> ) -> u32 {

		var lower = 0u;
		var upper = count - 1u;
		while ( lower < upper ) {

			let mid = ( lower + upper ) >> 1u;
			if ( ${ps}( cdf, offset + mid + 1u ) <= r ) {

				lower = mid + 1u;

			} else {

				upper = mid;

			}

		}

		let start = ${ps}( cdf, offset + lower );
		let end = ${ps}( cdf, offset + lower + 1u );
		*fraction = select( 0.5, saturate( ( r - start ) / ( end - start ) ), end > start );
		return lower;

	}
`,jt=p`
	fn getEnvPatchRowStart( map: texture_2d<f32>, row: u32 ) -> f32 {

		let height = f32( textureDimensions( map ).y );
		return clamp( f32( row ) - 0.5, 0.0, height );

	}
`,bo=p`
	fn getEnvCornerWeight( map: texture_2d<f32>, x: u32, row: u32 ) -> f32 {

		let size = textureDimensions( map );
		let texel = vec2u( x % size.x, u32( clamp( i32( row ) - 1, 0, i32( size.y ) - 1 ) ) );
		let luminance = dot( textureLoad( map, texel, 0 ).rgb, vec3f( 0.2126, 0.7152, 0.0722 ) );
		return luminance * sin( ${Oe} * ${jt}( map, row ) / f32( size.y ) );

	}
`,gs=p`
	fn getEnvPatchCorners( map: texture_2d<f32>, cell: vec2u ) -> vec4f {

		return vec4f(
			${bo}( map, cell.x, cell.y ),
			${bo}( map, cell.x + 1u, cell.y ),
			${bo}( map, cell.x, cell.y + 1u ),
			${bo}( map, cell.x + 1u, cell.y + 1u ),
		);

	}
`;var Ld=8192,So=class extends xt{constructor(){super(8,1),this.format=_s,this.type=ot,this.minFilter=st,this.magFilter=st,this.generateMipmaps=!1,this._mapNode=null,this._rowKernel=null,this._marginalKernel=null}generate(e,t){let{width:r,height:i}=t.image,s=i+2+(i+1)*(r+1)+1;this.setSize(Math.min(s,Ld),Math.ceil(s/Ld)),this._rowKernel===null&&this._initKernels(t),this._mapNode.value=t;let{_rowKernel:n,_marginalKernel:l}=this;e.compute(n.kernel,n.getDispatchSize(i+1)),e.compute(l.kernel,[1,1,1])}dispose(){super.dispose(),this._rowKernel?.dispose(),this._marginalKernel?.dispose(),this._rowKernel=null,this._marginalKernel=null}_initKernels(e){let t=ne(e),r=ki(this).toReadWrite(),i=p`
			fn readCdfEntry( i: u32 ) -> f32 {

				let width = textureDimensions( ${r} ).x;
				return textureLoad( ${r}, vec2u( i % width, i / width ) ).r;

			}
		`,s=p`
			fn writeCdfEntry( i: u32, value: f32 ) -> void {

				let width = textureDimensions( ${r} ).x;
				textureStore( ${r}, vec2u( i % width, i / width ), vec4f( value ) );

			}
		`,n=p`
			fn getPatchWeight( cell: vec2u ) -> f32 {

				let height = ${jt}( ${t}, cell.y + 1u ) - ${jt}( ${t}, cell.y );
				return height * dot( ${gs}( ${t}, cell ), vec4f( 0.25 ) );

			}
		`,l=p`
			fn compute( globalId: vec3u ) -> void {

				let size = textureDimensions( ${t} );
				let row = globalId.x;
				if ( row > size.y ) {

					return;

				}

				var total = 0.0;
				for ( var x = 0u; x < size.x; x ++ ) {

					total += ${n}( vec2u( x, row ) );

				}

				// an all black row is never picked, so its CDF is left at zero
				let rowStart = size.y + 2u + row * ( size.x + 1u );
				var sum = 0.0;
				${s}( rowStart, 0.0 );
				for ( var x = 0u; x < size.x; x ++ ) {

					sum += ${n}( vec2u( x, row ) );
					${s}( rowStart + x + 1u, select( 0.0, sum / total, total > 0.0 ) );

				}

				${s}( row + 1u, total );

			}
		`,a=p`
			fn compute( globalId: vec3u ) -> void {

				if ( globalId.x != 0u ) {

					return;

				}

				let size = textureDimensions( ${t} );
				var total = 0.0;
				for ( var y = 0u; y <= size.y; y ++ ) {

					total += ${i}( y + 1u );

				}

				var sum = 0.0;
				${s}( 0u, 0.0 );
				for ( var y = 0u; y <= size.y; y ++ ) {

					sum += ${i}( y + 1u );
					${s}( y + 1u, select( 0.0, sum / total, total > 0.0 ) );

				}

				${s}( size.y + 2u + ( size.y + 1u ) * ( size.x + 1u ), total );

			}
		`;this._mapNode=t,this._rowKernel=new W(l({globalId:q}),{workgroupSize:[64]}),this._marginalKernel=new W(a({globalId:q}),{workgroupSize:[1]})}};var To=class{constructor(){let e=new xe(new Uint8Array(4),1,1);e.minFilter=be,e.magFilter=be,e.needsUpdate=!0,this.defaultMap=e,this.cdfTexture=new So,this.mapNode=ne(e),this.mapSampler=Yt(this.mapNode),this.cdfTextureNode=ne(this.cdfTexture).setName("envCdf"),this.rotationNode=R(new Xt),this.intensityNode=R(1),this._initFns()}updateFrom(e,t){this.mapNode.value=t,this.cdfTexture.generate(e,t)}dispose(){this.defaultMap.dispose(),this.cdfTexture.dispose()}_initFns(){let{mapNode:e,mapSampler:t,cdfTextureNode:r,rotationNode:i,intensityNode:s}=this;this.getTotalSum=p`
			fn getEnvTotalSum() -> f32 {

				let resolution = textureDimensions( ${e} );
				return ${ps}( ${r}, resolution.y + 2u + ( resolution.y + 1u ) * ( resolution.x + 1u ) );

			}
		`;let n=p`
			${[X]}
			fn sampleEnvLinear( u: f32, a: f32, b: f32 ) -> f32 {

				let denominator = a + sqrt( mix( a * a, b * b, u ) );
				return select( u, min( u * ( a + b ) / denominator, ONE_MINUS_EPSILON ), denominator > 0.0 );

			}
		`,l=p`
			fn getEnvPatchPdf( corners: vec4f, local: vec2f, uv: vec2f ) -> f32 {

				// the bilinear weight over the total is the pdf over the map in texels
				let weight = mix( mix( corners.x, corners.y, local.x ), mix( corners.z, corners.w, local.x ), local.y );
				let total = ${this.getTotalSum}();
				let resolution = vec2f( textureDimensions( ${e} ) );

				// the equirect projection stretches the map by 1 / sin( theta ) over the sphere
				let sinTheta = sin( ${Oe} * uv.y );
				let isValid = sinTheta > 0.0 && total > 0.0;
				return select( 0.0, weight * resolution.x * resolution.y / ( total * 2.0 * ${Oe} * ${Oe} * sinTheta ), isValid );

			}
		`;this.sampleColor=p`
			fn sampleEnv( direction: vec3f ) -> vec4f {

				let sampleDir = ${i} * direction;
				let mapUv = ${fi}( sampleDir );
				let col = textureSampleLevel( ${e}, ${t}, mapUv, 0 );

				return vec4f( ${s} * col.rgb, col.a );

			}
		`,this.sampleDir=p`
			fn sampleEnvDir( r: vec2f ) -> ${Va} {

				var result: ${Va};

				// pick a patch: the marginal CDF picks its row and that row's CDF picks its column. Where each random
				// value falls between its two CDF entries is kept as a fraction, to place the sample within the patch
				let resolution = textureDimensions( ${e} );
				var rowFraction = 0.0;
				var columnFraction = 0.0;
				let row = ${bl}( ${r}, r.x, 0u, resolution.y + 1u, &rowFraction );
				let column = ${bl}( ${r}, r.y, resolution.y + 2u + row * ( resolution.x + 1u ), resolution.x, &columnFraction );
				let cell = vec2u( column, row );

				// place the sample within the patch in proportion to its bilinear weight, from 0 to 1 on each axis: its
				// height from the summed top and bottom corner weights, then its position across at that height
				let corners = ${gs}( ${e}, cell );
				var local: vec2f;
				local.y = ${n}( rowFraction, corners.x + corners.y, corners.z + corners.w );
				local.x = ${n}( columnFraction, mix( corners.x, corners.z, local.y ), mix( corners.y, corners.w, local.y ) );

				// the sample's position in texels. Patch column "column" starts at texel center "column", so the last
				// column wraps around the seam
				let position = vec2f(
					f32( column ) + 0.5 + local.x,
					mix( ${jt}( ${e}, row ), ${jt}( ${e}, row + 1u ), local.y ),
				);
				let uv = vec2f( fract( position.x / f32( resolution.x ) ), position.y / f32( resolution.y ) );

				let direction = ${Kf}( uv );
				let color = textureSampleLevel( ${e}, ${t}, uv, 0 ).rgb;

				result.direction = transpose( ${i} ) * direction;
				result.color = color * ${s};
				result.pdf = ${l}( corners, local, uv );

				return result;

			}
		`,this.getWeight=p`
			fn getEnvWeight() -> f32 {

				let resolution = textureDimensions( ${e} );
				return ${s} * ${Oe} * ${Oe} * ${this.getTotalSum}() / ( 2.0 * f32( resolution.x * resolution.y ) );

			}
		`,this.getDirPdf=p`
			fn getEnvDirPdf( direction: vec3f ) -> f32 {

				// the patch holding the direction, and where in it the direction falls from 0 to 1 on each axis. Patch
				// column "x" starts at texel center "x", so directions left of texel center 0 fall in the last column
				let rotatedDir = ${i} * direction;
				let mapUv = ${fi}( rotatedDir );
				let resolution = textureDimensions( ${e} );
				let x = mapUv.x * f32( resolution.x ) - 0.5;
				let y = mapUv.y * f32( resolution.y );
				let column = u32( floor( x ) + f32( resolution.x ) ) % resolution.x;
				let row = min( u32( y + 0.5 ), resolution.y );
				let start = ${jt}( ${e}, row );
				let end = ${jt}( ${e}, row + 1u );
				let local = vec2f( x - floor( x ), saturate( ( y - start ) / ( end - start ) ) );

				return ${l}( ${gs}( ${e}, vec2u( column, row ) ), local, mapUv );

			}
		`}};var Od=8,kd=6,lp=15,cp=65535,wo=8,Io=3,up=4,Hd=7,_o=class extends ir{constructor(e,t){super(),this.triangleBounds=e,this.trianglePowers=t,this.primitiveBuffer=new Uint32Array(e.length/6).map((r,i)=>i),this.primitiveBufferStride=1,this.init({strategy:0,targetLeafSize:1,_strictLeafSize:1,maxDepth:1/0,verbose:!1})}getRootRanges(){return[{offset:0,count:this.primitiveBuffer.length}]}writePrimitiveBounds(e,t,r){for(let i=0;i<6;i++)t[r+i]=this.triangleBounds[e*6+i]}packNodesBuffer(){let{trianglePowers:e,primitiveBuffer:t}=this,r=this._roots[0],i=new Float32Array(r),s=new Uint32Array(r),n=new Uint16Array(r),l=i.length/Od,a=new Float32Array(l*wo),u=new Uint32Array(e.length);for(let c=l-1;c>=0;c--){let f=c*Od,d=c*wo;for(let g=0;g<3;g++)a[d+g]=i[f+g],a[d+up+g]=i[f+3+g];if(n[f*2+lp]===cp){let g=s[f+kd],v=t[g];a[d+Io]=e[v],a[d+Hd]=-(v+1),u[v]=c}else{let g=c+1,v=c+s[f+kd],x=a[g*wo+Io],T=a[v*wo+Io];a[d+Io]=x+T,a[d+Hd]=v}}return{nodesBuffer:a,leafNodeIndices:u}}};var fp=8192,qt=class extends xe{constructor(e,t,r,i){let s=e.length/t,n=Math.min(Math.max(s,1),fp),l=Math.max(Math.ceil(s/n),1),a=new e.constructor(n*l*t);a.set(e),super(a,n,l,r,i),this.minFilter=st,this.magFilter=st,this.generateMipmaps=!1,this.needsUpdate=!0}};var dp=1e-20,Sl=new le,Ro=class{constructor(){this.triangleCountNode=R(0,"uint"),this.lightTreeTextureNode=ne(new qt(new Float32Array(0),4,Ue,ot)).setName("lightTree"),this.emissiveTrianglesTextureNode=ne(new qt(new Uint32Array(0),4,Nr,nt)).setName("emissiveTriangles"),this.firstTrianglesTextureNode=ne(new qt(new Uint32Array(0),2,ra,nt)).setName("firstEmissiveTriangles"),this._initFns()}update(e){if(e.bvh===null)return;let t=e.getAllObjectInfo(),r=new Uint32Array(t.length*2),i=[],s=0;t.forEach(d=>{let{objectIndex:h,primitiveOffset:g,primitiveCount:v,visible:x}=d,T=e.shadingModel.getEmissiveLuminance(e.getMaterial(d));T>0&&x&&(r[h*2]=s+1,r[h*2+1]=g,i.push({objectIndex:h,luminance:T}),s+=v)});let n=new Uint32Array(s*4),l=new Float32Array(n.buffer),a=new Float32Array(s*6),u=new Float32Array(s),c=0;i.forEach(({objectIndex:d,luminance:h})=>{e.forEachTriangle(d,(g,v)=>{let x=g.getArea();n[c*4]=d,n[c*4+1]=v,l[c*4+3]=x,u[c]=x*h,Sl.makeEmpty().expandByPoint(g.a).expandByPoint(g.b).expandByPoint(g.c),Sl.min.toArray(a,c*6),Sl.max.toArray(a,c*6+3),c++})});let f=new Float32Array(0);if(s>0){let{nodesBuffer:d,leafNodeIndices:h}=new _o(a,u).packNodesBuffer();h.forEach((g,v)=>n[v*4+2]=g),f=d}this.dispose(),this.triangleCountNode.value=s,this.lightTreeTextureNode.value=new qt(f,4,Ue,ot),this.emissiveTrianglesTextureNode.value=new qt(n,4,Nr,nt),this.firstTrianglesTextureNode.value=new qt(r,2,ra,nt)}dispose(){this.lightTreeTextureNode.value.dispose(),this.emissiveTrianglesTextureNode.value.dispose(),this.firstTrianglesTextureNode.value.dispose()}_initFns(){let{lightTreeTextureNode:e,emissiveTrianglesTextureNode:t,firstTrianglesTextureNode:r,triangleCountNode:i}=this,s=U("bvhData.storage.objects"),n=L("bvhData.fns.getTriangleIndices"),l=L("bvhData.fns.getVertexPosition"),a=L("shadingModel.fns.getHitEmission"),u=L("shadingModel.fns.getHitOpacity"),c=p`
			fn readLightTreeNode( nodeIndex: u32 ) -> ${ni} {

				let firstTexel = ${il}( ${e}, nodeIndex * 2u );
				let secondTexel = ${il}( ${e}, nodeIndex * 2u + 1u );

				// negative for a leaf
				let childOrTriangle = secondTexel.w;

				var node: ${ni};
				node.boundsMin = firstTexel.xyz;
				node.power = firstTexel.w;
				node.boundsMax = secondTexel.xyz;
				node.isLeaf = childOrTriangle < 0.0;
				if ( node.isLeaf ) {

					node.emissiveTriangleIndex = u32( - childOrTriangle - 1.0 );

				} else {

					node.firstChildIndex = nodeIndex + 1u;
					node.secondChildIndex = u32( childOrTriangle );

				}

				return node;

			}
		`,f=p`
			fn readEmissiveTriangle( emissiveTriangleIndex: u32 ) -> ${Ua} {

				let texel = ${sl}( ${t}, emissiveTriangleIndex );

				var triangle: ${Ua};
				triangle.objectIndex = texel.x;
				triangle.triangleIndex = texel.y;
				triangle.leafNodeIndex = texel.z;
				triangle.area = bitcast<f32>( texel.w );
				return triangle;

			}
		`,d=p`
			fn getEmissiveTriangleIndex( objectIndex: u32, triangleIndex: u32 ) -> i32 {

				let texel = vec2i( ${sl}( ${r}, objectIndex ).xy );
				let firstEmissiveTriangleIndex = texel.x - 1;
				let firstTriangleIndex = texel.y;
				if ( firstEmissiveTriangleIndex < 0 ) {

					return - 1;

				}

				return firstEmissiveTriangleIndex + i32( triangleIndex ) - firstTriangleIndex;

			}
		`,h=p`
			fn getLightTreeNodeImportance( node: ${ni}, position: vec3f ) -> f32 {

				let toCenter = ( node.boundsMin + node.boundsMax ) * 0.5 - position;
				let boundsSize = node.boundsMax - node.boundsMin;
				let distSq = dot( toCenter, toCenter );
				let radiusSq = dot( boundsSize, boundsSize ) * 0.25;
				return node.power / max( max( distSq, radiusSq ), ${dp} );

			}
		`,g=p`
			fn getFirstChildChance( firstChild: ${ni}, secondChild: ${ni}, position: vec3f ) -> f32 {

				let firstImportance = ${h}( firstChild, position );
				let secondImportance = ${h}( secondChild, position );
				let totalImportance = firstImportance + secondImportance;
				if ( totalImportance <= 0.0 ) {

					return - 1.0;

				}

				return firstImportance / totalImportance;

			}
		`;this.getWeight=p`
			fn getEmissiveWeight( position: vec3f ) -> f32 {

				if ( ${i} == 0u ) {

					return 0.0;

				}

				return ${h}( ${c}( 0u ), position );

			}
		`,this.sample=p`
			fn sampleEmissiveTriangle( position: vec3f, ruv: vec3f ) -> ${Ie} {

				var lightRec: ${Ie};

				// pick a leaf by walking down the tree, rescaling the random number to reuse it at each node
				var node = ${c}( 0u );
				var trianglePdf = 1.0;
				var random = ruv.x;
				while ( ! node.isLeaf ) {

					let firstChild = ${c}( node.firstChildIndex );
					let secondChild = ${c}( node.secondChildIndex );
					let firstChildChance = ${g}( firstChild, secondChild, position );
					if ( firstChildChance < 0.0 ) {

						return lightRec;

					}

					if ( random < firstChildChance ) {

						node = firstChild;
						trianglePdf *= firstChildChance;
						random = random / firstChildChance;

					} else {

						node = secondChild;
						trianglePdf *= 1.0 - firstChildChance;
						random = ( random - firstChildChance ) / ( 1.0 - firstChildChance );

					}

				}

				// get the triangle of the leaf
				let triangle = ${f}( node.emissiveTriangleIndex );
				let objectInfo = ${s}[ triangle.objectIndex ];
				let indices = ${n}( triangle.triangleIndex, objectInfo.indexOffset );
				let a = ${l}( indices.x, objectInfo.attributesOffset );
				let b = ${l}( indices.y, objectInfo.attributesOffset );
				let c = ${l}( indices.z, objectInfo.attributesOffset );
				let triangleNormal = normalize( ( transpose( objectInfo.inverseMatrixWorld ) * vec4f( cross( b - a, c - a ), 0.0 ) ).xyz );

				// pick a point uniformly over the triangle's area
				let sqrtRandom = sqrt( ruv.y );
				let barycoord = vec3f( 1.0 - sqrtRandom, ruv.z * sqrtRandom, ( 1.0 - ruv.z ) * sqrtRandom );
				let localPoint = barycoord.x * a + barycoord.y * b + barycoord.z * c;
				let lightPoint = ( objectInfo.matrixWorld * vec4f( localPoint, 1.0 ) ).xyz;

				let toPosition = position - lightPoint;
				let distSq = dot( toPosition, toPosition );
				let cosLight = dot( triangleNormal, toPosition ) * inverseSqrt( distSq );
				let side = select( - 1.0, 1.0, cosLight > 0.0 );

				// get the light emitted toward the position, scaled by the surface's opacity
				let opacity = ${u}( objectInfo.materialIndex, objectInfo.color.a, indices, objectInfo.attributesOffset, barycoord, side );
				let emission = opacity * ${a}(
					triangle.objectIndex, indices, barycoord, side, triangleNormal * side, toPosition * inverseSqrt( distSq ),
				);
				if ( triangle.area <= 0.0 || distSq <= 0.0 || cosLight == 0.0 || all( emission == vec3f( 0.0 ) ) ) {

					return lightRec;

				}

				${mi}( &lightRec, position, lightPoint, triangleNormal );
				lightRec.emission = emission;
				lightRec.lightType = ${ul};

				// convert the pdf from the triangle's area to solid angle
				lightRec.pdf = trianglePdf / triangle.area * distSq / abs( cosLight );
				return lightRec;

			}
		`,this.getPdf=p`
			fn getEmissiveTrianglePdf( position: vec3f, lightPoint: vec3f, triangleNormal: vec3f, objectIndex: u32, triangleIndex: u32 ) -> f32 {

				if ( ${i} == 0u ) {

					return 0.0;

				}

				let emissiveTriangleIndex = ${d}( objectIndex, triangleIndex );
				if ( emissiveTriangleIndex < 0 ) {

					return 0.0;

				}

				let triangle = ${f}( u32( emissiveTriangleIndex ) );
				let toPosition = position - lightPoint;
				let distSq = dot( toPosition, toPosition );
				let cosLight = abs( dot( triangleNormal, toPosition ) ) * inverseSqrt( distSq );
				if ( triangle.area <= 0.0 || distSq <= 0.0 || cosLight <= 0.0 ) {

					return 0.0;

				}

				// walk down the tree to the triangle's leaf. Nodes before the second child are under the first child
				var node = ${c}( 0u );
				var trianglePdf = 1.0;
				while ( ! node.isLeaf ) {

					let firstChild = ${c}( node.firstChildIndex );
					let secondChild = ${c}( node.secondChildIndex );
					let firstChildChance = ${g}( firstChild, secondChild, position );
					if ( firstChildChance < 0.0 ) {

						return 0.0;

					}

					if ( triangle.leafNodeIndex < node.secondChildIndex ) {

						node = firstChild;
						trianglePdf *= firstChildChance;

					} else {

						node = secondChild;
						trianglePdf *= 1.0 - firstChildChance;

					}

				}

				// convert the pdf from the triangle's area to solid angle
				return trianglePdf / triangle.area * distSq / cosLight;

			}
		`}};function zd(o){let e=0;if(o.byteLength!==0){let t=new Uint8Array(o);for(let r=0;r<o.byteLength;r++){let i=t[r];e=(e<<5)-e+i,e|=0}}return e}var Tl=6,hp=11,mp=0,pp=1,gp=2,xp=3,yp=4,ht=new P,ze=new P,Vd=new H,Mi=new zl,Ud=new P,$t=new P,vp=new P(0,1,0),$o=class{constructor(){let e=new xe(new Float32Array(4),1,1);e.format=Ue,e.type=ot,e.wrapS=gr,e.wrapT=gr,e.generateMipmaps=!1,e.minFilter=st,e.magFilter=st,this.tex=e,this.count=0}updateFrom(e,t=[]){let r=this.tex,i=Math.max(e.length*Tl,1),s=Math.ceil(Math.sqrt(i));r.image.width!==s&&(r.dispose(),r.image.data=new Float32Array(s*s*4),r.image.width=s,r.image.height=s);let n=r.image.data;for(let a=0,u=e.length;a<u;a++){let c=e[a],f=a*Tl*4,d=0;for(let g=0;g<Tl*4;g++)n[f+g]=0;c.getWorldPosition(ze),n[f+d++]=ze.x,n[f+d++]=ze.y,n[f+d++]=ze.z;let h=mp;if(c.isRectAreaLight&&c.isCircular?h=pp:c.isSpotLight?h=gp:c.isDirectionalLight||c.isSunLight?h=xp:c.isPointLight&&(h=yp),n[f+d++]=h,n[f+d++]=c.color.r,n[f+d++]=c.color.g,n[f+d++]=c.color.b,n[f+d++]=c.intensity,c.getWorldQuaternion(Mi),c.isRectAreaLight)ht.set(c.width,0,0).applyQuaternion(Mi),n[f+d++]=ht.x,n[f+d++]=ht.y,n[f+d++]=ht.z,d++,ze.set(0,c.height,0).applyQuaternion(Mi),n[f+d++]=ze.x,n[f+d++]=ze.y,n[f+d++]=ze.z,n[f+d++]=ht.cross(ze).length()*(c.isCircular?Math.PI/4:1);else if(c.isSpotLight){let g=c.radius||0;Ud.setFromMatrixPosition(c.matrixWorld),$t.setFromMatrixPosition(c.target.matrixWorld),Vd.lookAt(Ud,$t,vp),Mi.setFromRotationMatrix(Vd),ht.set(1,0,0).applyQuaternion(Mi),n[f+d++]=ht.x,n[f+d++]=ht.y,n[f+d++]=ht.z,d++,ze.set(0,1,0).applyQuaternion(Mi),n[f+d++]=ze.x,n[f+d++]=ze.y,n[f+d++]=ze.z,n[f+d++]=Math.PI*g*g,n[f+d++]=g,n[f+d++]=c.decay,n[f+d++]=c.distance,n[f+d++]=Math.cos(c.angle),n[f+d++]=Math.cos(c.angle*(1-c.penumbra)),n[f+d++]=c.iesMap?t.indexOf(c.iesMap):-1}else if(c.isPointLight){let g=ht.setFromMatrixPosition(c.matrixWorld);n[f+d++]=g.x,n[f+d++]=g.y,n[f+d++]=g.z,d++,d+=4,d+=1,n[f+d++]=c.decay,n[f+d++]=c.distance}else if(c.isDirectionalLight){let g=ht.setFromMatrixPosition(c.matrixWorld),v=ze.setFromMatrixPosition(c.target.matrixWorld);$t.subVectors(g,v).normalize(),n[f+d++]=$t.x,n[f+d++]=$t.y,n[f+d++]=$t.z}else c.isSunLight&&($t.setFromMatrixPosition(c.matrixWorld).normalize(),n[f+d++]=$t.x,n[f+d++]=$t.y,n[f+d++]=$t.z);n[f+hp]=c.visibleToCameraRays?1:0}this.count=e.length;let l=zd(n.buffer);return this.hash!==l?(this.hash=l,r.needsUpdate=!0,!0):!1}};var Do=class extends $o{constructor(){super(),this.envInfo=new To,this.emissiveTriangles=new Ro,this.countNode=R(this.count,"uint"),this.buffer=new N(new Float32Array(2*kt.getLength()),kt.getLength()),this.bufferNode=E(this.buffer,kt).toReadOnly().setName("lights"),this.iesAtlas=new Fi({type:pt},"Ies"),this._initFns()}updateFrom(e,t){let r=Array.from(new Set(t.map(u=>u.iesMap).filter(u=>u)));super.updateFrom(t,r),this.iesAtlas.setTextures(e,r);let i=kt.getLength(),s=this.count,n=Math.max(s,2);this.buffer.array.length!==n*i&&(this.buffer.dispose(),this.buffer=new N(new Float32Array(n*i),i),this.bufferNode.value=this.buffer);let l=this.tex.image.data;this.buffer.array.set(l.subarray(0,s*i));let a=new Int32Array(this.buffer.array.buffer);for(let u=0;u<s;u++){let c=u*i;a[c+3]=Math.round(l[c+3]),a[c+11]=Math.round(l[c+11]),a[c+21]=Math.round(l[c+21])}this.buffer.needsUpdate=!0,this.countNode.value=this.count}_initFns(){let{bufferNode:e,countNode:t,iesAtlas:r,envInfo:i,emissiveTriangles:s}=this;this.isLightVisibleToCamera=p`
			fn isLightVisibleToCamera( index: u32 ) -> bool {

				return ${e}[ index ].visibleToCameraRays != 0;

			}
		`,this.getLightWeight=p`
			fn getLightWeight( index: u32, position: vec3f ) -> f32 {

				let light = ${e}[ index ];
				let power = ${qf}( light.color * light.intensity );
				if ( light.lightType == ${ol} ) {

					// the most any point on the spot's disc lights the position. Ies profiles are not
					// evaluated here
					let nearest = ${ed}( light, position );
					var attenuation = 1.0;
					if ( light.iesProfile < 0 ) {

						attenuation = ${fl}( light.coneCos, light.penumbraCos, nearest.x );

					}

					return power * attenuation * ${An}( nearest.y, light.distance, light.decay );

				} else if ( light.lightType == ${ll} ) {

					// the point light's world position is packed into the u slot
					let dist = length( light.u - position );
					return power * ${An}( dist, light.distance, light.decay );

				} else if ( light.lightType == ${al} ) {

					return power;

				} else {

					let toLight = light.position - position;
					let distSq = dot( toLight, toLight );
					if ( distSq == 0.0 ) {

						return 0.0;

					}

					// area lights only emit from their front face, and the distance is held above the size
					// of the light so positions on or near it do not dominate
					let normal = normalize( cross( light.u, light.v ) );
					let cosTheta = dot( toLight, normal ) * inverseSqrt( distSq );
					return power * light.area * max( cosTheta, 0.0 ) / max( distSq, light.area );

				}

			}
		`,this.getLightsWeight=p`
			fn getLightsWeight( position: vec3f ) -> f32 {

				var total = ${i.getWeight}();
				${O("EMISSIVE_TRIANGLES")`total += ${s.getWeight}( position );`}
				for ( var i = 0u; i < ${t}; i ++ ) {

					total += ${this.getLightWeight}( i, position );

				}

				return total;

			}
		`,this.getEnvironmentPdf=p`
			fn getEnvironmentPdf( position: vec3f, direction: vec3f ) -> f32 {

				let envWeight = ${i.getWeight}();
				if ( envWeight <= 0.0 ) {

					return 0.0;

				}

				return ${i.getDirPdf}( direction ) * envWeight / ${this.getLightsWeight}( position );

			}
		`,this.selectLight=p`
			fn selectLight( position: vec3f, r: f32, selectionPdf: ptr<function, f32> ) -> u32 {

				let count = ${t};
				let envWeight = ${i.getWeight}();
				let totalWeight = ${this.getLightsWeight}( position );
				if ( totalWeight <= 0.0 ) {

					*selectionPdf = 0.0;
					return 0u;

				}

				let targetWeight = r * totalWeight;
				var accumulated = 0.0;

				// choose the emissive triangles
				${O("EMISSIVE_TRIANGLES")`
					let emissiveWeight = ${s.getWeight}( position );
					if ( targetWeight < emissiveWeight ) {

						*selectionPdf = emissiveWeight / totalWeight;
						return count + 1u;

					}

					accumulated = emissiveWeight;
				`}

				var lastWeighted = 0u;
				var index = count;
				for ( var i = 0u; i < count; i ++ ) {

					let lightWeight = ${this.getLightWeight}( i, position );
					accumulated += lightWeight;
					if ( lightWeight > 0.0 ) {

						lastWeighted = i;

					}

					if ( targetWeight < accumulated ) {

						index = i;
						break;

					}

				}

				// rounding can carry the target past the last light when there is no environment
				if ( index == count && envWeight <= 0.0 ) {

					index = lastWeighted;

				}

				var weight = envWeight;
				if ( index < count ) {

					weight = ${this.getLightWeight}( index, position );

				}

				*selectionPdf = weight / totalWeight;
				return index;

			}
		`,this.randomLightSample=p`
			fn randomLightSample( lightIndex: u32, rayOrigin: vec3f, ruv: vec2f ) -> ${Ie} {

				let light = ${e}[ lightIndex ];

				var result: ${Ie};
				if ( light.lightType == ${ol} ) {

					result = ${Jf}( light, rayOrigin, ruv );

					let spotNormal = normalize( cross( light.u, light.v ) );
					let cosTheta = dot( result.direction, spotNormal );
					var spotAttenuation: f32;
					if ( light.iesProfile >= 0 ) {

						// half a texel of the profile's tile in the atlas
						let texelInset = 0.5 / ${r.getTextureSize}( light.iesProfile );

						// tilt spans [ 0, 180 ]deg inset to the texel centers, twist covers [ 0, 359 ]deg and wraps
						let tiltAngle = mix( texelInset.x, 1.0 - texelInset.x, acos( cosTheta ) / PI );
						let twistAngle = ( atan2( dot( result.direction, light.v ), dot( result.direction, light.u ) ) + PI ) / ( 2.0 * PI ) + texelInset.y;
						let packedProfile = ( 1 << 25 ) | light.iesProfile;
						spotAttenuation = ${r.sampleTexel}( vec2f( tiltAngle, twistAngle ), packedProfile, 0.0 ).r;

					} else {

						spotAttenuation = ${fl}( light.coneCos, light.penumbraCos, cosTheta );

					}

					result.emission *= spotAttenuation;

				} else if ( light.lightType == ${ll} ) {

					// the point light's world position is packed into the u slot
					let lightRay = light.u - rayOrigin;
					let lightDist = length( lightRay );
					let cutoffDistance = light.distance;
					var distanceFalloff = 1.0 / max( pow( lightDist, light.decay ), 0.01 );
					if ( cutoffDistance > 0.0 ) {

						let window = clamp( 1.0 - pow( lightDist / cutoffDistance, 4.0 ), 0.0, 1.0 );
						distanceFalloff *= window * window;

					}

					${mi}( &result, rayOrigin, light.u, lightRay );
					result.pdf = 1.0;
					result.emission = light.color * light.intensity * distanceFalloff;
					result.lightType = light.lightType;

				} else if ( light.lightType == ${al} ) {

					// the directional light's direction is packed into the u slot
					result.dist = ${tt};
					result.direction = light.u;
					result.pdf = 1.0;
					result.emission = light.color * light.intensity;
					result.lightType = light.lightType;

				} else {

					result = ${Zf}( light, rayOrigin, ruv );

				}

				return result;

			}
		`,this.sampleLight=p`
			fn sampleLight( position: vec3f, random: vec4f ) -> ${Ie} {

				var lightRec: ${Ie};
				var selectionPdf = 0.0;
				let lightIndex = ${this.selectLight}( position, random.x, &selectionPdf );
				if ( selectionPdf <= 0.0 ) {

					return lightRec;

				}

				let environmentIndex = ${t};
				${O("EMISSIVE_TRIANGLES")`
					let emissiveTrianglesIndex = ${t} + 1u;
					if ( lightIndex == emissiveTrianglesIndex ) {

						lightRec = ${s.sample}( position, random.yzw );

					} else
				`}
				if ( lightIndex == environmentIndex ) {

					// the environment, sampled from its CDF, as a light of kind ENVIRONMENT
					let envSample = ${i.sampleDir}( random.zw );
					lightRec.direction = envSample.direction;
					lightRec.emission = envSample.color;
					lightRec.pdf = envSample.pdf;
					lightRec.dist = ${tt};
					lightRec.lightType = ${cl};

				} else {

					lightRec = ${this.randomLightSample}( lightIndex, position, random.zw );

				}

				lightRec.pdf *= selectionPdf;
				return lightRec;

			}
		`,this.intersectLightAtIndex=p`
			fn intersectLightAtIndex( rayOrigin: vec3f, rayDirection: vec3f, index: u32, lightRec: ptr<function, ${Ie}> ) -> bool {

				let light = ${e}[ index ];

				var u = light.u;
				var v = light.v;
				let normal = normalize( cross( u, v ) );

				// only front-facing area lights can be hit
				if ( dot( normal, rayDirection ) > 0.0 ) {

					u *= 1.0 / dot( u, u );
					v *= 1.0 / dot( v, v );

					var dist = - 1.0;
					if ( light.lightType == ${Fn} ) {

						dist = ${Xf}( light.position, normal, u, v, rayOrigin, rayDirection );

					} else if ( light.lightType == ${Mn} ) {

						dist = ${Yf}( light.position, normal, u, v, rayOrigin, rayDirection );

					}

					if ( dist > 0.0 ) {

						let cosTheta = dot( rayDirection, normal );
						lightRec.dist = dist;
						lightRec.pdf = ( dist * dist ) / ( light.area * cosTheta );
						lightRec.emission = light.color * light.intensity;
						lightRec.direction = rayDirection;
						lightRec.lightType = light.lightType;
						return true;

					}

				}

				return false;

			}
		`,this.getDirectLight=p`
			fn getDirectLight(
				lightPdf: f32, lightEmission: vec3f, lightType: i32, evalColor: vec3f, evalPdf: f32,
				transmittance: vec3f, skippedOcclusion: f32, throughput: vec3f, bounce: u32, maxBounces: u32,
			) -> vec3f {

				let isMISWeighted = ${Qf}( lightType ) && bounce < maxBounces;
				let misWeight = select( 1.0, mix( ${It}( lightPdf, evalPdf ), 1.0, skippedOcclusion ), isMISWeighted );
				let directLight = throughput * lightEmission * transmittance * evalColor * misWeight / lightPdf;
				return ${Re}( directLight, bounce );

			}
		`,this.getLightHits=p`
			fn getLightHits(
				origin: vec3f, direction: vec3f, start: f32, end: f32,
				throughput: vec3f, scatterPdf: f32, isMISWeighted: bool, bounce: u32,
			) -> vec4f {

				// NEE's total weight at the ray's origin
				var lightTotalWeight = 0.0;
				if ( isMISWeighted ) {

					lightTotalWeight = ${this.getLightsWeight}( origin );

				}

				var light = vec3f( 0.0 );
				var didHit = false;
				for ( var i = 0u; i < ${t}; i ++ ) {

					if ( bounce == 0u && ! ${this.isLightVisibleToCamera}( i ) ) {

						continue;

					}

					var lightRec: ${Ie};
					if ( ${this.intersectLightAtIndex}( origin, direction, i, &lightRec ) && lightRec.dist > start && lightRec.dist < end ) {

						var misWeight = 1.0;
						if ( isMISWeighted ) {

							let selectionPdf = ${this.getLightWeight}( i, origin ) / lightTotalWeight;
							misWeight = ${It}( scatterPdf, lightRec.pdf * selectionPdf );

						}

						light += ${Re}( lightRec.emission * throughput * misWeight, bounce );
						didHit = true;

					}

				}

				return vec4f( light, select( 0.0, 1.0, didHit ) );

			}
		`,this.getEmissiveHitWeight=p`
			fn getEmissiveHitWeight(
				origin: vec3f, position: vec3f, normal: vec3f, objectIndex: u32, triangleIndex: u32, scatterPdf: f32,
			) -> f32 {

				${O("EMISSIVE_TRIANGLES")`
					let trianglePdf = ${s.getPdf}( origin, position, normal, objectIndex, triangleIndex );
					if ( trianglePdf > 0.0 ) {

						let selectionPdf = ${s.getWeight}( origin ) / ${this.getLightsWeight}( origin );
						return ${It}( scatterPdf, trianglePdf * selectionPdf );

					}
				`}

				return 1.0;

			}
		`}dispose(){this.tex.dispose(),this.buffer.dispose(),this.iesAtlas.dispose(),this.envInfo.dispose(),this.emissiveTriangles.dispose()}};var Fo=class{get map(){return this.mapNode.value}set map(e){this.mapNode.value=e}get blur(){return this.blurNode.value}set blur(e){this.blurNode.value=e}get rotation(){return this.rotationNode.value}get intensity(){return this.intensityNode.value}set intensity(e){this.intensityNode.value=e}constructor(){let e=new xe(new Uint8Array([0,0,0,255]),1,1,Ue);e.minFilter=be,e.magFilter=be,e.wrapS=mt,e.wrapT=mt,e.generateMipmaps=!1,e.needsUpdate=!0,this.mapNode=ne(e),this.mapSampler=Yt(this.mapNode),this.blurNode=R(0),this.rotationNode=R(new H),this.intensityNode=R(1),this._initFns()}dispose(){this.map.dispose()}_initFns(){let{mapNode:e,mapSampler:t,blurNode:r,rotationNode:i,intensityNode:s}=this;this.sampleColor=p`
			fn sampleBackground( direction: vec3f, uv: vec2f ) -> vec4f {

				let rotatedDir = ( ${i} * vec4f( direction, 0.0 ) ).xyz;
				let offsetDir = ${Gf}( rotatedDir, uv ) * 0.5 * ${r};
				let sampleDir = normalize( rotatedDir + offsetDir );

				let mapUv = ${fi}( sampleDir );
				let col = textureSampleLevel( ${e}, ${t}, mapUv, 0 );

				return vec4f( ${s} * col.rgb, col.a );

			}
		`}};var Wd=Math.PI,Gd=Ms(([o])=>{let e=o.x.sub(.5),t=Se(1).sub(o.y),r=e.mul(2*Wd),i=t.mul(Wd),s=sa(i);return Hr(s.mul(na(r)),na(i),s.mul(sa(r)))});var wl=class extends Uc{constructor(){super(),this.envMapNode=zc(null,Gd(Ge())),this.colorNode=this.envMapNode,this.toneMapped=!1,this.depthWrite=!1,this.depthTest=!1}},Mo=class{constructor(e){this._renderer=e,this._quad=new Oi(new wl)}generate(e,t=null,r=null){if(!e.isCubeTexture)throw new Error("CubeToEquirectMaterial: Source can only be cube textures.");let i=e.images[0],s=this._renderer,n=this._quad;t===null&&(t=4*i.height),r===null&&(r=2*i.height);let l=new Lr(t,r,{type:ot,colorSpace:i.colorSpace,depthBuffer:!1});n.material.envMapNode.value=e;let a=s.getRenderTarget(),u=s.autoClear;s.autoClear=!0,s.setRenderTarget(l),n.render(s),s.setRenderTarget(a),s.autoClear=u;let c=l.texture;return c.minFilter=Bl,c.magFilter=be,c.wrapS=mt,c.wrapT=mt,c.mapping=ea,l}dispose(){this._quad.material.dispose()}};function Co(o){let e=new Uint16Array(o.length);for(let t=0,r=o.length;t<r;++t)e[t]=Bi.toHalfFloat(o[t]);return e}var Ao=class{constructor(e){this.onStop=e,this._called=!1,this._frame=null,this._check=()=>{if(!this._called){this._frame=null,this.onStop();return}this._called=!1,this._frame=requestAnimationFrame(this._check)}}markCalled(){this._called=!0,this._frame===null&&typeof requestAnimationFrame<"u"&&(this._frame=requestAnimationFrame(this._check))}dispose(){this._frame!==null&&(cancelAnimationFrame(this._frame),this._frame=null)}};var xs=new xr,bs=new H,jd=new H,Po=new H,qd=new $e,No=new ce,Kd=new Xt,Qd=new P,Xd=new P(0,0,1),Il=new Xl,bp={matrixWorld:bs,material:new Fs({side:Pr})},Yd=32,Sp=35,Tp=36,wp=40,ys=new G({matrixWorld:"mat4x4f",inverseMatrixWorld:"mat4x4f",visible:"uint",indexOffset:"uint",attributesOffset:"uint",materialIndex:"uint",visibleToShadowRays:"uint",_alignment0:"uint",_alignment1:"uint",_alignment2:"uint",color:"vec4f"},"PathTracerObjectRecord");function Ip(o,e){if(o.isBatchedMesh&&!o.getVisibleAt(e))return!1;for(let t=o;t;t=t.parent)if(t.visible===!1)return!1;return!0}var vs=new G({indices:"vec4u",normal:"vec3f",didHit:"bool",barycoord:"vec3f",objectIndex:"uint",fogDepth:"vec3f",side:"float",dist:"float",skippedOcclusion:"float",occlusion:"float"},"PathTracerIntersectionResult"),_l=new G({didHit:"bool",materialIndex:"uint",dist:"float",side:"float",minDist:"float"},"VolumeHit"),Ss=class extends dn{constructor(e,t,r={}){super(e,{attributes:{position:"vec3f",normal:"oct16",tangent:"oct16"},...r}),this.shadingModel=t,this.structs.objectRecord=ys,this.bvhMap=new Map}boxIntersectsMesh(e,t,r){let i=this.bvh.bvhMap.get(r)||[];for(let s=0;s<i.length;s++){let n=i[s];if(!n)continue;if(bs.copy(r.matrixWorld),(r.isInstancedMesh||r.isBatchedMesh)&&r.getMatrixAt(s,bs).premultiply(r.matrixWorld),jd.copy(bs).invert().multiply(t),No.set(e.min,e.max,jd),No.needsUpdate=!0,n.shapecast({intersectsBounds:u=>No.intersectsBox(u),intersectsTriangle:u=>No.intersectsTriangle(u)}))return!0;e.getCenter(Qd).applyMatrix4(t),Il.set(Qd,Xd),Il.firstHitOnly=!0;let a=n.raycastObject3D(bp,Il)[0];if(a&&(Kd.getNormalMatrix(bs),a.face.normal.applyMatrix3(Kd).dot(Xd)>0))return!0}return!1}updateUvAttributesFromScene(){let{attributes:e}=this,t=new Set(["color"]);delete e.color;for(let r=0;r<8;r++){let i=r===0?"uv":"uv"+r;delete e[i],t.add(i)}this.getRootObject().traverse(r=>{if(r.geometry)for(let i in r.geometry.attributes)t.has(i)&&(i==="color"?e[i]="4x16float":/^uv/.test(i)?e[i]="vec2f":e[i]="vec4f")})}updateUvSampleFunction(){let{structs:e,fns:t}=this,r=[],i=null;e.attributes.membersLayout.forEach(({name:s})=>{if(/^uv/.test(s)){let n=s==="uv"?0:Number(s.replace(/^uv/,""));r.push(`
					case ${n}u: {

						return vertexData.${s}.xy;

					}
				`),i===null&&(i=`vertexData.${s}.xy`)}}),t.getUvFromChannel=p`
			fn getUvFromChannel( vertexData: ${e.attributes}, packed: i32 ) -> vec2f {

				// the uv channel is packed into bits 22-24 of the "*Map" descriptor
				let channel = u32( ( packed >> 22 ) & 0x7 );
				switch ( channel ) {

					${r.join(`
`)}
					default: {

						return ${i??"vec2f( 0.0 )"};

					}

				}

			}
		`}updateColorSampleFn(){let{structs:e,fns:t}=this;!!e.attributes.membersLayout.find(({name:i})=>i==="color")?t.getColor=p`
				fn getColor( vertexData: ${e.attributes} ) -> vec4f {

					return vertexData.color;

				}
			`:t.getColor=p`
				fn getColor( vertexData: ${e.attributes} ) -> vec4f {

					return vec4f( 1.0 );

				}
			`}useTransparencyRaycastFn(){let{storage:e,fns:t}=this,r=L("shadingModel.fns.getHitOpacity"),i=L("shadingModel.fns.getHitTransmission"),s=L("shadingModel.fns.getMaterialMedium"),n=At().toVar("bvh_objectIndex"),l=Se(1).toVar("bvh_rayScalar"),a=p`
			fn rayBoundsDistance( ray: ${k}, bounds: ${Ce} ) -> f32 {

				let boundsMin = vec3( bounds.min[0], bounds.min[1], bounds.min[2] );
				let boundsMax = vec3( bounds.max[0], bounds.max[1], bounds.max[2] );

				// avoid 0 * infinity for rays parallel to a slab and on its boundary, as in three-mesh-bvh
				let parallel = ray.direction == vec3f( 0.0 );
				if ( any( parallel & ( ( ray.origin < boundsMin ) | ( ray.origin > boundsMax ) ) ) ) {

					return - 1.0;

				}

				let invDir = 1.0 / select( ray.direction, vec3f( 1.0 ), parallel );
				let tMinPlane = ( boundsMin - ray.origin ) * invDir;
				let tMaxPlane = ( boundsMax - ray.origin ) * invDir;

				// parallel axes never limit the slab interval
				const FLT_MAX = 3.402823e38;
				let tMinHit = select( min( tMinPlane, tMaxPlane ), vec3f( - FLT_MAX ), parallel );
				let tMaxHit = select( max( tMinPlane, tMaxPlane ), vec3f( FLT_MAX ), parallel );

				let t0 = max( max( tMinHit.x, tMinHit.y ), tMinHit.z );
				let t1 = min( min( tMaxHit.x, tMaxHit.y ), tMaxHit.z );

				let dist = max( t0, 0.0 );
				if ( t1 < dist ) {

					return - 1.0;

				}

				return dist * ${l};

			}
		`,u={shapeStruct:k,resultStruct:vs,boundsOrderFn:p`
				fn getBoundsOrder( ray: ${k}, splitAxis: u32, node: ${ct} ) -> bool {

					return ray.direction[ splitAxis ] >= 0.0;

				}
			`,intersectsBoundsFn:p`
				fn rayIntersectsBounds( ray: ${k}, bounds: ${Ce}, result: ptr<function, ${vs}> ) -> u32 {

					let dist = ${a}( ray, bounds );
					if ( dist < 0.0 ) {

						return 0u;

					} else if ( ray.maxDist > 0.0 && dist >= ray.maxDist ) {

						return 0u;

					} else if ( result.didHit && dist >= result.dist ) {

						return 0u;

					} else {

						return 1u;

					}

				}

			`,transformShapeFn:p`
				fn transformRay( ray: ptr<function, ${k}>, objectIndex: u32 ) -> bool {

					let toLocal = ${e.objects}[ objectIndex ].inverseMatrixWorld;
					ray.origin = ( toLocal * vec4f( ray.origin, 1.0 ) ).xyz;
					ray.direction = ( toLocal * vec4f( ray.direction, 0.0 ) ).xyz;

					let len = length( ray.direction );
					ray.direction /= len;
					${l} = 1.0 / len;
					${n} = objectIndex;
					return true;

				}
			`,transformResultFn:p`
				fn transformResult( hit: ptr<function, ${vs}>, objectIndex: u32 ) -> void {

					let toLocal = ${e.objects}[ objectIndex ].inverseMatrixWorld;
					hit.normal = normalize( ( transpose( toLocal ) * vec4f( hit.normal, 0.0 ) ).xyz );
					hit.objectIndex = objectIndex;

				}
			`,resetShapeFn:p`
				fn resetRayScalar( objectIndex: u32 ) -> void {

					${l} = 1.0;

				}
			`};t.raycastFirstHit=this.getShapecastFn({...u,name:"raycastFirstHit",intersectRangeFn:p`
				fn intersectRange( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${vs}> ) -> u32 {

					var didHit = false;
					for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

						let indices = ${t.getTriangleIndices}( ti, indexOffset );
						let a = ${t.getVertexPosition}( indices.x, attributesOffset );
						let b = ${t.getVertexPosition}( indices.y, attributesOffset );
						let c = ${t.getVertexPosition}( indices.z, attributesOffset );

						var triResult = ${Tt}( ray, a, b, c, 0.0 );
						triResult.dist *= ${l};
						if ( triResult.didHit && ( ray.maxDist <= 0.0 || triResult.dist < ray.maxDist ) && ( ! result.didHit || triResult.dist < result.dist ) ) {

							// partial opacity is resolved at surface processing, but faces on the side the material
							// doesn't render, fully transparent and alpha tested surfaces are skipped here
							let object = ${e.objects}[ ${n} ];
							let opacity = ${r}( object.materialIndex, object.color.a, indices, attributesOffset, triResult.barycoord, triResult.side );
							if ( opacity <= 0.0 ) {

								continue;

							}

							result.didHit = true;
							result.dist = triResult.dist;
							result.normal = triResult.normal;
							result.side = triResult.side;
							result.barycoord = triResult.barycoord;
							result.indices = vec4u( indices, ti );

							didHit = true;

						}

					}

					return select( ${0}u, ${1}u, didHit );

				}
			`}),t.raycastShadow=this.getShapecastFn({...u,name:"raycastShadow",intersectRangeFn:p`
				fn intersectShadowRange( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${vs}> ) -> u32 {

					for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

						let indices = ${t.getTriangleIndices}( ti, indexOffset );
						let a = ${t.getVertexPosition}( indices.x, attributesOffset );
						let b = ${t.getVertexPosition}( indices.y, attributesOffset );
						let c = ${t.getVertexPosition}( indices.z, attributesOffset );

						var triResult = ${Tt}( ray, a, b, c, 0.0 );
						triResult.dist *= ${l};
						if ( triResult.didHit && ( ray.maxDist <= 0.0 || triResult.dist < ray.maxDist ) ) {

							let object = ${e.objects}[ ${n} ];

							// pass fog volume boundaries, in any order: entering adds the fog's optical depth back from
							// the fog shadow distance, and leaving takes it away
							${O("FOG")`
								let medium = ${s}( object.materialIndex );
								if ( medium.fogVolume ) {

									let depth = medium.extinction * ( ${dl}( ray.maxDist ) - triResult.dist );
									result.fogDepth += select( - depth, depth, triResult.side > 0.0 );
									continue;

								}
							`}

							// faces on either side block the light, past fully transparent and alpha tested surfaces
							let opacity = ${r}( object.materialIndex, object.color.a, indices, attributesOffset, triResult.barycoord, 0.0 );
							if ( opacity <= 0.0 ) {

								continue;

							}

							// skip the objects not visible to shadow rays. Record the share of bsdf rays this face
							// would stop on the side the material renders: all of them if it's opaque, its opacity if
							// it's partially transparent, less the share it transmits, which bsdf rays pass
							if ( object.visibleToShadowRays == 0u ) {

								let sideOpacity = ${r}( object.materialIndex, object.color.a, indices, attributesOffset, triResult.barycoord, triResult.side );
								let transmission = ${i}( object.materialIndex, indices, attributesOffset, triResult.barycoord );
								result.skippedOcclusion += ( 1.0 - result.skippedOcclusion ) * sideOpacity * ( 1.0 - transmission );
								continue;

							}

							// pass partially transparent surfaces, each blocking its opacity's share of the light still
							// getting through, just as bsdf rays pass them by chance
							if ( opacity < 1.0 ) {

								result.occlusion += ( 1.0 - result.occlusion ) * opacity;
								continue;

							}

							// the first opaque hit ends the whole traversal
							result.didHit = true;
							return ${3}u;

						}

					}

					return ${0}u;

				}
			`}),t.raycastVolumeHit=this.getShapecastFn({name:"raycastVolumeHit",shapeStruct:k,resultStruct:_l,boundsOrderFn:u.boundsOrderFn,intersectsBoundsFn:p`
				fn volumeRayIntersectsBounds( ray: ${k}, bounds: ${Ce}, result: ptr<function, ${_l}> ) -> u32 {

					let dist = ${a}( ray, bounds );
					if ( dist < 0.0 || ( result.didHit && dist >= result.dist ) ) {

						return 0u;

					}

					return 1u;

				}
			`,intersectRangeFn:p`
				fn intersectVolumeRange( ray: ${k}, offset: u32, count: u32, indexOffset: u32, attributesOffset: u32, result: ptr<function, ${_l}> ) -> u32 {

					let object = ${e.objects}[ ${n} ];

					var didHit = false;
					for ( var ti = offset; ti < offset + count; ti = ti + 1u ) {

						let indices = ${t.getTriangleIndices}( ti, indexOffset );
						let a = ${t.getVertexPosition}( indices.x, attributesOffset );
						let b = ${t.getVertexPosition}( indices.y, attributesOffset );
						let c = ${t.getVertexPosition}( indices.z, attributesOffset );

						var triResult = ${Tt}( ray, a, b, c, 0.0 );
						triResult.dist *= ${l};
						if ( ! triResult.didHit || triResult.dist <= result.minDist || ( result.didHit && triResult.dist >= result.dist ) ) {

							continue;

						}

						// fully transparent and alpha tested surfaces on either side are passed
						let opacity = ${r}( object.materialIndex, object.color.a, indices, attributesOffset, triResult.barycoord, 0.0 );
						if ( opacity <= 0.0 ) {

							continue;

						}

						result.didHit = true;
						result.materialIndex = object.materialIndex;
						result.dist = triResult.dist;
						result.side = triResult.side;

						didHit = true;

					}

					return select( ${0}u, ${1}u, didHit );

				}
			`,transformShapeFn:p`
				fn transformVolumeRay( ray: ptr<function, ${k}>, objectIndex: u32 ) -> bool {

					let isVolume = ${s}( ${e.objects}[ objectIndex ].materialIndex ).volume;
					return isVolume && ${u.transformShapeFn}( ray, objectIndex );

				}
			`,resetShapeFn:u.resetShapeFn})}async update(){this.updateUvAttributesFromScene();let{bvh:e}=this;await super.update(),this.bvh!==e&&(this.updateUvSampleFunction(),this.updateColorSampleFn(),this.bvhMap.clear(),this.useTransparencyRaycastFn())}updateTransforms(){this.bvh!==null&&super.updateTransforms()}setShadingModel(e){this.shadingModel=e,this.updateMaterialIndices()}updateMaterialIndices(){let e=this.storage.objects.proxyNode;e!==null&&(this.getAllObjectInfo().forEach(t=>{this.writeMaterialData(t,t.objectIndex,e.value.array.buffer)}),e.value.needsUpdate=!0)}getMaterial({object:e,group:t}){let{material:r,geometry:i}=e;return Array.isArray(r)?r[i.groups[t].materialIndex]:r}_getObjectInfoAt(e){let t=this.storage.objects.proxyNode.value.array;return{...super._getObjectInfoAt(e),visible:t[e*ys.getLength()+Yd]!==0}}forEachTriangle(e,t){let{storage:r,attributeLayout:i}=this,{indexOffset:s,attributesOffset:n,primitiveOffset:l,primitiveCount:a}=this._getObjectInfoAt(e),u=r.geometry.proxyNode.value.array,c=new Float32Array(u.buffer,u.byteOffset,u.length),f=r.objects.proxyNode.value.array;Po.fromArray(new Float32Array(f.buffer,f.byteOffset,f.length),e*ys.getLength());let{stride:d,members:h}=i,g=n+h.find(({name:m})=>m==="position").offset,{a:v,b:x,c:T}=qd;for(let m=l;m<l+a;m++){let b=s+m*3;v.fromArray(c,g+u[b]*d).applyMatrix4(Po),x.fromArray(c,g+u[b+1]*d).applyMatrix4(Po),T.fromArray(c,g+u[b+2]*d).applyMatrix4(Po),t(qd,m)}}writeMaterialData(e,t,r){let{shadingModel:i}=this,{object:s,instanceId:n}=e,l=t*ys.getLength(),a=new Uint32Array(r),u=i.getMaterialIndex(this.getMaterial(e));a[l+Yd]=u!==-1&&Ip(s,n)?1:0,a[l+Sp]=u,s.isInstancedMesh&&s.instanceColor?(s.getColorAt(n,xs),xs.w=1):s.isBatchedMesh&&s._colorsTexture?s.getColorAt(n,xs):xs.setScalar(1),xs.toArray(new Float32Array(r),l+wp)}writeObjectRecord(e,t,r,i){super.writeObjectRecord(e,t,r,i),this.writeMaterialData(e,r,i);let s=new Uint32Array(i);s[r*ys.getLength()+Tp]=e.object.visibleToShadowRays===!1?0:1}getBVH(e,t,r){let{bvhMap:i}=this,s=super.getBVH(e,t,r);if(i.has(s)){let n=i.get(s);return Object.assign(r,n.range),n.bvh}else if(s.indirect){let n=new Or;n.attributes=s.geometry.attributes;let l;if(s.geometry.index)l=s.geometry.index.array.slice(r.start,r.count+r.start);else{let{start:u,count:c}=r;l=new Uint32Array(c);for(let f=0,d=r.count;f<d;f++)l[f]=u+f}n.index=new We(l,1),r.start=0;let a;if(s instanceof Lt){let u=s.mesh,c=new Gl(n);c.copy(u),c.matrixWorld.copy(u.matrixWorld).decompose(c.position,c.quaternion,c.scale),a=new Lt(c,{strategy:2,targetLeafSize:5})}else a=new Nt(n,{strategy:2,targetLeafSize:5});return i.set(s,{bvh:a,range:{...r}}),a}else return s}};var Eo=class extends Ye{set texture(e){this._texNode.value=e}set layer(e){this._layerUniform.value=e}constructor(){super(),this.blending=it,this._texNode=ne(new xe),this._layerUniform=R(0),this.colorNode=C(`
			fn atlasDebug( tex: texture_2d_array<f32>, coord: vec2f, layer: f32 ) -> vec4f {

				// flip y so texel origin shows at the top-left
				let dims = vec2f( textureDimensions( tex, 0 ).xy );
				let texel = vec2i( vec2f( coord.x, 1.0 - coord.y ) * dims );
				return textureLoad( tex, texel, i32( layer ), 0 );

			}
		`)(this._texNode,gt(Ge()),this._layerUniform)}};var Bo=class extends Ye{set texture(e){this._texNode.value=e}set minCount(e){this._minUniform.value=e}set maxCount(e){this._maxUniform.value=e}constructor(){super(),this.blending=it,this._texNode=ne(new xt(1,1)),this._minUniform=R(0),this._maxUniform=R(1);let e=p`
			fn sampleDensity( tex: texture_2d<u32>, coord: vec2f, minCount: f32, maxCount: f32 ) -> vec4f {

				let dims = vec2f( textureDimensions( tex, 0 ) );
				let texel = vec2i( coord * dims );

				// the high bits hold the ray state flags rather than part of the count
				let samples = textureLoad( tex, texel, 0 ).r & ${Ke}u;

				// stretched across the recorded range rather than from zero, otherwise a converged
				// image with counts bunched near the max reads as uniformly hot
				let range = max( maxCount - minCount, 1.0 );
				let t = clamp( ( f32( samples ) - minCount ) / range, 0.0, 1.0 );

				return vec4f( ${Ka}( t ), 1.0 );

			}
		`;this.colorNode=e(this._texNode,gt(Ge()),this._minUniform,this._maxUniform)}};var Lo=class extends Ye{set texture(e){this._texNode.value=e}set showNormal(e){this._showNormalUniform.value=e?1:0}constructor(){super(),this.blending=it,this._texNode=ne(Ht()),this._showNormalUniform=R(0,"uint");let e=p`
			fn auxDebug( tex: texture_2d_array<u32>, coord: vec2f, showNormal: u32 ) -> vec4f {

				// the rows are stored top down, so the quad's bottom up uv is flipped
				let texel = vec2u( vec2f( coord.x, 1.0 - coord.y ) * vec2f( textureDimensions( tex, 0 ) ) );
				var packed: vec3u;
				for ( var layer = 0u; layer < ${ke}u; layer ++ ) {

					packed[ layer ] = textureLoad( tex, texel, layer, 0 ).r;

				}

				let albedo = ${ja}( packed );
				let normal = ${qa}( packed );
				return vec4f( select( albedo, normal, showNormal == 1u ), 1.0 );

			}
		`;this.colorNode=e(this._texNode,gt(Ge()),this._showNormalUniform)}};function Zd(o,e){if(!o.index){let t=o.attributes.position.count,r=new Array(t);for(let i=0;i<t;i++)r[i]=i;o.setIndex(r)}if(!o.attributes.normal&&e&&e.includes("normal")&&o.computeVertexNormals(),!o.attributes.uv&&e&&e.includes("uv")){let t=o.attributes.position.count;o.setAttribute("uv",new We(new Float32Array(t*2),2,!1))}if(!o.attributes.uv2&&e&&e.includes("uv2")){let t=o.attributes.position.count;o.setAttribute("uv2",new We(new Float32Array(t*2),2,!1))}if(!o.attributes.tangent&&e&&e.includes("tangent"))if(o.attributes.uv&&o.attributes.normal)o.computeTangents();else{let t=o.attributes.position.count;o.setAttribute("tangent",new We(new Float32Array(t*4),4,!1))}if(!o.attributes.color&&e&&e.includes("color")){let t=o.attributes.position.count,r=new Float32Array(t*4);r.fill(1),o.setAttribute("color",new We(r,4))}}var Ci=class{constructor(e={},t=Me){let r={};return new Proxy({...e},{get(i,s){return r[s]||(r[s]=t(s,i)),r[s]},set(i,s,n){return i[s]=n,!0}})}};var Oo=class{constructor(){this._features={}}isUsed(e){return e in this._features}getUsedFeatures(){return Object.keys(this._features)}setUsed(e,t=!0){t===!1?delete this._features[e]:this._features[e]=!0}reset(){this._features={}}};function Jd(o){switch(o){case mt:return 0;case gr:return 1;case El:return 2;default:return 0}}var _p=new G({color:"vec3"},"Material"),Rp=new G({normal:"vec3f",color:"vec3f",emission:"vec3f",opacity:"f32"},"SurfaceRecord"),ko=class{constructor(){this.structs=new Ci({material:null,surfaceRecord:null}),this.storage=new Ci({materials:null}),this.fns=new Ci({sampleTexel:null,getTextureSize:null,getSurfaceRecord:null,bsdfSample:null,bsdfEvalPdf:null,getHitOpacity:null,getHitTransmission:null,getHitEmission:null,getMaterialMedium:null,applyDispersion:null,isAuxSurface:null,isMatte:null},ye),this.textureAtlas=new Fi,this.features=new Oo,this.materials=[],this.materialsMap=new Map,this.textures=[],this.texturesMap=new Map,this.materialGraphs=null,this.materialGraphOutputs=[],this.materialGraphProperties=[]}init(){}updateFunctions(){let{structs:e,fns:t,textureAtlas:r}=this;e.material=_p,e.surfaceRecord=Rp,t.sampleTexel=r.sampleTexel,t.getTextureSize=r.getTextureSize,t.getSurfaceRecord=p`

			fn getSurfaceRecord(
				material: ${e.material},
				objectColor: vec4f,
				vertexData: ${U("bvhData.structs.attributes")},
				hit: ${me},
				view: vec3f,
				blurRoughness: f32,
			) -> ${e.surfaceRecord} {

				var surf: ${e.surfaceRecord};
				surf.normal = hit.normal;
				surf.color = material.color * objectColor.rgb;
				surf.opacity = 1.0;
				return surf;

			}

		`,t.bsdfSample=p`

			fn bsdfSample( hit: ${me}, surf: ${e.surfaceRecord}, worldWo: vec3f ) -> ${he} {

				var record: ${he};

				let basis = ${_r}( surf.normal );
				let wo = normalize( worldWo * basis );
				let wi = ${Wf}( wo, ${pe}( ${bn} ) );
				record.color = surf.color * max( wi.z, 0.0 ) / PI;
				record.pdf = max( wi.z, 0.0 ) / PI;
				record.direction = normalize( basis * wi );

				return record;

			}

		`,t.bsdfEvalPdf=p`

			fn bsdfEvalPdf( hit: ${me}, surf: ${e.surfaceRecord}, worldWo: vec3f, worldWi: vec3f ) -> ${he} {

				var record: ${he};
				record.direction = worldWi;

				let cosine = max( dot( surf.normal, worldWi ), 0.0 );
				record.color = surf.color * cosine / PI;
				record.pdf = cosine / PI;

				return record;

			}

		`,t.getHitOpacity=p`

			fn getHitOpacity( materialIndex: u32, objectAlpha: f32, indices: vec3u, attributesOffset: u32, barycoord: vec3f, side: f32 ) -> f32 {

				return 1.0;

			}

		`,t.getHitTransmission=p`

			fn getHitTransmission( materialIndex: u32, indices: vec3u, attributesOffset: u32, barycoord: vec3f ) -> f32 {

				return 0.0;

			}

		`,t.getHitEmission=p`

			fn getHitEmission( objectIndex: u32, indices: vec3u, barycoord: vec3f, side: f32, faceNormal: vec3f, view: vec3f ) -> vec3f {

				return vec3f( 0.0 );

			}

		`,t.getMaterialMedium=p`

			fn getMaterialMedium( materialIndex: u32 ) -> ${si} {

				var medium: ${si};
				return medium;

			}

		`,t.applyDispersion=p`

			fn applyDispersion( surf: ptr<function, ${e.surfaceRecord}>, wavelength: f32 ) -> bool {

				return false;

			}

		`,t.isAuxSurface=p`

			fn isAuxSurface( surf: ${e.surfaceRecord}, scatterRec: ${he} ) -> bool {

				return true;

			}

		`,t.isMatte=p`

			fn isMatte( surf: ${e.surfaceRecord} ) -> bool {

				return false;

			}

		`}updateFeatures(){let{features:e}=this,t=e.getUsedFeatures().sort().join();return e.reset(),this.materials.forEach(r=>this.detectFeatures(r,e)),this.materialGraphs&&this.materialGraphs.graphs.length>0&&e.setUsed("MATERIAL_GRAPHS"),e.getUsedFeatures().sort().join()!==t}detectFeatures(){}getEmissiveLuminance(){return 0}updateTextures(e){let{materialGraphs:t}=this;t&&t.descriptorUniforms.forEach((r,i)=>{this.addTexture(i),r.value=this.getAtlasDescriptor(i)}),this.textureAtlas.setTextures(e,this.textures)}getTextureDescriptor(e,t){return t in e&&e[t]?(this.addTexture(e[t]),this.getAtlasDescriptor(e[t])):-1}addTexture(e){let{textures:t,texturesMap:r}=this,i=Di(e);r.has(i)||(r.set(i,t.length),t.push(e))}getAtlasDescriptor(e){let t=this.texturesMap.get(Di(e)),r=e.channel&7,i=Jd(e.wrapS),s=Jd(e.wrapT),n=e.magFilter===st?1:0;return(e.colorSpace===Ni?1:0)<<30|n<<29|s<<27|i<<25|r<<22|t&4194303}isVolumeMaterial(){return!1}writeTextureMatrixToArray(e,t,r,i){let s=e[t]&&e[t].isTexture?e[t]:null;if(s){s.matrixAutoUpdate&&s.updateMatrix();let n=s.matrix.elements;for(let l=0;l<3;l++)r[i+4*l+0]=n[3*l+0],r[i+4*l+1]=n[3*l+1],r[i+4*l+2]=n[3*l+2],r[i+4*l+3]=0}return 12}writeMaterialsBuffer(e){let t=this.structs.material.proxyNode.getLength(),r=new Float32Array(Math.max(e.length,2)*t);for(let i=0,s=e.length;i<s;i++){let n=e[i],l=i*t;r[l+0]="color"in n?n.color.r:1,r[l+1]="color"in n?n.color.g:1,r[l+2]="color"in n?n.color.b:1}return{materialData:new Int32Array(r.buffer)}}updateMaterials(e,t){let{materials:r,materialsMap:i,textures:s,texturesMap:n,structs:l}=this;if(i.clear(),r.length=0,n.clear(),s.length=0,e.traverse(x=>{x.material&&(Array.isArray(x.material)?x.material.forEach(T=>T&&v(T)):v(x.material))}),r.forEach((x,T)=>{i.set(x,T)}),this.storage.materials.proxyNode===null){let x=l.material.proxyNode,T=new N(new Uint8Array,x.getLength());this.storage.materials=E(T,x).toReadOnly().setName("bvh_materials")}let{materialGraphs:a}=this,u=a?a.update(r,this.materialGraphOutputs):!1,{materialData:c}=this.writeMaterialsBuffer(r),f=l.material.proxyNode,d=this.storage.materials.proxyNode,h=c.length/f.getLength();d.value.count<h&&(d.value.dispose(),d.value=new N(c,f.getLength())),d.value.array.set(c),d.value.needsUpdate=!0;let g=this.updateFeatures();return this.updateTextures(t),u||g;function v(x){i.has(x)||(r.push(x),i.set(x,-1))}}getMaterialIndex(e){let{materialsMap:t}=this;return t.has(e)?t.get(e):-1}dispose(){this.storage.materials.proxyNode?.value.dispose(),this.storage.materials=null,this.textureAtlas.dispose(),this.initialized=!1}};var $p=C(`

	fn eonDirectionalAlbedo( mu: f32, roughness: f32, A: f32 ) -> f32 {

		let muComp = 1.0 - mu;
		let gOverPi = muComp * (
			0.0571085289 + muComp * (
				0.491881867 + muComp * (
					- 0.332181442 + muComp * 0.0714429953
				)
			)
		);
		return A * ( 1.0 + roughness * gOverPi );

	}

`),eh=C(`

	fn fonSingleScatter( NdotV: f32, NdotL: f32, VdotH: f32, roughness: f32, A: f32, rho: vec3f ) -> vec3f {

		let VdotL = 2.0 * VdotH * VdotH - 1.0;
		let s = VdotL - NdotV * NdotL;
		let sOverT = select( s, s / max( NdotV, NdotL ), s > 0.0 );

		return ( rho / PI ) * A * ( 1.0 + roughness * sOverT );

	}

`,[X]),m3=C(`

	fn fonBrdf( NdotV: f32, NdotL: f32, VdotH: f32, surf: SurfaceRecord ) -> vec3f {

		let roughness = surf.diffuseRoughness;
		if ( roughness < 1e-5 ) {

			return surf.color / PI;

		}

		let rho = saturate( surf.color );
		let A = 1.0 / ( 1.0 + ( 0.5 - 2.0 / ( 3.0 * PI ) ) * roughness );

		return fonSingleScatter( NdotV, NdotL, VdotH, roughness, A, rho );

	}

`,[X,Je,eh]),th=C(`

	fn eonBrdf( NdotV: f32, NdotL: f32, VdotH: f32, surf: SurfaceRecord ) -> vec3f {

		let roughness = surf.diffuseRoughness;
		if ( roughness < 1e-5 ) {

			return surf.color / PI;

		}

		let rho = saturate( surf.color );
		let A = 1.0 / ( 1.0 + ( 0.5 - 2.0 / ( 3.0 * PI ) ) * roughness );
		let singleScatter = fonSingleScatter( NdotV, NdotL, VdotH, roughness, A, rho );

		let averageDirectionalAlbedo = A * ( 1.0 + ( 2.0 / 3.0 - 28.0 / ( 15.0 * PI ) ) * roughness );
		let directionalAlbedoV = eonDirectionalAlbedo( NdotV, roughness, A );
		let directionalAlbedoL = eonDirectionalAlbedo( NdotL, roughness, A );

		let rhoMultiScatter = rho * rho * averageDirectionalAlbedo /
			max( vec3f( 1e-7 ), vec3f( 1.0 ) - rho * ( 1.0 - averageDirectionalAlbedo ) );
		let multiScatter = ( rhoMultiScatter / PI ) *
			max( 1e-7, 1.0 - directionalAlbedoV ) *
			max( 1e-7, 1.0 - directionalAlbedoL ) /
			max( 1e-7, 1.0 - averageDirectionalAlbedo );

		return singleScatter + multiScatter;

	}

`,[X,Je,$p,eh]),rh=C(`

	fn eonLtcCoeffs( mu: f32, roughness: f32 ) -> vec4f {

		let a = 1.0 + roughness * (
			0.303392 + ( - 0.518982 + 0.111709 * mu ) * mu +
			( - 0.276266 + 0.335918 * mu ) * roughness
		);
		let b = roughness * (
			- 1.16407 + 1.15859 * mu + ( 0.150815 - 0.150105 * mu ) * roughness
		) / ( mu * mu * mu - 1.43545 );
		let c = 1.0 + roughness * ( 0.20013 + ( - 0.506373 + 0.261777 * mu ) * mu );
		let d = roughness * (
			0.540852 + ( - 1.01625 + 0.475392 * mu ) * mu
		) / ( - 1.0743 + ( 0.0725628 + mu ) * mu );

		return vec4f( a, b, c, d );

	}

`),ih=C(`

	fn eonLtcBasis( wo: vec3f ) -> mat3x3f {

		let lenSqr = dot( wo.xy, wo.xy );
		let invLen = inverseSqrt( lenSqr );
		let x = select(
			vec3f( 1.0, 0.0, 0.0 ),
			vec3f( wo.x, wo.y, 0.0 ) * invLen,
			lenSqr > 0.0,
		);
		let y = vec3f( - x.y, x.x, 0.0 );

		return mat3x3f( x, y, vec3f( 0.0, 0.0, 1.0 ) );

	}

`),Dp=C(`

	fn eonCltcPdf( wo: vec3f, wi: vec3f, roughness: f32 ) -> f32 {

		let toLtc = transpose( eonLtcBasis( wo ) );
		let wiLtc = toLtc * wi;
		let coeffs = eonLtcCoeffs( saturate( wo.z ), roughness );
		let a = coeffs.x;
		let b = coeffs.y;
		let c = coeffs.z;
		let d = coeffs.w;
		let detM = c * ( a - b * d );
		let wh = vec3f(
			c * ( wiLtc.x - b * wiLtc.z ),
			( a - b * d ) * wiLtc.y,
			- c * ( d * wiLtc.x - a * wiLtc.z ),
		);
		let lenSqr = max( dot( wh, wh ), 1e-7 );
		let vz = inverseSqrt( d * d + 1.0 );
		let s = 0.5 * ( 1.0 + vz );
		let jacobian = detM * detM / ( lenSqr * lenSqr );

		return jacobian * max( wh.z, 0.0 ) / ( PI * s );

	}

`,[X,rh,ih]),Fp=C(`

	fn eonCltcDirection( wo: vec3f, roughness: f32, uv: vec2f ) -> vec3f {

		let coeffs = eonLtcCoeffs( saturate( wo.z ), roughness );
		let a = coeffs.x;
		let b = coeffs.y;
		let c = coeffs.z;
		let d = coeffs.w;
		let radius = sqrt( uv.x );
		let phi = 2.0 * PI * uv.y;
		let y = radius * sin( phi );
		let vz = inverseSqrt( d * d + 1.0 );
		let s = 0.5 * ( 1.0 + vz );
		let x = - mix( sqrt( max( 1.0 - y * y, 0.0 ) ), radius * cos( phi ), s );
		let wh = vec3f( x, y, sqrt( max( 1.0 - x * x - y * y, 0.0 ) ) );
		let wiUnnormalized = vec3f(
			a * wh.x + b * wh.z,
			c * wh.y,
			d * wh.x + wh.z,
		);
		let wi = normalize( eonLtcBasis( wo ) * wiUnnormalized );

		return wi;

	}

`,[X,rh,ih]),Mp=C(`

	fn eonUniformHemisphereSample( uv: vec2f ) -> vec3f {

		let sinTheta = sqrt( max( 1.0 - uv.x * uv.x, 0.0 ) );
		let phi = 2.0 * PI * uv.y;
		return vec3f( sinTheta * cos( phi ), sinTheta * sin( phi ), uv.x );

	}

`,[X]),sh=C(`

	fn eonUniformProbability( wo: vec3f, roughness: f32 ) -> f32 {

		let mu = saturate( wo.z );
		return clamp( pow( roughness, 0.1 ), 0.0, 1.0 ) * (
			0.162925 + ( - 0.372058 + ( 0.538233 - 0.290822 * mu ) * mu ) * mu
		);

	}

`),nh=C(`

	fn eonDirection( wo: vec3f, roughness: f32, uv: vec2f ) -> vec3f {

		let uniformProbability = eonUniformProbability( wo, roughness );
		if ( uv.x <= uniformProbability && uniformProbability > 0.0 ) {

			return eonUniformHemisphereSample( vec2f( uv.x / uniformProbability, uv.y ) );

		}

		let cltcProbability = 1.0 - uniformProbability;
		let cltcUv = vec2f(
			( uv.x - uniformProbability ) / max( cltcProbability, 1e-7 ),
			uv.y,
		);
		return eonCltcDirection( wo, roughness, cltcUv );

	}

`,[Fp,Mp,sh]),oh=C(`

	fn eonPdf( wo: vec3f, wi: vec3f, roughness: f32 ) -> f32 {

		// The EON proposal is defined over the positive hemisphere.
		if ( wo.z <= 0.0 || wi.z <= 0.0 ) {

			return 0.0;

		}

		let uniformProbability = eonUniformProbability( wo, roughness );
		let cltcProbability = 1.0 - uniformProbability;
		let uniformPdf = 1.0 / ( 2.0 * PI );

		return uniformProbability * uniformPdf +
			cltcProbability * eonCltcPdf( wo, wi, roughness );

	}

`,[X,Dp,sh]);var Cp=p`

	fn velvetD( cosThetaH: f32, roughness: f32 ) -> f32 {

		var alpha = max( roughness, 0.07 );
		alpha = alpha * alpha;

		let invAlpha = 1.0 / alpha;
		let sqrCosThetaH = cosThetaH * cosThetaH;
		let sinThetaH = max( 1.0 - sqrCosThetaH, 0.001 );

		return ( 2.0 + invAlpha ) * pow( sinThetaH, 0.5 * invAlpha ) / ( 2.0 * PI );

	}

`,Ts=p`

	fn velvetParamsInterpolate( i: i32, oneMinusAlphaSquared: f32 ) -> f32 {

		let p0 = array<f32, 5>( 25.3245, 3.32435, 0.16801, - 1.27393, - 4.85967 );
		let p1 = array<f32, 5>( 21.5473, 3.82987, 0.19823, - 1.97760, - 4.32054 );

		return mix( p1[ i ], p0[ i ], oneMinusAlphaSquared );

	}

`,Rl=p`

	fn velvetL( x: f32, alpha: f32 ) -> f32 {

		let oneMinusAlpha = 1.0 - alpha;
		let oneMinusAlphaSquared = oneMinusAlpha * oneMinusAlpha;

		let a = ${Ts}( 0, oneMinusAlphaSquared );
		let b = ${Ts}( 1, oneMinusAlphaSquared );
		let c = ${Ts}( 2, oneMinusAlphaSquared );
		let d = ${Ts}( 3, oneMinusAlphaSquared );
		let e = ${Ts}( 4, oneMinusAlphaSquared );

		return a / ( 1.0 + b * pow( abs( x ), c ) ) + d * x + e;

	}

`,ah=p`

	fn velvetLambda( cosTheta: f32, alpha: f32 ) -> f32 {

		if ( abs( cosTheta ) < 0.5 ) {

			return exp( ${Rl}( cosTheta, alpha ) );

		} else {

			return exp( 2.0 * ${Rl}( 0.5, alpha ) - ${Rl}( 1.0 - cosTheta, alpha ) );

		}

	}

`,Ap=p`

	fn velvetG( cosThetaO: f32, cosThetaI: f32, roughness: f32 ) -> f32 {

		var alpha = max( roughness, 0.07 );
		alpha = alpha * alpha;

		return 1.0 / ( 1.0 + ${ah}( cosThetaO, alpha ) + ${ah}( cosThetaI, alpha ) );

	}

`,lh=p`

	fn directionalAlbedoSheen( cosThetaIn: f32, alpha: f32 ) -> f32 {

		let cosTheta = saturate( cosThetaIn );
		let c = 1.0 - cosTheta;
		let c3 = c * c * c;

		return 0.65584461 * c3 + 1.0 / ( 4.16526551 + exp( -7.97291361 * sqrt( alpha ) + 6.33516894 ) );

	}

`,ch=p`

	fn sheenAlbedoScaling( wo: vec3f, wi: vec3f, surf: ${Je} ) -> f32 {

		var alpha = max( surf.sheenRoughness, 0.07 );
		alpha = alpha * alpha;

		let maxSheenColor = max( max( surf.sheenColor.r, surf.sheenColor.g ), surf.sheenColor.b );

		let eWo = ${lh}( clamp( wo.z, 0.001, 1.0 ), alpha );
		let eWi = ${lh}( clamp( wi.z, 0.001, 1.0 ), alpha );

		return min( 1.0 - maxSheenColor * eWo, 1.0 - maxSheenColor * eWi );

	}

`,uh=p`

	fn sheenColor( wo: vec3f, wi: vec3f, wh: vec3f, surf: ${Je} ) -> vec3f {

		let cosThetaO = clamp( wo.z, 0.001, 1.0 );
		let cosThetaI = clamp( wi.z, 0.001, 1.0 );
		let cosThetaH = wh.z;

		let D = ${Cp}( cosThetaH, surf.sheenRoughness );
		let G = ${Ap}( cosThetaO, cosThetaI, surf.sheenRoughness );

		// See equation (1) in http://www.aconty.com/pdf/s2017_pbs_imageworks_sheen.pdf
		var color = surf.sheenColor;
		color *= D * G / ( 4.0 * abs( cosThetaO * cosThetaI ) );

		return color;

	}

`;var Ho=32,zo=16,Vo=class extends Qc{constructor(){super(Ho,Ho,31),this.type=pt,this.format=Ue,this.minFilter=be,this.magFilter=be,this.dielectricLayerCount=10,this.transmissiveLayerCount=10,this.minIoR=1,this.maxIoR=2.5,this.sampleConductorFn=ye("_sampleConductorFn",this),this.sampleDielectricFn=ye("_sampleDielectricFn",this),this.sampleTransmissiveFn=ye("_sampleTransmissiveFn",this)}generate(e){let{dielectricLayerCount:t,transmissiveLayerCount:r,minIoR:i,maxIoR:s}=this,n={outputTarget:Wc(this).toWriteOnly(),globalId:q,eta:R(1),layer:R(0,"uint"),includeFresnel:R(0),includeRefraction:R(0)},l=[Ho/zo,Ho/zo,1],a=new W(bd(n.outputTarget)(n),{workgroupSize:[zo,zo,1]});n.layer.value=0,n.eta.value=1,n.includeFresnel.value=0,n.includeRefraction.value=0,e.compute(a.kernel,l);for(let v=0;v<t;v++)n.layer.value++,n.eta.value=1/Ei.mapLinear(v,0,t-1,i,s),n.includeFresnel.value=1,e.compute(a.kernel,l);n.includeFresnel.value=1,n.includeRefraction.value=1;for(let v=0;v<r;v++){let x=Ei.mapLinear(v,0,r-1,i,s);n.layer.value=1+t+v,n.eta.value=1/x,e.compute(a.kernel,l),n.layer.value=1+t+r+v,n.eta.value=x,e.compute(a.kernel,l)}a.dispose();let u=p`
			fn mapLinearClamped( v: f32, a0: f32, a1: f32, b0: f32, b1: f32 ) -> f32 {

				let mapped = saturate( ( v - a0 ) / ( a1 - a0 ) );
				return mix( b0, b1, mapped );

			}
		`,c=Gc(this).setName("turquinTexture"),f=Yt(this).setName("turquinSampler"),d=1/(1+t+2*r);this._sampleConductorFn=p`
			fn sampleConductor( cosTheta0: f32, roughness: f32 ) -> f32 {

				let layer = 0.5;
				let uvw = vec3f( cosTheta0, roughness, layer * ${d} );
				return textureSampleLevel( ${c}, ${f}, uvw, 0 ).r;

			}
		`,this._sampleDielectricFn=p`
			fn sampleDielectric( cosTheta0: f32, roughness: f32, ior: f32 ) -> f32 {

				let blockStart = 1.0;
				let layer = ${u}(
					ior,
					f32( ${i} ), f32( ${s} ),
					0.5, f32( ${t} ) - 0.5,
				) + blockStart;

				let uvw = vec3f( cosTheta0, roughness, layer * ${d} );
				return textureSampleLevel( ${c}, ${f}, uvw, 0 ).r;

			}
		`;let h=1+t,g=1+t+r;this._sampleTransmissiveFn=p`
			fn sampleTransmissive( cosTheta0: f32, roughness: f32, ior: f32, entering: bool ) -> f32 {

				let blockStart = select(
					f32( ${g} ),
					f32( ${h} ),
					entering
				);
				let layer = ${u}(
					ior,
					f32( ${i} ), f32( ${s} ),
					0.5, f32( ${r} ) - 0.5,
				) + blockStart;

				let uvw = vec3f( cosTheta0, roughness, layer * ${d} );
				return textureSampleLevel( ${c}, ${f}, uvw, 0 ).r;

			}
		`}};bc.prototype.setup=function(o){let e=o.shaderStage==="compute"&&o.renderer.backend.isWebGLBackend!==!0;if(e||o.context.inlineVaryings===!0&&o.shaderStage==="fragment"){let t=this.node;for(;t.isSubBuildNode===!0;)t=t.node;if((e||t.isIndexNode!==!0)&&(t.isAttributeNode!==!0||t.getContextAttribute(o)))return this.node}this.setupVarying(o),o.flowNodeFromShaderStage("vertex",this.node)};ts.prototype.getNodeFunction=function(o){this._normalizedArgs===void 0&&this.setup(o);let{tokens:e,_normalizedArgs:t}=this,r=o.getDataFromNode(this),i=r.nodeFunction;if(i===void 0){let s="";for(let n=0,l=e.length;n<l;n++)if(s+=e[n],n<t.length){let a=t[n];Array.isArray(a)||(typeof a=="string"||typeof a=="number"?s+=String(a):a.isStructLayoutNode?s+=a.getNodeType(o):a.isStruct?s+=a.layout.getNodeType(o):s+="_arg"+n)}s=s.replace(/\/\/.*[\n\r]/g,""),i=o.parser.parseFunction(s),r.nodeFunction=i}return i};var fh=U("bvhData.structs.attributes"),dh=U("shadingModel.structs.surfaceRecord"),Pp=U("bvhData.storage.objects"),$l=L("bvhData.fns.getVertex"),Ai=L("bvhData.fns.getUvFromChannel"),Np=L("bvhData.fns.getColor"),Dt=se`
	var<private> graphHit: ${me};
	var<private> graphVertexData: ${fh};
	var<private> graphMatrixWorld: mat4x4f;
	var<private> graphMatrixWorldInverse: mat4x4f;
	var<private> graphAttributesOffset: u32;
	var<private> graphView: vec3f;
	var<private> graphSurf: ${dh};
	var<private> graphDiscarded: bool;
`,hh=p`
	fn setMaterialGraphHit( hit: ${me}, vertexData: ${fh}, view: vec3f, surf: ${dh} ) -> void {

		${[Dt]}
		let objectInfo = &${Pp}[ hit.objectIndex ];
		graphHit = hit;
		graphVertexData = vertexData;
		graphMatrixWorld = objectInfo.matrixWorld;
		graphMatrixWorldInverse = objectInfo.inverseMatrixWorld;
		graphAttributesOffset = objectInfo.attributesOffset;
		graphView = view;
		graphSurf = surf;
		graphDiscarded = false;

	}
`,Ml=o=>o.replace(/\bsurf\b/g,"graphSurf"),Ep=p`
	fn getGraphPosition() -> vec3f {

		${[Dt]}
		return ( graphMatrixWorldInverse * vec4f( graphVertexData.position.xyz, 1.0 ) ).xyz;

	}
`,mh=p`
	fn getGraphNormal() -> vec3f {

		${[Dt]}
		return normalize( ( transpose( graphMatrixWorld ) * vec4f( graphVertexData.normal.xyz, 0.0 ) ).xyz );

	}
`,Bp=p`
	fn getGraphUv() -> vec2f {

		${[Dt]}
		return ${Ai}( graphVertexData, 0 );

	}
`,Lp=p`
	fn getGraphUv1() -> vec2f {

		${[Dt]}
		return ${Ai}( graphVertexData, 1 << 22 );

	}
`,Op=p`
	fn getGraphColor() -> vec4f {

		${[Dt]}
		return ${Np}( graphVertexData );

	}
`,kp=p`
	fn getGraphTangent() -> vec4f {

		${[Dt]}
		let normal = ${mh()};
		let vertexTangent = vec4f( ( graphMatrixWorldInverse * vec4f( graphVertexData.tangent.xyz, 0.0 ) ).xyz, graphVertexData.tangent.w );
		if ( length( vertexTangent.xyz ) > 0.0 && vertexTangent.w != 0.0 ) {

			return vertexTangent;

		}

		let indices = graphHit.indices;
		let v0 = ${$l}( indices.x, graphAttributesOffset );
		let v1 = ${$l}( indices.y, graphAttributesOffset );
		let v2 = ${$l}( indices.z, graphAttributesOffset );
		let edge1 = v1.position.xyz - v0.position.xyz;
		let edge2 = v2.position.xyz - v0.position.xyz;
		let uvEdge1 = ${Ai}( v1, 0 ) - ${Ai}( v0, 0 );
		let uvEdge2 = ${Ai}( v2, 0 ) - ${Ai}( v0, 0 );
		let uvDet = uvEdge1.x * uvEdge2.y - uvEdge2.x * uvEdge1.y;
		let du = ( edge1 * uvEdge2.y - edge2 * uvEdge1.y ) / select( 1.0, uvDet, uvDet != 0.0 );
		let dv = ( edge2 * uvEdge1.x - edge1 * uvEdge2.x ) / select( 1.0, uvDet, uvDet != 0.0 );
		let tangent = du - normal * dot( normal, du );
		if ( uvDet == 0.0 || length( tangent ) == 0.0 ) {

			return vec4f( ${_r}( normal )[ 0 ], 1.0 );

		}

		return vec4f( normalize( tangent ), select( - 1.0, 1.0, dot( cross( normal, tangent ), dv ) >= 0.0 ) );

	}
`;function ph(o,e,t,r,i){return p`
		fn ${o}() -> ${s=>s.getType(r)} {

			${[Dt]}
			${new Dl(e,t,r,i)}

		}
	`}function ws(o){return!!(o&&o.isTexture)&&!o.isCubeTexture&&!o.isData3DTexture&&!o.isDataArrayTexture&&!o.isArrayTexture&&!o.isDepthTexture&&!o.isStorageTexture}var Dl=class extends yr{constructor(e,t,r,i){super(),this.material=e,this.graphType=r,this.materialGraphs=i,this._graphNode=t}build(e){return new Fl(e,this.material,this.materialGraphs).buildGraph(this._graphNode,this.graphType)}},Fl=class extends Kc{constructor(e,t,r){super(e.object,e.renderer),this.kernelBuilder=e,this.material=t,this.materialGraphs=r,this.camera=new kr,this.geometry=new Or,Object.entries({position:3,normal:3,tangent:4,uv:2,uv1:2,color:4}).forEach(([i,s])=>{this.geometry.setAttribute(i,new We(new Float32Array(s),s))}),this.setShaderStage("compute")}getUniformFromNode(e,t,r,i=null){let{kernelBuilder:s}=this,{textureAtlas:n}=s.getContext().shadingModel,l=e.value===n.texture||e.value===n.textureInfo;return e.isTextureNode&&!l&&ws(e.value)?super.getUniformFromNode(e,t,r,i):s.getUniformFromNode(e,t,s.shaderStage,i)}generateTexture(e,t,r,...i){if(!ws(e))return super.generateTexture(e,t,r,...i);let{shadingModel:s}=this.kernelBuilder.getContext(),n=this.materialGraphs.getDescriptorUniform(e);return s.fns.sampleTexel(De(r,"vec2"),n,Se(0)).build(this,"vec4")}generateTextureLevel(e,t,r,...i){return ws(e)?this.generateTexture(e,t,r):super.generateTextureLevel(e,t,r,...i)}generateTextureBias(e,t,r,...i){return ws(e)?this.generateTexture(e,t,r):super.generateTextureBias(e,t,r,...i)}generateTextureGrad(e,t,r,...i){return ws(e)?this.generateTexture(e,t,r):super.generateTextureGrad(e,t,r,...i)}getCodeFromNode(e,t){let{kernelBuilder:r}=this;return r.getCodeFromNode(e,t,r.shaderStage)}getStructTypeFromNode(e,t,r=null){let{kernelBuilder:i}=this;return i.getStructTypeFromNode(e,t,r,i.shaderStage)}addLineFlowCode(e,t){return super.addLineFlowCode(e==="discard"?"graphDiscarded = true":e,t)}buildGraph(e,t){let{kernelBuilder:r,material:i}=this,{camera:s,shadingModel:n}=r.getContext(),l={position:Ep().toVar(),normal:mh().toVar(),tangent:kp().toVar(),uv:Bp(),uv1:Lp(),color:Op()},a=De("graphMatrixWorld","mat4"),u=De("graphMatrixWorldInverse","mat4"),{viewMatrix:c}=s,f=a.element(3).xyz,d=[...n.materialGraphProperties.map(({node:v,type:x,read:T})=>[v,De(Ml(T),x)]),[Dc,c],[Ps,s.worldMatrix],[Fc,s.normalMatrix],[Mc,s.position],[Rc,s.projectionMatrix],[$c,s.projectionMatrixInverse],[Ic,s.near],[_c,s.far],[Ac,a],[Lc,u],[Bc,Cs(u).transpose()],[Pc,f],[Nc,Hr(a.element(0).xyz.length(),a.element(1).xyz.length(),a.element(2).xyz.length())],[Cc,a.element(2).xyz.normalize()],[Ec,c.mul(vr(f,1)).xyz],[kc,De("graphHit.side == 1.0","bool")],[Hc,De("graphHit.normal","vec3").transformDirection(c)],[Oc,De("graphView","vec3").transformDirection(c)]];this.context={...r.getContext(),getAttribute:v=>l[v]??null,setupNormal:()=>De("graphSurf.normal","vec3").transformDirection(c),setupClearcoatNormal:()=>De("graphSurf.clearcoatNormal","vec3").transformDirection(c),setupPositionView:()=>i.setupPositionView(this)};let h=wc(d,ec(e,t)),g=this.flowStagesNode(h,t);return this.nodes.forEach(v=>r.addNode(v)),this.sequentialNodes.forEach(v=>r.addSequentialNode(v)),`${g.vars}
${g.code}
	return ${g.result};`}};var Hp=U("bvhData.structs.attributes"),zp=U("shadingModel.structs.surfaceRecord"),Vp=U("bvhData.storage.objects"),Up=U("shadingModel.storage.materials");function xh(o,e){let t=o.map(({material:r,outputs:i},s)=>{let n=i.map(({field:l,type:a,node:u,transform:c,write:f})=>{let d=c?c(u):u,h=ph(`materialGraph${s}_${l}`,r,d,a,e);return f?se`{ let value = ${h}(); ${Ml(f)} }`:se`graphSurf.${l} = ${h}();`});return se`
			case ${s}: {

				${gh(n)}

			}
		`});return p`
		fn evaluateMaterialGraph(
			hit: ${me},
			vertexData: ${Hp},
			view: vec3f,
			surf: ptr<function, ${zp}>,
			discarded: ptr<function, bool>,
		) -> void {

			${[Dt]}
			${hh}( hit, vertexData, view, *surf );

			let materialIndex = ${Vp}[ hit.objectIndex ].materialIndex;
			switch ( ${Up}[ materialIndex ].graphIndex ) {

				${gh(t)}
				default: {}

			}

			*surf = graphSurf;
			*discarded = graphDiscarded;

		}
	`}function yh(o){let e=[];o.forEach(({outputs:r},i)=>{r.some(({field:s})=>s==="emission")&&e.push(i)});let t=e.length===0?"":`
		case ${e.join(", ")}: {

			return true;

		}
	`;return p`
		fn hasEmissionGraph( graphIndex: i32 ) -> bool {

			switch ( graphIndex ) {

				${t}
				default: {

					return false;

				}

			}

		}
	`}function gh(o){return se(["",...o.map(()=>`
`)],...o)}var Uo=class{constructor(){this.graphs=[],this.graphIndices=new Map,this.descriptorUniforms=new Map,this.evaluateFn=null,this.hasEmissionFn=null}update(e,t){let r=[];this.graphIndices.clear(),e.forEach(s=>{if(!s.isNodeMaterial)return;let n=t.filter(({property:l})=>s[l]).map(({property:l,...a})=>({...a,node:s[l]}));n.length>0&&(this.graphIndices.set(s,r.length),r.push({material:s,outputs:n}))});let i=this.evaluateFn===null||!Wp(r,this.graphs);return this.graphs=r,i&&(this.evaluateFn=xh(r,this),this.hasEmissionFn=yh(r),this.descriptorUniforms.clear()),i}getGraphIndex(e){return this.graphIndices.get(e)??-1}getDescriptorUniform(e){let{descriptorUniforms:t}=this;return t.has(e)||t.set(e,R(0,"int")),t.get(e)}};function Wp(o,e){if(o.length!==e.length)return!1;for(let t=0;t<o.length;t++){let r=o[t],i=e[t];if(r.material!==i.material||r.outputs.length!==i.outputs.length)return!1;for(let s=0;s<r.outputs.length;s++){let n=r.outputs[s],l=i.outputs[s];if(n.node!==l.node||n.field!==l.field||n.type!==l.type)return!1}}return!0}var Gp=new P,vh=new P,bh=Se(1.5),Sh=Se(1e6),Wo=class extends ko{constructor(e={}){super();let{specularBrdf:t=pl,specularBtdf:r=gl,diffuseBrdf:i=th,fresnelMix:s=gd,conductorFresnel:n=yd,fresnelCoat:l=vd,iridescentFresnel:a=xl}=e;this.turquinTexture=new Vo,this.specularBrdf=t,this.specularBtdf=r,this.diffuseBrdf=i,this.fresnelMix=s,this.conductorFresnel=n,this.fresnelCoat=l,this.iridescentFresnel=a,this.transmissionFresnel=xd(a),this.materialGraphs=new Uo;let u=d=>Hr(d).transformDirection(Ps);this.materialGraphOutputs=[{property:"normalNode",field:"normal",type:"vec3",transform:u},{property:"clearcoatNormalNode",field:"clearcoatNormal",type:"vec3",transform:u},{property:"opacityNode",field:"opacity",type:"float"},{property:"colorNode",field:"color",type:"vec4",write:"surf.color = value.rgb; surf.opacity *= value.a;"},{property:"metalnessNode",field:"metalness",type:"float"},{property:"roughnessNode",field:"roughness",type:"float"},{property:"iorNode",field:"ior",type:"float"},{property:"specularColorNode",field:"specularColor",type:"vec3"},{property:"specularIntensityNode",field:"specularIntensity",type:"float"},{property:"diffuseRoughnessNode",field:"diffuseRoughness",type:"float"},{property:"clearcoatNode",field:"clearcoat",type:"float"},{property:"clearcoatRoughnessNode",field:"clearcoatRoughness",type:"float"},{property:"sheenNode",field:"sheenColor",type:"vec3",write:"surf.sheenColor = value; surf.sheen = 1.0;"},{property:"sheenRoughnessNode",field:"sheenRoughness",type:"float"},{property:"iridescenceNode",field:"iridescence",type:"float"},{property:"iridescenceIORNode",field:"iridescenceIor",type:"float"},{property:"iridescenceThicknessNode",field:"iridescenceThickness",type:"float"},{property:"anisotropyNode",field:"anisotropyVector",type:"vec2"},{property:"transmissionNode",field:"transmission",type:"float"},{property:"dispersionNode",field:"dispersion",type:"float"},{property:"emissiveNode",field:"emission",type:"vec3"}];let c="( ( surf.ior - 1.0 ) / ( surf.ior + 1.0 ) )",f=`min( ${c} * ${c} * surf.specularColor, vec3f( 1.0 ) ) * surf.specularIntensity`;this.materialGraphProperties=[{node:tc,type:"vec4",read:"vec4f( surf.color, surf.opacity )"},{node:rc,type:"vec3",read:"surf.color * ( 1.0 - surf.metalness )"},{node:oc,type:"float",read:"surf.metalness"},{node:nc,type:"float",read:"clamp( surf.roughness, 0.045, 1.0 )"},{node:xc,type:"float",read:"surf.ior"},{node:mc,type:"vec3",read:f},{node:pc,type:"vec3",read:`mix( ${f}, surf.color, surf.metalness )`},{node:gc,type:"float",read:"mix( surf.specularIntensity, 1.0, surf.metalness )"},{node:ic,type:"float",read:"saturate( surf.diffuseRoughness )"},{node:ac,type:"float",read:"surf.clearcoat"},{node:lc,type:"float",read:"clamp( surf.clearcoatRoughness, 0.045, 1.0 )"},{node:cc,type:"vec3",read:"surf.sheenColor * surf.sheen"},{node:uc,type:"float",read:"surf.sheenRoughness"},{node:fc,type:"float",read:"surf.iridescence"},{node:dc,type:"float",read:"surf.iridescenceIor"},{node:hc,type:"float",read:"surf.iridescenceThickness"},{node:yc,type:"float",read:"surf.transmission"},{node:vc,type:"float",read:"surf.dispersion"},{node:sc,type:"vec3",read:"surf.emission"}]}init(e){this.turquinTexture.generate(e)}dispose(){super.dispose(),this.turquinTexture.dispose()}updateFunctions(){super.updateFunctions();let{structs:e,fns:t}=this;e.material=wf,e.surfaceRecord=Je,t.getSurfaceRecord=cd({materialStruct:e.material,surfaceRecordStruct:e.surfaceRecord,attributesStruct:U("bvhData.structs.attributes"),getVertex:L("bvhData.fns.getVertex"),objectsStorage:U("bvhData.storage.objects"),sampleTexel:t.sampleTexel,getTextureSize:t.getTextureSize,getUvFromChannel:L("bvhData.fns.getUvFromChannel"),getColor:L("bvhData.fns.getColor")});let r=e.surfaceRecord,i=p`

			// The material is organized as one scoped block per lobe in cascade order - clearcoat,
			// sheen, transmission, specular, diffuse - each accumulating into a shared result and
			// guarding its own hemisphere.
			// TODO: energy only cascades downward through front faces, so the layers are always traversed
			// outside-in and cannot reflect energy back into the glass from below.
			fn bsdfEval( ctx: ${Ga}, surf: ${r} ) -> vec3f {

				let NdotV = ctx.V.z;
				let NdotL = ctx.L.z;

				// Each lobe contributes into "result" within its own scope, evaluated in cascade.
				// "attenuation" carries the fraction of energy each layer passes through to
				// the layers beneath it. Every lobe guards its own hemisphere.
				var result = vec3f( 0.0 );
				var attenuation = vec3f( 1.0 );

				${O("CLEARCOAT")`
					// clearcoat
					if ( NdotL > 0.0 && surf.clearcoat > 0.0 ) {

						// the clearcoat evaluates in its own frame
						let toClearcoatMat = surf.clearcoatInvBasis * surf.normalBasis;
						let Vc = normalize( toClearcoatMat * ctx.V );
						let Lc = normalize( toClearcoatMat * ctx.L );
						let Hc = normalize( toClearcoatMat * ctx.H );
						let NdotVc = Vc.z;

						let clearcoatAlpha = surf.clearcoatRoughness * surf.clearcoatRoughness;

						// reuse the same pattern for energy conservation used in the dielectric layer
						let clearcoatEnergySS = max( ${this.turquinTexture.sampleConductorFn}( NdotVc, surf.clearcoatRoughness ), 1e-5 );
						let clearcoatBoost = 1.0 + ${qe}( 1.5 ) * ( 1.0 - clearcoatEnergySS ) / clearcoatEnergySS;

						let clearcoatSpecular = ${this.specularBrdf}( Vc, Lc, Hc, vec2( clearcoatAlpha ) ) * clearcoatBoost;
						let clearcoatFresnel = ${wt}( abs( dot( Vc, Hc ) ), ${qe}( 1.5 ) );

						// retrieve specular energy reflected by this layer
						let clearcoatFresnelEnergySS = ${this.turquinTexture.sampleDielectricFn}( NdotVc, surf.clearcoatRoughness, 1.5 ) * clearcoatBoost;

						result += surf.clearcoat * clearcoatFresnel * clearcoatSpecular;
						attenuation *= 1.0 - surf.clearcoat * clearcoatFresnelEnergySS;

					}
				`}

				${O("SHEEN")`
					// sheen
					if ( NdotL > 0.0 && surf.sheen > 0.0 ) {

						result += attenuation * surf.sheen * ${uh}( ctx.V, ctx.L, ctx.H, surf );
						attenuation *= mix( 1.0, ${ch}( ctx.V, ctx.L, surf ), surf.sheen );

					}
				`}

				${O("TRANSMISSION")`
					// transmission
					// handles specular reflection and transmission
					if ( surf.transmission > 0.0 ) {

						let matchedIor = ${yi}( surf.eta );

						// anisotropic roughness along tangent, bitangent
						let alphaB = surf.roughness * surf.roughness;
						let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
						let alpha = vec2( alphaT, alphaB );

						// multiscatter compensation, looked up at the RMS alpha as in the specular lobe below
						let compensationRoughness = sqrt( sqrt( 0.5 * dot( alpha, alpha ) ) );
						var glassBoost = 0.0;
						if ( matchedIor ) {

							glassBoost = 1.0;

						} else if ( surf.thinWall ) {

							// thin wall halves are reflection-shaped so each is compensated with the conductor albedo at its own roughness.
							glassBoost = 1.0 / max( ${this.turquinTexture.sampleConductorFn}( NdotV, compensationRoughness ), 1e-5 );

						} else {

							// volumetric bsdf is scaled by its total reflected + refracted energy
							glassBoost = 1.0 / max( ${this.turquinTexture.sampleTransmissiveFn}( NdotV, compensationRoughness, surf.ior, surf.frontFace ), 1e-5 );

						}

						let fresnelCosine = select( ctx.VdotH, NdotV, surf.thinWall );
						let fresnel = ${this.transmissionFresnel}( fresnelCosine, surf );

						if ( NdotL < 0.0 ) {

							var refraction = vec3f( 0.0 );
							if ( surf.thinWall && ! matchedIor ) {

								// evaluate the flipped reflection, compensated at the remapped roughness
								let wiMirror = vec3f( ctx.L.xy, - ctx.L.z );
								let thinWallAlpha = vec2f( ${qn}( alphaB, surf.ior ) );
								let thinWallEnergySS = max( ${this.turquinTexture.sampleConductorFn}( NdotV, sqrt( thinWallAlpha.x ) ), 1e-5 );
								refraction = fresnel.transmittance * ${this.specularBrdf}( ctx.V, wiMirror, ctx.H, thinWallAlpha ) / thinWallEnergySS;

							} else if ( ! matchedIor ) {

								// The default BTDF contains the plain dielectric Fresnel complement. Replace it
								// with the colored thin-film-aware coefficient shared by sampling and the PDF.
								let dielectricTransmittance = 1.0 - ${Rr}( abs( ctx.VdotH ), surf.eta );
								if ( dielectricTransmittance > EPSILON ) {

									refraction = ${this.specularBtdf}( ctx.V, ctx.L, ctx.H, alpha, surf.eta ) *
										fresnel.transmittance / dielectricTransmittance * glassBoost;

								}

							}

							// the refracted half is not attenuated by the layers above. A volume is entered and exited,
							// so each crossing takes the square root of the color, as in Cycles
							let transmissionTint = select( sqrt( surf.color ), surf.color, surf.thinWall );
							result += ( 1.0 - surf.metalness ) * surf.transmission * refraction * transmissionTint;

						} else {

							// the raw single scatter lobe scaled by the glass compensation boost rather
							// than the opaque dielectric boost
							let specular = ${this.specularBrdf}( ctx.V, ctx.L, ctx.H, alpha );
							let dielectricSpecular = specular * glassBoost;

							let reflection = dielectricSpecular * fresnel.reflectance;

							result += attenuation * ( 1.0 - surf.metalness ) * surf.transmission * reflection;

						}

					}
				`}

				// specular
				// metallic + dielectric + iridescence
				if ( NdotL > 0.0 ) {

					// anisotropic roughness along tangent, bitangent
					let alphaB = surf.roughness * surf.roughness;
					let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
					let alpha = vec2( alphaT, alphaB );

					// Sample the single scatter energy for specular. Anisotropic lobes are looked up at the root mean square
					// of their projected alpha over the view azimuth, which is the base roughness when isotropic
					let compensationRoughness = sqrt( sqrt( 0.5 * dot( alpha, alpha ) ) );
					let energySS = max( ${this.turquinTexture.sampleConductorFn}( NdotV, compensationRoughness ), 1e-5 );
					let specular = ${this.specularBrdf}( ctx.V, ctx.L, ctx.H, alpha );

					// metallic with the multiscatter comp
					let metallicBoost = 1.0 + surf.color * ( 1.0 - energySS ) / energySS;
					let metallicSpecular = specular * metallicBoost;
					var metallicReflectance = ${this.conductorFresnel}( ctx.VdotH, surf.color, vec3f( 1.0 ) );

					// dielectric with the multiscatter comp
					let dielectricBoost = 1.0 + surf.f0 * ( 1.0 - energySS ) / energySS;
					let dielectricSpecular = specular * dielectricBoost;

					// KHR_materials_specular: fold the specular color and intensity into the dielectric f0.
					// Schlick is used on both hit sides, matching Cycles - the opaque specular carries no
					// TIR so the energy removed from the base always matches the energy paid back
					let dielectricF0 = min( surf.f0 * surf.specularColor, vec3f( 1.0 ) );
					let dielectricFr = ${ci}( ctx.VdotH, dielectricF0, vec3f( 1.0 ) );
					var dielectricReflectance = surf.specularIntensity * dielectricFr;

					// iridescence
					var filmFresnelMax = 0.0;
					${O("IRIDESCENCE")`
						if ( surf.iridescence > 0.0 ) {

							// the media on either side of the film - air outside and the volume interior
							// as the base on front faces, swapped on back faces so TIR can take effect
							let outsideIor = select( surf.ior, 1.0, surf.frontFace );
							let filmBaseIor = select( 1.0, surf.ior, surf.frontFace );

							let metallicFilmFresnel = ${this.iridescentFresnel}( ctx.VdotH, surf.color, surf.iridescenceIor, outsideIor, surf.iridescenceThickness );
							metallicReflectance = mix( metallicReflectance, metallicFilmFresnel, surf.iridescence );

							let dielectricFilmFresnel = ${this.iridescentFresnel}( ctx.VdotH, vec3f( ${qe}( filmBaseIor ) ), surf.iridescenceIor, outsideIor, surf.iridescenceThickness );
							dielectricReflectance = mix( dielectricReflectance, dielectricFilmFresnel, surf.iridescence );
							filmFresnelMax = max( max( dielectricFilmFresnel.r, dielectricFilmFresnel.g ), dielectricFilmFresnel.b );

						}
					`}

					let metallic = metallicSpecular * metallicReflectance;
					let dielectric = dielectricSpecular * dielectricReflectance;

					// The energy the specular interface takes from the layers below, at the lobe's specular color
					// and intensity. The table holds the albedo at the ior's f0, and the Schlick albedo is linear
					// in f0, so the tinted albedo slides from it toward the conductor albedo at f0 = 1
					let iorEnergySS = ${this.turquinTexture.sampleDielectricFn}( NdotV, compensationRoughness, surf.ior );
					let tintedEnergySS = iorEnergySS + ( dielectricF0 - surf.f0 ) * ( energySS - iorEnergySS ) / ( 1.0 - surf.f0 );
					let fresnelEnergySS = surf.specularIntensity * tintedEnergySS * dielectricBoost;

					result += attenuation * mix( ( 1.0 - surf.transmission ) * dielectric, metallic, surf.metalness );
					attenuation *= ( 1.0 - surf.metalness ) * mix( 1.0 - fresnelEnergySS, vec3f( 1.0 - filmFresnelMax ), surf.iridescence );

				}

				// diffuse
				if ( NdotL > 0.0 ) {

					// the dielectric base mixes diffuse with transmission - the transmissive half
					// is carried by the glass lobe above
					let diffuseVdotH = sqrt( saturate( 0.5 * ( 1.0 + dot( ctx.V, ctx.L ) ) ) );
					let reflection = ${this.diffuseBrdf}( NdotV, NdotL, diffuseVdotH, surf );
					let diffuse = ( 1.0 - surf.transmission ) * reflection;

					result += attenuation * diffuse;

				}

				return result;

			}

		`;t.bsdfSample=p`

			fn bsdfSample( hit: ${me}, surf: ${r}, worldWo: vec3f ) -> ${he} {

				var result: ${he};
				result.color = vec3f( 0.0 );
				result.isTransmissive = false;
				result.direction = vec3f( 0.0 );
				result.pdf = 0.0;

				let wo = normalize( surf.normalInvBasis * worldWo );

				// the view direction in the clearcoat's frame, or the base frame's without clearcoat
				var woClearcoat = wo;
				${O("CLEARCOAT")`
					woClearcoat = normalize( surf.clearcoatInvBasis * worldWo );
				`}

				// TODO: mirror bsdfEval's layer structure - the glass layer should own both its
				// reflection and refraction halves
				// lobe selection weights and cumulative bounds in cascade order:
				// clearcoat, specular, transmission, diffuse
				let weights = ${nl}( wo, wo, woClearcoat, vec3( 0, 0, 1 ), ${bh}, surf );
				let cdfClearcoat = weights.clearcoat;
				let cdfSpecular = cdfClearcoat + weights.specular;
				let cdfTransmission = cdfSpecular + weights.transmission;
				let cdfTotal = cdfTransmission + weights.diffuse;

				// random samples for lobes
				let lobeSample = ${ft}( ${Pf} ) * cdfTotal;
				let directionUV = ${pe}( ${bn} );

				// output
				var wi: vec3f;
				var wh: vec3f;

				// TODO: see if we can clean up these flags so they're not necessary
				var isTransmissionLobe = false;
				var isDead = false;
				${O("TRANSMISSION")`
					var isDeltaTransmission = false;
					var deltaTransmittance = vec3f( 1.0 );
					var deltaProbability = 1.0;
				`}

				// without clearcoat the lobe chain starts at the specular lobe, so the gated "else" chains onto its "if"
				${O("CLEARCOAT")`
					if ( lobeSample <= cdfClearcoat ) {

						// clearcoat
						let clearcoatAlpha = surf.clearcoatRoughness * surf.clearcoatRoughness;
						let whCoat = ${Dr}( woClearcoat, vec2( clearcoatAlpha ), directionUV );
						let wiCoat = - normalize( reflect( woClearcoat, whCoat ) );

						wi = normalize( surf.normalInvBasis * surf.clearcoatBasis * wiCoat );
						wh = normalize( surf.normalInvBasis * surf.clearcoatBasis * whCoat );

						// reflected rays must leave above the geometry surface - flip rays that land
						// below it due to the shading normal. Rays below the shading hemisphere are
						// left as is since their loss is refunded by the energy compensation tables
						let faceNormal = normalize( surf.normalInvBasis * surf.faceNormal );
						let geomDotDir = dot( wi, faceNormal );
						if ( wi.z > 0.0 && geomDotDir < 0.0 ) {

							wi = normalize( wi - 2.0 * geomDotDir * faceNormal );

						}

					} else
				`} if ( lobeSample <= cdfSpecular ) {

					// specular
					// anisotropic roughness along tangent, bitangent
					let alphaB = surf.roughness * surf.roughness;
					let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
					let alpha = vec2( alphaT, alphaB );

					wh = ${Dr}( wo, alpha, directionUV );
					wi = - normalize( reflect( wo, wh ) );

					// reflected rays must leave above the geometry surface - flip rays that land
					// below it due to the shading normal. Rays below the shading hemisphere are
					// left as is since their loss is refunded by the energy compensation tables
					let faceNormal = normalize( surf.normalInvBasis * surf.faceNormal );
					let geomDotDir = dot( wi, faceNormal );
					if ( wi.z > 0.0 && geomDotDir < 0.0 ) {

						wi = normalize( wi - 2.0 * geomDotDir * faceNormal );

					}

				} else
				// without transmission the specular "else" chains onto the diffuse "if"
				${O("TRANSMISSION")`
					if ( lobeSample <= cdfTransmission ) {

						// transmission
						isTransmissionLobe = true;

						// anisotropic roughness along tangent, bitangent
						let alphaB = surf.roughness * surf.roughness;
						let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
						let alpha = vec2( alphaT, alphaB );

						// sample the half vector first and select reflection or refraction by the
						// facet fresnel, matching Cycles - total internal reflection drives the
						// fresnel to 1 so TIR facets always reflect with a matching pdf
						wh = ${Dr}( wo, alpha, directionUV );

						let fresnelCosine = select( dot( wo, wh ), wo.z, surf.thinWall );
						let fresnel = ${this.transmissionFresnel}( fresnelCosine, surf );

						let fresnelSample = ( lobeSample - cdfSpecular ) / ( cdfTransmission - cdfSpecular );
						let doReflect = fresnelSample < fresnel.reflectProbability;
						if ( doReflect ) {

							wi = - normalize( reflect( wo, wh ) );

						} else if ( ${yi}( surf.eta ) ) {

							// With no IOR boundary, rough transmission collapses to straight-through
							// delta transmission independent of the sampled microfacet.
							wi = - wo;
							wh = vec3f( 0.0, 0.0, 1.0 );
							isDeltaTransmission = true;
							deltaTransmittance = fresnel.transmittance;
							deltaProbability = 1.0 - fresnel.reflectProbability;

						} else if ( surf.thinWall ) {

							// model the double refraction as a single reflection flipped through the
							// surface at the remapped thin wall roughness
							let thinWallAlpha = vec2f( ${qn}( alphaB, surf.ior ) );
							wh = ${Dr}( wo, thinWallAlpha, directionUV );
							wi = - normalize( reflect( wo, wh ) );
							wi = vec3f( wi.xy, - wi.z );

						} else {

							wi = refract( - wo, wh, surf.eta );

							// "refract" returns zero on total internal reflection, so reflect instead and let "isDead" drop it
							if ( dot( wi, wi ) == 0.0 ) {

								wi = - normalize( reflect( wo, wh ) );

							}

						}

						// the facet choice must agree with the resulting hemisphere - reflection above,
						// transmission below. Mismatched samples are dropped since their loss is
						// refunded by the energy compensation tables
						isDead = doReflect != ( wi.z > 0.0 );

					} else
				`} if ( lobeSample <= cdfTotal ) {

					// diffuse
					// all diffuse BRDF variants share the EON sampling proposal
					wi = ${nh}( wo, surf.diffuseRoughness, directionUV );
					wh = normalize( wi + wo );

					// reflected rays must leave above the geometry surface - flip rays that land
					// below it due to the shading normal. Rays below the shading hemisphere are
					// left as is since their loss is refunded by the energy compensation tables
					let faceNormal = normalize( surf.normalInvBasis * surf.faceNormal );
					let geomDotDir = dot( wi, faceNormal );
					if ( wi.z > 0.0 && geomDotDir < 0.0 ) {

						wi = normalize( wi - 2.0 * geomDotDir * faceNormal );

					}

				}

				let worldWi = normalize( surf.normalBasis * wi );
				${O("TRANSMISSION")`
					if ( isDeltaTransmission ) {

						// Cycles represents a singular event with a large matching BSDF and PDF. Their
						// ratio preserves throughput while forward MIS correctly gives the event full weight.
						let transmissionTint = select( sqrt( surf.color ), surf.color, surf.thinWall );
						result.color = ( 1.0 - surf.metalness ) * surf.transmission * transmissionTint *
							deltaTransmittance * ${Sh};
						result.direction = worldWi;
						result.pdf = weights.transmission * deltaProbability * ${Sh};
						result.isTransmissive = dot( worldWi, surf.faceNormal ) < 0.0;

					} else
				`} {

					// evaluate the shared eval / pdf function for the sampled direction so the sample
					// and light-sampling paths can never disagree on color or pdf
					result = ${t.bsdfEvalPdf}( hit, surf, worldWo, worldWi );

				}

				// mismatched glass facets and reflection lobe samples that land below the
				// hemisphere carry no energy - their loss is refunded by the compensation tables
				let invalid = isDead || ( ! isTransmissionLobe && wi.z <= 0.0 );
				result.color *= select( 1.0, 0.0, invalid );

				return result;

			}

		`,t.bsdfEvalPdf=p`

			fn bsdfEvalPdf( hit: ${me}, surf: ${r}, worldWo: vec3f, worldWi: vec3f ) -> ${he} {

				var result: ${he};
				result.color = vec3f( 0.0 );
				result.isTransmissive = false;
				result.direction = worldWi;
				result.pdf = 0.0;

				let wo = normalize( surf.normalInvBasis * worldWo );
				let wi = normalize( surf.normalInvBasis * worldWi );

				let isTransmission = wi.z < 0.0;
				if ( isTransmission && ${yi}( surf.eta ) ) {

					// Delta transmission has no finite solid-angle BSDF or PDF. It is handled
					// explicitly by bsdfSample, matching PBRT-v4's eta == 1 path.
					return result;

				}

				// reconstruct the half vector bsdfSample would have used for this direction -
				// reflections use the standard half vector while refractions use the generalized
				// form scaled by the ior ratio, oriented into the upper hemisphere
				var wh: vec3f;
				if ( ! isTransmission ) {

					wh = normalize( wo + wi );

				} else ${O("TRANSMISSION")`
					if ( surf.thinWall ) {

						// thin wall transmission is modeled as a reflection flipped through the surface
						wh = normalize( wo + vec3f( wi.xy, - wi.z ) );

					} else
				`} {

					wh = normalize( wi + wo * surf.eta );
					wh *= sign( wh.z );

				}

				// the view direction in the clearcoat's frame, or the base frame's without clearcoat
				var woClearcoat = wo;
				${O("CLEARCOAT")`
					woClearcoat = normalize( surf.clearcoatInvBasis * worldWo );
				`}

				let weights = ${nl}( wo, wo, woClearcoat, vec3( 0, 0, 1 ), ${bh}, surf );

				// TODO: mirror bsdfEval's layer structure - the glass layer should own both its
				// reflection and refraction halves
				// pdf mixture - every lobe that can produce the direction contributes its share,
				// in the same cascade order and with the same terms as bsdfSample

				${O("CLEARCOAT")`
					// clearcoat
					if ( weights.clearcoat > 0.0 ) {

						// the clearcoat lobe evaluates in its own frame
						let toClearcoatMat = surf.clearcoatInvBasis * surf.normalBasis;
						let wiClearcoat = normalize( toClearcoatMat * wi );
						if ( wiClearcoat.z > 0.0 ) {

							let whClearcoat = normalize( toClearcoatMat * wh );
							let clearcoatAlpha = surf.clearcoatRoughness * surf.clearcoatRoughness;
							result.pdf += weights.clearcoat * ${Fr}( woClearcoat, whClearcoat, vec2( clearcoatAlpha ) );

						}

					}
				`}

				// specular
				if ( weights.specular > 0.0 && wi.z > 0.0 ) {

					// anisotropic roughness along tangent, bitangent
					let alphaB = surf.roughness * surf.roughness;
					let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
					let alpha = vec2( alphaT, alphaB );

					result.pdf += weights.specular * ${Fr}( wo, wh, alpha );

				}

				${O("TRANSMISSION")`
					// transmission
					if ( weights.transmission > 0.0 ) {

						// anisotropic roughness along tangent, bitangent
						let alphaB = surf.roughness * surf.roughness;
						let alphaT = mix( alphaB, 1.0, surf.anisotropy * surf.anisotropy );
						let alpha = vec2( alphaT, alphaB );

						// the glass lobe selects reflection or refraction by the facet fresnel so
						// each side carries the corresponding share of the transmission pdf
						let fresnelCosine = select( dot( wo, wh ), wo.z, surf.thinWall );
						let fresnel = ${this.transmissionFresnel}( fresnelCosine, surf );

						if ( wi.z > 0.0 ) {

							result.pdf += weights.transmission * fresnel.reflectProbability * ${Fr}( wo, wh, alpha );

						} else if ( surf.thinWall ) {

							// the flipped reflection shares the reflection pdf at the remapped roughness
							let thinWallAlpha = vec2f( ${qn}( alphaB, surf.ior ) );
							result.pdf += weights.transmission * ( 1.0 - fresnel.reflectProbability ) * ${Fr}( wo, wh, thinWallAlpha );

						} else {

							result.pdf += weights.transmission * ( 1.0 - fresnel.reflectProbability ) * ${Wn}( wo, wi, wh, alpha, surf.eta );

						}

					}
				`}

				// diffuse
				if ( weights.diffuse > 0.0 ) {

					result.pdf += weights.diffuse * ${oh}( wo, wi, surf.diffuseRoughness );

				}

				//

				// construct the scatter context
				var ctx: ${Ga};
				ctx.V = wo;
				ctx.L = wi;
				ctx.H = wh;
				ctx.VdotH = saturate( dot( wo, wh ) );

				// evaluate the bsdf for the direction
				result.color = ${i}( ctx, surf ) * abs( wi.z );

				// a direction crossing below the surface enters or leaves the volume
				result.isTransmissive = isTransmission && dot( worldWi, surf.faceNormal ) < 0.0;

				return result;

			}

		`,t.getHitOpacity=fd,t.getHitTransmission=dd,t.getHitEmission=hd;let s=U("shadingModel.storage.materials");t.getMaterialMedium=p`

			fn getMaterialMedium( materialIndex: u32 ) -> ${si} {

				let material = &${s}[ materialIndex ];
				var medium: ${si};
				medium.extinction = ${id}( material.attenuationColor, material.attenuationDistance );
				medium.fogVolume = material.fogVolume != 0;
				medium.multiscatterColor = material.multiscatterColor;
				medium.scatterStrength = material.scatterStrength;
				medium.scatterAnisotropy = material.scatterAnisotropy;
				medium.volume = medium.fogVolume || ( material.transmission > 0.0 && material.thinWall == 0 );
				return medium;

			}

		`,t.applyDispersion=md,t.isAuxSurface=If,t.isMatte=p`

			fn isMatte( surf: ${r} ) -> bool {

				return surf.matte;

			}

		`}getField(e,t,r){return t in e?e[t]:r}isVolumeMaterial(e){let t=!!e.isFogVolumeMaterial;return!(this.getField(e,"thickness",0)===0&&this.getField(e,"attenuationDistance",1/0)===1/0)&&e.transmission>0||t}detectFeatures(e,t){super.detectFeatures(e,t),e.isFogVolumeMaterial&&t.setUsed("FOG"),(this.getField(e,"clearcoat",0)>0||e.clearcoatNode)&&t.setUsed("CLEARCOAT"),(this.getField(e,"sheen",0)>0||e.sheenNode)&&t.setUsed("SHEEN"),(this.getField(e,"iridescence",0)>0||e.iridescenceNode)&&t.setUsed("IRIDESCENCE"),(this.getField(e,"anisotropy",0)>0||e.anisotropyNode)&&t.setUsed("ANISOTROPY"),(this.getField(e,"transmission",0)>0||e.transmissionNode)&&t.setUsed("TRANSMISSION"),this.getField(e,"scatterStrength",0)>0&&t.setUsed("SUBSURFACE"),this.getEmissiveLuminance(e)>0&&t.setUsed("EMISSIVE_TRIANGLES")}getEmissiveLuminance(e){return!e||e.isFogVolumeMaterial||!(e.emissive||e.emissiveNode)?0:e.emissiveNode?1:(Br.getLuminanceCoefficients(vh),Gp.setFromColor(e.emissive).dot(vh)*this.getField(e,"emissiveIntensity",1))}writeMaterialsBuffer(e){let t=0,r=Math.max(e.length,2),i=new Float32Array(r*this.structs.material.proxyNode.getLength()),s=new Int32Array(i.buffer);for(let n=0,l=e.length;n<l;n++){let a=e[n],u=!!a.isFogVolumeMaterial;"color"in a?(i[t++]=a.color.r,i[t++]=a.color.g,i[t++]=a.color.b):(i[t++]=1,i[t++]=1,i[t++]=1),s[t++]=this.getTextureDescriptor(a,"map"),i[t++]=this.getField(a,"metalness",0),s[t++]=this.getTextureDescriptor(a,"metalnessMap"),i[t++]=this.getField(a,"roughness",0),s[t++]=this.getTextureDescriptor(a,"roughnessMap"),i[t++]=this.getField(a,"ior",1.5),i[t++]=this.getField(a,"transmission",0),s[t++]=this.getTextureDescriptor(a,"transmissionMap"),i[t++]=this.getField(a,"emissiveIntensity",0),"emissive"in a?(i[t++]=a.emissive.r,i[t++]=a.emissive.g,i[t++]=a.emissive.b):(i[t++]=0,i[t++]=0,i[t++]=0),s[t++]=this.getTextureDescriptor(a,"emissiveMap"),s[t++]=a.normalNode?-1:this.getTextureDescriptor(a,"normalMap"),t++,"normalScale"in a?(i[t++]=a.normalScale.x,i[t++]=a.normalScale.y):(i[t++]=1,i[t++]=1),i[t++]=this.getField(a,"clearcoat",0),s[t++]=this.getTextureDescriptor(a,"clearcoatMap"),s[t++]=a.clearcoatNormalNode?-1:this.getTextureDescriptor(a,"clearcoatNormalMap"),t++,"clearcoatNormalScale"in a?(i[t++]=a.clearcoatNormalScale.x,i[t++]=a.clearcoatNormalScale.y):(i[t++]=1,i[t++]=1),i[t++]=this.getField(a,"clearcoatRoughness",0),s[t++]=this.getTextureDescriptor(a,"clearcoatRoughnessMap"),s[t++]=this.getTextureDescriptor(a,"iridescenceMap"),s[t++]=this.getTextureDescriptor(a,"iridescenceThicknessMap"),i[t++]=this.getField(a,"iridescence",0),i[t++]=this.getField(a,"iridescenceIOR",1.3),i[t++]=this.getField(a,"iridescenceThicknessMinimum",100),i[t++]=this.getField(a,"iridescenceThicknessMaximum",400),i[t++]=this.getField(a,"diffuseRoughness",0),i[t++]=this.getField(a,"dispersion",0),"specularColor"in a?(i[t++]=a.specularColor.r,i[t++]=a.specularColor.g,i[t++]=a.specularColor.b):(i[t++]=1,i[t++]=1,i[t++]=1),s[t++]=this.getTextureDescriptor(a,"specularColorMap"),i[t++]=this.getField(a,"specularIntensity",1),s[t++]=this.getTextureDescriptor(a,"specularIntensityMap");let c=this.getField(a,"thickness",0)===0&&this.getField(a,"attenuationDistance",1/0)===1/0;if(s[t++]=Number(c),t++,u?(i[t++]=Math.exp(-1),i[t++]=Math.exp(-1),i[t++]=Math.exp(-1)):"attenuationColor"in a?(i[t++]=a.attenuationColor.r,i[t++]=a.attenuationColor.g,i[t++]=a.attenuationColor.b):(i[t++]=1,i[t++]=1,i[t++]=1),u?i[t++]=a.density>0?1/a.density:1/0:i[t++]=this.getField(a,"attenuationDistance",1/0),s[t++]=this.getTextureDescriptor(a,"alphaMap"),i[t++]=a.opacity,i[t++]=a.alphaTest,this.isVolumeMaterial(a))i[t++]=0;else switch(a.side){case pr:i[t++]=1;break;case Ar:i[t++]=-1;break;case Pr:i[t++]=0;break}s[t++]=Number(this.getField(a,"matte",!1)),i[t++]=this.getField(a,"sheen",0),t+=2,"sheenColor"in a?(i[t++]=a.sheenColor.r,i[t++]=a.sheenColor.g,i[t++]=a.sheenColor.b):(i[t++]=0,i[t++]=0,i[t++]=0),s[t++]=this.getTextureDescriptor(a,"sheenColorMap"),i[t++]=this.getField(a,"sheenRoughness",0),s[t++]=this.getTextureDescriptor(a,"sheenRoughnessMap"),s[t++]=Number(a.vertexColors),s[t++]=Number(a.flatShading),s[t++]=Number(a.transparent),s[t++]=Number(u),i[t++]=this.getField(a,"anisotropy",0),i[t++]=this.getField(a,"anisotropyRotation",0),s[t++]=this.getTextureDescriptor(a,"anisotropyMap"),s[t++]=this.getTextureDescriptor(a,"bumpMap"),i[t++]=this.getField(a,"bumpScale",1),t++,t+=this.writeTextureMatrixToArray(a,"map",i,t),t+=this.writeTextureMatrixToArray(a,"metalnessMap",i,t),t+=this.writeTextureMatrixToArray(a,"roughnessMap",i,t),t+=this.writeTextureMatrixToArray(a,"transmissionMap",i,t),t+=this.writeTextureMatrixToArray(a,"emissiveMap",i,t),t+=this.writeTextureMatrixToArray(a,"normalMap",i,t),t+=this.writeTextureMatrixToArray(a,"clearcoatMap",i,t),t+=this.writeTextureMatrixToArray(a,"clearcoatNormalMap",i,t),t+=this.writeTextureMatrixToArray(a,"clearcoatRoughnessMap",i,t),t+=this.writeTextureMatrixToArray(a,"sheenColorMap",i,t),t+=this.writeTextureMatrixToArray(a,"sheenRoughnessMap",i,t),t+=this.writeTextureMatrixToArray(a,"iridescenceMap",i,t),t+=this.writeTextureMatrixToArray(a,"iridescenceThicknessMap",i,t),t+=this.writeTextureMatrixToArray(a,"specularColorMap",i,t),t+=this.writeTextureMatrixToArray(a,"specularIntensityMap",i,t),t+=this.writeTextureMatrixToArray(a,"alphaMap",i,t),t+=this.writeTextureMatrixToArray(a,"anisotropyMap",i,t),t+=this.writeTextureMatrixToArray(a,"bumpMap",i,t);let f=u?a.color:this.getField(a,"multiscatterColor",null);i[t++]=f?f.r:1,i[t++]=f?f.g:1,i[t++]=f?f.b:1,i[t++]=this.getField(a,"scatterStrength",0),i[t++]=this.getField(a,"scatterAnisotropy",0),s[t++]=this.materialGraphs.getGraphIndex(a),t+=2}return{materialData:s}}};var Cl=new P;function Pi(o,e,t=null){for(let r=-1;r<=1;r+=2)for(let i=-1;i<=1;i+=2)Cl.set(r,i,0).applyMatrix4(o.projectionMatrixInverse),t&&Cl.applyMatrix4(t),e.expandByPoint(Cl);return e}var Ft=new K,Go=new Rs,Th=new le,wh=new H,jo=new H,Al=new le,qo=new K,jp=250,Ih=16,_h=1.15,Rh=2,qp=4096,$h={strategy:2,targetLeafSize:5},Kp=4,Ko=0,Qo=1,Xo=2;function Qp(o){let e=new Map;return o.traverse(t=>{let{geometry:r}=t;t.isBatchedMesh?t._geometryInfo.forEach((i,s)=>{if(i.active&&!t.boundsTrees?.[s]){let n=t.getGeometryRangeAt(s);e.set(i,{geometry:r,options:{...$h,range:n},triangles:n.count/3,setBVH:l=>{t.boundsTrees=t.boundsTrees||[],t.boundsTrees[s]=l}})}}):t.isMesh&&!t.isSkinnedMesh&&!r.boundsTree&&e.set(r,{geometry:r,options:$h,triangles:(r.index?r.index.count:r.attributes.position.count)/3,setBVH:i=>{r.boundsTree=i}})}),e}var Yo=class{constructor(e,t){this.key=t,this.renderer=e,this.texture=null,this.hash=null;let r=new xe(Co([1,1,1,1]),1,1);r.type=pt,r.minFilter=be,r.magFilter=be,this.colorTex=r}dispose(){this.colorTex.dispose(),this.texture?.dispose()}setFromScene(e){let{renderer:t,key:r,colorTex:i}=this,s=e[r],n="";if(s)if(s.isColor)i.image.data.set(Co([s.r,s.g,s.b,1])),s=i,n=i.image.data.join(),i.needsUpdate=n!==this.hash;else if(s.isCubeTexture){n=null;let a=new Mo(t);s=a.generate(s),a.dispose()}else if(s.isRenderTargetTexture){n=null;let{width:a,height:u}=s.image,c=new xe(null,a,u,Ue,s.type);c.colorSpace=s.colorSpace,c.minFilter=be,c.magFilter=be,c.source.dataReady=!1,c.needsUpdate=!0,t.copyTextureToTexture(s,c),s=c}else n=s.uuid+"_"+s.version,n!==this.hash&&(s=s.clone(),s.minFilter=be,s.magFilter=be);else{let a=t.getClearAlpha();t.getClearColor(Go),i.image.data.set(Co([Go.r,Go.g,Go.b,a])),s=i,n=i.image.data.join(),i.needsUpdate=n!==this.hash}let l=n===null||n!==this.hash;if(l){let a=s.isRenderTarget?s.texture:s;a.wrapS=mt,a.wrapT=gr,this.texture?.dispose(),this.texture=s,this.hash=n}return l}},Pl=class extends Hl{get maxBounces(){return this._pathTracer.maxBounces}set maxBounces(e){this._pathTracer.maxBounces=e,this.reset()}get frameBudget(){return this._pathTracer.frameBudget}set frameBudget(e){this._pathTracer.frameBudget=e}get frameTime(){return this._pathTracer.timing.frameTime}get maxTransparentBounces(){return this._pathTracer.maxTransparentBounces}set maxTransparentBounces(e){this._pathTracer.maxTransparentBounces=e,this.reset()}get maxSubsurfaceBounces(){return this._pathTracer.maxSubsurfaceBounces}set maxSubsurfaceBounces(e){this._pathTracer.maxSubsurfaceBounces=e,this.reset()}get maxFogBounces(){return this._pathTracer.maxFogBounces}set maxFogBounces(e){this._pathTracer.maxFogBounces=e,this.reset()}get maxSamples(){return this._pathTracer.maxSamples}set maxSamples(e){this._pathTracer.maxSamples=e,this._denoiser?.reset(),this._lastSampleCounts.finished=0}get complete(){let e=this._denoiser;return this._lastSampleCounts.finished>=1&&(!e||e.complete)}async getSampleCountsAsync(){let e=this._pathTracer,t=this._lastSampleCounts,r=await e.getSampleCountsAsync();return t.min=r.min,t.max=r.max,t.avg=r.avg,t.finished=r.finished,t.renderTime=this.getRenderTime(),t.elapsedTime=Math.max(this._resetTime,0),t.samplesPerSecond=t.renderTime>0?1e3*t.avg/t.renderTime:0,{...t}}get transmissiveBackground(){return this._transmissiveBackground}set transmissiveBackground(e){this._transmissiveBackground!==e&&(this._transmissiveBackground=e,this._pathTracer.setTransmissiveBackground(e),this.reset())}get filterGlossyFactor(){return this._filterGlossyFactor}set filterGlossyFactor(e){this._filterGlossyFactor!==e&&(this._filterGlossyFactor=e,this._pathTracer.setFilterGlossy(e))}get multipleImportanceSampling(){return this._multipleImportanceSampling}set multipleImportanceSampling(e){this._multipleImportanceSampling!==e&&this.setMultipleImportanceSampling(e)}get clampDirect(){return this._clampDirect}set clampDirect(e){e=Math.max(0,e),this._clampDirect!==e&&(this._clampDirect=e,this._pathTracer.setClamping(e,this._clampIndirect))}get clampIndirect(){return this._clampIndirect}set clampIndirect(e){e=Math.max(0,e),this._clampIndirect!==e&&(this._clampIndirect=e,this._pathTracer.setClamping(this._clampDirect,e))}get fadeState(){return this._fadeState}get lowResTarget(){return this._lowResTarget}get lowResMode(){return this._pathTracer.lowResMode}get compiling(){return this._pathTracer.compiling}get textureAtlas(){return this._shadingModel.textureAtlas}useMegakernel(e){let t=this._pathTracer.maxSamples;this._pathTracer.dispose(),this._pathTracer=e?new io(this._renderer):new ms(this._renderer),this._pathTracer.maxSamples=t,this._timingCount=0,this._pathTracer.setBVHData(this._bvhData),this._pathTracer.setLightsInfo(this._lightsInfo),this._pathTracer.setBackgroundInfo(this._backgroundInfo),this._pathTracer.setShadingModel(this._shadingModel),this._pathTracer.setCameraUniforms(this._cameraUniforms),this._pathTracer.setRandom(this._random),this._pathTracer.setMultipleImportanceSampling(this.multipleImportanceSampling),this._pathTracer.setTransmissiveBackground(this._transmissiveBackground),this._pathTracer.setFilterGlossy(this._filterGlossyFactor),this._pathTracer.setClamping(this._clampDirect,this._clampIndirect),this._pathTracer.setAccumulateAux(!!(this._denoiser&&this._denoiser.useAuxiliaryBuffers)),this.setCamera(this.camera),this.reset()}constructor(e){super(),this._renderer=e,this._timer=new Ql,typeof document<"u"&&this._timer.connect(document),this._environmentCache=new Yo(e,"environment"),this._backgroundCache=new Yo(e,"background"),this._resetTime=-1,this._fadeState=0,this._lastSampleCounts={min:0,max:0,avg:0,finished:0,samplesPerSecond:0,renderTime:0,elapsedTime:0},this._size=new K,this._renderTime=0,this._renderedLastCall=!1,this._renderWatchdog=new Ao(()=>{this._timer.update(),this._renderedLastCall&&(this._renderTime+=1e3*this._timer.getDelta()),this._renderedLastCall=!1}),this._blitQuad=new lr(new mn),this._timingCount=0,this._frameTimeTotal=0,this._frameWorkTotal=0,this._frameTimeCount=0,this._warnedTimestamps=!1,this._fullFrameBudget=null,this._lowResTarget=ut("Low Res Preview"),this._lightsInfo=new Do,this._backgroundInfo=new Fo,this._cameraUniforms={viewMatrix:R(new H),worldMatrix:R(new H),normalMatrix:R(new Xt),position:R(new P),projectionMatrix:R(new H),projectionMatrixInverse:R(new H),near:R(0),far:R(0)},this._pathTracer=new ms(e),this._pathTracer.setLightsInfo(this._lightsInfo),this._pathTracer.setBackgroundInfo(this._backgroundInfo),this._pathTracer.setCameraUniforms(this._cameraUniforms),this._denoiser=null,this._upscaler=null,this._inputTarget=null,this._onDenoiserProgress=t=>this.dispatchEvent({type:"progress",stage:"denoising",progress:t.progress}),this._stage=Ko,this._sceneAbortController=new AbortController,this.minSamples=1,this.renderDelay=16,this.fadeDuration=250,this.dynamicLowRes=!0,this.adaptiveFrameBudget=!0,this.targetFrameTime=16,this.renderScale=1,this.interpolateDisplay=!0,this.synchronizeRenderSize=!0,this.renderToCanvas=!0,this.generateMissingAttributes=!0,this.commonAttributes=["normal","tangent"],this.stableNoise=!0,this.pause=!1,this.filterGlossyFactor=1,this._clampDirect=0,this._clampIndirect=10,this.multipleImportanceSampling=!0,this.transmissiveBackground=vi,this._random=Sd,this._shadingModel=new Wo,this._cameraWorldMatrix=R(new H),this._cameraProjectionInverse=R(new H),this._cameraRayFnHandle=null,this._BVHWorker=null,this._lastCompleteCheck=0,this._wasComplete=!1,this.setShadingModel(this._shadingModel),this.setRandom(this._random),this.scene=new Wl,this._bvhData=new Ss(this.scene,this._shadingModel),this._bvhData.update(),this._pathTracer.setBVHData(this._bvhData),this.setCamera(new kr)}setMultipleImportanceSampling(e){this._multipleImportanceSampling=e,this._pathTracer.setMultipleImportanceSampling(e),this.reset()}setDenoiser(e){this._denoiser?.reset(),this._denoiser?.removeEventListener("progress",this._onDenoiserProgress),this._denoiser=e,e&&(e.init(this._renderer),e.addEventListener("progress",this._onDenoiserProgress)),this._pathTracer.setAccumulateAux(!!(e&&e.useAuxiliaryBuffers)),this._updateInputTarget(),this.reset()}setUpscaler(e){this._upscaler=e,e&&e.init(this._renderer),this._updateInputTarget()}_updateInputTarget(){let e=!!(this._denoiser||this._upscaler);e&&!this._inputTarget?this._inputTarget=new Lr(1,1,{type:pt,depthBuffer:!1}):!e&&this._inputTarget&&(this._inputTarget.dispose(),this._inputTarget=null)}_upscale(e,t){let r=this._denoiser?.texture??this._renderInput();this._upscaler.upscale(r,this.camera,e,t)}_renderInput(){return this.renderTo(this._inputTarget,{output:"accumulated"}),this._inputTarget.texture}async setScene(e,t){this._sceneAbortController.abort(),this._sceneAbortController=new AbortController;let{signal:r}=this._sceneAbortController;this._setStage(Ko),this._denoiser?.reset();try{let i=Qp(e);if(this._BVHWorker&&i.size>0){if(await this._buildBVHsInWorkers(i,r),r.aborted)return}else i.forEach(({geometry:s,options:n,setBVH:l})=>{l(new Nt(s,n))});await this._setBuiltScene(e,t,r)}catch(i){throw r.aborted||(this._setStage(Qo),this.updateMaterials()),i}}setBVHWorker(e){this._BVHWorker=e}async _buildBVHsInWorkers(e,t){let r=[...e.values()],i=[];for(let u=0,c=Math.min(Kp,r.length);u<c;u++)i.push(new this._BVHWorker);let s=r.reduce((u,c)=>u+c.triangles,0),n=0,l=async u=>{for(;r.length>0;){let{geometry:c,options:f,triangles:d,setBVH:h}=r.shift(),g=0,v=x=>{n+=(x-g)*d,g=x,this.dispatchEvent({type:"progress",stage:"building",progress:n/s})};h(await u.generate(c,{...f,onProgress:v})),v(1)}},a=new Promise(u=>t.addEventListener("abort",u));try{await Promise.race([a,Promise.all(i.map(l))])}finally{r.length=0,i.forEach(u=>u.dispose())}}async _setBuiltScene(e,t,r){e.updateMatrixWorld(!0),t.updateMatrixWorld(),e.traverse(n=>{this.generateMissingAttributes&&n.geometry?.isBufferGeometry&&Zd(n.geometry,this.commonAttributes),n.isSkinnedMesh&&(n.boundsTree?n.boundsTree.refit():n.boundsTree=new Lt(n,{strategy:2,targetLeafSize:5,indirect:!0}),n.boundingBox===null&&(n.boundingBox=new le),n.boundsTree.getBoundingBox(n.boundingBox))});let{_shadingModel:i}=this,s=new Ss(e,i);if(await s.update(),r.aborted){s.dispose();return}i.updateMaterials(e,this._renderer),s.updateMaterialIndices(),this._setStage(Qo),this._bvhData&&this._bvhData.dispose(),this.scene=e,this._bvhData=s,this._pathTracer.setBVHData(s),this._updateEmissiveTriangles(),this.setCamera(t),this.updateEnvironment(),this.updateLights()}getShadingModel(){return this._shadingModel}setShadingModel(e){this._shadingModel=e,e.updateFunctions();let{_bvhData:t,_renderer:r,scene:i}=this;t&&(e.updateMaterials(i,r),t.setShadingModel(e),this._updateEmissiveTriangles()),this._pathTracer.setShadingModel(e),this.reset()}setRandom(e){this._random=e,this._pathTracer.setRandom(e),this.reset()}setCamera(e){if(this.camera=e,e.getCameraRayFn)this._cameraRayFnHandle=e.getCameraRayFn();else{let{_cameraWorldMatrix:t,_cameraProjectionInverse:r}=this;this._cameraRayFnHandle={update:()=>(e.coordinateSystem=Er,e.updateMatrixWorld(),(e.isOrthographicCamera||e.isPerspectiveCamera)&&e.updateProjectionMatrix(),t.value.copy(e.matrixWorld),r.value.copy(e.projectionMatrixInverse),!1),fn:p`
					fn getCameraRay( pixel: vec2u, sample: vec2f, resolution: vec2f, ray: ptr<function, ${k}> ) -> bool {

						let uv = ( vec2f( pixel ) + sample ) / resolution;
						let ndc = uv * 2.0 - vec2f( 1.0 );
						*ray = ${ar}( ndc, ${t}, ${r} );
						return true;

					}
				`,getRayOriginBounds:e.isPerspectiveCamera||e.isOrthographicCamera?(i,s)=>(s.copy(e.matrixWorld),Pi(e,i)):null}}this._bvhData.fns.getCameraRay=this._cameraRayFnHandle.fn,this._cameraRayFnHandle.update(),this._updateCameraUniforms(),this._updateCameraInVolume(),this._pathTracer.rebuild(),this.reset()}updateMaterials(){let{_bvhData:e,_renderer:t,_shadingModel:r,scene:i}=this,s=r.updateMaterials(i,t);e.updateMaterialIndices(),this._updateEmissiveTriangles(),s&&this._pathTracer.rebuild(),this._updateCameraInVolume(),this.reset()}updateTransforms(){this.scene.updateMatrixWorld(!0),this._bvhData.updateTransforms(),this._updateEmissiveTriangles(),this._updateCameraInVolume(),this.reset()}updateCamera(){let{_cameraRayFnHandle:e,_pathTracer:t}=this;e.update()&&t.rebuild(),this._updateCameraUniforms(),this._updateCameraInVolume(),this.reset()}_updateCameraUniforms(){let{camera:e,_cameraUniforms:t}=this;t.viewMatrix.value.copy(e.matrixWorldInverse),t.worldMatrix.value.copy(e.matrixWorld),t.normalMatrix.value.getNormalMatrix(e.matrixWorldInverse),t.position.value.setFromMatrixPosition(e.matrixWorld),t.projectionMatrix.value.copy(e.projectionMatrix),t.projectionMatrixInverse.value.copy(e.projectionMatrixInverse),t.near.value=e.near??0,t.far.value=e.far??0}_updateEmissiveTriangles(){this._lightsInfo.emissiveTriangles.update(this._bvhData)}_updateCameraInVolume(){let{_cameraRayFnHandle:e,_bvhData:t,_shadingModel:r,_pathTracer:i,scene:s}=this,n=!!e.getRayOriginBounds;n&&e.getRayOriginBounds(Th.makeEmpty(),wh);let l=!1;s.traverse(a=>{if(l||!a.isMesh)return;(Array.isArray(a.material)?a.material:[a.material]).some(c=>r.isVolumeMaterial(c))&&(l=!n||t.boxIntersectsMesh(Th,wh,a))}),i.cameraInVolume=l}updateEnvironment(){let{_lightsInfo:e,_backgroundInfo:t,scene:r,_environmentCache:i,_backgroundCache:s}=this,{envInfo:n}=e;if(i.setFromScene(r)){let{texture:l}=i;n.updateFrom(this._renderer,l.isRenderTarget?l.texture:l)}if(s.setFromScene(r)){t.dispose();let{texture:l}=s;t.map=l.isRenderTarget?l.texture:l}jo.makeRotationFromEuler(r.environmentRotation).invert(),n.rotationNode.value.setFromMatrix4(jo),n.intensityNode.value=r.environmentIntensity,jo.makeRotationFromEuler(r.backgroundRotation).invert(),t.rotationNode.value.copy(jo),t.intensity=r.backgroundIntensity,t.blur=r.backgroundBlurriness,this.reset()}updateLights(){let{_lightsInfo:e,_renderer:t,scene:r}=this;e.updateFrom(t,Pd(r)),this.reset()}setSize(e,t){(this._size.x!==e||this._size.y!==t)&&(this._size.set(e,t),this._cameraRayFnHandle?this.updateCamera():this.reset())}reset(){this._pathTracer.reset(),this._denoiser?.reset(),this._resetTime=-1,this._renderTime=0,this._renderedLastCall=!1,this._fadeState=0,this._timer.update(),this._lastSampleCounts={min:0,max:0,avg:0,finished:0,samplesPerSecond:0,renderTime:0,elapsedTime:0},this._lastCompleteCheck=0,this._wasComplete=!1,this.adaptiveFrameBudget&&this._fullFrameBudget!==null&&(this.frameBudget=this._fullFrameBudget),this._fullFrameBudget=null}_setStage(e){this._stage!==e&&(this._stage=e,e===Ko?this.dispatchEvent({type:"progress",stage:"building",progress:0}):e===Qo?this.dispatchEvent({type:"progress",stage:"compiling",progress:null}):this._dispatchRenderProgress({min:0,max:0,avg:0,finished:0,samplesPerSecond:0,renderTime:0,elapsedTime:0}))}_measureSamples(){let e=this._lastSampleCounts;this.getSampleCountsAsync().then(t=>{if(e===this._lastSampleCounts&&this._stage===Xo){let{maxSamples:r}=this;this.adaptiveFrameBudget&&this._fullFrameBudget===null&&r>0&&t.max>=r&&(this._fullFrameBudget=this.frameBudget),this._dispatchRenderProgress(t)}})}_dispatchRenderProgress(e){let{maxSamples:t}=this,r=t>0?Math.min(e.avg/t,1):null;this.dispatchEvent({type:"progress",stage:"rendering",progress:r,samples:e})}_readTiming(){let{timing:e,gpuTimer:t}=this._pathTracer;if(this.adaptiveFrameBudget&&!this._pathTracer.canMeasureFrameTime()&&!this._warnedTimestamps&&(console.warn(t?'WebGPUPathTracer: "adaptiveFrameBudget" needs a device with the "timestamp-query" feature.':'WebGPUPathTracer: "adaptiveFrameBudget" needs timestamp queries. Create the renderer with "trackTimestamp: true" on a device that supports them.'),this._warnedTimestamps=!0),e.count===this._timingCount)return;this._timingCount=e.count;let{frameBudget:r}=e;if(!this.adaptiveFrameBudget||r!==this.frameBudget){this._frameTimeTotal=0,this._frameWorkTotal=0,this._frameTimeCount=0;return}let{targetFrameTime:i}=this;if(this._frameTimeTotal+=e.frameTime,this._frameWorkTotal+=e.frameWork,this._frameTimeCount++,this._frameTimeCount<Ih&&this._frameTimeTotal<Ih*i)return;let s=this._frameTimeTotal/this._frameTimeCount,n=this._frameWorkTotal/this._frameTimeTotal;this._frameTimeTotal=0,this._frameWorkTotal=0,this._frameTimeCount=0;let l=s/i;if(l<_h&&l>1/_h)return;let a=n*i,u=Ei.clamp(a,r/Rh,r*Rh);this.frameBudget=Math.max(Math.round(u),qp)}renderSample(){let e=this._renderer,t=this._size,r=this._pathTracer,i=this._lowResTarget,s=this._timer,{renderDelay:n,dynamicLowRes:l,synchronizeRenderSize:a,renderScale:u,minSamples:c,maxSamples:f}=this;if(s.update(),this._renderWatchdog.markCalled(),!this._renderer._initialized)return;this._shadingModel.initialized||(this._shadingModel.init(e),this._shadingModel.initialized=!0),!this.pause&&this._stage>Ko&&(r.compileKernels(),this._setStage(r.compiling?Qo:Xo),this._shadingModel.updateTextures(e));let d=1e3*s.getDelta(),h=this._resetTime===-1;h&&(this._resetTime=0,d=0),this._resetTime+=d;let g=e.getRenderTarget(),v=e.autoClear;if(a){e.getDrawingBufferSize(Ft);let F=Math.floor(u*Ft.x),_=Math.floor(u*Ft.y);this.setSize(F,_)}let{width:x,height:T}=t,m=this._resetTime<n||h&&l&&c!==0;if(m){let F=Math.min(Math.sqrt(r.getPreviewPixelBudget()/(x*T)),1);x=Math.max(1,Math.floor(F*x)),T=Math.max(1,Math.floor(F*T))}if(r.getSize(Ft),!m&&r.lowResMode&&l){let{depth:F}=r.outputTarget;i.setSize(Ft.x,Ft.y,F),Al.min.set(0,0,0),Al.max.set(Ft.x,Ft.y,F),e.copyTextureToTexture(r.outputTarget,i,Al)}(Ft.x!==x||Ft.y!==T)&&r.setSize(x,T);let b=this._lastSampleCounts.finished>=1,y=!1;if(!this.pause&&!b&&this._stage===Xo&&(!m||m&&l)&&(r.lowResMode=m,r.stableNoise=this.stableNoise,r.update(),this._readTiming(),y=!0),this._renderedLastCall&&(this._renderTime+=d),this._renderedLastCall=y,this._stage<Xo){this._resetTime=-1;return}let S=this._denoiser,I=this._upscaler,w=!!S&&!S.complete&&!S.running&&f>0;m||(!b&&this._fadeState<1&&c>0?this._measureSamples():!b&&this._resetTime-this._lastCompleteCheck>=jp&&(this._lastCompleteCheck=this._resetTime,this._measureSamples()),this._lastSampleCounts.avg>=c&&(this._fadeState+=d/this.fadeDuration,this._fadeState=Math.min(1,this._fadeState)||1)),m||(w&&b&&S.update(this._renderInput(),r.auxTarget),I&&(e.getDrawingBufferSize(qo),this._upscale(qo.x,qo.y),e.setRenderTarget(g))),this.renderToCanvas&&this._drawOutput("beauty"),e.autoClear=v,e.setRenderTarget(g);let D=this.complete;D&&!this._wasComplete&&this.dispatchEvent({type:"complete"}),this._wasComplete=D}renderTo(e=null,t={}){let{output:r="beauty",resize:i=!0}=t,s=this._renderer,n=s.getRenderTarget(),l=r==="beauty"&&this._upscaler;if(e!==null&&i){let a=l?s.getDrawingBufferSize(qo):this._size;e.setSize(a.x,a.y)}else e!==null&&l&&!this.lowResMode&&this._upscale(e.width,e.height);s.setRenderTarget(e),this._drawOutput(r),s.setRenderTarget(n)}_drawOutput(e){let t=this._renderer,r=this._blitQuad,i=r.material,s=t.autoClear,n=e!=="accumulated";if(i.blending=n?Nl:it,n){let{lowResMode:l,dynamicLowRes:a,minSamples:u}=this,c=l?null:this._upscaler?.texture??this._denoiser?.texture??null,f=l&&a?1:this._fadeState,d=this._fadeState<1||u===0&&this._lastSampleCounts.min<1;t.autoClear=a?!0:f===1,i.transition=a?f:1,i.showPreview=a&&!l&&d,i.opacity=a?1:f,i.texture=c??this._pathTracer.outputTarget}else i.transition=1,i.showPreview=!1,i.opacity=1,i.texture=this._pathTracer.outputTarget;i.nearest=!this.interpolateDisplay,i.fromTexture=this._lowResTarget,i.maxValue=t.getRenderTarget()?.texture.type===pt?65504:0,i.clampNegative=n,r.render(t),t.autoClear=s}renderDebugBounds(e={}){let{displayTLAS:t=!0,displayBLAS:r=!0,stopAtSurface:i=!1,saturationCount:s=64}=e,n=this._renderer,l=this.camera;if(!n._initialized)return;l.updateMatrixWorld(),(this._debugBoundsQuad===void 0||this._debugBoundsData!==this._bvhData||this._debugBoundsShadingModel!==this._shadingModel)&&this._buildDebugBoundsQuad();let a=this._debugBoundsUniforms;a.cameraToModelMatrix.value.copy(l.matrixWorld),a.inverseProjectionMatrix.value.copy(l.projectionMatrixInverse),a.displayTLAS.value=t?1:0,a.displayBLAS.value=r?1:0,a.stopAtSurface.value=i?1:0,a.saturationCount.value=s;let u=n.getRenderTarget(),c=n.autoClear,f=n.toneMapping;n.setRenderTarget(null),n.autoClear=!0,n.toneMapping=Qt,this._debugBoundsQuad.render(n),n.setRenderTarget(u),n.autoClear=c,n.toneMapping=f}_buildDebugBoundsQuad(){let{_bvhData:e,_shadingModel:t}=this,r=$f(e,t),i=new Ye;i.colorNode=r(gt(Ge())).context({bvhData:e,shadingModel:t}),this._debugBoundsQuad===void 0?this._debugBoundsQuad=new lr(i):(this._debugBoundsQuad.material.dispose(),this._debugBoundsQuad.material=i),this._debugBoundsUniforms=r.uniforms,this._debugBoundsData=e,this._debugBoundsShadingModel=t}renderTextureAtlas(e=0){let t=this._renderer;this._atlasDebugQuad||(this._atlasDebugQuad=new lr(new Eo));let r=this._atlasDebugQuad;r.material.texture=this.textureAtlas.texture,r.material.layer=e,t.setRenderTarget(null),r.render(t)}renderSampleDensity(){let e=this._renderer;if(!e._initialized)return;this.getSampleCountsAsync(),this._sampleDensityQuad||(this._sampleDensityQuad=new lr(new Bo));let t=e.toneMapping;e.toneMapping=Qt;let r=this._sampleDensityQuad;r.material.texture=this._pathTracer.sampleCountTarget,r.material.minCount=this._lastSampleCounts.min,r.material.maxCount=this._lastSampleCounts.max,e.setRenderTarget(null),r.render(e),e.toneMapping=t}renderAuxBuffer(e="albedo"){let t=this._renderer,r=this._pathTracer;if(!t._initialized||!r.auxTarget)return;this._auxDebugQuad||(this._auxDebugQuad=new lr(new Lo));let i=t.toneMapping;t.toneMapping=Qt;let s=this._auxDebugQuad;s.material.texture=r.auxTarget,s.material.showNormal=e==="normal",t.setRenderTarget(null),s.render(t),t.toneMapping=i}dispose(){this._pathTracer.dispose(),this._bvhData.dispose(),this._lightsInfo.dispose(),this._shadingModel.dispose(),this._environmentCache.dispose(),this._backgroundCache.dispose(),this._lowResTarget.dispose(),this._inputTarget?.dispose(),this._blitQuad.dispose(),this._blitQuad.material.dispose(),this._atlasDebugQuad?.dispose(),this._atlasDebugQuad?.material.dispose(),this._sampleDensityQuad?.dispose(),this._sampleDensityQuad?.material.dispose(),this._auxDebugQuad?.dispose(),this._auxDebugQuad?.material.dispose(),this._debugBoundsQuad!==void 0&&(this._debugBoundsQuad.dispose(),this._debugBoundsQuad.material.dispose()),this._timer.dispose(),this._renderWatchdog.dispose()}getRenderTime(){return this._renderTime}};var Zo=class extends jl{constructor(){super(),this.isEquirectCamera=!0}};var Dh=new P;Zo.prototype.getCameraRayFn=function(){let e=R(new H);return{fn:p`
		fn getCameraRay( pixel: vec2u, sample: vec2f, resolution: vec2f, ray: ptr<function, ${k}> ) -> bool {

			// screen uv to spherical direction, matching three.js' equirect orientation
			let uv = ( vec2f( pixel ) + sample ) / resolution;
			let theta = ( uv.x - 0.5 ) * 2.0 * ${Oe};
			let phi = ( 1.0 - uv.y ) * ${Oe};
			let sinPhi = sin( phi );
			let direction = vec3f( sinPhi * cos( theta ), cos( phi ), sinPhi * sin( theta ) );

			// equirect ignores the projection - orient by the camera world matrix and place the origin.
			// there is no projection far plane, so the trace distance is unbounded
			ray.origin = ( ${e} * vec4f( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
			ray.direction = ( ${e} * vec4f( direction, 0.0 ) ).xyz;
			ray.maxDist = 0.0;
			return true;

		}
	`,update:()=>(e.value.copy(this.matrixWorld),!1),getRayOriginBounds:(s,n)=>(n.copy(this.matrixWorld),s.set(Dh.set(0,0,0),Dh))}};var Jo=class extends kr{set bokehSize(e){this.fStop=this.getFocalLength()/e}get bokehSize(){return this.getFocalLength()/this.fStop}constructor(...e){super(...e),this.fStop=1.4,this.apertureBlades=0,this.apertureRotation=0,this.focusDistance=25,this.anamorphicRatio=1}copy(e,t){return super.copy(e,t),this.fStop=e.fStop,this.apertureBlades=e.apertureBlades,this.apertureRotation=e.apertureRotation,this.focusDistance=e.focusDistance,this.anamorphicRatio=e.anamorphicRatio,this}};var Xp=p`
	fn sampleCircle( uv: vec2f ) -> vec2f {

		let angle = 2.0 * ${Oe} * uv.x;
		let radius = sqrt( uv.y );
		return vec2f( cos( angle ), sin( angle ) ) * radius;

	}
`,Yp=p`
	fn sampleTriangle( a: vec2f, b: vec2f, c: vec2f, rIn: vec2f ) -> vec2f {

		let e1 = a - b;
		let e2 = c - b;

		var r = rIn;
		if ( r.x + r.y > 1.0 ) {

			r = vec2f( 1.0 ) - r;

		}

		return e1 * r.x + e2 * r.y;

	}
`,Zp=p`
	fn sampleRegularPolygon( sidesIn: i32, uvw: vec3f ) -> vec2f {

		let sides = max( sidesIn, 3 );
		let anglePerSegment = 2.0 * ${Oe} / f32( sides );
		let segment = floor( f32( sides ) * uvw.x );

		let angle1 = anglePerSegment * segment;
		let angle2 = angle1 + anglePerSegment;
		let a = vec2f( sin( angle1 ), cos( angle1 ) );
		let b = vec2f( 0.0, 0.0 );
		let c = vec2f( sin( angle2 ), cos( angle2 ) );

		return ${Yp}( a, b, c, uvw.yz );

	}
`,Jp=p`
	fn sampleAperture( blades: i32, uvw: vec3f ) -> vec2f {

		if ( blades == 0 ) {

			return ${Xp}( uvw.xy );

		} else {

			return ${Zp}( blades, uvw );

		}

	}
`,eg=p`
	fn rotateVector( v: vec2f, t: f32 ) -> vec2f {

		let vc = cos( t );
		let vs = sin( t );
		return vec2f( v.x * vc - v.y * vs, v.x * vs + v.y * vc );

	}
`;Jo.prototype.getCameraRayFn=function(){let e=R(new H),t=R(new H),r=R(0),i=R(0),s=R(0,"int"),n=R(0),l=R(1);return{fn:p`
		fn getCameraRay( pixel: vec2u, sample: vec2f, resolution: vec2f, ray: ptr<function, ${k}> ) -> bool {

			// base ray
			let uv = ( vec2f( pixel ) + sample ) / resolution;
			let ndc = uv * 2.0 - vec2f( 1.0 );
			*ray = ${ar}( ndc, ${e}, ${t} );

			// camera state
			let forward = normalize( ( ${e} * vec4f( 0.0, 0.0, - 1.0, 0.0 ) ).xyz );
			let cameraOrigin = ( ${e} * vec4f( 0.0, 0.0, 0.0, 1.0 ) ).xyz;

			// depth of field
			// measure focus distance from the camera origin along the optical axis so the focal
			// surface is a flat plane perpendicular to the camera forward vector rather than a sphere
			let focalPoint = cameraOrigin + ray.direction * ( ${r} / dot( ray.direction, forward ) );
			let nearDistance = dot( ray.origin - cameraOrigin, forward );

			// sample the aperture shape
			let shapeUVW = ${Ef}( ${Nf} );
			var apertureSample = ${Jp}( ${s}, shapeUVW );
			apertureSample *= ${i} * 0.5 * 1e-3;

			// rotate + squash the sample for anamorphic apertures
			apertureSample =
				${eg}( apertureSample, ${n} )
				* vec2f( ${l}, 1.0 / ${l} );

			// aim from the aperture through the focal point, starting on the near plane like the base ray
			ray.origin = cameraOrigin + ( ${e} * vec4f( apertureSample, 0.0, 0.0 ) ).xyz;
			ray.direction = normalize( focalPoint - ray.origin );
			ray.origin += ray.direction * ( nearDistance / dot( ray.direction, forward ) );

			return true;

		}
	`,update:()=>(this.coordinateSystem=Er,this.updateMatrixWorld(),this.updateProjectionMatrix(),e.value.copy(this.matrixWorld),t.value.copy(this.projectionMatrixInverse),r.value=this.focusDistance,i.value=this.bokehSize,s.value=this.apertureBlades,n.value=this.apertureRotation,l.value=this.anamorphicRatio,!1),getRayOriginBounds:(f,d)=>{let h=this.bokehSize*.5*.001*Math.max(this.anamorphicRatio,1/this.anamorphicRatio);return d.copy(this.matrixWorld),Pi(this,f).expandByScalar(h)}}};var Fh=new H,Mh=new H;Kl.prototype.getCameraRayFn=function(){let e={fn:null,update:null,getRayOriginBounds:null},t=Zl(0),r=As([],"mat4"),i=As([],"mat4"),s=As([],"vec4");return e.fn=p`
		fn getCameraRay( pixel: vec2u, sample: vec2f, resolution: vec2f, ray: ptr<function, ${k}> ) -> bool {

			let point = vec2f( pixel ) + sample;

			for ( var i = 0u; i < ${t}u; i ++ ) {

				let viewport = ${s}[ i ];
				let viewportMax = viewport.xy + viewport.zw;
				if ( all( point >= viewport.xy ) && all( point < viewportMax ) ) {

					let cameraUv = ( point - viewport.xy ) / viewport.zw;
					let ndc = cameraUv * 2.0 - vec2f( 1.0 );
					*ray = ${ar}( ndc, ${r}[ i ], ${i}[ i ] );
					return true;

				}

			}

			return false;

		}
	`,e.update=()=>{let{cameras:n}=this,l=t.value!==n.length;for(t.value=n.length;s.array.length<n.length;)s.array.push(new xr),r.array.push(new H),i.array.push(new H);r.array.length=n.length,i.array.length=n.length,s.array.length=n.length;for(let a=0;a<n.length;a++){let u=n[a],c=u.viewport;u.coordinateSystem=Er,u.updateMatrixWorld(),u.updateProjectionMatrix(),r.array[a].copy(u.matrixWorld),i.array[a].copy(u.projectionMatrixInverse),s.array[a].copy(c)}return l},e.getRayOriginBounds=(n,l)=>{l.copy(this.matrixWorld),Fh.copy(this.matrixWorld).invert();for(let a of this.cameras)Mh.multiplyMatrices(Fh,a.matrixWorld),Pi(a,n,Mh);return n},e};export{xe as DataTexture,Bi as DataUtils,ea as EquirectangularReflectionMapping,pt as HalfFloatType,Ah as MeshStandardMaterial,Ue as RGBAFormat,Ph as RectAreaLight,Pl as WebGPUPathTracer};
