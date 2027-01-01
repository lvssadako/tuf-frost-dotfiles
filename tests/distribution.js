const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict")
const box={}
vm.runInNewContext(fs.readFileSync(__dirname+"/../modules/lucid/.config/quickshell/FrostDistribution.js","utf8").split("\n").slice(1).join("\n"),box)
for(let n=1;n<=10;n++) {
 const keys=Array.from({length:n},(_,i)=>"DP-"+i)
 for(const main of keys) for(let visible=1;visible<=10;visible++){
  const plan=box.distribute(keys,main,10,visible)
  assert.equal(Object.keys(plan).length,10)
  assert.equal(plan[1],main)
  for(const bound of [visible,10]){
   const count=k=>Object.values(plan).slice(0,bound).filter(v=>v===k).length
   for(const k of keys) {
    assert.ok(count(main)>=count(k))
    if(bound>=n)assert.ok(count(k)>0)
   }
  }
 }
}
assert.deepEqual(Object.values(box.distribute(["eDP","HDMI"],"HDMI",10,6)),["HDMI","HDMI","HDMI","HDMI","eDP","eDP","HDMI","HDMI","eDP","eDP"])
console.log("PASS 550 workspace combinations")
