"use strict";const $=id=>document.getElementById(id),E=ServiceDesk;let data=[],current=[],page=0,epoch=0;
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text??"";return n;},pct=n=>n===null?"N/A":n.toFixed(1)+"%",num=n=>n===null?"N/A":n.toFixed(1);
function msg(s,error=false){$("status").textContent=s;$("status").className=error?"error":"";}
function row(values){const tr=el("tr");for(const x of values)tr.append(el("td",x));return tr;}
function setOptions(){for(const k of ["queue","priority","month"]){$(k).replaceChildren();const all=el("option","All "+(k==="month"?"months":k==="priority"?"priorities":"queues"));all.value="all";$(k).append(all);for(const v of [...new Set(data.map(x=>x[k]))].sort()){const o=el("option",v);o.value=v;$(k).append(o);}}}
function bar(id,rows,metric,format,max){$(id).replaceChildren();for(const r of rows){const d=el("div");d.className="barrow";const meter=el("meter");meter.min=0;meter.max=max||1;meter.value=r[metric]??0;meter.setAttribute("aria-label",r.name+" "+format(r[metric]));d.append(el("span",r.name),meter,el("span",format(r[metric])));$(id).append(d);}}
function render(){page=0;current=E.filter(data,Object.fromEntries(["queue","priority","month"].map(k=>[k,$(k).value])));const m=E.metrics(current),g=E.groups(current,"queue"),months=E.groups(current,"month");for(const [id,value] of Object.entries({tickets:m.tickets,resolved:m.resolved,open:m.open,sla:pct(m.sla),reopened:pct(m.reopened),avg:num(m.avg)}))$(id).textContent=value;bar("queuechart",g,"sla",pct,100);bar("misschart",g,"misses",String,Math.max(1,...g.map(x=>x.misses)));bar("monthchart",months,"tickets",String,Math.max(1,...months.map(x=>x.tickets)));$("summary").replaceChildren();for(const r of g)$("summary").append(row([r.name,r.tickets,r.resolved,r.open,r.within,r.misses,pct(r.sla)]));const ranked=[...g].sort((a,b)=>b.misses-a.misses);$("insight").textContent=m.misses?ranked[0].name+" contributes "+ranked[0].misses+" of "+m.misses+" resolved misses ("+pct(100*ranked[0].misses/m.misses)+"). Investigate the selected cohort.":m.resolved?"No resolved misses in the selected records.":"No resolved tickets in the selected records.";$("export").disabled=!current.length;extra();detail();updateGoal();drawBI();}
function extra(){const g=E.groups(current,"queue"),m=E.metrics(current),ranked=[...g].sort((a,b)=>b.misses-a.misses);$("pareto").textContent=m.misses?ranked.slice(0,2).map(x=>x.name).join(" + ")+" account for "+pct(100*ranked.slice(0,2).reduce((n,x)=>n+x.misses,0)/m.misses)+" of resolved misses.":"No resolved misses.";
$("heatmap").replaceChildren();for(const r of g){const tr=row([r.name]);for(const p of ["P1","P2","P3"]){const k=E.metrics(current.filter(x=>x.queue===r.name&&x.priority===p));const td=el("td",k.resolved?k.misses+" / "+k.resolved:"N/A");td.className=!k.resolved?"heat-none":k.misses/k.resolved>=.25?"heat-high":"";tr.append(td);}$("heatmap").append(tr);}
const bins=[{name:"0–4 hours",lo:0,hi:4},{name:"5–12 hours",lo:5,hi:12},{name:"13–24 hours",lo:13,hi:24},{name:"25+ hours",lo:25,hi:Infinity}].map(b=>({...b,n:current.filter(x=>x.hours!==null&&x.hours>=b.lo&&x.hours<=b.hi).length}));bar("duration",bins,"n",String,Math.max(1,...bins.map(x=>x.n)));$("qualitysummary").textContent=data.length+" validated tickets in the current dataset; "+current.length+" match the filters. Source label: "+$("origin").textContent+".";whatif();}
function whatif(){const factor=Number($("factor").value),resolved=current.filter(x=>x.hours!==null),within=resolved.filter(x=>x.hours<=x.target*factor).length;$("whatif").textContent=factor.toFixed(2)+"× targets: "+(resolved.length?pct(100*within/resolved.length):"N/A")+" ("+within+" of "+resolved.length+" resolved)";}
function showPage(name){for(const v of document.querySelectorAll("[data-report]"))v.hidden=v.dataset.report!==name;for(const b of document.querySelectorAll("[data-page]"))b.setAttribute("aria-pressed",String(b.dataset.page===name));}
function detail(){const f=$("detail").value;const rows=current.filter(x=>f==="all"||x.status===f||f==="miss"&&x.status==="Resolved"&&x.hours>x.target);const n=25;page=Math.max(0,Math.min(page,Math.ceil(rows.length/n)-1));$("detailrows").replaceChildren();for(const r of rows.slice(page*n,(page+1)*n))$("detailrows").append(row([r.id,r.month,r.queue,r.priority,r.status,r.hours??"—",r.target,r.reopened]));$("detailcount").textContent=rows.length?String(page*n+1)+"–"+Math.min(rows.length,(page+1)*n)+" of "+rows.length:"0 tickets";$("prev").disabled=page===0;$("next").disabled=(page+1)*n>=rows.length;}
function restore(){epoch++;data=E.parse(SERVICE_DESK_CSV);$("file").value="";$("origin").textContent="Synthetic benchmark";setOptions();$("detail").value="all";render();msg("Loaded "+data.length+" synthetic benchmark tickets.");}
for(const k of ["queue","priority","month"])$(k).addEventListener("change",render);$("reset").addEventListener("click",()=>{for(const k of ["queue","priority","month"])$(k).value="all";$("detail").value="all";render();});$("restore").addEventListener("click",restore);$("detail").addEventListener("change",()=>{page=0;detail();});$("prev").addEventListener("click",()=>{page--;detail();});$("next").addEventListener("click",()=>{page++;detail();});
$("file").addEventListener("change",async()=>{const f=$("file").files[0];if(!f)return;const e=++epoch;try{if(f.size>2*1024*1024)throw Error("CSV limit: 2 MiB");const rows=E.parse(await f.text());if(e!==epoch)return;data=rows;$("origin").textContent="Local import / provenance unverified";setOptions();$("detail").value="all";render();msg("Imported "+data.length+" tickets locally.");}catch(err){if(e!==epoch)return;msg("Import rejected: "+err.message+". Previous dataset retained.",true);}});
$("export").addEventListener("click",()=>{const u=URL.createObjectURL(new Blob([E.csv(current)],{type:"text/csv"}));const a=el("a");a.href=u;a.download="filtered-tickets.csv";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});for(const b of document.querySelectorAll("[data-page]"))b.addEventListener("click",()=>showPage(b.dataset.page));$("factor").addEventListener("input",whatif);restore();

// Export a point-in-time brief from the same values currently displayed.
(() => {
 const trigger = document.createElement('button');
 trigger.type='button';
 trigger.id='brief-download';
 trigger.textContent='Service brief · TXT';
 trigger.className='secondary';
 document.getElementById('export').after(trigger);
 const sections=[["origin", "Source"], ["queue", "Queue"], ["priority", "Priority"], ["month", "Opening month"], ["tickets", "Tickets"], ["resolved", "Resolved"], ["open", "Open at cutoff"], ["sla", "Resolved SLA"], ["reopened", "Reopened rate"], ["avg", "Average hours"], ["insight", "Investigation"], ["whatif", "Hypothetical target change"]];
 function read(id) {
  const node=document.getElementById(id);
  if(node instanceof HTMLSelectElement)return node.selectedOptions[0]?.textContent;
  if(node.matches('textarea,input'))return node.value;
  if(node.matches('ol,ul'))return Array.from(node.children,li=>'- '+li.textContent).join('\n');
  if(node.matches('tbody'))return Array.from(node.rows,row=>Array.from(row.cells,c=>c.textContent).join(' / ')).join('\n');
  return node.textContent;
 }
 trigger.addEventListener('click',()=>{
  const now=new Date().toISOString();
  const lines=['Service brief',now,'Open tickets are excluded from the SLA denominator. The target adjustment is a scenario only.'];
  for(const [id,label] of sections)lines.push('',label.toUpperCase(),read(id)?.trim()||'—');
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/plain;charset=utf-8'}));
  link.download='bi-'+now.slice(0,10)+'.txt';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
 });
})();

{const name=new URLSearchParams(location.search).get("sample");if(name&&Object.hasOwn(AnalyticsSamples.sizes,name)){epoch++;data=E.parse(AnalyticsSamples.get(name));$("origin").textContent="Synthetic "+name+" dataset";setOptions();$("detail").value="all";render();msg("Loaded "+data.length+" synthetic tickets.");}}

function updateGoal(){
 const m=E.metrics(current), percent=Number($("goal-rate").value)
 const needed=Math.ceil(percent*m.resolved/100), gap=Math.max(0,needed-m.within)
 $("goal-pct").textContent=percent+"%"
 $("gap-total").textContent=!m.resolved?"No resolved tickets":gap?gap+" more on time":"Goal reached"
 $("gap-context").textContent=m.resolved?m.within+" met target out of "+m.resolved+" resolved. The goal requires "+needed+".":"Choose a different filter to calculate the gap."
 $("see-misses").disabled=!m.misses
}
$("goal-rate").addEventListener("input",updateGoal)
$("see-misses").onclick=()=>{
 $("detail").value="miss";page=0;detail();showPage("tickets");$("detail").focus()
}

function jumpToVisuals(){
 if(location.hash==="#visuals"){showPage("visuals");$("visuals").scrollIntoView()}
}
document.querySelector('a[href="#visuals"]').addEventListener("click",()=>showPage("visuals"));
addEventListener("hashchange",jumpToVisuals);
jumpToVisuals();
