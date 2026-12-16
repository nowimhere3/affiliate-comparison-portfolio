const fs=require('fs'),assert=require('assert/strict'),vm=require('vm');const ctx={document:{getElementById:()=>null,querySelectorAll:()=>[]}};vm.runInNewContext(fs.readFileSync('lab.js','utf8'),ctx);
for(const c of [1,3,10,30]) for(const d of [1,3,4,10,11,25,26,40]) for(const s of [1,15,16,40,41,100,101,120]){
 const [a,b]=vm.runInContext('model',ctx)(c,d,s);const target=(d>25||s>100)?null:(d>10||s>40)?279:(d>3||s>15)?139:44;
 assert.equal(a,target);assert.equal(b,c*20);
}console.log('256 tier boundary cases passed');
