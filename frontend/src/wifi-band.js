// A frequency comes from the modem's observation, never from an IP address
// or the device owner's identity. Keep a stable order for dual-band rows.
export function wifiBands(row){
 const values=Array.isArray(row?.bands)?row.bands:[];
 return ['2,4 GHz','5 GHz','6 GHz'].filter(b=>values.some(v=>String(v).replace(/\s/g,'').replace(',','.').toLowerCase()===b.replace(/\s/g,'').replace(',','.').toLowerCase()));
}
export function wifiLabel(row){
 const bands=wifiBands(row);
 return bands.length?'Wi-Fi '+bands.join(' / '):'Wi-Fi · bande non confirmée';
}

export const isWifiGroup=id=>['wifi','wifi24','wifi5'].includes(id);
export function wifiGroup(row){
 const bands=wifiBands(row);
 return bands.length===1?{'2,4 GHz':'wifi24','5 GHz':'wifi5'}[bands[0]]||'wifi':'wifi';
}
