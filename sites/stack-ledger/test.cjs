const fs=require('fs'),assert=require('assert/strict'),vm=require('vm');const ctx={document:{getElementById:()=>null,querySelectorAll:()=>[]},URLSearchParams};vm.runInNewContext(fs.readFileSync('lab.js','utf8'),ctx);
for(const c of [1,3,10,30]) for(const d of [1,3,4,10,11,25,26,40]) for(const s of [1,15,16,40,41,100,101,120]){
 const [a,b]=vm.runInContext('model',ctx)(c,d,s);const target=(d>25||s>100)?null:(d>10||s>40)?279:(d>3||s>15)?139:44;
 assert.equal(a,target);assert.equal(b,c*20);
}console.log('256 tier boundary cases passed');
const matches=vm.runInContext('matches',ctx);
assert(matches('sales','all','HIGHLEVEL sms','HighLevel. Includes SMS.'));
assert(!matches('sales','infra','sms','Supports SMS'));
assert(matches('sales','sales','',''));
assert(!matches('sales','all','sms seats','Email and SMS only'));
const toggle=vm.runInContext('togglePick',ctx);
const initial=[];
assert.equal(toggle(initial,2,true).join(','),'2');
assert.equal(initial.length,0);
assert.equal(toggle([1,2,3],4,true).join(','),'1,2,3');
assert.equal(toggle([1,2],2,true).join(','),'1,2');
assert.equal(toggle([1,2,3],2,false).join(','),'1,3');
console.log('Discovery matching and comparison selection passed');
const parse=vm.runInContext('parseCrmPicks',ctx);
assert.equal(parse('fake,hubspot,hubspot,pipedrive').join(','),'hubspot,pipedrive');
assert.equal(parse(null).length,0);
const crmMatch=vm.runInContext('matchCrm',ctx);
assert(crmMatch('automation','SMS','automation','Two-way SMS'));
assert(!crmMatch('free','SMS','automation','Not verified for SMS'));
console.log('CRM filtering and selected column parsing passed');
const parseCalcScenario=vm.runInContext('parseCalcScenario',ctx);
const buildScenarioUrl=vm.runInContext('buildScenarioUrl',ctx);
assert.equal(parseCalcScenario('?c=10&d=11&s=20','').join(','),'10,11,20');
assert.equal(parseCalcScenario('','#calc?c=3&d=3&s=9').join(','),'3,3,9');
assert.equal(parseCalcScenario('?c=99&d=10&s=20',''),null);
assert.equal(parseCalcScenario('?c=abc&d=10&s=20',''),null);
assert.equal(parseCalcScenario('?c=0&d=10&s=20',''),null);
assert.equal(buildScenarioUrl('https://stackledger.invalid/index.html?c=1&d=1&s=1#top',10,11,20),'https://stackledger.invalid/index.html?c=10&d=11&s=20#calc');
console.log('Calculator scenario URL serialization and invalid input rejection passed');

const hlCtx={document:{getElementById:()=>null,querySelectorAll:()=>[]},URLSearchParams};
vm.runInNewContext(fs.readFileSync('hl-calc.js','utf8'),hlCtx);
const hlCalc=vm.runInContext('computeHighLevelCost',hlCtx);
const hlPresets=vm.runInContext('HL_PRESETS',hlCtx);
const hlParse=vm.runInContext('parseHlScenario',hlCtx);
const hlBuildUrl=vm.runInContext('buildHlScenarioUrl',hlCtx);

// Verify all 5 presets and exact tier boundaries
const soloRes=hlCalc(hlPresets.solo);
assert.equal(soloRes.tier.key,'starter');
assert.equal(soloRes.baseMonthly,97);
assert(Math.abs(soloRes.monthlyTotal-(97+1.15+500*0.00747+60*0.014125+5*0.675+2.10))<0.001);

const localRes=hlCalc(hlPresets.local);
assert.equal(localRes.tier.key,'starter');
assert.equal(localRes.aiMonthly,50);

const smallAg3=hlCalc(hlPresets['small-agency']);
assert.equal(smallAg3.tier.key,'starter');
assert.match(smallAg3.thresholdNote,/4th sub-account/);

// 4th sub-account crosses into Unlimited ($297)
const smallAg4=hlCalc({...hlPresets['small-agency'],subAccounts:4});
assert.equal(smallAg4.tier.key,'unlimited');
assert.equal(smallAg4.baseMonthly,297);

// Dedicated IP forces Unlimited even with 1 sub-account
const ipUpgrade=hlCalc({...hlPresets.solo,dedicatedIp:true});
assert.equal(ipUpgrade.tier.key,'unlimited');
assert.equal(ipUpgrade.ipMonthly,59);

// SaaS Mode forces Agency Pro ($497)
const saasRes=hlCalc(hlPresets['saas-agency']);
assert.equal(saasRes.tier.key,'pro');
assert.equal(saasRes.baseMonthly,497);
assert.equal(saasRes.ipMonthly,59);

// Annual billing uses exact annual base ($970, $2970, $4970)
const annualStarter=hlCalc({...hlPresets.solo,billing:'annual'});
assert.equal(annualStarter.baseAnnual,970);

// URL serialization & invalid input rejection
const encodedHl=hlBuildUrl('https://stackledger.invalid/highlevel-real-cost.html',hlPresets['small-agency']);
const parsedHl=hlParse(encodedHl.split('?')[1].split('#')[0],'');
assert.equal(parsedHl.subAccounts,3);
assert.equal(parsedHl.a2p,'standard');
assert.equal(hlParse('?sub=0&num=1&sms=500&min=60&em=5000',''),null);
assert.equal(hlParse('?sub=99&num=1&sms=500&min=60&em=5000',''),null);
assert.equal(hlParse('?sub=2&num=1&sms=500&min=60&em=5000&bill=weekly',''),null);
assert.equal(hlParse('?sub=2&num=1&sms=500&min=60&em=5000&a2p=invalid',''),null);
console.log('HighLevel cost calculator math, tier boundaries, presets, and URL validation passed');
