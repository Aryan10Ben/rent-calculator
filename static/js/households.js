"use strict";
const $ = id => document.getElementById(id);
const create = $("create"), expense = $("expense");
let group = null;
const fmt = cents => new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR"}).format(cents/100);
async function api(path, body) {
    const res = await fetch(path, body === undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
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
    if(selected){$("groups").value=selected;await load(selected);}
}
async function load(id){group=await api("/api/households/"+id);if(String(id)!==$("groups").value)return;render();}
function render(){
    $("workspace").hidden=false;$("group-title").textContent=group.name;
    expense.elements.payer.replaceChildren();$("participants").replaceChildren();
    for(const m of group.members){
        expense.elements.payer.append(option(m.id,m.name));
        const row=el("div");row.className="participant";
        const label=el("label"), check=el("input");check.type="checkbox";check.checked=true;check.value=m.id;
        label.append(check,document.createTextNode(m.name));
        const value=el("input");value.type="number";value.min="0";value.step="any";value.value="1";value.setAttribute("aria-label","Share for "+m.name);
        row.append(label,value);$("participants").append(row);
        check.addEventListener("change",syncMode);
    }
    expense.elements.date.value=localDate();syncMode();renderEntries();
}
function syncMode(){const mode=expense.elements.mode.value;for(const row of $("participants").children){const c=row.querySelector('input[type=checkbox]'),v=row.querySelector('input[type=number]');v.hidden=mode==="equal";v.disabled=!c.checked||mode==="equal";}}
function renderEntries(){
    const names=new Map(group.members.map(m=>[String(m.id),m.name]));$("entries").replaceChildren();
    $("total").textContent="Total expenses: "+fmt(group.expenses.reduce((s,e)=>s+e.amount_minor,0));
    for(const e of [...group.expenses].sort((a,b)=>b.date.localeCompare(a.date)||b.id-a.id)){
        const tr=el("tr");for(const v of [e.date,e.label,e.category,names.get(String(e.payer_id)),fmt(e.amount_minor),Object.entries(e.shares).map(([id,amount])=>names.get(id)+": "+fmt(amount)).join("; ")])tr.append(el("td",v));$("entries").append(tr);
    }
}
async function submit(form,fn){const button=form.querySelector("button");button.disabled=true;message("");try{await fn();}catch(e){message(e.message);}finally{button.disabled=false;}}
create.addEventListener("submit",e=>{e.preventDefault();submit(create,async()=>{const g=await api("/api/households",{name:create.elements.name.value,members:create.elements.members.value.split("\n").map(s=>s.trim()).filter(Boolean)});create.reset();await list(g.id);});});
$("groups").addEventListener("change",async()=>{const id=$("groups").value;group=null;$("workspace").hidden=true;if(id)try{await load(id);}catch(e){message(e.message);}});
expense.elements.mode.addEventListener("change",syncMode);
expense.addEventListener("submit",e=>{e.preventDefault();submit(expense,async()=>{if(!group)return;const id=group.id,participants=[],values={};for(const row of $("participants").children){const c=row.querySelector('input[type=checkbox]');if(c.checked){participants.push(Number(c.value));values[c.value]=row.querySelector('input[type=number]').value;}}
const data=await api("/api/households/"+id+"/expenses",{label:expense.elements.label.value,category:expense.elements.category.value,amount:expense.elements.amount.value,date:expense.elements.date.value,payer_id:Number(expense.elements.payer.value),split_mode:expense.elements.mode.value,participants,values});if(String(id)===$("groups").value){group=data;renderEntries();expense.elements.label.value="";expense.elements.amount.value="";}});});
list().catch(e=>message(e.message));
