(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.ServiceDesk=api;})(globalThis,function(){
"use strict";
const header=["TicketID","OpenedMonth","Queue","Priority","Status","Hours","TargetHours","Reopened"],queues=["Applications","Connectivity","Devices","Identity"],targets={P1:4,P2:12,P3:24};
function parse(text) {
  if (typeof text !== "string" || new TextEncoder().encode(text).length > 2*1024*1024)
    throw Error("CSV limit: 2 MiB");
  const lines = text.replace(/^\uFEFF/, "").trimEnd().split(/\r?\n/);
  if (lines.shift() !== header.join(",")) throw Error("Use the exact eight-column ticket schema");
  if (!lines.length || lines.length > 20000) throw Error("Expected 1–20,000 rows");
  const seen = new Map();
  const integer = x => /^\d+$/.test(x) && Number.isSafeInteger(Number(x)) && Number(x) <= 2147483647;
  return lines.map((line, i) => {
    const fields = line.split(",");
    const bad = reason => { throw Error("CSV line " + (i + 2) + " · " + reason); };
    if (fields.length !== 8) bad("Use exactly eight fields.");
    const [id,month,queue,priority,status,hours,target,reopened] = fields;
    if (!integer(id) || Number(id) < 1) bad("TicketID must be a positive integer.");
    if (seen.has(Number(id))) bad("Duplicate TicketID. First seen on line " + seen.get(Number(id)) + ".");
    if (!/^[1-9]\d{3}-(0[1-9]|1[0-2])$/.test(month)) bad("OpenedMonth must use YYYY-MM.");
    if (!queues.includes(queue)) bad("Choose a queue listed in the schema.");
    if (!Object.hasOwn(targets, priority)) bad("Priority must be P1, P2 or P3.");
    if (!integer(target) || Number(target) !== targets[priority]) bad("TargetHours must equal " + targets[priority] + " for this priority.");
    if (!["0","1"].includes(reopened)) bad("Reopened must be 0 or 1.");
    if (!["Open","Resolved"].includes(status)) bad("Status must be Open or Resolved.");
    if (status === "Open" && (hours !== "" || reopened !== "0")) bad("Open tickets need blank Hours and Reopened set to 0.");
    if (status === "Resolved" && !integer(hours)) bad("Resolved tickets need nonnegative whole Hours.");
    seen.set(Number(id), i + 2);
    return {id:Number(id),month,queue,priority,status,hours:hours===""?null:Number(hours),target:Number(target),reopened:Number(reopened)};
  });
}
function metrics(rows){const resolved=rows.filter(x=>x.status==="Resolved"),within=resolved.filter(x=>x.hours<=x.target).length;return {tickets:rows.length,resolved:resolved.length,open:rows.length-resolved.length,within,misses:resolved.length-within,sla:resolved.length?100*within/resolved.length:null,reopened:resolved.length?100*resolved.reduce((n,x)=>n+x.reopened,0)/resolved.length:null,avg:resolved.length?resolved.reduce((n,x)=>n+x.hours,0)/resolved.length:null};}
function filter(rows,f){return rows.filter(x=>["queue","priority","month"].every(k=>!f[k]||f[k]==="all"||x[k]===f[k]));}
function groups(rows,key){return [...new Set(rows.map(r=>r[key]))].sort().map(name=>({name,...metrics(rows.filter(r=>r[key]===name))}));}
function csv(rows){return [header.join(","),...rows.map(x=>[x.id,x.month,x.queue,x.priority,x.status,x.hours??"",x.target,x.reopened].join(","))].join("\r\n")+"\r\n";}
return {parse,metrics,filter,groups,csv};});
