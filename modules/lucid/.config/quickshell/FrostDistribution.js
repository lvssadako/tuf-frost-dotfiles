.pragma library
// Allocate the persistent (visible) prefix before the remaining shortcuts.
// Avoid a tie when the primary can have more without starving an output.
function distribute(keys, primary, total, shown) {
    let order = keys.filter((k,i,a) => k && a.indexOf(k) === i)
    const pos = order.indexOf(primary)
    if (pos > 0) order.unshift(order.splice(pos,1)[0])
    const plan = {}
    const n = order.length
    if (!n || total < 1) return plan
    function counts(size) {
        const result = order.map(() => 0)
        if (n === 1) {result[0]=size;return result}
        if (size <= n) {
            for(let i=0;i<size;i++) result[i]=1
            return result
        }
        result[0] = Math.min(size-n+1, Math.max(1,Math.round(size*0.60)))
        const rest=size-result[0]
        for(let i=1;i<n;i++) result[i]=Math.floor(rest/(n-1))+(i<=rest%(n-1)?1:0)
        return result
    }
    const limits=counts(total)
    const visible=counts(Math.max(1, Math.min(total, shown)))
    let id=1
    for(let i=0;i<n;i++) {
        const take=Math.min(limits[i],visible[i])
        for(let j=0;j<take;j++) plan[id++]=order[i]
        limits[i]-=take
    }
    for(let i=0;i<n;i++) for(let j=0;j<limits[i];j++) plan[id++]=order[i]
    return plan
}
