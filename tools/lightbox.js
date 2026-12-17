(function(){
  var figs=document.querySelectorAll('figure[data-full]'); if(!figs.length) return;
  var ov=document.createElement('div');
  ov.setAttribute('role','dialog'); ov.setAttribute('aria-modal','true');
  ov.style.cssText='position:fixed;inset:0;z-index:200;background:rgba(10,8,7,.94);display:none;align-items:center;justify-content:center;padding:4vh 4vw;cursor:zoom-out';
  var im=document.createElement('img'); im.alt='';
  im.style.cssText='max-width:100%;max-height:100%;object-fit:contain;box-shadow:0 30px 80px rgba(0,0,0,.6)';
  var x=document.createElement('button'); x.type='button'; x.textContent='×';
  x.setAttribute('aria-label', document.documentElement.lang==='en'?'Close':'Fermer');
  x.style.cssText='position:absolute;top:18px;right:24px;background:none;border:0;color:#f4f2ee;font-size:40px;line-height:1;cursor:pointer';
  ov.appendChild(im); ov.appendChild(x); document.body.appendChild(ov);
  var last=null;
  function open(f){ last=f; im.src=f.getAttribute('data-full'); var i=f.querySelector('img'); im.alt=i?i.alt:''; ov.style.display='flex'; document.body.style.overflow='hidden'; x.focus(); }
  function close(){ ov.style.display='none'; im.removeAttribute('src'); document.body.style.overflow=''; if(last) last.focus(); }
  figs.forEach(function(f){ f.style.cursor='zoom-in';
    f.addEventListener('click',function(){open(f)});
    f.addEventListener('keydown',function(e){ if(e.key==='Enter'||e.key===' '){e.preventDefault();open(f);} });
  });
  ov.addEventListener('click',close);
  document.addEventListener('keydown',function(e){ if(e.key==='Escape'&&ov.style.display==='flex') close(); });
})();
