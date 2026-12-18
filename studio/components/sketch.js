// Original planning layouts. Final artwork must follow the project's approved style.
function sketch(canvas, id, labels, t, accent = "#88e2c1") {
  const ctx = canvas.getContext("2d");
  const w = canvas.width, h = canvas.height, unit = Math.min(w,h);
  const ease = start => 1 - (1 - Math.max(0,Math.min(1,(t-start)/.56)))**3;
  const text = (s,x,y,size,amount=1,color="#f3f7fc",limit=.82) => {
    ctx.save();
    ctx.globalAlpha = amount;
    ctx.fillStyle = color;
    ctx.font = "600 " + size*unit + "px system-ui";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(s),x*w,(y+.05*(1-amount))*h,w*limit);
    ctx.restore();
  };
  ctx.fillStyle="#161d28"; ctx.fillRect(0,0,w,h);
  ctx.fillStyle="#273341";
  for(let x=0;x<w;x+=unit/18) for(let y=0;y<h;y+=unit/18) ctx.fillRect(x,y,2,2);
  const [a,b]=labels;
  ctx.fillStyle=accent;
  if(id==="metric"){
    text(a,.5,.44,.33,ease(0),accent);
    text(b,.5,.7,.084,ease(.36));
  } else if(id==="sequence" || id==="comparison"){
    text(a,.24,.5,.15,ease(0),"white",.34);
    if(id==="sequence"){
      const x=w*(.43+.14*ease(.3));
      ctx.fillRect(.43*w,h*.5,x-.43*w,unit*.009);
      text("›",x/w,.493,.12,ease(.35),accent);
    } else ctx.fillRect(.5*w,.35*h,unit*.006,.3*h*ease(.24));
    text(b,.76,.5,.15,ease(.55),accent,.34);
  } else if(id==="source"){
    ctx.fillStyle="#e9edf0"; ctx.fillRect(.1*w,.2*h,.8*w,.6*h);
    text(a,.5,.36,.064,ease(0),"#425063",.68);
    ctx.fillStyle=accent; ctx.fillRect(.15*w,.49*h,.70*w*ease(.5),.16*h);
    text(b,.5,.57,.095,ease(.25),"#16202b",.65);
  } else {
    text(a,.5,.45,.15,ease(0));
    text(b,.5,.63,.08,ease(.45),accent);
  }
}
