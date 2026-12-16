const q=id=>document.getElementById(id);
const money=n=>'$'+n.toLocaleString('en-US');
const model=(c,d,s)=>{
 const t=[[3,15,44,'Individual'],[10,40,139,'Professional'],[25,100,279,'Business']].find(([D,S])=>d<=D&&s<=S);
 return [t?t[2]:null,c*20,t?t[3]:null];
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
 document.querySelectorAll('input[type=range]').forEach(i=>i.addEventListener('input',compute));
 document.querySelectorAll('[data-shape]').forEach(el=>el.onclick=()=>{el.dataset.shape.split(',').forEach((v,i)=>q(['clients','boards','sources'][i]).value=v);compute()});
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

