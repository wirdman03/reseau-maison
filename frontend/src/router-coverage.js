export function compactInfrastructureAddresses(ips=[]){
 const first=ips.find(ip=>!ip.includes(':'))||ips[0];
 return first?first+(ips.length>1?' · +'+(ips.length-1)+' adresse'+(ips.length>2?'s':''):''):'IP non fournie';
}
