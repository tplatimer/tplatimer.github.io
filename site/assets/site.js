
(function(){
var calm=matchMedia('(prefers-reduced-motion: reduce)').matches,s=document.getElementById('swarm'),b=document.getElementById('shuffle');
function set(m){s.classList.toggle('messy',m);b.setAttribute('aria-pressed',m);b.textContent=m?'Sort it out':'Scramble the data'}
if(s){if(!calm){s.classList.add('messy');set(true);setTimeout(function(){set(false)},900)}b.addEventListener('click',function(){set(!s.classList.contains('messy'))})}
document.querySelectorAll('[data-metric]').forEach(function(t){t.addEventListener('click',function(){var f=t.closest('figure');f.querySelectorAll('[data-metric]').forEach(function(o){o.setAttribute('aria-pressed',o===t)});f.querySelectorAll('[data-panel]').forEach(function(p){p.hidden=p.dataset.panel!==t.dataset.metric})})});
var r=document.getElementById('cost');
if(r){r.addEventListener('input',function(){var d=r.closest('.sens').dataset,c=+r.value,v=+d.base-c*+d.rate;
document.getElementById('cost-out').textContent=(c>0?'+$':c<0?'−$':'$')+Math.abs(c);
var w=v>+d.std&&v>+d.deep?'ahead of Standard and Deep discount':v>+d.deep?'behind Standard, ahead of Deep discount':'behind both other offers';
document.getElementById('sens-result').innerHTML='Meal credit: <b>$'+v.toFixed(2)+'</b> per visitor, '+w+'. Standard is $'+(+d.std).toFixed(2)+'; Deep discount is $'+(+d.deep).toFixed(2)+'.'});r.dispatchEvent(new Event('input'))}
var tip=document.getElementById('tip');
function show(e){var t=e.target.closest&&e.target.closest('[data-tip]');if(!t){tip.hidden=true;return}tip.textContent=t.dataset.tip;tip.hidden=false;var q=t.getBoundingClientRect(),x=e.clientX||q.left+q.width/2,y=e.clientY||q.top;tip.style.left=Math.max(8,Math.min(x+12,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=Math.max(8,y-tip.offsetHeight-10)+'px'}
document.addEventListener('pointermove',show);document.addEventListener('focusin',show);addEventListener('scroll',function(){tip.hidden=true})
})();
