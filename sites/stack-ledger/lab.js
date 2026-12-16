const q=id=>document.getElementById(id);
const money=n=>'$'+n.toLocaleString('en-US');
const model=(c,d,s)=>{
 const t=[[3,15,44,'Individual'],[10,40,139,'Professional'],[25,100,279,'Business']].find(([D,S])=>d<=D&&s<=S);
 return [t?t[2]:null,c*20,t?t[3]:null];
};
const parseCalcScenario=(search,hash)=>{
 const raw=(search&&search.includes('c='))?search:(hash&&hash.includes('c=')?hash.replace(/^#[^?]*\??/,''):'');
 if(!raw) return null;
 const p=new URLSearchParams(raw.startsWith('?')?raw.slice(1):raw);
 const vals=[['c',1,30],['d',1,40],['s',1,120]].map(([k,min,max])=>{
  const v=p.get(k);
  if(v===null||!/^\d{1,3}$/.test(v.trim())) return NaN;
  const n=Number(v.trim());
  return (n>=min&&n<=max)?n:NaN;
 });
 return vals.every(Number.isFinite)?vals:null;
};
const buildScenarioUrl=(href,c,d,s)=>{
 const base=String(href||'').split('#')[0].split('?')[0];
 return `${base}?c=${c}&d=${d}&s=${s}#calc`;
};
function compute(){
 const ids=['clients','boards','sources'], [c,d,s]=ids.map(id=>+q(id).value);
 ids.forEach((id,i)=>q(id+'Value').textContent=[c,d,s][i]);
 const [a,b,label]=model(c,d,s);
 q('dash').textContent=a==null?'Check tier':money(a)+'/mo';
 q('aa').textContent=money(b)+'/mo';
 q('dashDetail').textContent=a==null?'Beyond three modelled tiers':label+' · '+money(a*12)+'/yr';
 q('aaDetail').textContent='Core · '+money(b*12)+'/yr';
 q('verdict').textContent=a==null?'Check DashThis’s larger plans before choosing.':a===b?'The listed base prices tie.':(a<b?'DashThis':'AgencyAnalytics')+' costs '+money(Math.abs(a-b)*12)+' less per year on these inputs.';
 q('why').textContent=a==null?'The calculator stops at 25 dashboards or 100 sources. No price is extrapolated.':'DashThis needs a tier that fits both '+d+' dashboards and '+s+' distinct sources. AgencyAnalytics bills '+c+' client '+(c===1?'slot':'slots')+' at $20 each per month.';
 q('boxA').classList.toggle('win',a!==null&&a<b);q('boxB').classList.toggle('win',a!==null&&b<a);
 document.querySelectorAll('[data-shape]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.shape===[c,d,s].join(','))));
}
if(q('calc')){
 const restored=typeof location!=='undefined'?parseCalcScenario(location.search,location.hash):null;
 if(restored){['clients','boards','sources'].forEach((id,i)=>{if(q(id))q(id).value=String(restored[i]);});}
 const sync=()=>{
  compute();
  if(typeof history!=='undefined'&&typeof location!=='undefined'){
   try{history.replaceState(null,'',buildScenarioUrl(location.href,+q('clients').value,+q('boards').value,+q('sources').value));}catch{}
  }
 };
 document.querySelectorAll('input[type=range]').forEach(i=>i.addEventListener('input',sync));
 document.querySelectorAll('[data-shape]').forEach(el=>el.onclick=()=>{el.dataset.shape.split(',').forEach((v,i)=>q(['clients','boards','sources'][i]).value=v);sync()});
 if(q('copyScenario')){
  q('copyScenario').onclick=async()=>{
   const shareUrl=buildScenarioUrl(location.href,+q('clients').value,+q('boards').value,+q('sources').value);
   try{await navigator.clipboard.writeText(shareUrl);q('scenarioStatus').textContent='Scenario link copied.';}
   catch{q('scenarioStatus').textContent='Share link ready: '+shareUrl;}
  };
 }
 if(q('printScenario')){q('printScenario').onclick=()=>{if(typeof window!=='undefined'&&window.print)window.print();};}
 compute();
}
const normalize=value=>value.normalize('NFKD').replace(/\p{Diacritic}/gu,'').toLowerCase().trim();
const matches=(job,category,query,text)=> (category==='all'||job===category) &&
 normalize(query).split(/\s+/).every(word=>normalize(text).includes(word));
const cap=3;
function togglePick(selection,id,checked){
 if(!checked) return selection.filter(x=>x!==id);
 if(selection.includes(id)||selection.length>=cap) return selection;
 return [...selection,id];
}
if(q('toolSearch')){
 const rows=[...document.querySelectorAll('[data-offer]')];
 const labels={reporting:'analytics reporting dashboard',sales:'CRM sales funnels',infra:'SEO hosting'};
 const categories=[...document.querySelectorAll('[data-topic]')];
 const inputs=[...document.querySelectorAll('[data-pick]')];
 const records=JSON.parse(q('compareData').textContent);
 const cell=(row,text,tag='td')=>{
  const item=document.createElement(tag);item.textContent=text;
  if(tag==='th') item.scope='col';
  row.append(item);
 };
 let category='all',selection=[];
 function discovery(){
  let visible=0;
  for(const row of rows){
   row.hidden=!matches(row.dataset.job,category,q('toolSearch').value,row.textContent+' '+labels[row.dataset.job]);
   if(!row.hidden) visible++;
  }
  q('noMatches').hidden=visible!==0;
  q('resultCount').textContent=visible+' '+(visible===1?'tool':'tools')+(category==='all'&&!q('toolSearch').value.trim()?'':' of '+rows.length);
  for(const button of categories) button.setAttribute('aria-pressed',String(button.dataset.topic===category));
 }
 function compare(){
  q('comparePanel').replaceChildren();
  for(const input of inputs){
   input.checked=selection.includes(+input.dataset.pick);
   input.disabled=!input.checked && selection.length>=cap;
  }
  q('resetPicks').hidden=!selection.length;
  q('jumpCompare').hidden=!selection.length;
  q('compareStatus').textContent=selection.length?selection.length+' of 3 tools selected. Selections are kept when you filter.':'Choose up to three tools.';
  if(!selection.length) return;
  const table=document.createElement('table');
  table.setAttribute('aria-label','Selected software comparison');
  const head=table.createTHead().insertRow();
  ['Tool / job','Plan','Pros and cons'].forEach(t=>cell(head,t,'th'));
  const body=table.createTBody();
  for(const i of selection){
   const [name,job,amount,pro,con]=records[i],row=body.insertRow();
   cell(row,name+' · '+job);cell(row,amount);
   const item=row.insertCell();
   for(const [label,text] of [['Pro: ',pro],['Trade-off: ',con]]){
    const line=document.createElement('div'),strong=document.createElement('strong');
    strong.textContent=label;line.append(strong,text);item.append(line);
   }
  }
  q('comparePanel').append(table);
 }
 q('toolSearch').addEventListener('input',discovery);
 for(const button of categories) button.onclick=()=>{category=button.dataset.topic;discovery();};
 for(const input of inputs) input.onchange=()=>{selection=togglePick(selection,+input.dataset.pick,input.checked);compare();};
 q('resetPicks').onclick=()=>{selection=[];compare();q('toolSearch').focus();};
 discovery();compare();
 for(const el of document.querySelectorAll('[data-enhance]')) el.hidden=false;
}


function matchCrm(job,query,priority,text){
 return (!priority||job===priority)&&normalize(query).split(/\s+/).every(word=>normalize(text).includes(word));
}
if(q('crmQuery')){
 const exact=[...document.querySelectorAll('.shortlist [data-crm-card]')];
 const status=q('crmCount'),empty=q('crmEmpty');
 const container=exact[0].parentNode;
 const alternate={pipeline:'crm deal pipeline tracking',automation:'crm SMS email text automation workflow',free:'crm free contacts tasks'};
 const update=()=>{
  let visible=0;
  const mode=q('crmSort').value, query=q('crmQuery').value, focus=document.activeElement;
  const ranked=exact.slice().sort((a,b)=>{
   if(mode==='basis') return +a.dataset.cost-+b.dataset.cost||a.dataset.title.localeCompare(b.dataset.title);
   if(mode==='name') return a.dataset.title.localeCompare(b.dataset.title);
   return 0;
  });
  for(const card of ranked){
   card.hidden=!matchCrm(card.dataset.group,query,q('crmFit').value,card.textContent+' '+alternate[card.dataset.group]);
   if(!card.hidden) visible++;
  }
  if(ranked.some((x,i)=>container.children[i]!==x)){
   for(const card of ranked) container.append(card);
   if(focus&&container.contains(focus)&&!focus.closest('[data-crm-card]').hidden) focus.focus();
  }
  status.textContent=visible+' of '+exact.length+' CRM picks';
  empty.hidden=visible!==0;
 };
 q('crmQuery').addEventListener('input',update);
 q('crmSort').addEventListener('change',update);
 q('crmFit').addEventListener('change',update);
 for(const node of document.querySelectorAll('[data-crm-enhance]')) node.hidden=false;
 update();
}
const CRM_IDS=['pipedrive','highlevel','hubspot','zoho-crm'];
function parseCrmPicks(value){
 return [...new Set((value||'').split(',').filter(id=>CRM_IDS.includes(id)))];
}
if(q('crmCompareGo')){
 const toggles=[...document.querySelectorAll('[data-crm-pick]')];
 const destination=q('crmCompareGo').getAttribute('href');
 if(destination.startsWith('#')) q('crmCompareGo').onclick=()=>showCrmMatrix(selection());
 const clear=q('crmClear');
 const selection=()=>toggles.filter(el=>el.checked).map(el=>el.dataset.crmPick);
 const refresh=()=>{
  const selected=selection();
  q('crmSelected').textContent=selected.length+' of 4 CRM picks selected. Filters keep your selection.';
  q('crmCompareGo').textContent=selected.length>=2?'Compare selected tools':'Open full feature matrix';
  q('crmCompareGo').href=selected.length>=2&&!destination.startsWith('#')?destination+'?tools='+selected.join(','):destination;
  clear.hidden=selected.length===0;
 };
 for(const toggle of toggles) toggle.addEventListener('change',refresh);
 clear.onclick=()=>{for(const t of toggles)t.checked=false;refresh();q('crmQuery').focus();};
 refresh();
}
function showCrmMatrix(ids){
 const scope=q('crmMatrixScope'), table=scope.nextElementSibling.querySelector('table');
 const valid=ids.length>=2;
 for(const row of table.rows){
  [...row.cells].slice(1).forEach((cell,i)=>{cell.hidden=valid&&!ids.includes(CRM_IDS[i]);});
 }
 scope.hidden=!valid;
 q('crmMatrixStatus').textContent=valid?'Showing '+ids.length+' selected tools.':'Showing all four tools.';
}
if(q('crmMatrixScope')){
 const requested=parseCrmPicks(new URLSearchParams(location.search).get('tools'));
 if(requested.length>=2)showCrmMatrix(requested);
 q('crmMatrixAll').onclick=()=>{showCrmMatrix([]);q('crmMatrixScope').nextElementSibling.focus();};
}
