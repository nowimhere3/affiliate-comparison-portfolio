const CURRENCIES=['CAD','USD','EUR','GBP'];
const isValidQuoteField=(s,i)=>{
 const t=String(s||'').trim();
 const v=Number(t);
 return /^\d{1,7}(\.\d{1,2})?$/.test(t)&&(i>1||v>0)&&(i!==2&&i!==3||v<=100);
};
function parseWorksheetScenario(search,hash){
 const raw=(search&&search.includes('a='))?search:(hash&&hash.includes('a=')?hash.replace(/^#[^?]*\??/,''):'');
 if(!raw) return null;
 const p=new URLSearchParams(raw.startsWith('?')?raw.slice(1):raw);
 const cur=(p.get('cur')||'CAD').toUpperCase();
 if(!CURRENCIES.includes(cur)) return null;
 const a=(p.get('a')||'').split(','), b=(p.get('b')||'').split(',');
 if(a.length!==4||b.length!==4) return null;
 const vals=[a[0],b[0],a[1],b[1],a[2],b[2],a[3],b[3]].map(v=>v.trim());
 if(!vals.every((v,i)=>isValidQuoteField(v,i))) return null;
 return {cur,vals};
}
function buildWorksheetUrl(href,cur,vals){
 const base=String(href||'').split('#')[0].split('?')[0];
 const a=[vals[0],vals[2],vals[4],vals[6]].join(',');
 const b=[vals[1],vals[3],vals[5],vals[7]].join(',');
 return `${base}?cur=${encodeURIComponent(cur)}&a=${a}&b=${b}#compare`;
}
if(document.getElementById("compare")){
const $=id=>document.getElementById(id), fields=Array.from(document.querySelectorAll('#compare input')), fmt=c=>new Intl.NumberFormat('en-CA',{style:'currency',currency:$('currency').value,currencyDisplay:'code',maximumFractionDigits:2,minimumFractionDigits:0}).format(c/100);
function recalc(){
const data=fields.map((f,i)=>{const s=f.value.trim();const valid=isValidQuoteField(s,i);f.setAttribute("aria-invalid",valid?"false":"true");return valid?Math.round(Number(s)*100):NaN});
const [a,b]=[0,1].map(i=>data[i]+Math.round(data[i]*data[i+2]/10000)+data[i+4]+data[i+6]);
const good=Number.isFinite(a+b);
$('a').textContent=good?fmt(a):'—';$('b').textContent=good?fmt(b):'—';
$('barA').style.width=good?(100*a/Math.max(a,b))+'%':'0%';$('barB').style.width=good?(100*b/Math.max(a,b))+'%':'0%';
$('verdict').textContent=good?(a===b?'The totals match.':'Quote '+(a<b?'A':'B')+' is '+fmt(Math.abs(a-b))+' lower.'):'Check the highlighted fields.';
$('note').textContent=!good?'Use a positive base price and enter 0 for included extras. Use digits with up to two decimals, no commas. Fee: 0–100%. Amounts: under 10 million.':(a===b?'Check the change and cancellation terms before deciding.':((a-b)*(data[0]-data[1])<0?'The lower headline price becomes the higher total once these extras are included. ':'')+'An extra '+fmt(Math.abs(a-b))+' on the lower quote would erase its advantage.');
}
const restored=typeof location!=='undefined'?parseWorksheetScenario(location.search,location.hash):null;
if(restored&&fields.length===8&&$('currency')){$('currency').value=restored.cur;fields.forEach((f,i)=>f.value=restored.vals[i]);if($('mode'))$('mode').textContent='Shared comparison';}
fields.forEach(f=>f.addEventListener('input',()=>{$('mode').textContent='Edited amounts';recalc()}));
$('currency').onchange=recalc;
$('sample').onclick=()=>{fields.forEach(f=>f.value=f.defaultValue);$('currency').value="CAD";$('mode').textContent='Illustration only';recalc()};
$('clear').onclick=()=>{fields.forEach((f,i)=>f.value=i<2?'':'0');$('mode').textContent='Enter your quotes';recalc();fields[0].focus()};
if($('copyScenario')){$('copyScenario').onclick=async()=>{const vals=fields.map(f=>f.value.trim());if(!vals.every((v,i)=>isValidQuoteField(v,i))){if($('scenarioStatus'))$('scenarioStatus').textContent='Fix highlighted fields before copying a link.';return;}const shareUrl=buildWorksheetUrl(location.href,$('currency').value,vals);try{await navigator.clipboard.writeText(shareUrl);if($('scenarioStatus'))$('scenarioStatus').textContent='Comparison link copied.';}catch{if($('scenarioStatus'))$('scenarioStatus').textContent='Share link ready: '+shareUrl;}};}
if($('print')){$('print').onclick=()=>window.print();}
if($('copy')){$('copy').onclick=async()=>{const msg=Array.from(document.querySelectorAll('#asks li')).map((li,i)=>(i+1)+'. '+li.innerText).join('\n');try{await navigator.clipboard.writeText(msg);$('copyStatus').textContent='Questions copied.'}catch{const r=document.createRange();r.selectNodeContents($('asks'));const s=window.getSelection();s.removeAllRanges();s.addRange(r);$('copyStatus').textContent='Questions selected. Choose Copy on your device.'}};}
recalc();

}
