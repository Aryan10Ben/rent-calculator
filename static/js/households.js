"use strict";
const $ = id => document.getElementById(id);
const create = $("create"), expense = $("expense"), repayment = $("repayment");
let group = null, editing = null;
const fmt = cents => new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR"}).format(cents/100);
async function api(path, body, method = "POST") {
    const res = await fetch(path, body === undefined && method === "POST" ? {} : {method,headers:{"Content-Type":"application/json","X-CSRF-Token":decodeURIComponent(document.cookie.split("; ").find(c=>c.startsWith("rc_csrf="))?.split("=")[1]||"")},body:body === undefined ? undefined : JSON.stringify(body)});
    const result = await res.json().catch(()=>({}));
    if(!res.ok) throw new Error(result.error || "Request failed ("+res.status+")");
    return result;
}
function el(tag,text){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;}
function option(value,text){const node=el("option",text);node.value=value;return node;}
function message(text){$("message").textContent=text;}
function localDate(){const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");}
async function list(selected){
    const groups=await api("/api/households"); $("groups").replaceChildren(option("","Select a household"));
    for(const g of groups)$("groups").append(option(g.id,g.name));
    $("household-status").textContent=groups.length?groups.length+" household"+(groups.length===1?"":"s")+" available":"No households yet.";
    $("empty-workspace").hidden=!!groups.length;
    if(!groups.length)$("create-panel").open=true;
    const initial=selected||groups[0]?.id;
    if(initial){$("groups").value=initial;await load(initial);}
}
async function load(id){const data=await api("/api/households/"+id);if(String(id)!==$("groups").value)return;group=data;render();}
function render(){
    resetEdit();
    $("empty-workspace").hidden=true;$("workspace").hidden=false;
    $("viewer").replaceChildren(...group.members.map(m=>option(m.id,m.name)));
    $("expense-search").value="";$("category-filter").value="";$("month-filter").value="";$("group-title").textContent=group.name;
    expense.elements.payer.replaceChildren();$("participants").replaceChildren();
    for(const m of group.members){
        expense.elements.payer.append(option(m.id,m.name));
        const row=el("div");row.className="participant";
        const label=el("label"), check=el("input");check.type="checkbox";check.checked=true;check.value=m.id;
        label.append(check,document.createTextNode(m.name));
        const value=el("input");value.type="number";value.min="0";value.step="any";value.value="1";value.setAttribute("aria-label","Share for "+m.name);
        const days=el("input");days.type="number";days.min="0";days.max="31";days.step="1";days.value="30";days.className="occupied-days";days.setAttribute("aria-label","Occupied days for "+m.name);days.title="Occupied days";
        value.className="share-value";row.append(label,value,days);$("participants").append(row);
        check.addEventListener("change",syncMode);
    }
    repayment.elements.sender.replaceChildren();repayment.elements.receiver.replaceChildren();
    for(const m of group.members){repayment.elements.sender.append(option(m.id,m.name));repayment.elements.receiver.append(option(m.id,m.name));}
    repayment.elements.receiver.selectedIndex=1;repayment.elements.date.value=localDate();
    expense.elements.date.value=localDate();syncMode();syncMeter();renderEntries();
}
function syncMode(){
    const mode=expense.elements.mode.value, occupancy=mode==="occupancy";
    $("occupancy-fields").hidden=!occupancy;
    expense.elements.period_days.disabled=!occupancy;
    expense.elements.period_days.required=occupancy;
    for(const row of $("participants").children){
        const c=row.querySelector('input[type=checkbox]'),v=row.querySelector('.share-value'),d=row.querySelector('.occupied-days');
        v.hidden=mode==="equal";v.disabled=!c.checked||mode==="equal";v.required=!v.disabled;
        v.title=occupancy?"Relative room weight":"Share value";
        d.hidden=!occupancy;d.disabled=!occupancy||!c.checked;d.required=!d.disabled;d.max=expense.elements.period_days.value;
    }
}
function syncMeter(){
    const enabled=expense.elements.use_meter.checked;
    $("meter-fields").hidden=!enabled;$("meter-help").hidden=!enabled;
    expense.elements.amount.disabled=enabled;expense.elements.amount.required=!enabled;
    for(const input of $("meter-fields").querySelectorAll("input")){input.disabled=!enabled;input.required=enabled;}
    if(enabled)expense.elements.category.value="Electricity";
}
function billingDetails(e,names){
    const d=e.details||{}, parts=[];
    if(d.meter)parts.push(d.meter.previous+" → "+d.meter.current+" kWh; "+d.meter.units+" units × ₹"+d.meter.tariff+"; fixed "+fmt(d.meter.fixed_minor));
    if(d.occupancy)parts.push(d.occupancy.period_days+"-day period; "+Object.entries(d.occupancy.members).map(([id,v])=>names.get(id)+": "+v.days+" days × "+v.weight).join("; "));
    return parts.join(" | ")||"—";
}
function refreshCategories(){
    const select=$("category-filter"),current=select.value;
    select.replaceChildren(option("","All categories"),...[...new Set(group.expenses.map(e=>e.category))].sort().map(c=>option(c,c)));
    select.value=[...select.options].some(o=>o.value===current)?current:"";
}
function renderOverview(filtered){
    $("metric-total").textContent=fmt(group.expenses.reduce((s,e)=>s+e.amount_minor,0));
    $("metric-count").textContent=group.expenses.length+" recorded expenses";
    $("metric-outstanding").textContent=fmt(Object.values(group.balances).reduce((s,b)=>s+Math.max(0,b.net),0));
    $("metric-repaid").textContent=fmt(group.repayments.reduce((s,p)=>s+p.amount_minor,0));
    const viewer=group.balances[$("viewer").value];
    $("viewer-owes").textContent=viewer?fmt(Math.max(0,-viewer.net)):"—";
    $("viewer-receives").textContent=viewer?fmt(Math.max(0,viewer.net)):"—";
    $("viewer-note").textContent=viewer?(viewer.net===0?"Settled up.":"Net balance across all recorded expenses and repayments."):"Select a roommate.";
    const byCategory=new Map();
    for(const e of filtered)byCategory.set(e.category,(byCategory.get(e.category)||0)+e.amount_minor);
    const total=filtered.reduce((s,e)=>s+e.amount_minor,0),chart=$("category-bars");
    chart.replaceChildren();
    if(!total){chart.append(el("p","No expenses match this view."));return;}
    for(const [category,amount] of [...byCategory].sort((a,b)=>b[1]-a[1])){
        const row=el("div"),label=el("div"),track=el("div"),fill=el("div");
        row.className="bar-row";label.className="bar-label";track.className="bar-track";fill.className="bar-fill";
        label.append(el("span",category),el("strong",fmt(amount)));fill.style.width=(100*amount/total)+"%";track.setAttribute("aria-hidden","true");track.append(fill);row.append(label,track);chart.append(row);
    }
}
function renderEntries(){
    if(!group)return;
    refreshCategories();
    const names=new Map(group.members.map(m=>[String(m.id),m.name]));
    const search=$("expense-search").value.trim().toLowerCase(),category=$("category-filter").value,month=$("month-filter").value;
    const filtered=group.expenses.filter(e=>(!category||e.category===category)&&(!month||e.date.slice(0,7)===month)&&(!search||[e.label,e.category,names.get(String(e.payer_id)),...Object.keys(e.shares).map(id=>names.get(id))].join(" ").toLowerCase().includes(search)));
    $("entries").replaceChildren();
    $("total").textContent=filtered.length+" of "+group.expenses.length+" expenses · "+fmt(filtered.reduce((s,e)=>s+e.amount_minor,0));
    if(!filtered.length){const tr=el("tr"),td=el("td","No expenses match this view.");td.colSpan=8;tr.append(td);$("entries").append(tr);}
    for(const e of [...filtered].sort((a,b)=>b.date.localeCompare(a.date)||b.id-a.id)){
        const tr=el("tr");
        for(const v of [e.date,e.label,e.category,names.get(String(e.payer_id)),fmt(e.amount_minor)])tr.append(el("td",v));
        const split=el("td"),details=el("details");details.className="expense-detail";
        details.append(el("summary",Object.keys(e.shares).length+" participants"),el("p",Object.entries(e.shares).map(([id,amount])=>names.get(id)+": "+fmt(amount)).join("; ")));split.append(details);tr.append(split,el("td",billingDetails(e,names)));
        const actions=el("td"),edit=el("button","Edit"),del=el("button","Delete");edit.type=del.type="button";edit.className=del.className="secondary";
        edit.addEventListener("click",()=>startEdit(e));del.addEventListener("click",()=>deleteExpense(e));actions.append(edit,del);tr.append(actions);
        $("entries").append(tr);
    }
    renderOverview(filtered);renderSettlement();renderActivity();renderMonths();
}
function renderSettlement(){
    const names=new Map(group.members.map(m=>[String(m.id),m.name]));
    $("balances").replaceChildren();$("transfers").replaceChildren();$("repayments").replaceChildren();
    for(const [id,b] of Object.entries(group.balances)){
        const tr=el("tr");for(const v of [names.get(id),fmt(b.paid),fmt(b.share),fmt(b.net)])tr.append(el("td",v));$("balances").append(tr);
    }
    for(const p of group.suggested_transfers)$("transfers").append(el("li",names.get(String(p.sender_id))+" pays "+names.get(String(p.receiver_id))+" "+fmt(p.amount_minor)));
    if(!group.suggested_transfers.length)$("transfers").append(el("li","Everyone is settled."));
    for(const p of group.repayments)$("repayments").append(el("li",p.date+": "+names.get(String(p.sender_id))+" paid "+names.get(String(p.receiver_id))+" "+fmt(p.amount_minor)));
}
function resetEdit(){
    editing=null;expense.reset();$("expense-heading").textContent="Add expense";$("save-expense").textContent="Save expense";$("cancel-edit").hidden=true;$("edit-note").hidden=true;
    expense.elements.date.value=localDate();syncMode();syncMeter();
}
function startEdit(e){
    resetEdit();editing=e.id;const fields=expense.elements;
    $("expense-heading").textContent="Edit expense";$("save-expense").textContent="Save changes";$("cancel-edit").hidden=false;$("edit-note").hidden=false;
    $("edit-note").textContent="Existing allocations are loaded as exact amounts, or as occupied days/weights for occupancy splits. Saving recalculates balances.";
    fields.label.value=e.label;fields.category.value=e.category;if(!fields.category.value){fields.category.append(option(e.category,e.category));fields.category.value=e.category;}
    fields.amount.value=(e.amount_minor/100).toFixed(2);fields.date.value=e.date;fields.payer.value=e.payer_id;
    const d=e.details||{};fields.mode.value=d.occupancy?"occupancy":"exact";
    if(d.occupancy)fields.period_days.value=d.occupancy.period_days;
    for(const row of $("participants").children){
        const c=row.querySelector('input[type=checkbox]'),v=row.querySelector('.share-value'),days=row.querySelector('.occupied-days');
        c.checked=Object.hasOwn(e.shares,c.value);
        v.value=d.occupancy?.members[c.value]?.weight??((e.shares[c.value]||0)/100).toFixed(2);
        days.value=d.occupancy?.members[c.value]?.days??fields.period_days.value;
    }
    if(d.meter){fields.use_meter.checked=true;fields.previous.value=d.meter.previous;fields.current.value=d.meter.current;fields.tariff.value=d.meter.tariff;fields.fixed.value=(d.meter.fixed_minor/100).toFixed(2);}
    syncMode();syncMeter();$("add-expense").scrollIntoView();fields.label.focus();
}
async function deleteExpense(e){
    if(!group||!confirm("Delete "+e.label+"? Balances will be recalculated."))return;
    const id=group.id;
    try{const data=await api("/api/households/"+id+"/expenses/"+e.id,undefined,"DELETE");
        if(String(id)===$("groups").value){group=data;if(editing===e.id)resetEdit();renderEntries();}}
    catch(err){message(err.message);}
}
function renderActivity(){
    $("activity-list").replaceChildren();for(const a of [...(group.activity||[])].reverse()){
        const item=el("li"),record=a.after||a.before;item.append(el("strong",a.action+" · "+record.label),el("p",new Date(a.at).toLocaleString()+" · "+(a.before?fmt(a.before.amount_minor)+" → ":"")+(a.after?fmt(a.after.amount_minor):"deleted")));$("activity-list").append(item);}
    if(!$("activity-list").children.length)$("activity-list").append(el("li","No expense changes yet."));
}
function renderMonths(){
    const months=new Map();for(const e of group.expenses){const key=e.date.slice(0,7);months.set(key,(months.get(key)||0)+e.amount_minor);}
    const entries=[...months].sort((a,b)=>a[0].localeCompare(b[0])).slice(-12),max=Math.max(1,...entries.map(x=>x[1]));
    $("monthly-bars").replaceChildren();for(const [month,amount] of entries){const row=el("div"),label=el("div"),track=el("div"),fill=el("div");row.className="bar-row";label.className="bar-label";track.className="bar-track";fill.className="bar-fill";label.append(el("span",month),el("strong",fmt(amount)));fill.style.width=100*amount/max+"%";track.append(fill);row.append(label,track);$("monthly-bars").append(row);}
    if(!entries.length)$("monthly-bars").append(el("p","No recorded expenses yet."));
}
$("cancel-edit").addEventListener("click",()=>{resetEdit();render();});
async function submit(form,fn){const button=form.querySelector("button");button.disabled=true;message("");try{await fn();}catch(e){message(e.message);}finally{button.disabled=false;}}
create.addEventListener("submit",e=>{e.preventDefault();submit(create,async()=>{const g=await api("/api/households",{name:create.elements.name.value,members:create.elements.members.value.split("\n").map(s=>s.trim()).filter(Boolean)});create.reset();$("create-panel").open=false;await list(g.id);});});
$("groups").addEventListener("change",async()=>{const id=$("groups").value;group=null;$("workspace").hidden=true;$("empty-workspace").hidden=!!id;if(id)try{await load(id);}catch(e){message(e.message);$("empty-workspace").hidden=false;}});
expense.elements.mode.addEventListener("change",syncMode);
expense.elements.period_days.addEventListener("input",syncMode);
expense.elements.use_meter.addEventListener("change",syncMeter);
expense.addEventListener("submit",e=>{e.preventDefault();submit(expense,async()=>{
    if(!group)return;
    const id=group.id,participants=[],values={},occupancyMembers={};
    for(const row of $("participants").children){
        const c=row.querySelector('input[type=checkbox]');
        if(c.checked){participants.push(Number(c.value));values[c.value]=row.querySelector('.share-value').value;occupancyMembers[c.value]={days:Number(row.querySelector('.occupied-days').value),weight:values[c.value]};}
    }
    const fields=expense.elements;
    const payload={label:fields.label.value,category:fields.category.value,amount:fields.amount.value,date:fields.date.value,payer_id:Number(fields.payer.value),split_mode:fields.mode.value,participants,values};
    if(payload.split_mode==="occupancy")payload.occupancy={period_days:Number(fields.period_days.value),members:occupancyMembers};
    if(fields.use_meter.checked)payload.meter={previous:fields.previous.value,current:fields.current.value,tariff:fields.tariff.value,fixed:fields.fixed.value};
    const target=editing;
    const data=await api("/api/households/"+id+"/expenses"+(target?"/"+target:""),payload,target?"PATCH":"POST");
    if(String(id)===$("groups").value){group=data;if(target){resetEdit();render();}else{renderEntries();fields.label.value="";fields.amount.value="";}}
});});
repayment.addEventListener("submit",e=>{e.preventDefault();submit(repayment,async()=>{if(!group)return;const id=group.id;const data=await api("/api/households/"+id+"/repayments",{sender_id:Number(repayment.elements.sender.value),receiver_id:Number(repayment.elements.receiver.value),amount:repayment.elements.amount.value,date:repayment.elements.date.value});if(String(id)===$("groups").value){group=data;renderEntries();repayment.elements.amount.value="";}});});
$("copy-settlement").addEventListener("click",async()=>{try{await navigator.clipboard.writeText([...$("transfers").children].map(li=>li.textContent).join("\n"));message("Settlement summary copied.");}catch(e){message("Copy unavailable; select and copy the suggested transfers.");}});
for(const id of ["expense-search","category-filter","month-filter","viewer"]){$(id).addEventListener(id==="expense-search"?"input":"change",renderEntries);}
$("clear-filters").addEventListener("click",()=>{$("expense-search").value="";$("category-filter").value="";$("month-filter").value="";renderEntries();});
document.querySelectorAll('a[href="#new-household"]').forEach(a=>a.addEventListener("click",()=>{$("create-panel").open=true;}));
document.querySelectorAll("[data-workspace-link]").forEach(a=>a.addEventListener("click",e=>{if(!group){e.preventDefault();$("groups").focus();message("Create or select a household first.");}}));
list().catch(e=>{message(e.message);$("household-status").textContent="Unable to load households.";});
