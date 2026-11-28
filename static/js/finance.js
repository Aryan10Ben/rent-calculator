"use strict";
const financeMessage=t=>{$("finance-message").textContent=t;};
let financeVersion=0, preview=null;
const budgetForm=$("budget-form"),billForm=$("bill-form"),generateForm=$("generate-form"),importForm=$("import-form");
function resetImport(){preview=null;$("confirm-import").disabled=true;$("import-preview").textContent="";}
async function refreshFinance(){
    if(!group)return;
    const id=group.id,version=++financeVersion;
    const data=await api("/api/households/"+id+"/finance");
    if(!group||group.id!==id||version!==financeVersion)return;
    const payer=billForm.elements.payer,old=payer.value;
    payer.replaceChildren(...group.members.map(m=>option(m.id,m.name)));
    if([...payer.options].some(o=>o.value===old))payer.value=old;
    $("csv-export").href="/api/households/"+id+"/expenses.csv";
    $("budget-list").replaceChildren();
    for(const b of data.budgets){
        const row=el("div"),label=el("div"),track=el("div"),fill=el("div");
        row.className="bar-row";label.className="bar-label";track.className="bar-track";fill.className="bar-fill";
        label.append(el("span",b.month),el("strong",fmt(b.spent_minor)+" / "+fmt(b.amount_minor)));
        fill.style.width=Math.min(100,100*b.spent_minor/b.amount_minor)+"%";track.append(fill);row.append(label,track,el("p",b.spent_minor>b.amount_minor?"Over budget by "+fmt(b.spent_minor-b.amount_minor):"Remaining "+fmt(b.amount_minor-b.spent_minor)));$("budget-list").append(row);
    }
    if(!data.budgets.length)$("budget-list").append(el("p","No budgets yet."));
    $("bill-list").replaceChildren();
    for(const b of data.bills){
        const li=el("li"),button=el("button",b.active?"Pause":"Resume");button.type="button";button.className="secondary";
        li.append(el("span",b.label+" · "+fmt(b.amount_minor)+" · day "+b.day+" · "+(b.active?"Active":"Paused")),document.createTextNode(" "),button);
        button.addEventListener("click",()=>financeAction(async()=>{await api("/api/households/"+id+"/bills/"+b.id+"/toggle",{active:!b.active});}));$("bill-list").append(li);
    }
}
async function financeAction(fn){if(!group)return;financeMessage("");try{await fn(group.id);await refreshFinance();}catch(e){financeMessage(e.message);}}
function bindFinance(form,fn){form.addEventListener("submit",e=>{e.preventDefault();submit(form,()=>financeAction(id=>fn(id,form.elements)));});}
bindFinance(budgetForm,async(id,v)=>{await api("/api/households/"+id+"/budgets",{month:v.month.value,amount:v.amount.value});financeMessage("Budget saved.");});
bindFinance(billForm,async(id,v)=>{await api("/api/households/"+id+"/bills",{label:v.label.value,category:v.category.value,payer_id:Number(v.payer.value),amount:v.amount.value,day:Number(v.day.value)});financeMessage("Template saved.");});
bindFinance(generateForm,async(id,v)=>{const d=await api("/api/households/"+id+"/bills/generate",{month:v.month.value});if(group?.id===id){group=d.household;renderEntries();financeMessage(d.created+" bills generated.");}});
bindFinance(importForm,async(id,v)=>{resetImport();const raw=v.csv.value,d=await api("/api/households/"+id+"/imports",{csv:raw});if(group?.id!==id||v.csv.value!==raw)return;preview={id,raw,digest:d.digest};$("import-preview").textContent=d.rows.length+" equal-split expenses: "+fmt(d.rows.reduce((s,e)=>s+e.amount_minor,0))+" — "+d.rows.map(e=>e.date+" "+e.label+" "+fmt(e.amount_minor)).join("; ");$("confirm-import").disabled=false;});
importForm.elements.csv.addEventListener("input",resetImport);
$("confirm-import").addEventListener("click",()=>financeAction(async(id)=>{if(!preview||preview.id!==id)return;const p=preview;resetImport();const d=await api("/api/households/"+id+"/imports",{csv:p.raw,digest:p.digest,confirm:true});if(group?.id===id){group=d.household;renderEntries();financeMessage(d.imported+" expenses imported.");}}));
for(const form of [budgetForm,generateForm])form.elements.month.value=localDate().slice(0,7);
const oldRenderEntries=renderEntries;
renderEntries=function(){oldRenderEntries();refreshFinance().catch(e=>financeMessage(e.message));};
$("groups").addEventListener("change",resetImport);
if(group)refreshFinance().catch(e=>financeMessage(e.message));
