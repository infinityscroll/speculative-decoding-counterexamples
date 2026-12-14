'use strict';
const $ = id => document.getElementById(id);
const presets = [
  [3, 57,1,1,1, 3,1,1,1],
  [3, 5,5,5,9, 5,5,5,1],
  [2, 1,1,1,1, 1,2,3,4],
  [3, 1,1,1,1, 1,1,1,1]
];
const names = ['A','B','C','D'];
const label = mask => names.filter((_,i) => mask & (1<<i)).join('') || '∅';
const pct = (n,places=2) => Number((n * 100).toFixed(places)) + '%';
const buttons = document.querySelectorAll('[data-preset]');
const draftButtons = [...$('draws').querySelectorAll('button')];
const inputs = [];
let state;
function pick(values) {
  state = values.slice();
  inputs.forEach((el,i) => el.value=state[i+1]);
  render();
}
function load() {
  const parsed = location.hash.slice(1).split(',').map(Number);
  pick(parsed.length===9 && parsed.every((n,i)=>Number.isInteger(n) && n>0 && n<=(i?99:3)) ? parsed : presets[0]);
}
function edit(i, el) {
  const v=Number(el.value);
  if(Number.isInteger(v) && v>=1 && v<=99){
    state[i+1]=v;
    render();
  }
}
names.forEach((name,i)=>{
  const row=document.createElement('div');
  row.className='row';
  row.innerHTML='<strong>'+name+'</strong>';
  ['Target','Draft'].forEach((kind,j)=>{
    const cell=document.createElement('div');
    const el=document.createElement('input');
    const index=i+4*j;
    el.type='number';el.min=1;el.max=99;el.inputMode='numeric';
    el.setAttribute('aria-label',kind+' weight for '+name);
    el.oninput=()=>edit(index,el);
    el.onchange=()=>{el.value=state[index+1]};
    el.onblur=el.onchange;
    cell.append(el,document.createElement('small'));
    inputs[index]=el;
    row.append(cell);
  });
  $('weights').append(row);
});
function result(id, name, hint, law) {
  const value=pct(law.rate,3);
  const frac=law.fraction.replace(/\/1$/, '');
  return '<div class="'+id+'"><div class="values"><span>'+name+'</span><b>'+value+'</b></div>'+
    '<div class="track" aria-hidden="true"><div style="width:'+100*law.rate+'%"></div></div></div>'+
    '<p class="desc">'+hint+' Exact rate '+frac+'.</p>';
}
function render(){
  const k=state[0], p=state.slice(1,5), q=state.slice(5);
  const {ss,cps,rrs}=solve(p,q,k);
  buttons.forEach((el,i)=>el.setAttribute('aria-pressed',String(presets[i].join()===state.join())));
  draftButtons.forEach((el,i)=>el.setAttribute('aria-pressed',String(i+1===k)));
  inputs.forEach((el,i)=>{
    const values=i<4?p:q;
    el.nextElementSibling.textContent=pct(state[i+1]/values.reduce((a,b)=>a+b),1);
  });
  $('out').innerHTML=result('ss','Successive sampling','Draw one at a time, removing each winner.',ss)
      + result('cps','Conditional Poisson','Draw independently, keeping only distinct batches.',cps);
  const gap=100*Math.abs(ss.rate-cps.rate), same=ss.fraction===cps.fraction;
  const gapText=gap<0.001?'less than 0.001':String(Number(gap.toFixed(3)));
  $('takeaway').textContent=same?'The two sampling rules tie on these weights.':
    (ss.rate>cps.rate?'Successive sampling':'Conditional Poisson')+' leads by '+gapText+' percentage point'+(gapText==='1'?'':'s')+'.';
  $('rrs').textContent='With successive drafts, recursive rejection sampling (RRS) hits '+
    pct(rrs.rate,3)+' versus a best possible '+pct(ss.rate,3)+'.'+
    (rrs.aboveCps?' It can exceed the conditional Poisson limit because the drafts follow a different rule.':'');
  let law=ss.rate<cps.rate?ss:cps, method=law===ss?'successive sampling':'conditional Poisson sampling';
  if (same && ss.fraction==='1/1') {
    $('explanation').textContent='Both rules can achieve a hit on every draw while preserving the target distribution. Change the target or draft weights to find a separation.';
  } else if (k===1) {
    $('explanation').textContent='With one draft, removing a token has no effect. The best possible hit rate is the sum of the smaller probability at each token across the two models.';
  } else {
    const group=label(law.cut).split('').join(', ');
    $('explanation').textContent='Under '+method+', all drafts fall inside {'+group+'} with probability '+pct(law.proposalMass.rate,3)+'. The target assigns only '+pct(law.targetMass.rate,3)+' to that set. The smallest possible miss rate is '+pct(law.deficit.rate,3)+' (rounded).';
  }
  $('sets').innerHTML=ss.sets.map((a,i)=>'<tr><td>'+label(a.mask)+'</td><td>'+a.fraction+'</td><td>'+cps.sets[i].fraction+'</td></tr>').join('');
  $('share').textContent='Copy link';
  if(location.protocol.startsWith('http'))history.replaceState(null,'','#'+state.join());
}
buttons.forEach((el,i)=>el.onclick=()=>pick(presets[i]));
draftButtons.forEach((el,i)=>el.onclick=()=>{state[0]=i+1;render()});
$('reset').onclick=()=>pick(presets[0]);
$('share').onclick=async()=>{
  try {await navigator.clipboard.writeText(location.href);$('share').textContent='Copied';}
  catch {window.prompt('Copy this link',location.href);}
};
window.addEventListener('hashchange',load);
load();
