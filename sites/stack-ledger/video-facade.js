/* Click-to-load YouTube cards. Without JavaScript the card keeps its plain "Watch on YouTube" link.
   Nothing is requested from YouTube until the reader presses the button. */
(function(){
 var cards=document.querySelectorAll('.video-card[data-yt-id]');
 Array.prototype.forEach.call(cards,function(card){
  var id=card.getAttribute('data-yt-id');
  if(!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
  var btn=card.querySelector('.video-load');
  var slot=card.querySelector('.video-slot');
  if(!btn||!slot) return;
  btn.hidden=false;
  btn.addEventListener('click',function(){
   var f=document.createElement('iframe');
   f.src='https://www.youtube-nocookie.com/embed/'+id+'?rel=0';
   f.title=(card.querySelector('figcaption strong')||{}).textContent||'YouTube video';
   f.loading='lazy';
   f.allow='encrypted-media; picture-in-picture; fullscreen';
   f.setAttribute('allowfullscreen','');
   f.referrerPolicy='strict-origin-when-cross-origin';
   slot.appendChild(f);
   btn.hidden=true;
   f.focus();
  });
 });
})();
