"use strict";
const $=id=>document.getElementById(id);
let csrf="";
async function call(path,method="GET",body){
 const r=await fetch(path,{method,headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:body===undefined?undefined:JSON.stringify(body)});
 const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||"Request failed");return d;
}
function report(t){$("account-message").textContent=t;}
async function refresh(){
 const d=await call("/api/session");csrf=d.csrf;$("account-status").textContent=d.username?"Signed in as "+d.username:"Guest session";$("guest").hidden=!!d.username;$("signed").hidden=!d.username;
 if(!d.username)return;
 const groups=await call("/api/households");$("share-group").replaceChildren(new Option("Choose household",""),...groups.map(g=>new Option(g.name,g.id)));await sharing();
}
async function sharing(){
 $("invite-code").textContent="";$("editors").replaceChildren();$("invite").disabled=true;const id=$("share-group").value;if(!id)return;
 const d=await call("/api/households/"+id+"/sharing");if($("share-group").value!==id)return;
 $("invite").disabled=!d.owner;for(const e of d.editors){const li=document.createElement("li"),b=document.createElement("button");li.textContent=e.username+" ";b.textContent="Revoke";b.className="secondary";b.addEventListener("click",()=>action(async()=>{await call("/api/households/"+id+"/editors/"+e.id,"DELETE");await sharing();}));li.append(b);$("editors").append(li);}
}
async function action(fn){report("");try{await fn();}catch(e){report(e.message);}}
$("credentials").addEventListener("submit",e=>{e.preventDefault();const v=e.target.elements;action(async()=>{await call("/api/account/"+e.submitter.value,"POST",{username:v.username.value,password:v.password.value});e.target.reset();await refresh();});});
$("logout").addEventListener("click",()=>action(async()=>{await call("/api/account/logout","POST",{});await refresh();}));
$("join").addEventListener("submit",e=>{e.preventDefault();action(async()=>{await call("/api/account/join","POST",{code:e.target.elements.code.value});e.target.reset();await refresh();report("Household joined.");});});
$("share-group").addEventListener("change",()=>action(sharing));
$("invite").addEventListener("click",()=>action(async()=>{const id=$("share-group").value,d=await call("/api/households/"+id+"/invites","POST",{});if($("share-group").value===id)$("invite-code").textContent="Share privately: "+d.code+" (24 hours, one use)";}));
action(refresh);
