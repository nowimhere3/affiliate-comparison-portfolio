if(document.getElementById("compare")){
const $=id=>document.getElementById(id), fields=Array.from(document.querySelectorAll('#compare input')), fmt=c=>new Intl.NumberFormat('en-CA',{style:'currency',currency:$('currency').value,currencyDisplay:'code',maximumFractionDigits:2,minimumFractionDigits:0}).format(c/100);
function recalc(){
const data=fields.map((f,i)=>{const s=f.value.trim();const v=Number(s);const valid=/^\d{1,7}(\.\d{1,2})?$/.test(s)&&(i>1||v>0)&&(i!==2&&i!==3||v<=100);f.setAttribute("aria-invalid",valid?"false":"true");return valid?Math.round(v*100):NaN});
const [a,b]=[0,1].map(i=>data[i]+Math.round(data[i]*data[i+2]/10000)+data[i+4]+data[i+6]);
const good=Number.isFinite(a+b);
$('a').textContent=good?fmt(a):'—';$('b').textContent=good?fmt(b):'—';
$('barA').style.width=good?(100*a/Math.max(a,b))+'%':'0%';$('barB').style.width=good?(100*b/Math.max(a,b))+'%':'0%';
$('verdict').textContent=good?(a===b?'The totals match.':'Quote '+(a<b?'A':'B')+' is '+fmt(Math.abs(a-b))+' lower.'):'Check the highlighted fields.';
$('note').textContent=!good?'Use a positive base price and enter 0 for included extras. Use digits with up to two decimals, no commas. Fee: 0–100%. Amounts: under 10 million.':(a===b?'Check the change and cancellation terms before deciding.':((a-b)*(data[0]-data[1])<0?'The lower headline price becomes the higher total once these extras are included. ':'')+'An extra '+fmt(Math.abs(a-b))+' on the lower quote would erase its advantage.');
}
fields.forEach(f=>f.addEventListener('input',()=>{$('mode').textContent='Edited amounts';recalc()}));
$('currency').onchange=recalc;
$('sample').onclick=()=>{fields.forEach(f=>f.value=f.defaultValue);$('currency').value="CAD";$('mode').textContent='Illustration only';recalc()};
$('clear').onclick=()=>{fields.forEach((f,i)=>f.value=i<2?'':'0');$('mode').textContent='Enter your quotes';recalc();fields[0].focus()};
$('print').onclick=()=>window.print();
$('copy').onclick=async()=>{const msg=Array.from(document.querySelectorAll('#asks li')).map((li,i)=>(i+1)+'. '+li.innerText).join('\n');try{await navigator.clipboard.writeText(msg);$('copyStatus').textContent='Questions copied.'}catch{const r=document.createRange();r.selectNodeContents($('asks'));const s=window.getSelection();s.removeAllRanges();s.addRange(r);$('copyStatus').textContent='Questions selected. Choose Copy on your device.'}};
recalc();

}
