// Served only after local owner authentication. Never include credentials here.
export const profile=globalThis.RESEAU_PROFILE||{timezone:'UTC',people:[],services:[],hosts:[],router:{ips:[]}};
export const inventory=profile.inventory||{version:1,hardware:{},declared:{}};
export const automationInventory=profile.automationInventory||{devices:[],sources:[]};
export const peerLabels=profile.peerLabels||{},wifiLabels=profile.wifiLabels||{},plexLabels=profile.plexLabels||{},knownRelays=profile.relays||[];
