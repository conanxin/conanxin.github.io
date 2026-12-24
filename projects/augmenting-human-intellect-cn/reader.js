/* 《增强人类智力》中文阅读页：目录、检索、原文对照与互动图。无外部依赖。 */
(function(){
'use strict';
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var root=$('.ahi'); if(!root) return;
var store={get:function(k){try{return localStorage.getItem('ahi-'+k)}catch(e){return null}},set:function(k,v){try{localStorage.setItem('ahi-'+k,v)}catch(e){}}};
var EN=window.AHI_EN||{}, TERMS=window.AHI_TERMS||{};
var svgNS='http://www.w3.org/2000/svg';
function el(n,a,p){var e=document.createElementNS(svgNS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}

/* ---- 原文对照 ---- */
var allOpen=false;
function original(g,open){
  var b=$('.ahi-id',g),box=$('.ahi-en',g);
  if(!b||!EN[g.dataset.id])return;
  if(open&&!box){box=document.createElement('div');box.className='ahi-en';box.lang='en';
    EN[g.dataset.id].forEach(function(t){var p=document.createElement('p');p.textContent=t;box.appendChild(p)});g.appendChild(box)}
  if(box)box.hidden=!open;
  b.setAttribute('aria-expanded',open?'true':'false');
}
$$('.ahi-id').forEach(function(b){b.addEventListener('click',function(){
  var g=b.parentNode,shut=g.classList.contains('layered')&&!g.classList.contains('open');openGist(g,true);original(g,shut||b.getAttribute('aria-expanded')!=='true');
  try{history.replaceState(null,'','#'+g.id)}catch(e){}
})});
function anchorTop(){var gs=groups;for(var i=0;i<gs.length;i++){var r=gs[i].getBoundingClientRect();if(r.bottom>90)return {g:gs[i],y:r.top}}return null}
var groups=$$('.ahi-g');
$('#ahi-orig').addEventListener('click',function(){
  var a=anchorTop();allOpen=!allOpen;this.setAttribute('aria-pressed',allOpen);
  groups.forEach(function(g){original(g,allOpen)});
  if(a&&window.scrollY>300)window.scrollBy(0,a.g.getBoundingClientRect().top-a.y);
});

/* ---- 字号 ---- */
var fs=parseInt(store.get('fs'),10)||(window.innerWidth<560?17:18);
function setFs(v){fs=Math.max(15,Math.min(24,v));root.style.setProperty('--fs',fs+'px');store.set('fs',fs)}
setFs(fs);
$('#ahi-minus').addEventListener('click',function(){setFs(fs-1)});$('#ahi-plus').addEventListener('click',function(){setFs(fs+1)});

/* ---- 目录、进度、续读 ---- */
var toc=$('.ahi-toc'),links=$$('a',toc),heads=links.map(function(a){return document.getElementById(a.getAttribute('href').slice(1))});
var now=$('.ahi-bar .now'),bar=$('.ahi-bar i'),text=$('.ahi-text'),cur=-1,tick=false,ready=false;
function onScroll(){
  tick=false;var i,k=-1;
  for(i=0;i<heads.length;i++){if(!heads[i]||!heads[i].offsetParent)continue;if(heads[i].getBoundingClientRect().top<120)k=i;else break}
  var r=text.getBoundingClientRect(),p=Math.max(0,Math.min(1,(80-r.top)/(r.height-window.innerHeight+80)));
  bar.style.setProperty('--p',p.toFixed(4));
  if(k!==cur){if(cur>=0)links[cur].removeAttribute('aria-current');cur=k;
    if(k>=0){links[k].setAttribute('aria-current','location');var a=links[k];if(toc.offsetParent!==null&&!toc.classList.contains('open')){var t=a.offsetTop;if(t<toc.scrollTop+40||t>toc.scrollTop+toc.clientHeight-60)toc.scrollTop=t-toc.clientHeight/2}}}
  now.textContent=ses?'第 '+ses+' 次，共 13 次：'+names[ses]+'　'+Math.round(p*100)+'%':k>=0?links[k].textContent+'　'+Math.round(p*100)+'%':'共六部分，约 '+root.dataset.min+' 分钟';
  if(ready&&p>0.005){var g=anchorTop();if(g)store.set('pos',g.g.id)}
}
window.addEventListener('scroll',function(){if(!tick){tick=true;requestAnimationFrame(onScroll)}},{passive:true});
window.addEventListener('resize',onScroll);
var menu=$('#ahi-menu');
function closeToc(){toc.classList.remove('open');menu.setAttribute('aria-expanded','false')}
menu.addEventListener('click',function(e){e.stopPropagation();var o=toc.classList.toggle('open');menu.setAttribute('aria-expanded',o);if(o){var c=$('[aria-current]',toc)||links[0];c.focus()}});
document.addEventListener('click',function(e){if(toc.classList.contains('open')&&(!toc.contains(e.target)||e.target.closest('a')))closeToc()});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){if(toc.classList.contains('open')){closeToc();menu.focus()}hidePop()}});
function jump(id){var t=document.getElementById(id)||document.getElementById('p-'+id)||document.getElementById('s-'+id);if(!t)return false;
  if(/^ses-/.test(t.id)){openSes(t.dataset.s);return true}
  reveal(t);if(t.classList.contains('ahi-g'))openGist(t,true);
  t.scrollIntoView({behavior:'instant',block:'start'});if(t.classList.contains('ahi-g')){t.classList.remove('hit');void t.offsetWidth;t.classList.add('hit')}return true}
var saved=store.get('pos'),res=$('#ahi-resume');
if(saved&&document.getElementById(saved)&&saved!=='p-1a1'){res.hidden=false;res.addEventListener('click',function(e){e.preventDefault();var t=document.getElementById(saved);reveal(t);t.scrollIntoView({behavior:'instant',block:'start'})})}
function fromHash(){var h=decodeURIComponent(location.hash.slice(1));if(!h){if(ses)focusOn(0);return}if(/^[1-6][a-z0-9]*$/.test(h)||/^(p|ses)-/.test(h)||(ses&&document.getElementById(h)))jump(h)}
window.addEventListener('hashchange',fromHash);

/* ---- 术语 ---- */
var pop=null,popFor=null;
function hidePop(){if(pop){pop.remove();pop=null;if(popFor)popFor.removeAttribute('aria-describedby');popFor=null}}
function showPop(b){hidePop();var t=TERMS[b.dataset.t];if(!t)return;pop=document.createElement('div');pop.className='ahi-pop';pop.id='ahi-pop';pop.setAttribute('role','tooltip');
  var s=document.createElement('strong');s.textContent=t[0];var m=document.createElement('em');m.textContent=t[1];pop.appendChild(s);pop.appendChild(m);pop.appendChild(document.createTextNode(t[2]));place(b)}
function place(b){
  root.appendChild(pop);root.style.position='relative';var r=b.getBoundingClientRect(),o=root.getBoundingClientRect(),w=pop.offsetWidth;
  var x=Math.min(Math.max(r.left,16),window.innerWidth-w-16);pop.style.left=(x-o.left)+'px';
  var below=r.bottom+pop.offsetHeight+14<window.innerHeight;pop.style.top=((below?r.bottom+8:r.top-pop.offsetHeight-8)-o.top)+'px';
  b.setAttribute('aria-describedby','ahi-pop');popFor=b}
function showRef(b){var li=document.getElementById(b.getAttribute('href').slice(1));hidePop();if(!li)return;pop=document.createElement('div');pop.className='ahi-pop';pop.id='ahi-pop';pop.setAttribute('role','tooltip');
  var c=li.cloneNode(true);while(c.firstChild)pop.appendChild(c.firstChild);place(b)}
document.addEventListener('click',function(e){var f=e.target.closest&&e.target.closest('.ahi-text a.ahi-ref');if(f&&!e.ctrlKey&&!e.metaKey){e.preventDefault();popFor===f?hidePop():showRef(f);return}
  var b=e.target.closest&&e.target.closest('.ahi-term');if(b){popFor===b?hidePop():showPop(b)}else if(pop&&!pop.contains(e.target))hidePop()});

/* ---- 检索 ---- */
var dlg=$('#ahi-search'),q=$('#ahi-q'),out=$('#ahi-r'),msg=$('#ahi-m'),index=null;
function esc(s){return s.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function buildIndex(){index=groups.map(function(g){var z=$$(':scope > p',g).map(function(p){return p.textContent}).join(' ');
  var s=g.closest('section');return {id:g.id,no:g.dataset.id,z:z,e:(EN[g.dataset.id]||[]).join(' '),h:s?s.dataset.t:''}})}
function search(){if(!index)buildIndex();var v=q.value.trim();out.innerHTML='';if(!v){msg.textContent='输入中文或英文关键词，也可以输入段落编号，如 3b6d。';return}
  var lv=v.toLowerCase(),n=0,html='';index.forEach(function(d){var src=d.z,i=src.toLowerCase().indexOf(lv);
    if(i<0){i=d.e.toLowerCase().indexOf(lv);src=d.e}if(i<0&&d.no===lv){i=0;src=d.z}if(i<0)return;n++;if(n>60)return;
    var a=Math.max(0,i-26),hit=d.no===lv?0:v.length;html+='<li><a href="#'+d.id+'"><small>'+esc(d.no+'　'+d.h)+'</small>'+(a?'…':'')+esc(src.slice(a,i))+'<mark>'+esc(src.slice(i,i+hit))+'</mark>'+esc(src.slice(i+hit,i+hit+64))+'…</a></li>'});
  out.innerHTML=html;msg.textContent=n?('找到 '+n+' 段'+(n>60?'，显示前 60 段':'')):'没有找到。试试更短的词，或换成英文。'}
$('#ahi-find').addEventListener('click',function(){dlg.showModal();q.focus();q.select();search()});
var typing;q.addEventListener('input',function(){clearTimeout(typing);typing=setTimeout(search,120)});
$('#ahi-search form').addEventListener('submit',function(e){e.preventDefault();var f=$('a',out);if(f&&document.activeElement===q){f.focus()}});
$('#ahi-close').addEventListener('click',function(){dlg.close()});
dlg.addEventListener('click',function(e){if(e.target===dlg){dlg.close();return}var a=e.target.closest('a');if(a){e.preventDefault();var id=a.getAttribute('href').slice(1);dlg.close();try{history.replaceState(null,'','#'+id)}catch(x){}jump(id)}});
document.addEventListener('keydown',function(e){if(e.key==='/'&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)&&!dlg.open){e.preventDefault();$('#ahi-find').click()}});

/* ---- 标签页 ---- */
$$('[data-tabs]').forEach(function(t){var bs=$$('[role=tab]',t);function pick(i,f){bs.forEach(function(b,j){b.setAttribute('aria-selected',i===j);b.tabIndex=i===j?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=i!==j});if(f)bs[i].focus()}
  bs.forEach(function(b,i){b.addEventListener('click',function(){pick(i)});b.addEventListener('keydown',function(e){if(e.key==='ArrowRight')pick((i+1)%bs.length,1);if(e.key==='ArrowLeft')pick((i-1+bs.length)%bs.length,1)})});pick(0)});
function pressed(list,b){list.forEach(function(x){x.setAttribute('aria-pressed',x===b)})}

/* 建筑师 */
(function(){var hill=$('#arch-hill');if(!hill)return;
  function y(x){var t=(x-6)/393;return 282-150*t-16*Math.sin(t*7)-55*t*t}
  var d='M6 324',g='',x;for(x=6;x<=399;x+=8)d+='L'+x+' '+y(x).toFixed(1);hill.setAttribute('d',d+'L399 '+y(399)+'L399 324Z');
  [40,80,120].forEach(function(o){for(x=6;x<=399;x+=8){var v=y(x)+o;if(v<322)g+=(g&&!/M$/.test(g)?(x===6?'M':'L'):'M')+x+' '+v.toFixed(1)}});$('#arch-grid').setAttribute('d',g);
  [52,92,176,232,262].forEach(function(tx,i){var h=20+i%3*6,b=y(tx),t=$('#arch-trees');el('path',{d:'M'+tx+' '+b+'V'+(b-h),stroke:'#56645c','stroke-width':2},t);el('circle',{cx:tx,cy:b-h-8,r:11,fill:'#7f9b87'},t)});
  var pts=[[72],[318]],m=$('#arch-mark');
  function draw(){m.innerHTML='';pts.forEach(function(p){p[1]=y(p[0])});if(pts.length===2){el('path',{d:'M'+pts[0]+'L'+pts[1],stroke:'#995b3f','stroke-width':2.5,'stroke-dasharray':'7 5'},m)}
    pts.forEach(function(p){el('circle',{cx:p[0],cy:p[1],r:8,fill:'#995b3f',stroke:'#fff','stroke-width':2},m)});
    var D='…',H='…',S='…';if(pts.length===2){var dx=Math.abs(pts[0][0]-pts[1][0])*.6,dy=Math.abs(pts[0][1]-pts[1][1])*.6;D=Math.round(dx)+' 英尺';H=Math.round(dy)+' 英尺';S=dx<1?'—':Math.round(dy/dx*100)+'%'}
    $('#arch-d').textContent=D;$('#arch-h').textContent=H;$('#arch-s').textContent=S}
  $('#arch-view').addEventListener('click',function(e){var s=hill.ownerSVGElement,r=s.getBoundingClientRect(),X=(e.clientX-r.left)/r.width*600;X=Math.max(16,Math.min(388,X));if(pts.length===2)pts=[];pts.push([X]);draw()});
  $('#arch-r').addEventListener('click',function(){pts=[[20+Math.random()*150],[210+Math.random()*170]];draw()});draw()})();

/* 图1 */
(function(){var say=$('#fig1-say');if(!say)return;var T={h:'人类过程：完全在人身上发生的过程，例如决定要打哪个词。',a:'器物过程：由器物执行、不需要人介入的过程，例如把墨迹印到纸上。',mh:'人一侧的匹配过程：专为交换而设的动作，例如手指按键。',ma:'器物一侧的匹配过程：接收动作的部分，例如打字机的按键联动机构。',i:'人—器物界面：两个域交换能量的边界，其中很大一部分只是为了交换信息。文中说，它在“人机界面”这个词出现之前已存在几个世纪。',out:'外部世界：通过与人或器物交换能量，同整个系统相互作用。'};
  var ps=$$('.k-part',$('#f-fig1'));ps.forEach(function(p){function f(){ps.forEach(function(x){x.classList.toggle('on',x===p)});say.textContent=T[p.dataset.k]}p.addEventListener('click',f);p.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();f()}})})})();

/* 四个阶段 */
(function(){var v=$('#stage-v');if(!v)return;var cols=['#fff','#d9c7a8','#7a6a58'],names=['白','褐','黑'],i,sheep=[];
  for(i=0;i<27;i++)sheep.push([(i*7+i%4)%3,.82+((i*5)%7)*.04,(i%3)*3]);
  function one(s){return '<svg viewBox="0 0 42 32" aria-hidden="true"><g transform="translate(21 16) scale('+s[1]+') translate(-21 -16)" stroke="#29322e" stroke-width="1.4"><path d="M14 23V29M26 23V29"/><ellipse cx="20" cy="16" rx="'+(12+s[2]/2)+'" ry="9" fill="'+cols[s[0]]+'"/><ellipse cx="35" cy="13" rx="5" ry="4.4" fill="#29322e"/></g></svg>'}
  var n=[0,0,0];sheep.forEach(function(s){n[s[0]]++});
  var V=[sheep.map(one).join(''),'<span class="big">27</span>','<span class="zheng">正正正正正丅</span>',n.map(function(c,k){return '<div class="row"><span>'+names[k]+'羊</span><i style="--w:'+c/14*100+'%"></i><b>'+c+'</b></div>'}).join('')+'<div class="row"><span>合计</span><span></span><b>27</b></div>'];
  var T=['只有原始概念时，得记住每只羊的模样，再逐一回想有没有少。','用一个符号代表数量，只要记住“27”，偶尔数一遍。','把符号写到纸上或沙地上，记忆和想象有了外部的支撑。','机器替你排列、移动和计算符号，一个指令就换一种看法，例如按毛色分组。'];
  var bs=$$('button',v.parentNode);bs.forEach(function(b,k){b.addEventListener('click',function(){pressed(bs,b);v.innerHTML=V[k];$('#stage-t').textContent=T[k]})});bs[0].click()})();

/* 砖头铅笔 */
(function(){var I=$('#type-i');if(!I)return;var Q=$('#type-q'),S=Q.textContent,o=$('#type-o'),mode=0,t0=0,last=0,done={};
  var bs=$$('[data-m]',I.closest('.ahi-type'));function reset(){I.value='';t0=0;last=0;mark()}function mark(){var n=0;while(n<I.value.length&&I.value[n]===S[n])n++;Q.innerHTML='<span class="ok">'+S.slice(0,n)+'</span>'+S.slice(n);return n}
  bs.forEach(function(b){b.addEventListener('click',function(){pressed(bs,b);mode=+b.dataset.m;reset();I.focus()})});
  I.addEventListener('beforeinput',function(e){if(mode&&e.inputType==='insertText'){var n=Date.now();if(n-last<420){e.preventDefault();return}last=n}});
  I.addEventListener('input',function(){if(!t0)t0=Date.now();var n=mark();if(n===S.length&&I.value.length===S.length){var s=(Date.now()-t0)/1000;done[mode]=s;o.textContent=(mode?'绑上砖头':'正常输入')+'用时 '+s.toFixed(1)+' 秒。'+(done[0]&&done[1]?'绑砖后慢了 '+(done[1]/done[0]).toFixed(1)+' 倍；1962 年的实验里，绑砖连笔是普通连笔的 3.25 倍。':(mode?'再试试正常输入。':'原实验用打字机是 7 秒。再试试绑上砖头。'));t0=0}
    else if(I.value.length>n)o.textContent='第 '+(n+1)+' 个字符不对，退格改一下。';else o.textContent='继续……'})})();

/* 再生循环 */
(function(){var t=$('#loop-t');if(!t)return;var ns=$$('[data-n]',$('#f-loop')),step=-1,r=1,rg=$('#loop-rings');
  var T=['更好的过程：人能组织并执行更有力的操作步骤。','更好的符号结构：操作更强，概念可以用更合适的形式排列和呈现。','更好的概念结构：符号安排得当，就能形成并比较更复杂的概念。','更好的心智结构：理解加深，人又能构想出上一轮想不到的新过程。'];
  function draw(){rg.innerHTML='';for(var i=0;i<Math.min(r,6);i++)el('circle',{cx:230,cy:170,r:44+i*7},rg);$('#loop-r').textContent=r;ns.forEach(function(n,i){n.classList.toggle('on',i===step)})}
  function go(i){step=i;t.textContent='第 '+r+' 轮，'+T[i];draw()}
  $('#loop-b').addEventListener('click',function(){var n=(step+1)%4;if(step===3)r++;go(n)});
  $('#loop-x').addEventListener('click',function(){step=-1;r=1;t.textContent='从更好的器物开始：它先改进人能执行的过程。多数人只看到这“一次性”的改进。';draw()});
  ns.forEach(function(n,i){n.addEventListener('click',function(){go(i)});n.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go(i)}})});$('#loop-x').click()})();

/* 针式分选 */
(function(){var v=$('#card-v');if(!v)return;var K=['显示','语言','费用','待查'],C=[['屏幕上能放多少字？',[0,3]],['缩写能省多少击键',[1]],['显示器报价',[0,2]],['概念先于词，还是词先于概念？',[1,3]],['每字符存储单价',[2]],['光笔与键组的配合',[0]],['回头核对这条出处',[3]],['术语表的初稿',[1]]],on=-1;
  var k=$('#card-k');K.forEach(function(n,i){var b=document.createElement('button');b.type='button';b.textContent=n;b.setAttribute('aria-pressed','false');b.addEventListener('click',function(){on=on===i?-1:i;draw()});k.appendChild(b)});
  function draw(){$$('button',k).forEach(function(b,i){b.setAttribute('aria-pressed',i===on)});v.innerHTML=C.map(function(c){return '<div class="ahi-card'+(on<0?'':c[1].indexOf(on)>=0?' drop':' stay')+'">'+K.map(function(_,i){return '<span class="'+(c[1].indexOf(i)>=0?'n ':'')+(i===on?'s':'')+'" style="left:'+(14+i*22)+'%"></span>'}).join('')+c[0]+'</div>'}).join('');
    var n=C.filter(function(c){return c[1].indexOf(on)>=0}).length;$('#card-t').textContent=on<0?'选一个描述词，把针穿进对应的孔。':'针穿过“'+K[on]+'”孔，'+n+' 张开了槽的卡片落下，其余留在针上。'}draw()})();

/* 存储价格 */
(function(){var i=$('#cost-n');if(!i)return;var P=[['高速存储',.6,1.5],['磁鼓',.05],['磁带（单卷）',.02/3],['磁盘',.01/7],['磁带（二十卷）',.01/30]];
  function m(x){return x>=100?'$'+Math.round(x).toLocaleString('en-US'):x>=10?'$'+x.toFixed(0):'$'+x.toFixed(2)}
  function draw(){var n=+i.value;$('#cost-o').textContent=n;$('#cost-v').innerHTML=P.map(function(p,k){var a=p[1]*3000*n,b=(p[2]||p[1])*3000*n;var w=Math.max(3,Math.log(b/.5)/Math.log(450000/.5)*100);return '<div'+(k?'':' class="x"')+'><span>'+p[0]+'</span><i style="--w:'+w+'%"></i><b>'+(p[2]?m(a)+'–'+m(b):m(b))+'</b></div>'}).join('')}
  i.addEventListener('input',draw);draw()})();

/* 单框操作 */
(function(){var f=$('#ed-v');if(!f)return;var S=['其实呢，','那个，','文字','一旦','能够','自由移动，','思路','就','更容易','更容易','整理。','先说结论：'],w,a,b,trash,mv,t=$('#ed-t');
  function say(s){t.textContent=s}
  function sel(i){return a!==null&&i>=Math.min(a,b)&&i<=Math.max(a,b)}
  function draw(){f.innerHTML='';w.forEach(function(x,i){var e=document.createElement('button');e.type='button';e.textContent=x;e.setAttribute('aria-pressed',sel(i));e.addEventListener('click',function(){pick(i)});f.appendChild(e)});$('#ed-u').disabled=!trash;$('#ed-d').disabled=$('#ed-m').disabled=a===null}
  function pick(i){if(mv){if(sel(i)){say('请点选中部分以外的位置。');return}var lo=Math.min(a,b),n=Math.abs(a-b)+1,x=w.splice(lo,n),at=i>lo?i-n:i;w.splice.apply(w,[at,0].concat(x));a=b=null;mv=false;draw();say('已移动，其余文字自动让出位置。');return}
    if(a===null||a!==b){a=b=i}else if(a===i){a=b=null}else b=i;draw();say(a===null?'先点一个词。':'已选中。再点另一个词可以选中一段，然后删除或移动。')}
  $('#ed-d').addEventListener('click',function(){var lo=Math.min(a,b),n=Math.abs(a-b)+1;trash=[lo,w.splice(lo,n)];a=b=null;mv=false;draw();say('删掉了“'+trash[1].join('')+'”，空位随即合拢。反悔可以调回来。')});
  $('#ed-m').addEventListener('click',function(){mv=true;say('点一个词，把选中的部分插到它前面。')});
  $('#ed-u').addEventListener('click',function(){if(!trash)return;w.splice.apply(w,[Math.min(trash[0],w.length),0].concat(trash[1]));trash=null;a=b=null;draw();say('已调回原处。')});
  $('#ed-x').addEventListener('click',function(){w=S.slice();a=b=trash=null;mv=false;draw();say('这句话又啰唆又颠倒。点词选中，把多余的删掉，把“先说结论”移到最前面。')});$('#ed-x').click()})();

/* 论证网络 */
(function(){var N=$('#net-n');if(!N)return;var P={A:[80,46],C:[380,46],D:[230,46],B:[150,140],E:[290,190],F:[180,284]},E=[['A','B'],['B','E'],['D','E'],['C','E'],['A','F'],['D','F'],['E','F']],cur='E',mode='up',ns={},es=[];
  E.forEach(function(e){var p=P[e[0]],q=P[e[1]],d=Math.hypot(q[0]-p[0],q[1]-p[1]),k=26/d;var bend=e.join('')==='AF'?-70:e.join('')==='DF'?-8:0;var mx=(p[0]+q[0])/2+bend,my=(p[1]+q[1])/2;var s=[p[0]+(mx-p[0])*0+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k],z=[q[0]-(q[0]-mx)/Math.hypot(q[0]-mx,q[1]-my)*30,q[1]-(q[1]-my)/Math.hypot(q[0]-mx,q[1]-my)*30];es.push(el('path',{d:'M'+s+'Q'+mx+' '+my+' '+z,'marker-end':'url(#ar)'},$('#net-e')))});
  Object.keys(P).sort().forEach(function(k){var g=el('g',{'class':'k-node',tabindex:0,role:'button','aria-label':'陈述 '+k},N);el('circle',{cx:P[k][0],cy:P[k][1],r:24},g);el('text',{x:P[k][0],y:P[k][1]+7,'text-anchor':'middle'},g).textContent=k;function f(){cur=k;draw()}g.addEventListener('click',f);g.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();f()}});ns[k]=g});
  function next(k){return E.filter(function(e){return e[mode==='up'?1:0]===k}).map(function(e){return e[mode==='up'?0:1]})}
  function all(k){var s={},q=[k];while(q.length)next(q.pop()).forEach(function(x){if(!s[x]){s[x]=1;q.push(x)}});return Object.keys(s).sort()}
  function draw(){var d=next(cur).sort(),a=all(cur),far=a.filter(function(x){return d.indexOf(x)<0});
    Object.keys(ns).forEach(function(k){ns[k].setAttribute('class','k-node'+(k===cur?' on':a.indexOf(k)>=0?' rel':' off'))});
    es.forEach(function(p,i){var e=E[i],s=a.concat(cur);p.setAttribute('class',s.indexOf(e[0])>=0&&s.indexOf(e[1])>=0?'rel':'')});
    $('#net-t').textContent=mode==='up'?(d.length?cur+' 直接依据 '+d.join('、')+(far.length?'；再往上追，还依赖 '+far.join('、')+'。':'。'):cur+' 是独立陈述，没有前项。'):(d.length?cur+' 直接支持 '+d.join('、')+(far.length?'；再往下，影响到 '+far.join('、')+'。':'。'):cur+' 是终点，没有后项，它就是这段论证的成果陈述。');
    $('#net-s').textContent='写在纸上只能排成：A → B → C → D → E → F'}
  var bs=$$('button',$('#net-m'));bs.forEach(function(b){b.addEventListener('click',function(){pressed(bs,b);mode=b.dataset.m;draw()})});draw()})();

/* 图5 */
(function(){var p=$('#plan');if(!p)return;var L=[['D1','A2','实线、虚线'],['A2','A3','实线、虚线'],['A3','A2','实线、虚线'],['A3','A4','实线、虚线'],['A3','M1','实线'],['A3','U1','虚线'],['A4','U1','实线'],['M1','U1','虚线'],['U1','A3','虚线汇出、实线输入'],['A4','A3','虚线汇出、实线输入']],bs=$$('button',p);
  bs.forEach(function(b){b.addEventListener('click',function(){pressed(bs,b);var k=b.dataset.b,i=L.filter(function(x){return x[1]===k}),o=L.filter(function(x){return x[0]===k}),f=function(a,n){return a.map(function(x){return x[n]+'（'+x[2]+'）'}).join('、')};
    var rel=i.map(function(x){return x[0]}).concat(o.map(function(x){return x[1]}));bs.forEach(function(x){x.classList.toggle('rel',x!==b&&rel.indexOf(x.dataset.b)>=0);x.classList.toggle('off',x!==b&&rel.indexOf(x.dataset.b)<0)});
    $('#plan-t').textContent=k+'：'+(i.length?'来自 '+f(i,0):'图中没有输入')+'；'+(o.length?'送往 '+f(o,1):'图中没有输出')+'。'+(k==='A2'?'A2 的成果还以虚线回到自身，这就是自举。':'')})})})();

/* ---- 三层阅读：每段先给一句大意，点开才显示译文 ---- */
var brief=$('#ahi-brief'),mode='gist';
function openGist(g,o){var b=$('.ahi-gist',g);if(!b||!g.classList.contains('layered'))return;g.classList.toggle('open',o);b.setAttribute('aria-expanded',o);
  $$('[data-with="'+g.id+'"]').forEach(function(n){n.hidden=!o})}
function setMode(m){mode=m;var full=m==='full';brief.setAttribute('aria-pressed',!full);
  $$('.ahi-mode [data-mode]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.mode===m)});
  groups.forEach(function(g){var b=$('.ahi-gist',g);if(!b)return;b.hidden=full;b.setAttribute('aria-expanded','false');g.classList.toggle('layered',!full);g.classList.remove('open')});
  $$('[data-with]').forEach(function(n){var g=document.getElementById(n.dataset.with);n.hidden=!full&&!!g&&g.classList.contains('layered')})}
function keep(node,fn){var y=node?node.getBoundingClientRect().top:0;fn();if(node)window.scrollBy({top:node.getBoundingClientRect().top-y,behavior:'instant'});onScroll()}
brief.addEventListener('click',function(){var a=anchorTop(),m=mode==='gist'?'full':'gist';keep(a&&window.scrollY>300?a.g:null,function(){setMode(m)});store.set('mode',m)});
$$('.ahi-mode [data-mode]').forEach(function(b){b.addEventListener('click',function(){keep(b,function(){setMode(b.dataset.mode)});store.set('mode',b.dataset.mode)})});
groups.forEach(function(g){var b=$('.ahi-gist',g);if(b)b.addEventListener('click',function(){openGist(g,!g.classList.contains('open'));onScroll()})});

/* ---- 13 次短读：只显示这一次，读完打勾 ---- */
var ses=0,names={},exit=$('#ahi-exit'),start=$('#ahi-start');
$$('.ahi-ses').forEach(function(h){names[h.dataset.s]=$('.t',h).textContent});
function focusOn(n){ses=+n;root.classList.toggle('focus',!!ses);exit.hidden=!ses;
  $$('.ahi-text > *').forEach(function(e){e.classList.toggle('out',!!ses&&e.dataset.s!==String(ses))});
  $$('.ahi-mode .fo').forEach(function(b){b.setAttribute('aria-pressed',!!ses);b.textContent=ses?'显示全书':'只显示这一次'});hidePop()}
function reveal(t){if(!ses||!t.closest('.out,.ahi-hero,.ahi-plan13,.ahi-paths'))return;var h=t.closest('[data-s]');focusOn(h&&h.closest('.ahi-text')?h.dataset.s:0)}
$$('.ahi-mode .fo').forEach(function(b){b.addEventListener('click',function(){var h=b.closest('.ahi-ses');keep(b,function(){focusOn(ses?0:h.dataset.s)})})});
exit.addEventListener('click',function(){var a=anchorTop();keep(a?a.g:null,function(){focusOn(0)})});
function done(){try{return JSON.parse(store.get('done'))||[]}catch(e){return []}}
function drawDone(){var d=done(),i,nx=0;$$('.ahi-plan13 li').forEach(function(l){var y=d.indexOf(+l.dataset.s)>=0;l.classList.toggle('done',y);var a=$('a',l);if(y)a.setAttribute('aria-label',a.textContent+'，已读完');else a.removeAttribute('aria-label')});
  for(i=1;i<14&&!nx;i++)if(d.indexOf(i)<0)nx=i;nx=nx||1;start.href='#ses-'+nx;start.textContent=(d.length&&d.length<13?'继续第 ':'开始第 ')+nx+' 次短读'}
function openSes(n){focusOn(n);var h=$('#ses-'+n);h.scrollIntoView({behavior:'instant',block:'start'});requestAnimationFrame(function(){requestAnimationFrame(function(){h.scrollIntoView({behavior:'instant',block:'start'})})});h.tabIndex=-1;h.focus({preventScroll:true});onScroll()}
root.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(!a||e.ctrlKey||e.metaKey||e.shiftKey)return;var id=a.getAttribute('href').slice(1),t;
  if(a.dataset.done){var d=done(),n=+a.dataset.done;if(d.indexOf(n)<0)d.push(n);store.set('done',JSON.stringify(d));drawDone()}
  if(/^ses-/.test(id)){e.preventDefault();try{history.pushState(null,'','#'+id)}catch(x){}openSes(id.slice(4));return}
  if(ses&&(t=document.getElementById(id))&&!a.classList.contains('ahi-ref')&&a.id!=='ahi-resume'&&!a.closest('dialog')){e.preventDefault();try{history.pushState(null,'','#'+id)}catch(x){}jump(id)}});
setMode(store.get('mode')==='full'?'full':'gist');brief.hidden=false;$$('.ahi-mode').forEach(function(m){m.hidden=false});drawDone();

/* ---- 样章：先回想，再看要点 ---- */
$$('.ahi-think').forEach(function(t){var ol=t.nextElementSibling,b=document.createElement('button');b.type='button';b.className='ahi-b';b.textContent='想好了，看三点小结';ol.hidden=true;ol.tabIndex=-1;t.appendChild(b);
  b.addEventListener('click',function(){ol.hidden=false;b.remove();ol.focus({preventScroll:true});onScroll()})});
$$('[data-recall]').forEach(function(a){a.setAttribute('role','button');a.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();
  var ol=$('#recap-'+a.dataset.recall+' ol').cloneNode(true);ol.hidden=false;ol.className='recalled';$$('.src',ol).forEach(function(x){x.remove()});ol.tabIndex=-1;a.parentNode.insertAdjacentElement('afterend',ol);a.remove();ol.focus({preventScroll:true});onScroll()});
  a.addEventListener('keydown',function(e){if(e.key===' '){e.preventDefault();a.click()}})});

onScroll();if(location.hash)setTimeout(fromHash,60);setTimeout(function(){ready=true},800);
})();
