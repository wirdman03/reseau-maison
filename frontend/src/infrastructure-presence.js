export function freshInfrastructureSource(feed,source,now=Date.now()){return feed?.status==='ok'&&now-Date.parse(feed.checkedAt)<45000;}
export function withInfrastructurePresence(model){return model;}
