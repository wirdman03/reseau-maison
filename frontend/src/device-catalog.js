import {entries} from './generic-network.js';
export const normaliseDevice=s=>String(s??'').normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase();
export const deviceGroups=[['wifi','Wi-Fi'],['ethernet','Ethernet'],['domotique','Domotique'],['network','Réseaux et routeurs'],['servers','Serveurs'],['access','VPN, tunnels et relais'],['remote','Appareils distants'],['services','Services'],['unknown','À identifier']].map(([id,label])=>({id,label,description:'Classement fondé sur le rôle et les informations fournies, indépendamment du fournisseur.'}));
export const buildDeviceCatalog=data=>entries(data);
