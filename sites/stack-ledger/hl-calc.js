/* HighLevel Real Monthly Cost Calculator (source-backed US/Canada LC Phone & LC Email rates). */
const HL_TIERS={
 starter:{key:'starter',name:'Starter',monthly:97,annual:970,subLimit:3},
 unlimited:{key:'unlimited',name:'Unlimited',monthly:297,annual:2970,subLimit:Infinity},
 pro:{key:'pro',name:'Agency Pro (SaaS Mode)',monthly:497,annual:4970,subLimit:Infinity}
};
const HL_RATES={
 numberMonthly:1.15,
 smsSegment:0.00747,
 voiceMinute:0.014125, // 50% outbound ($0.0166/min) + 50% inbound local ($0.01165/min)
 emailPerThousand:0.675,
 a2pMonthly:{none:0,sole:2.10,standard:10.00},
 a2pSetup:{none:0,sole:22.50,standard:22.50},
 aiMonthly:{none:0,growth:50,unlimited:97},
 dedicatedIp:59,
 whatsapp:10,
 hipaa:297
};
const HL_PRESETS={
 solo:{label:'Solo entrepreneur',subAccounts:1,billing:'monthly',saasMode:false,numbers:1,sms:500,voice:60,emails:5000,a2p:'sole',ai:'none',dedicatedIp:false,whatsapp:0,hipaa:false},
 local:{label:'Local service business',subAccounts:1,billing:'monthly',saasMode:false,numbers:2,sms:2500,voice:300,emails:10000,a2p:'standard',ai:'growth',dedicatedIp:false,whatsapp:0,hipaa:false},
 'small-agency':{label:'Small marketing agency',subAccounts:3,billing:'monthly',saasMode:false,numbers:3,sms:4500,voice:240,emails:25000,a2p:'standard',ai:'none',dedicatedIp:false,whatsapp:0,hipaa:false},
 'growing-agency':{label:'Growing multi-client agency',subAccounts:10,billing:'monthly',saasMode:false,numbers:10,sms:15000,voice:600,emails:60000,a2p:'standard',ai:'none',dedicatedIp:false,whatsapp:0,hipaa:false},
 'saas-agency':{label:'Agency reselling software',subAccounts:15,billing:'monthly',saasMode:true,numbers:15,sms:25000,voice:1000,emails:100000,a2p:'standard',ai:'none',dedicatedIp:true,whatsapp:0,hipaa:false}
};

function computeHighLevelCost(raw){
 const subAccounts=Math.min(50,Math.max(1,Math.round(Number(raw.subAccounts)||1)));
 const billing=raw.billing==='annual'?'annual':'monthly';
 const saasMode=Boolean(raw.saasMode);
 const numbers=Math.min(50,Math.max(0,Math.round(Number(raw.numbers)||0)));
 const sms=Math.min(200000,Math.max(0,Math.round(Number(raw.sms)||0)));
 const voice=Math.min(20000,Math.max(0,Math.round(Number(raw.voice)||0)));
 const emails=Math.min(500000,Math.max(0,Math.round(Number(raw.emails)||0)));
 const a2p=Object.prototype.hasOwnProperty.call(HL_RATES.a2pMonthly,raw.a2p)?raw.a2p:'none';
 const ai=Object.prototype.hasOwnProperty.call(HL_RATES.aiMonthly,raw.ai)?raw.ai:'none';
 const dedicatedIp=Boolean(raw.dedicatedIp);
 const whatsapp=Math.min(30,Math.max(0,Math.round(Number(raw.whatsapp)||0)));
 const hipaa=Boolean(raw.hipaa);

 let tier=HL_TIERS.starter;
 let thresholdNote='Fits Starter (up to 3 sub-accounts).';
 if(saasMode){
  tier=HL_TIERS.pro;
  thresholdNote='SaaS Mode automated rebilling with markup requires Agency Pro ($497/mo or $4,970/yr).';
 }else if(subAccounts>3||dedicatedIp){
  tier=HL_TIERS.unlimited;
  thresholdNote=subAccounts>3
   ?'More than 3 sub-accounts requires Unlimited ($297/mo or $2,970/yr). Usage and A2P fees can be rebilled at cost.'
   :'Dedicated IP ($59/mo) requires Unlimited ($297/mo) or Agency Pro ($497/mo).';
 }else if(subAccounts===3){
  thresholdNote='At Starter’s 3-sub-account ceiling. Adding a 4th sub-account jumps your base plan by +$200/mo to Unlimited.';
 }

 const baseMonthly=billing==='annual'?(tier.annual/12):tier.monthly;
 const baseAnnual=billing==='annual'?tier.annual:(tier.monthly*12);
 const numbersCost=numbers*HL_RATES.numberMonthly;
 const smsCost=sms*HL_RATES.smsSegment;
 const voiceCost=voice*HL_RATES.voiceMinute;
 const emailCost=(emails/1000)*HL_RATES.emailPerThousand;
 const usageMonthly=numbersCost+smsCost+voiceCost+emailCost;

 const a2pCampaigns=a2p==='none'?0:subAccounts;
 const a2pMonthly=a2pCampaigns*HL_RATES.a2pMonthly[a2p];
 const a2pOneTime=a2pCampaigns*HL_RATES.a2pSetup[a2p];
 const aiMonthly=HL_RATES.aiMonthly[ai];
 const ipMonthly=(dedicatedIp&&tier.key!=='starter')?HL_RATES.dedicatedIp:0;
 const waMonthly=whatsapp*HL_RATES.whatsapp;
 const hipaaMonthly=hipaa?HL_RATES.hipaa:0;
 const addonsMonthly=a2pMonthly+aiMonthly+ipMonthly+waMonthly+hipaaMonthly;

 const monthlyTotal=baseMonthly+usageMonthly+addonsMonthly;
 const annualTotal=baseAnnual+(usageMonthly+addonsMonthly)*12;
 return {
  inputs:{subAccounts,billing,saasMode,numbers,sms,voice,emails,a2p,ai,dedicatedIp,whatsapp,hipaa},
  tier,thresholdNote,baseMonthly,baseAnnual,
  numbersCost,smsCost,voiceCost,emailCost,usageMonthly,
  a2pCampaigns,a2pMonthly,a2pOneTime,aiMonthly,ipMonthly,waMonthly,hipaaMonthly,addonsMonthly,
  monthlyTotal,annualTotal,yearOneTotal:annualTotal+a2pOneTime
 };
}

function parseHlScenario(search,hash){
 const raw=(search&&search.includes('sub='))?search:(hash&&hash.includes('sub=')?hash.replace(/^#[^?]*\??/,''):'');
 if(!raw) return null;
 const p=new URLSearchParams(raw.startsWith('?')?raw.slice(1):raw);
 const intCheck=(k,min,max)=>{
  const v=p.get(k);
  if(v===null||!/^\d{1,6}$/.test(v.trim())) return null;
  const n=Number(v.trim());
  return (n>=min&&n<=max)?n:null;
 };
 const subAccounts=intCheck('sub',1,50);
 const numbers=intCheck('num',0,50);
 const sms=intCheck('sms',0,200000);
 const voice=intCheck('min',0,20000);
 const emails=intCheck('em',0,500000);
 const whatsapp=p.get('wa')===null?0:intCheck('wa',0,30);
 if([subAccounts,numbers,sms,voice,emails,whatsapp].some(x=>x===null)) return null;
 const billing=p.get('bill')||'monthly';
 const a2p=p.get('a2p')||'none';
 const ai=p.get('ai')||'none';
 if(!['monthly','annual'].includes(billing)) return null;
 if(!Object.prototype.hasOwnProperty.call(HL_RATES.a2pMonthly,a2p)) return null;
 if(!Object.prototype.hasOwnProperty.call(HL_RATES.aiMonthly,ai)) return null;
 return {
  subAccounts,billing,saasMode:p.get('saas')==='1',
  numbers,sms,voice,emails,a2p,ai,
  dedicatedIp:p.get('ip')==='1',whatsapp,hipaa:p.get('hipaa')==='1'
 };
}

function buildHlScenarioUrl(href,c){
 const base=String(href||'').split('#')[0].split('?')[0];
 const q=new URLSearchParams({
  sub:c.subAccounts,bill:c.billing,saas:c.saasMode?1:0,
  num:c.numbers,sms:c.sms,min:c.voice,em:c.emails,
  a2p:c.a2p,ai:c.ai,ip:c.dedicatedIp?1:0,wa:c.whatsapp,hipaa:c.hipaa?1:0
 });
 return `${base}?${q.toString()}#hl-calc`;
}

if(document.getElementById('hl-calc')){
 const el=id=>document.getElementById(id);
 const usd=n=>'$'+n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
 const usd0=n=>'$'+Math.round(n).toLocaleString('en-US');
 const readInputs=()=>({
  subAccounts:el('hlSub').value,
  billing:el('hlBill').value,
  saasMode:el('hlSaas').checked,
  numbers:el('hlNum').value,
  sms:el('hlSms').value,
  voice:el('hlVoice').value,
  emails:el('hlEmail').value,
  a2p:el('hlA2p').value,
  ai:el('hlAi').value,
  dedicatedIp:el('hlIp').checked,
  whatsapp:el('hlWa').value,
  hipaa:el('hlHipaa').checked
 });
 const writeInputs=(c,presetKey='')=>{
  el('hlSub').value=String(c.subAccounts);
  el('hlBill').value=c.billing;
  el('hlSaas').checked=Boolean(c.saasMode);
  el('hlNum').value=String(c.numbers);
  el('hlSms').value=String(c.sms);
  el('hlVoice').value=String(c.voice);
  el('hlEmail').value=String(c.emails);
  el('hlA2p').value=c.a2p;
  el('hlAi').value=c.ai;
  el('hlIp').checked=Boolean(c.dedicatedIp);
  el('hlWa').value=String(c.whatsapp);
  el('hlHipaa').checked=Boolean(c.hipaa);
  document.querySelectorAll('[data-hl-preset]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.hlPreset===presetKey)));
 };
 const renderHl=(syncUrl=false)=>{
  const res=computeHighLevelCost(readInputs());
  const i=res.inputs;
  el('hlSubValue').textContent=i.subAccounts;
  el('hlNumValue').textContent=i.numbers;
  el('hlSmsValue').textContent=i.sms.toLocaleString('en-US');
  el('hlVoiceValue').textContent=i.voice.toLocaleString('en-US');
  el('hlEmailValue').textContent=i.emails.toLocaleString('en-US');
  el('hlWaValue').textContent=i.whatsapp;

  el('hlMonthlyTotal').textContent=usd(res.monthlyTotal)+'/mo';
  el('hlAnnualTotal').textContent=usd0(res.annualTotal)+'/yr';
  el('hlTierName').textContent=res.tier.name+(i.billing==='annual'?' · Annual':' · Monthly');
  el('hlBaseValue').textContent=usd(res.baseMonthly)+'/mo';
  el('hlUsageValue').textContent=usd(res.usageMonthly)+'/mo';
  el('hlAddonsValue').textContent=usd(res.addonsMonthly)+'/mo';
  el('hlSetupNote').textContent=res.a2pOneTime>0?`Estimated one-time A2P 10DLC registration (~${usd(res.a2pOneTime)} for ${res.a2pCampaigns} campaign${res.a2pCampaigns===1?'':'s'}) billed separately at setup.`:'No one-time A2P registration fee included.';
  el('hlThresholdNote').textContent=res.thresholdNote;
  el('hlBreakdown').textContent=`Breakdown: Base ${usd(res.baseMonthly)} + Numbers ${usd(res.numbersCost)} + SMS ${usd(res.smsCost)} + Voice ${usd(res.voiceCost)} + Email ${usd(res.emailCost)} + Compliance/Add-ons ${usd(res.addonsMonthly)}.`;
  if(syncUrl&&typeof history!=='undefined'&&typeof location!=='undefined'){
   try{history.replaceState(null,'',buildHlScenarioUrl(location.href,i));}catch{}
  }
 };

 const restored=typeof location!=='undefined'?parseHlScenario(location.search,location.hash):null;
 writeInputs(restored||HL_PRESETS['small-agency'],restored?'':'small-agency');
 renderHl(false);

 ['hlSub','hlBill','hlSaas','hlNum','hlSms','hlVoice','hlEmail','hlA2p','hlAi','hlIp','hlWa','hlHipaa'].forEach(id=>{
  el(id).addEventListener('input',()=>{
   document.querySelectorAll('[data-hl-preset]').forEach(b=>b.setAttribute('aria-pressed','false'));
   renderHl(true);
  });
  el(id).addEventListener('change',()=>{
   document.querySelectorAll('[data-hl-preset]').forEach(b=>b.setAttribute('aria-pressed','false'));
   renderHl(true);
  });
 });
 document.querySelectorAll('[data-hl-preset]').forEach(btn=>{
  btn.onclick=()=>{
   const p=HL_PRESETS[btn.dataset.hlPreset];
   if(!p)return;
   writeInputs(p,btn.dataset.hlPreset);
   renderHl(true);
  };
 });
 if(el('hlCopyScenario')){
  el('hlCopyScenario').onclick=async()=>{
   const url=buildHlScenarioUrl(location.href,computeHighLevelCost(readInputs()).inputs);
   try{await navigator.clipboard.writeText(url);el('hlScenarioStatus').textContent='HighLevel scenario link copied.';}
   catch{el('hlScenarioStatus').textContent='Share link ready: '+url;}
  };
 }
 if(el('hlPrintScenario')){
  el('hlPrintScenario').onclick=()=>{if(typeof window!=='undefined'&&window.print)window.print();};
 }
}
