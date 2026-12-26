/* Sitio de un restaurante. Todo lo propio del cliente está en su config.json.
   index.html?cliente=<carpeta> lee ../clientes/<carpeta>/; sin `cliente`, la carpeta donde está la página. */
(async()=>{
const cliente=(new URLSearchParams(location.search).get("cliente")||"").replace(/[^a-z0-9-]/g,"");
const base=cliente?"../clientes/"+cliente+"/":document.documentElement.dataset.base||"",suelto=window.DATOS; /* DATOS: versión de un solo archivo */
const ruta=f=>suelto?suelto.archivos[f]:base+f;
let C;try{if(suelto)C=suelto.config;else{const q=await fetch(base+"config.json");if(!q.ok)throw 0;C=await q.json()}}catch{document.body.innerHTML='<p style="padding:40px;text-align:center">No se pudo cargar la carta. Recarga la página.</p>';return}
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const money=n=>"$"+Math.round(n).toLocaleString("es-CO");
const r=document.documentElement.style,K=C.colores;
r.setProperty("--p",K.vino);r.setProperty("--g",K.dorado);r.setProperty("--d",K.grafito);
document.title=C.nombre+" "+C.subtitulo;
$("bName").textContent=C.nombre;$("bSub").textContent=C.subtitulo;$("fName").textContent=(C.demo?"Demostración, no es el sitio oficial · ":"")+C.nombre+" "+C.subtitulo;
$("hKicker").textContent=C.portada.antetitulo;$("hTitle").textContent=C.portada.titulo;$("hText").textContent=C.portada.texto;
$("vAddr").textContent=C.direccion||"";$("boxDir").hidden=!C.direccion;
$("vPhone").textContent=C.whatsapp.replace(/^57(\d{3})(\d{3})(\d{4})$/,"$1 $2 $3");
const wa=t=>"https://wa.me/"+C.whatsapp+"?text="+encodeURIComponent(t);
$("vWa").href=wa("Hola "+C.nombre+", quiero más información.");
const HORAS=C.horario||[],MIN=C.pedidoMinimo||0,FEE=C.domicilio;
if(C.demo){const d={direccion:"dirección",horario:"horario",pedidoMinimo:"pedido mínimo",domicilio:"valor del domicilio"},l=(C.porConfirmar||[]).map(k=>d[k]);$("sampleNote").hidden=false;$("sampleNote").textContent="Demo: los pedidos llegan a un número de prueba."+(l.length?" Por confirmar con el restaurante: "+l.join(", ")+".":"")}

/* ---------- Horario ---------- */
const days=["Domingo","Lunes","Martes","Miércoles","Jueves","Viernes","Sábado"];
const nowBog=()=>{const p=new Intl.DateTimeFormat("en-US",{timeZone:"America/Bogota",weekday:"short",hour:"2-digit",minute:"2-digit",hour12:false}).formatToParts(new Date());const g=t=>p.find(x=>x.type===t).value;return{d:["Sun","Mon","Tue","Wed","Thu","Fri","Sat"].indexOf(g("weekday")),m:(+g("hour")%24)*60+ +g("minute")}};
const mins=s=>{const[a,b]=s.split(":");return a*60+ +b};
const fmt=s=>{let[h,m]=s.split(":").map(Number);const ap=h>=12?"p. m.":"a. m.";h=h%12||12;return h+(m?":"+String(m).padStart(2,"0"):"")+" "+ap};
function openState(){const n=nowBog();const today=HORAS.filter(h=>h[0]===n.d);const cur=today.find(h=>n.m>=mins(h[1])&&n.m<mins(h[2]));if(cur)return{open:true,label:"Abierto ahora · cierra a las "+fmt(cur[2])};
  const later=today.find(h=>mins(h[1])>n.m);if(later)return{open:false,label:"Cerrado ahora · abre hoy a las "+fmt(later[1])};
  for(let i=1;i<=7;i++){const d=(n.d+i)%7;const f=HORAS.filter(h=>h[0]===d).sort((a,b)=>mins(a[1])-mins(b[1]))[0];if(f)return{open:false,label:"Cerrado ahora · abre "+(i===1?"mañana":"el "+days[d].toLowerCase())+" a las "+fmt(f[1])}}
  return{open:false,label:"Cerrado"}}
const st=openState();$("status").hidden=$("boxHor").hidden=!HORAS.length;$("status").classList.toggle("on",st.open);$("status").querySelector("span").textContent=st.label;
const tdy=nowBog().d;
$("vHours").innerHTML=[1,2,3,4,5,6,0].map(d=>{const t=HORAS.filter(h=>h[0]===d);return`<li class="${d===tdy?"today":""}"><span>${days[d]}</span><span>${t.length?t.map(h=>fmt(h[1])+" – "+fmt(h[2])).join("<br>"):"Cerrado"}</span></li>`}).join("");

/* ---------- Carta: con foto real, tarjeta; sin foto, solo texto ---------- */
let cat=C.categorias[0].id;
const all=C.categorias.flatMap(c=>c.platos);
const find=id=>all.find(i=>i.id===id);
const choose=it=>it.opciones?openOptions(it):addToCart(it,[],"");
function renderTabs(){$("tabs").innerHTML=C.categorias.map(c=>`<button type="button" data-c="${esc(c.id)}" aria-pressed="${c.id===cat}">${esc(c.nombre)}</button>`).join("")}
const card=it=>{const off=it.available===false,tag=off?"Agotado hoy":it.insignia||"",t=tag?`<span class="tag"${off?' style="background:#555;color:#fff"':""}>${esc(tag)}</span>`:"";return`<article class="item ${off?"off":""}">
  ${it.foto?`<div class="ph"><img src="${esc(ruta(it.foto))}" alt="${esc(it.nombre)}" loading="lazy">${t}</div>`:""}
  <div class="b">${!it.foto&&t?`<div>${t.replace('class="tag"','class="tag sf"')}</div>`:""}<h3>${esc(it.nombre)}</h3><p>${esc(it.descripcion||"")}</p><div class="row"><span class="price">${money(it.precio)}</span><button class="add" type="button" data-id="${esc(it.id)}" aria-label="${off?"Agotado":"Agregar"}: ${esc(it.nombre)}" ${off?"disabled":""}>${off?"Agotado":"Agregar"}</button></div></div></article>`};
function renderGrid(){const c=C.categorias.find(c=>c.id===cat),f=c.platos.filter(p=>p.foto),s=c.platos.filter(p=>!p.foto);
  $("grid").innerHTML=(f.length?`<div class="grid">${f.map(card).join("")}</div>`:"")+(s.length?`<div class="grid ${f.length?"solo":""}">${s.map(card).join("")}</div>`:"");$("alcohol").hidden=!c.alcohol}
$("tabs").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const x=$("tabs").scrollLeft;cat=b.dataset.c;renderTabs();$("tabs").scrollLeft=x;renderGrid()});
$("grid").addEventListener("click",e=>{const b=e.target.closest(".add");if(b&&!b.disabled)choose(find(b.dataset.id))});
renderTabs();renderGrid();

/* ---------- Opciones de un plato ---------- */
function openOptions(it){const m=$("modal");m.innerHTML=`<h3>${esc(it.nombre)}</h3><p style="margin:0;color:var(--mut)">${money(it.precio)}</p>
  ${it.opciones.map((o,oi)=>`<fieldset class="opt"><legend>${esc(o.nombre)}</legend><div class="chips">${o.valores.map((c,ci)=>`<label><input type="${o.tipo!=="varios"?"radio":"checkbox"}" name="o${oi}" value="${esc(c)}" ${o.tipo!=="varios"&&ci===0?"checked":""}>${esc(c)}</label>`).join("")}</div></fieldset>`).join("")}
  <label style="display:grid;gap:6px;margin-top:14px;font-size:14px;color:var(--mut)">Nota para la cocina<input id="optNote" placeholder="Ej.: sin sal" style="min-height:46px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--ink);padding:10px 12px"></label>
  <div style="display:flex;gap:10px;margin-top:18px"><button class="btn" style="flex:1;background:var(--card);color:var(--ink);border:1px solid var(--line)" id="optCancel">Cancelar</button><button class="btn gold" style="flex:1" id="optOk">Agregar</button></div>`;
  m.classList.add("show");$("ov").classList.add("show");
  $("optCancel").onclick=closeAll;
  $("optOk").onclick=()=>{const sel=it.opciones.map((o,oi)=>{const v=[...m.querySelectorAll(`input[name=o${oi}]:checked`)].map(x=>x.value);return v.length?(o.tipo==="varios"?o.nombre+" "+v.join(", "):o.nombre+": "+v[0]):""}).filter(Boolean);addToCart(it,sel,$("optNote").value.trim());closeAll()}}

/* ---------- Carrito ---------- */
let cart=[];const datos={};$("drawer").addEventListener("input",e=>{if(e.target.id)datos[e.target.id]=e.target.value});
let mode="Domicilio";let pay="Nequi";
const KEY="pedido-anterior-"+C.nombre;
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY)||"null")}catch{return null}};
const save=v=>{try{localStorage.setItem(KEY,JSON.stringify(v))}catch{}};
function addToCart(it,sel,note){const k=it.id+"|"+sel.join("|")+"|"+note;const ex=cart.find(c=>c.k===k);ex?ex.q++:cart.push({k,id:it.id,name:it.nombre,price:it.precio,sel,note,q:1});update();toast(it.nombre+" agregado")}
const sub=()=>cart.reduce((a,c)=>a+c.price*c.q,0);
function update(){$("count").textContent=cart.reduce((a,c)=>a+c.q,0);if($("drawer").classList.contains("show"))renderCart()}
/* cada media hora mientras esté abierto: hoy lo que falte, o el próximo día de servicio */
function horas(abierto){if(!HORAS.length)return["Lo antes posible"];const n=nowBog(),o=abierto?["Lo antes posible"]:[];
  for(let i=0;i<=7;i++){const d=(n.d+i)%7,l=[];for(const h of HORAS.filter(h=>h[0]===d))for(let m=mins(h[1])+30;m<=mins(h[2]);m+=30)if(i||m>n.m+30)l.push((i===0?"Hoy":i===1?"Mañana":days[d])+", "+fmt(Math.floor(m/60)+":"+String(m%60).padStart(2,"0")));if(l.length||o.length)return o.concat(l)}
  return o}
function renderCart(){const prev=load();
  if(!cart.length){$("cartBody").innerHTML=`<p class="empty">Aún no has agregado platos.</p>${prev?`<button class="again" id="again">Repetir mi último pedido (${prev.items.length} ${prev.items.length===1?"plato":"platos"})</button>`:""}`;$("cartFoot").innerHTML=`<a class="btn gold" href="#carta" id="goMenu">Ver la carta</a>`;
    if(prev)$("again").onclick=()=>{cart=prev.items.flatMap(c=>{const it=find(c.id);return it&&it.available!==false?[{...c,name:it.nombre,price:it.precio}]:[]});update();renderCart()};
    $("goMenu").onclick=closeAll;return}
  const s=openState();const fee=mode==="Domicilio"?FEE||0:0;
  $("cartBody").innerHTML=cart.map((c,i)=>`<div class="ci"><b>${esc(c.name)}</b><div class="qty"><button data-i="${i}" data-d="-1" aria-label="Quitar uno">−</button><span>${c.q}</span><button data-i="${i}" data-d="1" aria-label="Agregar uno">+</button></div>${c.sel.length||c.note?`<small>${esc([...c.sel,c.note].filter(Boolean).join(" · "))}</small>`:""}<small>${money(c.price*c.q)}</small></div>`).join("")+`
  ${s.open?"":`<p class="warn">${esc(s.label)}. Elige abajo para cuándo lo quieres.</p>`}
  <div class="seg" id="modeSeg">${["Domicilio","Recoger en el local"].map(m=>`<button type="button" aria-pressed="${m===mode}">${m}</button>`).join("")}</div>
  <label>Nombre<input id="cName" autocomplete="name" placeholder="¿Quién recibe?"></label>
  ${mode==="Domicilio"?`<label>Dirección y barrio<input id="cAddr" autocomplete="street-address" placeholder="Ej.: Cra 5 #10-20, Altico"></label>`:""}
  <label>¿Para cuándo?<select id="cWhen">${horas(s.open).map(t=>`<option>${t}</option>`).join("")}</select></label>
  <label>Forma de pago<select id="cPay">${["Nequi","Transferencia","Efectivo","Datáfono al recibir"].map(p=>`<option ${p===pay?"selected":""}>${p}</option>`).join("")}</select></label>
  <label>Nota general<textarea id="cNote" placeholder="Ej.: tocar el timbre del apartamento 302"></textarea></label>`;
  $("cartFoot").innerHTML=`${fee?`<div class="tot" style="font-size:15px;font-weight:600"><span>Domicilio</span><span>${money(fee)}</span></div>`:""}<div class="tot"><span>Total</span><span>${money(sub()+fee)}</span></div>
  ${mode==="Domicilio"&&sub()<MIN?`<p class="warn" style="margin:0">El pedido mínimo para domicilio es ${money(MIN)}.</p>`:""}
  <p class="err" id="cErr" role="alert" style="color:#c0392b"></p><a class="btn gold" id="send" href="#">Enviar pedido por WhatsApp</a>`;
  $("cartBody").querySelectorAll(".qty button").forEach(b=>b.onclick=()=>{const c=cart[b.dataset.i];c.q+= +b.dataset.d;if(c.q<1)cart.splice(b.dataset.i,1);update();renderCart()});
  $("modeSeg").querySelectorAll("button").forEach(b=>b.onclick=()=>{mode=b.textContent;renderCart()});
  for(const k of["cName","cAddr","cNote","cWhen"])if($(k)&&datos[k]&&(k!=="cWhen"||[...$(k).options].some(o=>o.value===datos[k])))$(k).value=datos[k];
  $("cPay").onchange=e=>pay=e.target.value;
  $("send").onclick=sendOrder}
function sendOrder(e){const n=$("cName").value.trim(),a=$("cAddr")?.value.trim();const err=$("cErr");
  if(!n){e.preventDefault();err.textContent="Escribe tu nombre.";return}
  if(mode==="Domicilio"&&!a){e.preventDefault();err.textContent="Escribe la dirección de entrega.";return}
  if(mode==="Domicilio"&&sub()<MIN){e.preventDefault();err.textContent="Agrega más platos para llegar al pedido mínimo.";return}
  const num="#"+String(Date.now()).slice(-4);const fee=mode==="Domicilio"?FEE||0:0;
  const lines=[(C.demo?"[PEDIDO DE PRUEBA] ":"")+"Nuevo pedido "+num+" – "+C.nombre,"",...cart.map(c=>`${c.q} × ${c.name} — ${money(c.price*c.q)}${c.sel.length||c.note?"\n   "+[...c.sel,c.note].filter(Boolean).join(" · "):""}`),"",mode!=="Domicilio"?"":FEE==null?"Domicilio: por confirmar":fee?"Domicilio: "+money(fee):"Domicilio: gratis","Total: "+money(sub()+fee),"","Entrega: "+mode,a?"Dirección: "+a:"","Para: "+$("cWhen").value,"Pago: "+$("cPay").value,"Nombre: "+n,$("cNote").value.trim()?"Nota: "+$("cNote").value.trim():""].filter((l,i,arr)=>l!==""||arr[i-1]!=="");
  $("send").href=wa(lines.join("\n"));save({items:cart.map(c=>({...c}))});setTimeout(()=>{cart=[];update();renderCart();toast("Pedido "+num+" listo en WhatsApp")},400)}
function openCart(){renderCart();$("drawer").classList.add("show");$("ov").classList.add("show")}
function closeAll(){$("drawer").classList.remove("show");$("modal").classList.remove("show");$("ov").classList.remove("show")}
$("openCart").onclick=openCart;$("closeCart").onclick=closeAll;$("ov").onclick=closeAll;
addEventListener("keydown",e=>{if(e.key==="Escape")closeAll()});
let tt;function toast(t){const el=$("toast");el.textContent=t;el.classList.add("show");clearTimeout(tt);tt=setTimeout(()=>el.classList.remove("show"),1800)}

/* ---------- Reservas ---------- */
$("rPeople").innerHTML=Array.from({length:12},(_,i)=>`<option>${i+1} ${i?"personas":"persona"}</option>`).join("")+"<option>Más de 12</option>";$("rPeople").selectedIndex=1;
const t=new Date();$("rDate").min=`${t.getFullYear()}-${String(t.getMonth()+1).padStart(2,"0")}-${String(t.getDate()).padStart(2,"0")}`;
$("resForm").addEventListener("submit",e=>{e.preventDefault();const d=$("rDate").value,h=$("rTime").value,n=$("rName").value.trim();
  if(!d||!h||!n){$("rErr").textContent="Completa fecha, hora y nombre.";return}$("rErr").textContent="";
  const[y,mo,da]=d.split("-");const msg=[(C.demo?"[RESERVA DE PRUEBA] ":"")+"Solicitud de reserva – "+C.nombre,"","Fecha: "+da+"/"+mo+"/"+y,"Hora: "+fmt(h),"Personas: "+$("rPeople").value,"Ocasión: "+$("rOcc").value,"Nombre: "+n,$("rNote").value.trim()?"Comentarios: "+$("rNote").value.trim():""].filter(Boolean).join("\n");
  const a=document.createElement("a");a.href=wa(msg);a.target="_blank";a.rel="noopener";document.body.appendChild(a);a.click();a.remove();e.target.reset();$("rPeople").selectedIndex=1;toast("Abriendo WhatsApp…")});

/* ---------- Los más pedidos: tomas reales, al arrastrar se mueve la cámara ---------- */
const tops=[...(C.destacados||[])].sort((a,b)=>a.puesto-b.puesto).filter(d=>find(d.id));
if(!tops.length)$("stage").hidden=true;else{
  const cv=$("vivaC"),cx=cv.getContext("2d"),caja=$("viva"),quieto=matchMedia("(prefers-reduced-motion:reduce)").matches,cache={};
  let d,F=[],pos=0,meta=0,drag=false,lx=0,t0=0,pausa=0,visible=true,hecho=-1;
  const nombre=(d,i)=>d.viva+"/"+String(i).padStart(2,"0")+".webp";
  const pide=(d,i)=>{const c=cache[d.id]||(cache[d.id]=[]);if(!c[i]){const m=c[i]=new Image();m.onload=()=>{m.ok=true;hecho=-1};m.src=ruta(nombre(d,i))}return c[i]};
  /* siempre un cuadro real, sin mezclar: mezclarlos deja la comida borrosa */
  function pinta(){let k=Math.round(pos);if(!(F[k]&&F[k].ok)){k=-1;F.forEach((m,i)=>{if(m&&m.ok&&(k<0||Math.abs(i-pos)<Math.abs(k-pos)))k=i})}
    if(k<0||k===hecho)return;cx.drawImage(F[k],0,0,cv.width,cv.height);hecho=k}
  function ver(x){d=x;const it=find(d.id),n=d.cuadros,off=it.available===false;$("tops").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===d.id));
    $("vivaT").textContent=d.ilustrativa?"Arrastra para girar el plato":"Arrastra para mover la cámara";$("ilus").hidden=!d.ilustrativa;$("dName").textContent=d.nombreCorto;$("dPrice").textContent=money(it.precio);$("dAdd").disabled=off;$("dAdd").textContent=off?"Agotado":"Agregar";$("dAdd").setAttribute("aria-label",(off?"Agotado: ":"Agregar: ")+it.nombre);cv.setAttribute("aria-label",d.nombreCorto);
    pos=meta=(n-1)/2;hecho=-1;t0=performance.now();F=cache[d.id]||(cache[d.id]=[]);const m=pide(d,Math.round(pos)),resto=()=>{for(let i=0;i<n;i++)pide(d,i)};m.ok?resto():(m.addEventListener("load",resto),m.addEventListener("error",resto))}
  $("tops").innerHTML=tops.map(d=>`<button type="button" data-id="${esc(d.id)}">${esc(d.nombreCorto)}</button>`).join("");
  $("tops").hidden=tops.length<2;
  $("tops").onclick=e=>{const b=e.target.closest("button");if(b)ver(tops.find(d=>d.id===b.dataset.id))};
  $("dAdd").onclick=()=>choose(find(d.id));
  cv.onpointerdown=e=>{drag=true;lx=e.clientX;meta=pos;cv.setPointerCapture(e.pointerId);caja.classList.add("tocada")};
  cv.onpointermove=e=>{if(!drag)return;meta=Math.max(0,Math.min(d.cuadros-1,meta+(d.sentido||-1)*(e.clientX-lx)/cv.clientWidth*d.cuadros*1.2));lx=e.clientX};
  cv.onpointerup=cv.onpointercancel=()=>{if(!drag)return;drag=false;pausa=performance.now()+2500;t0=0};
  new IntersectionObserver(e=>visible=e[0].isIntersecting).observe(cv);
  ver(tops[0]);
  (function bucle(t){requestAnimationFrame(bucle);if(!visible)return;const h=(d.cuadros-1)/2;
    if(!drag&&!quieto&&t>pausa){if(!t0)t0=t-Math.asin(Math.max(-1,Math.min(1,(pos-h)/(h*.96))))*2200;meta=h+Math.sin((t-t0)/2200)*h*.96}
    pos+=(meta-pos)*(drag?.35:.12);if(Math.abs(meta-pos)<.003)pos=meta;pinta()})(performance.now());
}
})();
