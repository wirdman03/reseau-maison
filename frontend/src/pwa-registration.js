function register(){
 if(!window.reseauDesktop&&'serviceWorker' in navigator&&window.isSecureContext){
  navigator.serviceWorker.register('/sw.js',{scope:'/',updateViaCache:'none'}).catch(()=>{});
 }
}
if(document.readyState==='complete')register();else window.addEventListener('load',register,{once:true});
