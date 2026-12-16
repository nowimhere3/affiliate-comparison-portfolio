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
document.querySelectorAll('[data-topic]').forEach(btn=>btn.onclick=()=>{
 document.querySelectorAll('[data-topic]').forEach(e=>e.setAttribute('aria-pressed',String(e===btn)));
 document.querySelectorAll('[data-job]').forEach(row=>row.hidden=btn.dataset.topic!=='all'&&row.dataset.job!==btn.dataset.topic);
});

