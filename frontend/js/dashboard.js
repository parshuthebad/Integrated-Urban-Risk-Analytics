// Selects the configured backend URL or falls back to the local development API.
const API=window.API_BASE_URL||"http://127.0.0.1:8000";
// Provides a short, consistent way to retrieve elements by ID.
const $=id=>document.getElementById(id);
const SVG_NS="http://www.w3.org/2000/svg";
// Maps each dashboard page ID to the matching reusable SVG icon.
const SECTION_SYMBOLS={overview:"overview",incidents:"incident",assessment:"assessment",priority:"priority",historical:"history",prediction:"prediction",clustering:"clusters","cluster-compare":"comparison",geography:"map",inventory:"inventory",recommendations:"recommendations",interventions:"intervention",models:"model",reports:"report",history:"history"};
// Creates an accessible SVG instance that references an icon in the HTML symbol library.
function createSymbol(name,className){const icon=document.createElementNS(SVG_NS,"svg");icon.setAttribute("class",className);icon.setAttribute("viewBox","0 0 24 24");icon.setAttribute("aria-hidden","true");const use=document.createElementNS(SVG_NS,"use");use.setAttribute("href","#icon-"+name);icon.append(use);return icon}
// Adds matching icons to page headings and the title of the initially selected page.
function addSectionSymbols(){document.querySelectorAll(".page").forEach(page=>{const name=SECTION_SYMBOLS[page.id];if(!name)return;page.querySelectorAll(".section-intro h2,.panel h3").forEach(heading=>heading.prepend(createSymbol(name,"heading-symbol")))});const initial=document.querySelector(".page.active");if(initial&&$("page-title"))$("page-title").prepend(createSymbol(SECTION_SYMBOLS[initial.id],"page-title-symbol"))}
addSectionSymbols();
// Formats counts for display and escapes untrusted text before inserting it as HTML.
const fmt=n=>n==null?"—":Number(n).toLocaleString();
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
// Updates the shared API status indicator shown in the dashboard header.
function setApiStatus(state){const pill=document.querySelector(".system-status");const label=$("api-status-text");if(!pill||!label)return;pill.dataset.state=state;label.textContent={checking:"Checking API",connected:"API connected",disconnected:"API unavailable"}[state]}
// Makes JSON requests and reads each response body once, including plain-text API errors.
async function api(path,opts={}){
 setApiStatus("checking");
 let response;
 try{response=await fetch(API+path,{headers:{"Content-Type":"application/json"},...opts})}
 catch(error){setApiStatus("disconnected");throw error}
 setApiStatus("connected");
 const body=await response.text();
 let data=null;
 if(body){
  try{data=JSON.parse(body)}
  catch{data={message:body}}
 }
 if(!response.ok){
  const detail=data&&typeof data==="object"?(data.detail??data.message):null;
  const message=typeof detail==="string"?detail:detail?JSON.stringify(detail):`${response.status} ${response.statusText}`;
  throw new Error(message)
 }
 return data
}
// Resolves either an incident code or numeric database ID into the API's incident ID.
async function resolveIncidentReference(value){
 const reference=String(value||"").trim();
 if(!reference)throw new Error("Enter an incident code or record ID.");
 const matches=await api("/api/incidents?"+new URLSearchParams({search:reference,limit:"500"}));
 const exact=matches.find(x=>String(x.incident_code).toLowerCase()===reference.toLowerCase());
 if(exact)return exact.id;
 if(/^\d+$/.test(reference)){
  const record=await api("/api/incidents/"+encodeURIComponent(reference));
  if(record.incident)return record.incident.id;
 }
 throw new Error(`Incident "${reference}" was not found. Enter the incident code shown in the incident register, or its numeric record ID.`);
}
// Displays temporary success or error feedback in the shared toast region.
function toast(msg,error=false){const t=$("toast");t.textContent=msg;t.className="toast show "+(error?"error":"ok");setTimeout(()=>t.classList.remove("show"),4500)}
// Small request helpers keep POST and PUT form submissions consistent.
function post(path,data){return api(path,{method:"POST",body:JSON.stringify(data)})}
function put(path,data){return api(path,{method:"PUT",body:JSON.stringify(data)})}
// Builds a reusable CRUD dialog from field metadata and submits its values to the supplied handler.
function openCrudModal(title,fields,onSubmit){
 const modal=$("crud-modal"),form=$("crud-modal-form");
 if(!modal||!form)return;
 $("crud-modal-title").textContent=title;
 // Selects a textarea, select menu, or input control for each declared field.
 form.innerHTML=fields.map(f=>{const value=f.value==null?"":f.value;const required=f.required?"required":"";const wide=f.wide?"modal-wide":"";
  const attrs=`id="crud-${esc(f.name)}" name="${esc(f.name)}" ${required}`;
  if(f.type==="textarea")return `<label class="${wide}">${esc(f.label)}<textarea ${attrs}>${esc(value)}</textarea></label>`;
  if(f.type==="select")return `<label class="${wide}">${esc(f.label)}<select ${attrs}>${(f.options||[]).map(o=>{const v=typeof o==="object"?o.value:o;const l=typeof o==="object"?o.label:o;return `<option value="${esc(v)}" ${String(value)===String(v)?"selected":""}>${esc(l)}</option>`}).join("")}</select></label>`;
  return `<label class="${wide}">${esc(f.label)}<input ${attrs} type="${f.type||"text"}" placeholder="${esc(f.placeholder||"Enter "+f.label.toLowerCase())}" value="${esc(value)}" ${f.min!==undefined?`min="${f.min}"`:""} ${f.max!==undefined?`max="${f.max}"`:""} ${f.step!==undefined?`step="${f.step}"`:""}></label>`;
 }).join("")+`<div class="modal-actions"><button type="button" class="btn secondary" id="crud-modal-cancel">Cancel</button><button type="submit" class="btn primary">Save changes</button></div>`;
 // Opens the dialog, prevents background scrolling, and wires save and cancel actions.
 modal.classList.add("open");modal.setAttribute("aria-hidden","false");document.body.style.overflow="hidden";
 form.onsubmit=async event=>{event.preventDefault();try{const data=Object.fromEntries([...new FormData(form).entries()].map(([k,v])=>[k,v==="null"?null:v]));await onSubmit(data);closeCrudModal()}catch(e){toast(e.message||String(e),true)}};
 $("crud-modal-cancel").onclick=closeCrudModal;
}
// Supplies accessible, context-appropriate placeholders to inputs that do not already have one.
function ensureInputPlaceholders(root=document){
 root.querySelectorAll("input").forEach(input=>{
  if(input.hasAttribute("placeholder"))return;
  const label=input.closest("label");
  const labelText=label?.childNodes[0]?.textContent?.trim().replace(/\s*\*\s*$/,"");
  const placeholderById={
   "incident-date-from":"Choose start date","incident-date-to":"Choose end date",
   "report-date-from":"Choose start date","report-date-to":"Choose end date",
   "incident-search":"Search by code, city, or description"
  };
  input.setAttribute("placeholder",placeholderById[input.id]||(labelText?`Enter ${labelText.toLowerCase()}`:"Enter a value"));
 });
}
ensureInputPlaceholders();
// Closes the CRUD dialog and restores normal page scrolling.
function closeCrudModal(){const modal=$("crud-modal");if(!modal)return;modal.classList.remove("open");modal.setAttribute("aria-hidden","true");document.body.style.overflow=""}
$("crud-modal-close")?.addEventListener("click",closeCrudModal);
$("crud-modal")?.addEventListener("click",event=>{if(event.target===event.currentTarget)closeCrudModal()});
const PLOTLY_URL="https://cdn.plot.ly/plotly-2.35.2.min.js";
const LEAFLET_CSS_URL="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
const LEAFLET_JS_URL="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
const externalScriptLoads=new Map();
let leafletStylesLoad=null;
// Share one asynchronous load per vendor script so CDN downloads never block dashboard startup.
// Reuses an in-progress vendor download and removes failed promises so a later retry can succeed.
function loadExternalScript(url,globalName){
 if(window[globalName])return Promise.resolve(window[globalName]);
 if(externalScriptLoads.has(url))return externalScriptLoads.get(url);
 const promise=new Promise((resolve,reject)=>{
  const script=document.createElement("script");script.src=url;script.async=true;
  script.onload=()=>window[globalName]?resolve(window[globalName]):reject(new Error(`${globalName} did not initialize.`));
  script.onerror=()=>reject(new Error(`Could not load ${globalName}.`));
  document.head.append(script);
 });
 externalScriptLoads.set(url,promise);
 return promise.catch(error=>{externalScriptLoads.delete(url);throw error});
}
// Loads Leaflet's stylesheet on demand and permits another attempt if loading fails.
function loadLeafletStyles(){
 if(leafletStylesLoad)return leafletStylesLoad;
 leafletStylesLoad=new Promise((resolve,reject)=>{
  const link=document.createElement("link");link.rel="stylesheet";link.href=LEAFLET_CSS_URL;
  link.onload=resolve;
  link.onerror=()=>{link.remove();reject(new Error("Could not load map styles."))};
  document.head.append(link);
 });
 return leafletStylesLoad.catch(error=>{leafletStylesLoad=null;throw error});
}
// Defer the map library and its stylesheet until a map page is actually opened.
function ensureLeaflet(){return window.L?Promise.resolve(window.L):loadLeafletStyles().then(()=>loadExternalScript(LEAFLET_JS_URL,"L"))}
// Renders or updates a Plotly chart, loading the library only when a chart is needed.
function plot(id,data,layout={}){
 const element=$(id);if(!element)return;
 const render=()=>{
  const options={paper_bgcolor:"white",plot_bgcolor:"white",font:{family:"DM Sans",size:11,color:"#496176"},margin:{l:45,r:15,t:15,b:45},...layout};
  // React updates an existing chart in place; newPlot is only needed for first render.
  const draw=element._fullLayout?Plotly.react(element,data,options,{responsive:true,displayModeBar:false}):Plotly.newPlot(element,data,options,{responsive:true,displayModeBar:false});
  draw.catch(error=>{element.innerHTML='<div class="empty">Chart could not be rendered.</div>';console.error(`Could not render chart ${id}.`,error)});
 };
 if(window.Plotly){render();return}
 element.setAttribute("aria-busy","true");
 loadExternalScript(PLOTLY_URL,"Plotly").then(()=>{element.removeAttribute("aria-busy");render()}).catch(error=>{
  element.removeAttribute("aria-busy");
  element.innerHTML='<div class="empty">Charts are unavailable. Check your internet connection and refresh.</div>';
  console.error("Could not load Plotly.",error);
 });
}
// Escapes table labels and cell values while allowing explicitly supplied renderers for custom cells.
function table(rows,columns){if(!rows?.length)return '<div class="empty">No records available.</div>';return `<table class="data-table"><thead><tr>${columns.map(c=>`<th>${esc(c.label)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${columns.map(c=>`<td>${c.render?c.render(r):esc(r[c.key])}</td>`).join("")}</tr>`).join("")}</tbody></table>`}
// Converts severity text into a consistently styled badge.
function badge(v){let c=String(v||"").toLowerCase().includes("critical")?"critical":String(v||"").toLowerCase().includes("high")?"high":String(v||"").toLowerCase().includes("medium")?"medium":"low";return `<span class="badge ${c}">${esc(v||"—")}</span>`}
// Converts empty numeric inputs to null so optional model fields are not sent as zero.
function emptyNumber(id){const v=$(id)?.value;return v===""||v==null?null:Number(v)}
// Collects prediction and clustering form fields using the API's expected model feature names.
function modelInputs(prefix){return {
 Start_Time:$(prefix+"-time").value||null,Start_Lat:emptyNumber(prefix+"-lat"),Start_Lng:emptyNumber(prefix+"-lng"),
 State:$(prefix+"-state").value||null, "Temperature(F)":emptyNumber(prefix+"-temp"),
 "Humidity(%)":emptyNumber(prefix+"-humidity"),"Visibility(mi)":emptyNumber(prefix+"-visibility"),
 "Wind_Speed(mph)":emptyNumber(prefix+"-wind"),"Precipitation(in)":emptyNumber(prefix+"-precip"),
 "Wind_Chill(F)":emptyNumber(prefix+"-chill"),"Pressure(in)":emptyNumber(prefix+"-pressure"),
 Weather_Condition:$(prefix+"-condition").value||null,Wind_Direction:$(prefix+"-direction")?.value||null,
 Sunrise_Sunset:$(prefix+"-sun")?.value||null,
 ...Object.fromEntries(["Amenity","Bump","Crossing","Give_Way","Junction","No_Exit","Railway","Roundabout","Station","Stop","Traffic_Calming","Traffic_Signal","Turning_Loop"].map(k=>[k,$(prefix+"-road-"+k)?.value===""?null:$(prefix+"-road-"+k)?.value==="true"]))
};}
// Removes blank or null values before sending optional form fields to the API.
function cleanObject(o){return Object.fromEntries(Object.entries(o).filter(([,v])=>v!==null&&v!==""&&v!==undefined))}
// Switches the visible page, updates navigation and breadcrumbs, loads page data, and closes the drawer.
function setPage(id){document.querySelectorAll(".page").forEach(x=>x.classList.toggle("active",x.id===id));document.querySelectorAll(".nav-link").forEach(x=>x.classList.toggle("active",x.dataset.target===id));const b=document.querySelector(`[data-target="${id}"]`);const title=b?.querySelector("span:last-child")?.textContent||id;const pageTitle=$("page-title");pageTitle.textContent=title;if(SECTION_SYMBOLS[id])pageTitle.prepend(createSymbol(SECTION_SYMBOLS[id],"page-title-symbol"));if($("breadcrumb-current"))$("breadcrumb-current").textContent=title;loadPage(id);closeSidebar()}
document.querySelectorAll(".nav-link").forEach(b=>b.addEventListener("click",()=>setPage(b.dataset.target)));
document.querySelectorAll("[data-goto]").forEach(b=>b.addEventListener("click",()=>setPage(b.dataset.goto)));
$("breadcrumb-home")?.addEventListener("click",event=>{event.preventDefault();setPage("overview")});
const topbar=document.querySelector(".topbar");
function updateTopbarShadow(){topbar?.classList.toggle("scrolled",window.scrollY>2)}
window.addEventListener("scroll",updateTopbarShadow,{passive:true});
updateTopbarShadow();
const sampleFormValues={
 "incident-form":{"i-operator":"Sample TMC Operator","i-description":"Multi-vehicle collision with a lane obstruction near a busy intersection.","i-lat":"34.0522","i-lng":"-118.2437","i-state":"CA","i-city":"Los Angeles","i-county":"Los Angeles","i-disruption":"75","i-access":"30","i-obstruction":"true","i-weather":"false","i-temp":"68","i-humidity":"45","i-visibility":"10","i-wind":"4","i-precip":"0","i-chill":"65","i-pressure":"29.92","i-condition":"Clear","i-direction":"NW","i-sun":"Day","i-road-Crossing":"true","i-road-Traffic_Signal":"true"},
 "prediction-form":{"p-lat":"34.0522","p-lng":"-118.2437","p-state":"CA","p-temp":"68","p-humidity":"45","p-visibility":"10","p-wind":"4","p-precip":"0","p-condition":"Clear","p-direction":"NW","p-sun":"Day","p-chill":"65","p-pressure":"29.92"},
 "cluster-form":{"c-lat":"34.0522","c-lng":"-118.2437","c-state":"CA","c-temp":"68","c-humidity":"45","c-visibility":"10","c-wind":"4","c-precip":"0","c-condition":"Clear","c-direction":"NW","c-chill":"65","c-pressure":"29.92","c-sun":"Day"},
 "priority-form":{"w-severity":"35","w-disruption":"20","w-geo":"10","w-profile":"15","w-weather":"10","w-access":"10","t-critical":"75","t-high":"55","t-medium":"30","priority-operator":"Sample TMC Operator"},
 "resource-form":{"r-code":"DOT-SAMPLE-001","r-name":"Sample traffic response team","r-category":"Traffic management personnel","r-total":"3","r-available":"3","r-allocated":"0","r-location":"Sample Los Angeles depot","r-lat":"34.0522","r-lng":"-118.2437"},
 "recommend-form":{},
 "rule-form":{"rule-name":"Sample high-disruption response","rule-category":"Traffic management personnel","rule-qty":"1","rule-severity":"3","rule-disruption":"70","rule-obstruction":"true","rule-weather":"","rule-reason":"Sample rule for high-disruption incidents with a reported road obstruction."},
 "intervention-form":{"v-type":"Field inspection","v-operator":"Sample TMC Operator","v-notes":"Sample inspection notes: verify lane blockage and coordinate a safe traffic-control response."},
 "report-filter-form":{"report-severity":"3","report-priority":"High Priority","report-status-filter":"Reported"}
};
// Creates a local-calendar date string for sample date filters without UTC date shifting.
function sampleLocalDate(daysAgo=0){
 const date=new Date(Date.now()-new Date().getTimezoneOffset()*60000-daysAgo*86400000);
 return date.toISOString().slice(0,10);
}
// Fills a form with clearly labeled sample values; it never submits or saves the form.
async function fillSampleForm(form,button){
 const values={...(sampleFormValues[form.id]||{})};
 const incidentField=form.id==="recommend-form"?"recommend-incident-id":form.id==="intervention-form"?"v-incident":null;
 if(incidentField){
  const rows=await api("/api/incidents?limit=1");
  if(!rows.length)throw new Error("Register an incident first; its code will be filled here as sample input.");
  values[incidentField]=rows[0].incident_code;
 }
 if(form.id==="incident-form"||form.id==="prediction-form"||form.id==="cluster-form"){
  const prefix=form.id==="incident-form"?"i":form.id==="prediction-form"?"p":"c";
  values[prefix+"-time"]=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16);
 }
 if(form.id==="report-filter-form"){
  values["report-date-from"]=sampleLocalDate(7);values["report-date-to"]=sampleLocalDate();
 }
 Object.entries(values).forEach(([id,value])=>{
  const field=$(id);if(!field)return;
  field.value=value;
  field.dispatchEvent(new Event("input",{bubbles:true}));
  field.dispatchEvent(new Event("change",{bubbles:true}));
 });
 toast("Sample values filled in. Review them, then submit the form to save.");
}
// Adds an explicit sample-data button to supported forms without changing their submit behavior.
Object.keys(sampleFormValues).forEach(formId=>{
 const form=$(formId);if(!form)return;
 const button=document.createElement("button");
 button.type="button";button.className="btn secondary sample-data-button";button.textContent="Fill sample data";
 button.title="Fill this form only. Nothing is saved until you submit the form.";
 button.addEventListener("click",async()=>{
  try{button.disabled=true;await fillSampleForm(form,button)}
  catch(e){toast(e.message,true)}
  finally{button.disabled=false}
 });
 const actions=form.querySelector(".form-actions");
 if(actions)actions.insertBefore(button,actions.firstChild);
 else form.insertBefore(button,form.querySelector("button")||null);
});
// Keeps the navigation menu's accessible label and expanded state synchronized with its visibility.
function setNavigationExpanded(expanded){$("nav-toggle")?.setAttribute("aria-expanded",String(expanded));$("nav-toggle")?.setAttribute("aria-label",expanded?"Close section navigation":"Open section navigation");$("sidebar-close")?.setAttribute("aria-expanded",String(expanded))}
// Opens the mobile drawer or restores the sidebar on desktop, depending on the current viewport.
function toggleSidebar(){const sidebar=$("sidebar"),shell=$("app-shell");if(!sidebar||!shell)return;if(window.matchMedia("(max-width: 899px)").matches){if(sidebar.classList.contains("open")){closeSidebar();return}shell.classList.remove("sidebar-dismissed");sidebar.classList.add("open");$("sidebar-backdrop")?.classList.add("open");document.body.style.overflow="hidden"}else{shell.classList.remove("sidebar-dismissed");sidebar.classList.remove("open");$("sidebar-backdrop")?.classList.remove("open")}setNavigationExpanded(true)}
// Hides the mobile drawer and clears its backdrop and body scroll lock.
function closeSidebar(){const sidebar=$("sidebar"),shell=$("app-shell");if(!sidebar)return;sidebar.classList.remove("open");$("sidebar-backdrop")?.classList.remove("open");setNavigationExpanded(Boolean(shell&&!window.matchMedia("(max-width: 899px)").matches&&!shell.classList.contains("sidebar-dismissed")));document.body.style.overflow=""}
// Dismisses the mobile drawer or collapses the desktop sidebar.
function dismissSidebar(){if(window.matchMedia("(max-width: 899px)").matches){closeSidebar();return}const shell=$("app-shell");if(!shell)return;shell.classList.add("sidebar-dismissed");setNavigationExpanded(false);document.body.style.overflow=""}
$("nav-toggle")?.addEventListener("click",toggleSidebar);
$("sidebar-close")?.addEventListener("click",dismissSidebar);
$("sidebar-backdrop")?.addEventListener("click",closeSidebar);
document.addEventListener("keydown",event=>{if(event.key==="Escape"){closeSidebar();closeCrudModal()}});
if($("footer-api-link"))$("footer-api-link").href=API+"/docs";
// Reloads the currently selected section while exposing loading state on the refresh button.
$("refresh-all").addEventListener("click",async()=>{const button=$("refresh-all");button.classList.add("is-loading");button.setAttribute("aria-busy","true");button.disabled=true;try{await loadPage(document.querySelector(".page.active").id);toast("Current section refreshed.")}finally{button.classList.remove("is-loading");button.setAttribute("aria-busy","false");button.disabled=false}});
// Loads dashboard totals, summary charts, and the most recent incident records.
async function loadOverview(){try{const d=await api("/api/dashboard");$("k-registered").textContent=fmt(d.registered_incidents);$("k-open").textContent=fmt(d.open_incidents);$("k-critical").textContent=fmt(d.critical_priority_incidents);$("k-available").textContent=fmt(d.resources_available);$("k-allocated").textContent=fmt(d.resources_allocated);$("k-historical").textContent=fmt(d.historical.records);
 const h=d.historical||{};const sev=h.severity_distribution||{};plot("overview-severity",[{type:"bar",x:Object.keys(sev),y:Object.values(sev),marker:{color:["#7c9db8","#2b80c4","#e4a54c","#c65353"]}}],{xaxis:{title:"Reported traffic-impact severity"}});
 plot("overview-status",[{type:"pie",labels:Object.keys(d.incidents_by_status||{}),values:Object.values(d.incidents_by_status||{}),hole:.5,textinfo:"label+value"}]);
 const years=h.accidents_by_year||{};plot("overview-years",[{type:"scatter",mode:"lines+markers",x:Object.keys(years),y:Object.values(years),line:{color:"#2185c5"}}]);
 plot("overview-priority",[{type:"bar",x:Object.keys(d.incidents_by_priority||{}),y:Object.values(d.incidents_by_priority||{}),marker:{color:"#2385c5"}}],{xaxis:{tickangle:-15}});
 const inc=await api("/api/incidents?limit=8");$("recent-incidents").innerHTML=table(inc,[{key:"incident_code",label:"Incident"},{key:"city",label:"City"},{key:"status",label:"Status"},{key:"predicted_severity",label:"Severity"},{key:"priority_level",label:"Priority",render:r=>badge(r.priority_level)}]);
 }catch(e){toast(e.message,true)}}
// Applies the selected search, status, severity, priority, date, and sort filters to incidents.
async function loadIncidents(){try{const q=new URLSearchParams();if($("incident-search").value)q.set("search",$("incident-search").value);if($("incident-status-filter").value)q.set("status",$("incident-status-filter").value);if($("incident-severity-filter").value)q.set("severity",$("incident-severity-filter").value);if($("incident-priority-filter").value)q.set("priority",$("incident-priority-filter").value);if($("incident-date-from").value)q.set("date_from",$("incident-date-from").value);if($("incident-date-to").value)q.set("date_to",$("incident-date-to").value);if($("incident-sort").value){const [sort_by,sort_order]=$("incident-sort").value.split(":");q.set("sort_by",sort_by);q.set("sort_order",sort_order)}const rows=await api("/api/incidents?"+q);$("incident-table").innerHTML=table(rows,[
 {key:"incident_code",label:"Incident"},{key:"report_time",label:"Reported"},{key:"city",label:"City"},{key:"state",label:"State"},
 {key:"status",label:"Status"},{key:"predicted_severity",label:"Severity"},{key:"priority_level",label:"Priority",render:r=>badge(r.priority_level)},
 {key:"actions",label:"Actions",render:r=>`<button class="btn small" onclick="viewIncident(${r.id})">View</button> <button class="btn small" onclick="recommendFor(${r.id})">Recommend</button> <button class="btn small" onclick="editIncident(${r.id})">Edit</button> <button class="btn small" onclick="changeIncidentStatus(${r.id})">Status</button> <button class="btn small danger" onclick="deleteIncident(${r.id})">Delete</button>`}
 ]);}catch(e){toast(e.message,true)}}
// Exposes incident detail, edit, status, delete, and recommendation actions used by table buttons.
window.viewIncident=async id=>{try{const d=await api("/api/incidents/"+id);const x=d.incident;alert(`${x.incident_code}\nStatus: ${x.status}\nPredicted traffic-impact severity: ${x.predicted_severity??"Unavailable"}\nProbabilities: ${JSON.stringify(x.severity_probabilities)}\nHistorical profile: ${x.cluster_profile||"Unavailable"}\nPriority: ${x.priority_score??"Unassessed"} (${x.priority_level})\nComponents: ${JSON.stringify(x.priority_components)}\nRecommendations: ${d.recommendations.length}\nAllocations: ${d.allocations.length}`)}catch(e){toast(e.message,true)}};
window.editIncident=async id=>{try{const d=await api("/api/incidents/"+id);const x=d.incident;openCrudModal("Edit incident",[
 {name:"description",label:"Incident description",type:"textarea",value:x.description||"",wide:true},
 {name:"operator_name",label:"Operator name",type:"text",value:x.operator_name,required:true},
 {name:"traffic_disruption_score",label:"Traffic disruption (0-100)",type:"number",value:x.traffic_disruption_score??"",min:0,max:100},
 {name:"accessibility_constraint_score",label:"Accessibility constraint (0-100)",type:"number",value:x.accessibility_constraint_score??"",min:0,max:100},
 {name:"city",label:"City",type:"text",value:x.city||""},{name:"county",label:"County",type:"text",value:x.county||""}
 ],async data=>{const payload={operator_name:data.operator_name,description:data.description,city:data.city||null,county:data.county||null,traffic_disruption_score:data.traffic_disruption_score===""?null:Number(data.traffic_disruption_score),accessibility_constraint_score:data.accessibility_constraint_score===""?null:Number(data.accessibility_constraint_score)};await put("/api/incidents/"+id,payload);toast("Incident updated and reassessed.");loadIncidents();loadOverview()})}catch(e){toast(e.message,true)}};
window.changeIncidentStatus=async id=>{openCrudModal("Update incident status",[
 {name:"status",label:"New status",type:"select",required:true,options:["Reported","Under Assessment","Awaiting Approval","Resources Allocated","In Progress","Resolved","Closed"]},
 {name:"operator_name",label:"Operator name",type:"text",required:true},
 {name:"note",label:"Status note",type:"textarea",wide:true}
 ],async data=>{await post(`/api/incidents/${id}/status`,{status:data.status,operator_name:data.operator_name,note:data.note||"Status updated from dashboard"});toast("Incident status updated.");loadIncidents();loadOverview()})};
window.deleteIncident=async id=>{if(!confirm("Delete this incident? Active allocations prevent deletion."))return;try{await api("/api/incidents/"+id,{method:"DELETE"});toast("Incident deleted.");loadIncidents()}catch(e){toast(e.message,true)}};
window.recommendFor=async id=>{try{const d=await post(`/api/incidents/${id}/recommendations`,{});toast(`${d.length} recommendation(s) created.`);loadRecommendations()}catch(e){toast(e.message,true)}};
$("filter-incidents").onclick=loadIncidents;
$("incident-search").addEventListener("keydown",e=>{if(e.key==="Enter")loadIncidents()});
$("incident-form").addEventListener("submit",async e=>{e.preventDefault();try{const report=$("i-time").value;const inputs=cleanObject({
 ...modelInputs("i"),"Pressure(in)":emptyNumber("i-pressure"),"Wind_Chill(F)":emptyNumber("i-chill"),
 Amenity:null,Bump:null,Crossing:null,Give_Way:null,Junction:null,No_Exit:null,Railway:null,Roundabout:null,
 Station:null,Stop:null,Traffic_Calming:null,Traffic_Signal:null,Turning_Loop:null
 });
 const payload={report_time:new Date(report).toISOString(),operator_name:$("i-operator").value,description:$("i-description").value,
 latitude:emptyNumber("i-lat"),longitude:emptyNumber("i-lng"),state:$("i-state").value||null,city:$("i-city").value||null,
 county:$("i-county").value||null,traffic_disruption_score:emptyNumber("i-disruption"),
 accessibility_constraint_score:emptyNumber("i-access"),road_obstruction:$("i-obstruction").value===""?null:$("i-obstruction").value==="true",
 weather_hazard:$("i-weather").value===""?null:$("i-weather").value==="true",model_inputs:inputs};
 const d=await post("/api/incidents",payload);toast(`Incident ${d.incident.incident_code} registered.`);$("incident-form").reset();loadIncidents();loadOverview();
 }catch(e){toast(e.message,true)}});
// Loads historical aggregate data and renders year, hour, state, weather, and severity charts.
async function loadHistorical(){try{const d=await api("/api/analytics");if(d.status==="pending"){toast(d.message,true);return}
 plot("hist-years",[{type:"bar",x:Object.keys(d.accidents_by_year),y:Object.values(d.accidents_by_year),marker:{color:"#237fc0"}}]);
 plot("hist-hours",[{type:"bar",x:Object.keys(d.accidents_by_hour),y:Object.values(d.accidents_by_hour),marker:{color:"#40a5c5"}}]);
 plot("hist-states",[{type:"bar",orientation:"h",y:d.top_states.map(x=>x.state).reverse(),x:d.top_states.map(x=>x.records).reverse(),marker:{color:"#2b83c3"}}],{height:400,margin:{l:65,r:15,t:15,b:35}});
 plot("hist-weather",[{type:"bar",orientation:"h",y:d.top_weather.slice(0,12).map(x=>x.weather).reverse(),x:d.top_weather.slice(0,12).map(x=>x.records).reverse(),marker:{color:"#4c9a9a"}}],{height:400,margin:{l:130,r:15,t:15,b:35}});
 plot("hist-severity",[{type:"bar",x:Object.keys(d.severity_distribution),y:Object.values(d.severity_distribution),marker:{color:["#7c9db8","#2b80c4","#e4a54c","#c65353"]}}]);
 }catch(e){toast(e.message,true)}}
// Sends prediction inputs and renders the predicted class, probabilities, and interpretation.
$("prediction-form").addEventListener("submit",async e=>{e.preventDefault();try{const x=cleanObject(modelInputs("p"));const d=await post("/api/predict",x);$("prediction-result").classList.remove("hidden");$("prediction-result").innerHTML=`<b>Predicted reported traffic-impact severity: ${d.predicted_severity}</b><div class="metric-grid">${Object.entries(d.class_probabilities).map(([k,v])=>`<div><small>Class ${k}</small><b>${(v*100).toFixed(2)}%</b></div>`).join("")}</div><p class="muted">${esc(d.interpretation)}</p>`}catch(e){toast(e.message,true)}});
// Submits a profile for historical cluster assignment and displays the returned cluster or warnings.
$("cluster-form").addEventListener("submit",async e=>{e.preventDefault();try{const d=await post("/api/cluster",cleanObject(modelInputs("c")));$("cluster-result").classList.remove("hidden");$("cluster-result").innerHTML=d.assigned?`<b>Cluster ${d.cluster_id}: ${esc(d.cluster_profile)}</b><p>Centroid distance: ${Number(d.distance).toFixed(3)} · Historical profile score: ${d.historical_profile_score?.toFixed(1)??"—"}</p>`:`<b>No supported cluster assignment</b><p>${esc((d.warnings||[]).join(" "))}</p>`}catch(e){toast(e.message,true)}});
// Loads saved cluster summaries and draws their evaluation-sample distribution.
async function loadClustering(){try{const d=await api("/api/clustering-results");if(d.status==="pending"){ $("cluster-profiles").innerHTML=`<div class="empty">${esc(d.message)}</div>`;return}
 const p=d.cluster_profiles||{};const ids=Object.keys(p);plot("cluster-distribution",[{type:"bar",x:ids.map(k=>"Cluster "+k),y:ids.map(k=>p[k].records_in_evaluation_sample),marker:{color:"#2185c5"}}]);
 $("cluster-profiles").innerHTML=table(ids.map(k=>({id:k,...p[k]})),[{key:"id",label:"Cluster"},{key:"name",label:"Profile"},{key:"records_in_evaluation_sample",label:"Records (evaluation sample)"},{key:"mean_severity",label:"Mean severity",render:r=>r.mean_severity.toFixed(2)},{key:"risk_context_score",label:"Post-hoc context score",render:r=>r.risk_context_score.toFixed(1)},{key:"top_weather",label:"Common weather"}]);
 }catch(e){toast(e.message,true)}}
// Shows clustering algorithm metrics on a shared evaluation sample for comparison.
async function loadClusterCompare(){try{const d=await api("/api/clustering-results");if(d.status==="pending"){$("cluster-comparison-table").innerHTML=`<div class="empty">${esc(d.message)}</div>`;return}
 const rows=d.metrics||[];$("cluster-comparison-table").innerHTML=`<p class="muted">Selected: ${esc(d.selected_algorithm)} · k=${d.selected_k} · Mean pairwise ARI across seeds: ${d.stability?.mean_pairwise_adjusted_rand_index?.toFixed(3)??"not available"} · Common evaluation sample: ${fmt(d.evaluation_rows_per_algorithm)} rows</p>`+table(rows,[{key:"algorithm",label:"Algorithm"},{key:"parameters",label:"Parameters",render:r=>esc(JSON.stringify(r.parameters))},{key:"clusters_excluding_noise",label:"Clusters"},{key:"noise_percentage",label:"Noise %",render:r=>r.noise_percentage?.toFixed(2)??"—"},{key:"silhouette",label:"Silhouette",render:r=>r.silhouette?.toFixed(4)??"—"},{key:"davies_bouldin",label:"Davies-Bouldin",render:r=>r.davies_bouldin?.toFixed(4)??"—"},{key:"calinski_harabasz",label:"Calinski-Harabasz",render:r=>r.calinski_harabasz?.toFixed(1)??"—"},{key:"fit_seconds",label:"Fit seconds",render:r=>r.fit_seconds.toFixed(2)}]);
 plot("cluster-comparison-chart",[{type:"bar",x:rows.map((r,i)=>r.algorithm+" "+JSON.stringify(r.parameters)),y:rows.map(r=>r.silhouette),marker:{color:"#2b83c3"}}],{xaxis:{tickangle:-35}})}catch(e){toast(e.message,true)}}
const AUSTIN_TRAFFIC_URL="https://data.austintexas.gov/resource/dx9v-zd7x.json";
let maps={},liveTrafficLayer=null,liveTrafficTimer=null,liveTrafficController=null,liveTrafficHasCentered=false,liveTrafficHasLoaded=false;
// Creates and caches a Leaflet map with OpenStreetMap tiles.
function initMap(id,center=[37.8,-96],zoom=4){if(maps[id])return maps[id];const m=L.map(id).setView(center,zoom);L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:18,attribution:"&copy; OpenStreetMap"}).addTo(m);maps[id]=m;return m}
// Updates the live traffic feed label and state-dependent styling.
function setLiveTrafficState(state,message){const label=$("live-feed-state");if(!label)return;label.dataset.state=state;label.textContent=message}
// Renders Austin incident data in the live list and replaces map markers with current reports.
function renderLiveTraffic(incidents){
 $("live-incident-count").textContent=fmt(incidents.length);
 const newest=incidents.reduce((latest,item)=>{const time=Date.parse(item.updatedAt||"");return Number.isFinite(time)?Math.max(latest,time):latest},0);
 $("live-feed-updated").textContent=newest?new Date(newest).toLocaleString():(incidents.length?"Not provided":"No active reports");
 $("live-traffic-list").innerHTML=table(incidents,[
  {key:"updatedAt",label:"Last updated (local)",render:item=>item.updatedAt?esc(new Date(item.updatedAt).toLocaleString()):"—"},
  {key:"issue",label:"Reported issue",render:item=>esc(item.issue||"Not specified")},
  {key:"address",label:"Location",render:item=>esc(item.address||"Location not provided")},
  {key:"agency",label:"Reporting agency",render:item=>esc(item.agency||"Not provided")}
 ]);
 const map=initMap("live-traffic-map",[30.2672,-97.7431],11);
 if(liveTrafficLayer)map.removeLayer(liveTrafficLayer);
 const markers=incidents.map(item=>L.circleMarker([item.latitude,item.longitude],{radius:7,color:"#c44343",fillColor:"#c44343",fillOpacity:.78,weight:2})
  .bindPopup(`<strong>${esc(item.issue||"Traffic incident")}</strong><br>${esc(item.address||"Location not provided")}<br>Status: ${esc(item.status)}<br>Agency: ${esc(item.agency||"Not provided")}<br>Updated: ${item.updatedAt?esc(new Date(item.updatedAt).toLocaleString()):"Not provided"}`));
 liveTrafficLayer=L.layerGroup(markers).addTo(map);
 if(!liveTrafficHasCentered&&incidents.length){map.fitBounds(L.latLngBounds(incidents.map(item=>[item.latitude,item.longitude])).pad(.12),{maxZoom:13});liveTrafficHasCentered=true}
 setTimeout(()=>map.invalidateSize(),150);
}
// Fetches active Austin public incident reports with cancellation and timeout handling.
async function loadLiveTraffic(){
 const button=$("refresh-live-traffic");
 if(liveTrafficController)liveTrafficController.abort();
 const controller=new AbortController();liveTrafficController=controller;
 const timeout=setTimeout(()=>controller.abort(),15000);
 const checkedAt=new Date();
 if(button){button.disabled=true;button.setAttribute("aria-busy","true")}
 setLiveTrafficState("loading","Checking public feed…");
 try{
  await ensureLeaflet();
  const query=new URLSearchParams({"$select":"traffic_report_id,published_date,issue_reported,latitude,longitude,address,traffic_report_status,traffic_report_status_date_time,agency","$where":"traffic_report_status='ACTIVE'","$order":"traffic_report_status_date_time DESC","$limit":"500"});
  const response=await fetch(`${AUSTIN_TRAFFIC_URL}?${query.toString()}`,{headers:{Accept:"application/json"},cache:"no-store",signal:controller.signal});
  if(!response.ok)throw new Error(`Austin data service returned HTTP ${response.status}.`);
  const rows=await response.json();
  if(!Array.isArray(rows))throw new Error("Austin data service returned an unexpected response.");
  const incidents=rows.map(row=>({
   id:String(row.traffic_report_id||""),
   issue:String(row.issue_reported||""),
   address:String(row.address||""),
   agency:String(row.agency||"").trim(),
   status:String(row.traffic_report_status||""),
   updatedAt:row.traffic_report_status_date_time||row.published_date||"",
   latitude:row.latitude==null||row.latitude===""?NaN:Number(row.latitude),
   longitude:row.longitude==null||row.longitude===""?NaN:Number(row.longitude)
  })).filter(item=>item.id&&item.status.toUpperCase()==="ACTIVE"&&Number.isFinite(item.latitude)&&Number.isFinite(item.longitude)&&Math.abs(item.latitude)<=90&&Math.abs(item.longitude)<=180);
  if(controller.signal.aborted)return;
  renderLiveTraffic(incidents);
  liveTrafficHasLoaded=true;
  $("live-feed-checked").textContent=checkedAt.toLocaleTimeString();
  $("live-feed-message").textContent="Austin-Travis County reports only. These public reports are separate from the historical model and TMC incident register; verify conditions with official local sources.";
  setLiveTrafficState("live",`Connected · checked ${checkedAt.toLocaleTimeString()}`);
 }catch(error){
  if(error.name==="AbortError"){
   if(liveTrafficController===controller){
    setLiveTrafficState("error",liveTrafficHasLoaded?"Refresh timed out · showing last successful data":"Live feed request timed out");
    $("live-feed-message").textContent="The Austin public feed did not respond within 15 seconds. Existing dashboard records are unchanged; use the official source links to verify current conditions.";
    if(!liveTrafficHasLoaded)$("live-traffic-list").innerHTML='<div class="empty">The public feed timed out. Try refreshing or open the official Austin source below.</div>';
   }
   return;
  }
  setLiveTrafficState("error",liveTrafficHasLoaded?"Refresh failed · showing last successful data":"Live feed unavailable");
  $("live-feed-message").textContent="Could not refresh the Austin public traffic feed. Existing dashboard records are unchanged; use the official source links to verify current conditions.";
  if(!liveTrafficHasLoaded)$("live-traffic-list").innerHTML='<div class="empty">The public feed is unavailable. Try refreshing or open the official Austin source below.</div>';
 }finally{
  clearTimeout(timeout);
  if(liveTrafficController===controller){
   liveTrafficController=null;
   if(button){button.disabled=false;button.removeAttribute("aria-busy")}
  }
 }
}
// Loads the selected geography maps and refreshes the public feed while its page is visible.
async function loadMaps(){
 if(!liveTrafficTimer)liveTrafficTimer=setInterval(()=>{if(document.visibilityState==="visible"&&$("geography")?.classList.contains("active"))void loadLiveTraffic()},300000);
 try{
  await ensureLeaflet();
  void loadLiveTraffic();
  const hist=await api("/api/maps/historical");const hm=initMap("historical-map");hm.eachLayer(l=>{if(l instanceof L.CircleMarker)hm.removeLayer(l)});hist.hotspots.forEach(p=>L.circleMarker([p.latitude,p.longitude],{radius:Math.max(3,Math.min(12,3+p.records/20)),color:"#c44",fillOpacity:.35}).bindPopup(`${p.records} historical records<br>Grid score ${p.risk_score}`).addTo(hm));
  const inc=await api("/api/maps/incidents");const im=initMap("incident-map");im.eachLayer(l=>{if(l instanceof L.Marker)im.removeLayer(l)});inc.forEach(x=>L.marker([x.latitude,x.longitude]).bindPopup(`${esc(x.incident_code)}<br>${esc(x.status)}<br>${esc(x.priority_level)}`).addTo(im));
  const res=await api("/api/maps/resources");const rm=initMap("resource-map");rm.eachLayer(l=>{if(l instanceof L.Marker)rm.removeLayer(l)});res.forEach(x=>L.marker([x.latitude,x.longitude]).bindPopup(`${esc(x.name)}<br>Available: ${x.available_quantity}`).addTo(rm));
  setTimeout(()=>Object.values(maps).forEach(m=>m.invalidateSize()),150);
 }catch(e){toast(e.message,true)}}
$("refresh-live-traffic")?.addEventListener("click",()=>void loadLiveTraffic());
 // Displays saved severity, historical profile, and priority outputs for registered incidents.
async function loadAssessment(){try{const rows=await api("/api/incidents?limit=500");$("assessment-table").innerHTML=table(rows,[{key:"incident_code",label:"Incident"},{key:"predicted_severity",label:"Predicted severity"},{key:"severity_probabilities",label:"Class probabilities",render:r=>r.severity_probabilities?esc(Object.entries(r.severity_probabilities).map(([k,v])=>k+":"+(v*100).toFixed(1)+"%").join(" · ")):"Unavailable"},{key:"cluster_profile",label:"Historical profile"},{key:"priority_score",label:"Priority score"},{key:"priority_level",label:"Priority",render:r=>badge(r.priority_level)},{key:"status",label:"Status"}])}catch(e){toast(e.message,true)}}
 // Loads and renders priority scoring weights, thresholds, component details, and change history.
async function loadPriority(){try{const d=await api("/api/priority-config");const w=d.weights,t=d.thresholds;$("w-severity").value=Math.round(w.severity*100);$("w-disruption").value=Math.round(w.traffic_disruption*100);$("w-geo").value=Math.round(w.geographical_context*100);$("w-profile").value=Math.round(w.historical_profile*100);$("w-weather").value=Math.round(w.weather_environment*100);$("w-access").value=Math.round(w.accessibility_constraints*100);$("t-critical").value=t.critical;$("t-high").value=t.high;$("t-medium").value=t.medium;
 const rows=await api("/api/incidents?limit=100");$("priority-breakdown").innerHTML=table(rows,[{key:"incident_code",label:"Incident"},{key:"priority_score",label:"Score"},{key:"priority_level",label:"Priority",render:r=>badge(r.priority_level)},{key:"priority_components",label:"Visible component contributions",render:r=>esc(JSON.stringify(r.priority_components?.contributions||{}))},{key:"missing",label:"Missing criteria",render:r=>esc((r.priority_components?.missing_components||[]).join(", ")||"None")}]);
 const history=await api("/api/priority-config/history");$("priority-history").innerHTML=table(history,[{key:"config_key",label:"Setting"},{key:"old_value",label:"Previous value",render:r=>esc(JSON.stringify(r.old_value))},{key:"new_value",label:"New value",render:r=>esc(JSON.stringify(r.new_value))},{key:"changed_by",label:"Changed by"},{key:"changed_at",label:"Changed at"}])}catch(e){toast(e.message,true)}}
$("priority-form").addEventListener("submit",async e=>{e.preventDefault();try{const vals=["severity","disruption","geo","profile","weather","access"].map(k=>Number($("w-"+k).value));const sum=vals.reduce((a,b)=>a+b,0);if(!sum)throw new Error("At least one priority weight must be positive.");const d=await put("/api/priority-config",{operator_name:$("priority-operator").value,weights:{severity:vals[0]/sum,traffic_disruption:vals[1]/sum,geographical_context:vals[2]/sum,historical_profile:vals[3]/sum,weather_environment:vals[4]/sum,accessibility_constraints:vals[5]/sum},thresholds:{critical:Number($("t-critical").value),high:Number($("t-high").value),medium:Number($("t-medium").value)}});toast("Priority configuration saved.");loadPriority()}catch(e){toast(e.message,true)}});
// Loads the DOT resource inventory and attaches edit and delete controls to each row.
async function loadResources(){try{const rows=await api("/api/resources");$("resource-table").innerHTML=table(rows,[{key:"resource_code",label:"Code"},{key:"name",label:"Resource"},{key:"category",label:"Category"},{key:"total_quantity",label:"Total"},{key:"available_quantity",label:"Available"},{key:"allocated_quantity",label:"Allocated"},{key:"location",label:"Location"},{key:"operational_status",label:"Status"},{key:"updated_at",label:"Last updated"},{key:"actions",label:"Actions",render:r=>`<button class="btn small" onclick="editResource(${r.id})">Edit</button> <button class="btn small danger" onclick="deleteResource(${r.id})">Delete</button>`}])}catch(e){toast(e.message,true)}}
window.editResource=async id=>{try{const rows=await api("/api/resources");const r=rows.find(x=>x.id===id);openCrudModal("Edit DOT resource",[
 {name:"name",label:"Resource name",type:"text",value:r.name,required:true,wide:true},
 {name:"category",label:"Category",type:"select",value:r.category,options:["Traffic management personnel","Road inspection teams","Road maintenance crews","DOT operational vehicles","Road clearance and maintenance equipment","Temporary traffic control equipment","Traffic diversion equipment and signage"]},
 {name:"operational_status",label:"Operational status",type:"select",value:r.operational_status,options:["Operational","Maintenance","Unavailable"]},
 {name:"total_quantity",label:"Total quantity",type:"number",value:r.total_quantity,min:0},
 {name:"available_quantity",label:"Available quantity",type:"number",value:r.available_quantity,min:0},
 {name:"location",label:"Location",type:"text",value:r.location||"",wide:true},
 {name:"latitude",label:"Latitude",type:"number",value:r.latitude??"",step:"any"},
 {name:"longitude",label:"Longitude",type:"number",value:r.longitude??"",step:"any"}
 ],async data=>{await put("/api/resources/"+id,{name:data.name,category:data.category,operational_status:data.operational_status,total_quantity:Number(data.total_quantity),available_quantity:Number(data.available_quantity),location:data.location||null,latitude:data.latitude===""?null:Number(data.latitude),longitude:data.longitude===""?null:Number(data.longitude)});toast("Resource updated.");loadResources();loadMaps();loadOverview()})}catch(e){toast(e.message,true)}};
window.deleteResource=async id=>{if(!confirm("Delete this resource?"))return;try{await api("/api/resources/"+id,{method:"DELETE"});toast("Resource deleted.");loadResources()}catch(e){toast(e.message,true)}};
$("resource-form").addEventListener("submit",async e=>{e.preventDefault();try{const d=await post("/api/resources",{resource_code:$("r-code").value,name:$("r-name").value,category:$("r-category").value,total_quantity:Number($("r-total").value),available_quantity:Number($("r-available").value),allocated_quantity:Number($("r-allocated").value),location:$("r-location").value||null,latitude:emptyNumber("r-lat"),longitude:emptyNumber("r-lng")});toast("Resource added.");$("resource-form").reset();loadResources()}catch(e){toast(e.message,true)}});
// Loads recommendation decisions, rules, and active allocation records.
async function loadRecommendations(){try{const rows=await api("/api/recommendations");$("recommendation-table").innerHTML=table(rows,[{key:"incident_code",label:"Incident"},{key:"resource",label:"Recommended resource"},{key:"category",label:"Category"},{key:"quantity",label:"Quantity"},{key:"available",label:"Available now"},{key:"reason",label:"Reason"},{key:"status",label:"Status"},{key:"actions",label:"Human review",render:r=>r.status==="Proposed"?`<button class="btn small success" onclick="reviewRec(${r.id},true)">Approve</button> <button class="btn small" onclick="reviewRec(${r.id},false)">Reject</button> <button class="btn small danger" onclick="deleteRecommendation(${r.id})">Delete</button>`:"—"}]);
 await loadRules();const a=await api("/api/allocations");$("allocation-table").innerHTML=table(a,[{key:"incident_code",label:"Incident"},{key:"resource",label:"Resource"},{key:"quantity",label:"Qty"},{key:"status",label:"Status"},{key:"operator",label:"Operator"},{key:"allocated_at",label:"Allocated"},{key:"actions",label:"Release",render:r=>r.status==="Active"?`<button class="btn small" onclick="releaseAllocation(${r.id})">Release</button>`:"Released"}])}catch(e){toast(e.message,true)}}
$("rule-form").addEventListener("submit",async e=>{e.preventDefault();try{const condition={};if($("rule-severity").value!=="")condition.min_severity=Number($("rule-severity").value);if($("rule-disruption").value!=="")condition.min_disruption=Number($("rule-disruption").value);if($("rule-obstruction").value!=="")condition.road_obstruction=$("rule-obstruction").value==="true";if($("rule-weather").value!=="")condition.weather_hazard=$("rule-weather").value==="true";await post("/api/rules",{name:$("rule-name").value,condition,resource_category:$("rule-category").value,quantity:Number($("rule-qty").value),reason:$("rule-reason").value,enabled:true});toast("Recommendation rule saved.");$("rule-form").reset();loadRules()}catch(e){toast(e.message,true)}});
// Renders recommendation rules with controls to edit, enable, disable, or delete them.
async function loadRules(){const rows=await api("/api/rules");$("rule-table").innerHTML=table(rows,[{key:"name",label:"Rule"},{key:"resource_category",label:"Resource category"},{key:"quantity",label:"Quantity"},{key:"condition",label:"Condition",render:r=>esc(JSON.stringify(r.condition))},{key:"enabled",label:"Enabled"},{key:"actions",label:"Actions",render:r=>`<button class="btn small" onclick="editRule(${r.id})">Edit</button> <button class="btn small" onclick="toggleRule(${r.id},${!r.enabled})">${r.enabled?"Disable":"Enable"}</button> <button class="btn small danger" onclick="deleteRule(${r.id})">Delete</button>`}])}
window.editRule=async id=>{try{const rows=await api("/api/rules");const r=rows.find(x=>x.id===id);openCrudModal("Edit recommendation rule",[
 {name:"name",label:"Rule name",type:"text",value:r.name,required:true,wide:true},
 {name:"resource_category",label:"Resource category",type:"select",value:r.resource_category,options:["Traffic management personnel","Road inspection teams","Road maintenance crews","DOT operational vehicles","Road clearance and maintenance equipment","Temporary traffic control equipment","Traffic diversion equipment and signage"]},
 {name:"quantity",label:"Quantity",type:"number",value:r.quantity,min:1,required:true},
 {name:"reason",label:"Reason",type:"textarea",value:r.reason,required:true,wide:true},
 {name:"condition",label:"Conditions (JSON)",type:"textarea",value:JSON.stringify(r.condition,null,2),required:true,wide:true}
 ],async data=>{let condition;try{condition=JSON.parse(data.condition)}catch{throw new Error("Conditions must be valid JSON.")}await put("/api/rules/"+id,{name:data.name,resource_category:data.resource_category,quantity:Number(data.quantity),reason:data.reason,condition});toast("Rule updated.");loadRules()})}catch(e){toast(e.message,true)}};
window.toggleRule=async(id,enabled)=>{try{await put("/api/rules/"+id,{enabled});toast("Rule updated.");loadRules()}catch(e){toast(e.message,true)}};
window.deleteRule=async id=>{if(!confirm("Delete this recommendation rule?"))return;try{await api("/api/rules/"+id,{method:"DELETE"});loadRules();toast("Rule deleted.")}catch(e){toast(e.message,true)}};
window.deleteRecommendation=async id=>{if(!confirm("Delete this proposed recommendation?"))return;try{await api("/api/recommendations/"+id,{method:"DELETE"});toast("Recommendation deleted.");loadRecommendations()}catch(e){toast(e.message,true)}};
window.reviewRec=async(id,approved)=>{openCrudModal(approved?"Approve and allocate":"Reject recommendation",[
 {name:"operator_name",label:"Operator name",type:"text",required:true},
 ...(approved?[{name:"quantity",label:"Quantity to allocate",type:"number",min:1}]:[]),
 {name:"note",label:approved?"Allocation note":"Rejection reason",type:"textarea",wide:true}
 ],async data=>{await post(`/api/recommendations/${id}/review`,{operator_name:data.operator_name,approved,quantity:data.quantity?Number(data.quantity):null,note:data.note||""});toast(approved?"Recommendation approved and allocated.":"Recommendation rejected.");loadRecommendations();loadResources();loadOverview();loadIncidents()})};
window.releaseAllocation=async id=>{openCrudModal("Release allocated resources",[
 {name:"operator_name",label:"Operator name",type:"text",required:true},
 {name:"notes",label:"Release notes",type:"textarea",wide:true}
 ],async data=>{await post(`/api/allocations/${id}/release`,{operator_name:data.operator_name,notes:data.notes||""});toast("Resource released to inventory.");loadRecommendations();loadResources();loadOverview()})};
$("recommend-form").addEventListener("submit",async e=>{e.preventDefault();try{const id=await resolveIncidentReference($("recommend-incident-id").value);const d=await post(`/api/incidents/${id}/recommendations`,{});toast(`${d.length} recommendation(s) generated.`);loadRecommendations()}catch(e){toast(e.message,true)}});
$("intervention-form").addEventListener("submit",async e=>{e.preventDefault();try{const id=await resolveIncidentReference($("v-incident").value);await post(`/api/incidents/${id}/interventions`,{intervention_type:$("v-type").value,operator_name:$("v-operator").value,notes:$("v-notes").value});toast("Intervention recorded.");$("intervention-form").reset();loadInterventions()}catch(e){toast(e.message,true)}});
// Loads intervention records and the related status-change audit history.
async function loadInterventions(){try{const [i,h]=await Promise.all([api("/api/interventions"),api("/api/status-history")]);$("intervention-table").innerHTML=table(i,[{key:"incident_code",label:"Incident"},{key:"type",label:"Type"},{key:"notes",label:"Notes"},{key:"operator",label:"Operator"},{key:"created_at",label:"Time"},{key:"actions",label:"Actions",render:r=>`<button class="btn small" onclick="editIntervention(${r.id})">Edit</button> <button class="btn small danger" onclick="deleteIntervention(${r.id})">Delete</button>`}]);$("status-history-table").innerHTML=table(h,[{key:"incident_code",label:"Incident"},{key:"from_status",label:"From"},{key:"to_status",label:"To"},{key:"note",label:"Note"},{key:"operator",label:"Operator"}])}catch(e){toast(e.message,true)}}
let historyOffset=0;
const historyPageSize=200;
// Loads the change log in pages and supports resetting or appending the next page of rows.
async function loadChangeHistory(reset=true){try{
 if(reset){historyOffset=0;$("change-history-table").innerHTML=""}
 const rows=await api(`/api/history?limit=${historyPageSize}&offset=${historyOffset}`);
 const target=$("change-history-table");
 if(reset)target.innerHTML=table(rows,[
 {key:"created_at",label:"Date / time"},
 {key:"actor",label:"User / operator"},
 {key:"action",label:"Action"},
 {key:"entity_type",label:"Record type"},
 {key:"entity_id",label:"Record ID"},
 {key:"details",label:"Changed values",render:r=>`<details class="history-detail"><summary>View details</summary><pre>${esc(JSON.stringify(r.details,null,2))}</pre></details>`}
 ]);
 else if(rows.length)target.querySelector("tbody")?.insertAdjacentHTML("beforeend",rows.map(r=>`<tr><td>${esc(r.created_at)}</td><td>${esc(r.actor)}</td><td>${esc(r.action)}</td><td>${esc(r.entity_type)}</td><td>${esc(r.entity_id)}</td><td><details class="history-detail"><summary>View details</summary><pre>${esc(JSON.stringify(r.details,null,2))}</pre></details></td></tr>`).join(""));
 historyOffset+=rows.length;
 $("load-more-history").hidden=rows.length<historyPageSize;
 }catch(e){toast(e.message,true)}}
if($("refresh-history"))$("refresh-history").addEventListener("click",()=>loadChangeHistory(true));
if($("load-more-history"))$("load-more-history").addEventListener("click",()=>loadChangeHistory(false));
window.editIntervention=async id=>{try{const rows=await api("/api/interventions");const r=rows.find(x=>x.id===id);openCrudModal("Edit intervention",[
 {name:"intervention_type",label:"Intervention type",type:"text",value:r.type,required:true,wide:true},
 {name:"operator_name",label:"Operator name",type:"text",value:r.operator,required:true},
 {name:"notes",label:"Notes",type:"textarea",value:r.notes,required:true,wide:true}
 ],async data=>{await put("/api/interventions/"+id,{intervention_type:data.intervention_type,operator_name:data.operator_name,notes:data.notes});toast("Intervention updated.");loadInterventions()})}catch(e){toast(e.message,true)}};
window.deleteIntervention=async id=>{if(!confirm("Delete this intervention record?"))return;try{await api("/api/interventions/"+id,{method:"DELETE"});toast("Intervention deleted.");loadInterventions()}catch(e){toast(e.message,true)}};
// Loads saved classifier evaluation metrics and renders comparison and final-model details.
async function loadModels(){try{const d=await api("/api/model-results");if(d.status==="pending"){$("supervised-table").innerHTML=`<div class="empty">${esc(d.message)}</div>`;return}
 $("supervised-table").innerHTML=table(d.comparison,[{key:"model",label:"Model"},{key:"accuracy",label:"Accuracy",render:r=>r.accuracy.toFixed(4)},{key:"macro_f1",label:"Macro F1",render:r=>r.macro_f1.toFixed(4)},{key:"weighted_f1",label:"Weighted F1",render:r=>r.weighted_f1.toFixed(4)},{key:"balanced_accuracy",label:"Balanced accuracy",render:r=>r.balanced_accuracy.toFixed(4)},{key:"training_seconds",label:"Train seconds",render:r=>r.training_seconds.toFixed(1)}]);
 plot("supervised-chart",[{type:"bar",x:d.comparison.map(x=>x.model),y:d.comparison.map(x=>x.macro_f1),marker:{color:"#277fbd"}}],{yaxis:{title:"Macro F1",range:[0,1]}});
 const f=d.final;const fitCounts=[["Test records",fmt(f.test_records)],["Evaluation train records",fmt(f.evaluation_train_records??f.train_records)]];if(f.deployment_fit_records!=null)fitCounts.push(["Deployment fit records",fmt(f.deployment_fit_records)]);$("final-model-detail").innerHTML=`<div class="metric-grid">${[["Selected model",f.selected_model],["Test accuracy",f.accuracy.toFixed(4)],["Macro F1",f.macro_f1.toFixed(4)],["Balanced accuracy",f.balanced_accuracy.toFixed(4)],["Macro ROC-AUC",f.roc_auc_ovr_macro?.toFixed(4)??"—"],...fitCounts].map(x=>`<div><small>${x[0]}</small><b>${x[1]}</b></div>`).join("")}</div>`;
 const cm=f.confusion_matrix||[];if(cm.length)plot("confusion-matrix",[{type:"heatmap",z:cm,x:["Pred 1","Pred 2","Pred 3","Pred 4"],y:["Actual 1","Actual 2","Actual 3","Actual 4"],colorscale:"Blues",showscale:true}],{xaxis:{side:"bottom"}});
 const cr=f.classification_report||{};const rows=["1","2","3","4"].map(k=>({severity:k,...cr[k]}));$("class-report").innerHTML=table(rows,[{key:"severity",label:"Severity"},{key:"precision",label:"Precision",render:r=>r.precision?.toFixed(3)??"—"},{key:"recall",label:"Recall",render:r=>r.recall?.toFixed(3)??"—"},{key:"f1-score",label:"F1",render:r=>r["f1-score"]?.toFixed(3)??"—"},{key:"support",label:"Support",render:r=>fmt(r.support)}]);
 }catch(e){toast(e.message,true)}}
async function loadReports(){const links=[["Dataset audit","/api/reports/dataset-audit.json"],["Final model metrics","/api/reports/final-model-metrics.json"],["Supervised model comparison","/api/reports/model-evaluation.csv"],["Clustering comparison","/api/reports/clustering-comparison.csv"],["Cluster profiles","/api/reports/cluster-profiles.csv"],["SHAP global importance","/api/reports/shap-importance.csv"],["Temporal validation","/api/reports/temporal-validation.json"]];$("report-status").innerHTML=`<div class="export-list">${links.map(([label,path])=>`<a class="btn small" href="${API+path}">${esc(label)}</a>`).join("")}</div>`}
function updateExportLinks(){const q=new URLSearchParams();const values={"date_from":"report-date-from","date_to":"report-date-to","severity":"report-severity","priority":"report-priority","status":"report-status-filter"};for(const [key,id] of Object.entries(values)){const v=$(id).value;if(v)q.set(key,v)}const suffix=q.toString()?"?"+q.toString():"";$("export-csv").href=API+"/api/reports/incidents.csv"+suffix;$("export-pdf").href=API+"/api/reports/summary.pdf"+suffix}
$("report-filter-form").addEventListener("submit",e=>{e.preventDefault();updateExportLinks();toast("Export filters applied.")});
$("report-filter-form").addEventListener("reset",()=>setTimeout(updateExportLinks,0));
async function loadPage(id){const actions={overview:loadOverview,incidents:loadIncidents,historical:loadHistorical,clustering:loadClustering,"cluster-compare":loadClusterCompare,geography:loadMaps,assessment:loadAssessment,priority:loadPriority,inventory:loadResources,recommendations:loadRecommendations,interventions:loadInterventions,models:loadModels,reports:loadReports,history:loadChangeHistory};if(actions[id])await actions[id]()}
function buildRoadFields(prefix){
 const keys=["Amenity","Bump","Crossing","Give_Way","Junction","No_Exit","Railway","Roundabout","Station","Stop","Traffic_Calming","Traffic_Signal","Turning_Loop"];
 const host=$(prefix+"-road-context");if(!host)return;
 host.innerHTML='<div class="road-title">ROAD / ENVIRONMENT INDICATORS · UNKNOWN IS ALLOWED</div>'+keys.map(k=>`<label>${k.replaceAll("_"," ")}<select id="${prefix}-road-${k}"><option value="">Unknown</option><option value="false">No</option><option value="true">Yes</option></select></label>`).join("");
}
["i","p","c"].forEach(buildRoadFields);
function initDefaults(){const now=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16);["i-time","p-time","c-time"].forEach(id=>$(id).value=now)}
if($("export-csv"))$("export-csv").href=API+"/api/reports/incidents.csv";
if($("export-pdf"))$("export-pdf").href=API+"/api/reports/summary.pdf";
initDefaults();loadOverview();
