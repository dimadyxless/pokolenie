// Production analytics only; previews and local development must not send visits.
(function () {
  if (location.hostname !== 'pro-pokolenie.com') return;
  (function(m,e,t,r,i,k,a){
    m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
    m[i].l=1*new Date();
    for(var j=0;j<document.scripts.length;j++){if(document.scripts[j].src===r)return;}
    k=e.createElement(t);a=e.getElementsByTagName(t)[0];k.async=1;k.src=r;a.parentNode.insertBefore(k,a);
  })(window,document,'script','https://mc.yandex.ru/metrika/tag.js?id=114810770','ym');
  ym(114810770,'init',{clickmap:true,accurateTrackBounce:true,trackLinks:true,webvisor:false});
})();
