const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('reseauDesktop',Object.freeze({renew:()=>ipcRenderer.invoke('local-renew')}));
