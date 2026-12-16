'use strict';
const vm=require('node:vm'),assert=require('node:assert/strict'), fs=require('node:fs');
const fields=Array.from({length:8},()=>({value:'0', defaultValue:'0', addEventListener(){},setAttribute(){},focus(){}}));
const mk=()=>({textContent:'', style:{}, value:'CAD'});
const els=new Proxy({}, {get:(o,k)=>o[k]??(o[k]=mk())});
fields[0].value=fields[1].value='10';
const document={getElementById:id=>els[id],querySelectorAll:()=>fields};
const ctx={document};
vm.runInNewContext(fs.readFileSync(__dirname+'/compare.js','utf8'),ctx);
function tryQuote(v,expect){
  fields.forEach((f,i)=>f.value=v[i]);
  ctx.recalc();
  assert.match(els.verdict.textContent,expect);
}
tryQuote(['9000','9500','0','0','0','0','300','0'],/Quote A.*200.*lower/);
tryQuote(['9000','9500','0','0','0','0','500','0'],/totals match/);
tryQuote(['9000','9500','0','0','0','0','600','0'],/Quote B.*100.*lower/);
tryQuote(['9000','9500','13','0','0','0','0','0'],/Quote B.*670.*lower/);
tryQuote(['9000','9500','250','0','0','0','0','0'],/highlighted/);
tryQuote(['','9500','0','0','0','0','0','0'],/highlighted/);
els.currency.value='USD';tryQuote(['9000','9500','0','0','0','0','0','0'],/USD.*500/);
console.log('Seven quote scenarios passed: cheaper A/B, tie, percentages, invalid input, currency label.');
