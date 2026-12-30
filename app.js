"use strict";
const $ = selector => document.querySelector(selector);
const icons = {
  ticket: 'M3 5h18v5a2 2 0 0 0 0 4v5H3v-5a2 2 0 0 0 0-4z M15 6v2m0 3v2m0 3v2',
  pulse: 'M2 12h5l3-9 4 18 3-9h5',
  plus: 'M12 5v14M5 12h14',
  open: 'M21 12a9 9 0 1 1-9-9m9 9a9 9 0 0 0-9-9M12 8v5l3 2',
  progress: 'M21 12a9 9 0 1 1-9-9 M16 4l1 .5m2.5 2.6L20 8M12 7v5l3 2',
  resolved: 'M21 11v1a9 9 0 1 1-5.5-8.3M8 11l4 4L21 5',
  search: 'M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0ZM16 16l5 5',
  filter: 'M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M18 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  sort: 'M6 20V4L3 7m3-3 3 3m3 0h9m-9 5h7m-7 5h4',
  down: 'M6 9l6 6 6-6', right:'M9 6l6 6-6 6', left:'M15 6l-6 6 6 6', close:'M6 6l12 12M18 6 6 18',
  refresh: 'M20 10a8 8 0 0 0-14-3l-2 3m0-6v6h6M4 14a8 8 0 0 0 14 3l2-3m0 6v-6h-6',
  Network:'M2 8a16 16 0 0 1 20 0M5 12a11 11 0 0 1 14 0M8 16a6 6 0 0 1 8 0M12 20h.01',
  Hardware:'M4 17V5h16v12M2 17h20l-1 3H3z',
  Software:'M3 4h18v16H3zM3 9h18M6 6.5h.1M9 6.5h.1',
  Security:'M12 2c3 2 6 3 8 3v6q0 7-8 11-8-4-8-11V5q4-1 8-3zM12 8v5m0 3h.01',
  Access:'M4 10h16v11H4zM8 10V7a4 4 0 1 1 8 0v3m-4 4v3'
};
function icon(name) {
  return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="' + (icons[name] || icons.ticket) + '"/></svg>';
}
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));
const escapeText = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const levels = ['High', 'Medium', 'Low'];
const states = ['All tickets','Open','In progress','Resolved'];
const symbols = ['ticket','open','progress','resolved'];
let tickets = [], filter = 0, page = 1, current, toastTimer;
const perPage = 8;
function age(date) {
  const minutes = Math.max(0, Math.floor((Date.now()-Date.parse(date))/60000));
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return minutes + ' min ago';
  if (minutes < 1440) return Math.floor(minutes/60) + ' hr ago';
  return new Date(date).toLocaleDateString('en-GB',{day:'numeric',month:'short'});
}
const stamp = date => new Date(date).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
function toast(message) {
  const box = $('.toast');
  clearTimeout(toastTimer);
  box.textContent = message;
  box.hidden = false;
  toastTimer = setTimeout(() => box.hidden = true, 4200);
}
async function api(action, data={}) {
  if (window.relayDemo) return window.relayDemo(action, data);
  const res = await fetch('/tickets', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...data, action})});
  const body = await res.json();
  if (!res.ok) throw new Error(body.error || 'Please try again.');
  return body;
}
function priority(t) {
  return '<span class="priority p'+levels.indexOf(t.priority)+'"><span class="signal"><b></b><b></b><b></b></span>'+escapeText(t.priority)+'</span>';
}
function statusBadge(s) {
  return '<span class="status s'+states.indexOf(s)+'">'+escapeText(s)+'</span>';
}
function row(t) {
  const initials = t.requester.split(/\s+/).slice(0,2).map(s=>s[0]).join('').toUpperCase();
  const color = [...t.requester].reduce((n,l)=>n+l.charCodeAt(0),0)%6;
  return `<tr data-id="${escapeText(t.id)}">
    <td><button class="ticket"><span class="category">${icon(t.category)}</span>
      <span class="subject"><strong>${escapeText(t.subject)}</strong><small>${escapeText(t.id)} <em></em> ${escapeText(t.category)}</small></span></button></td>
    <td><div class="person"><span class="avatar a${color}">${escapeText(initials)}</span><span>${escapeText(t.requester)}</span></div></td>
    <td>${priority(t)}</td><td>${statusBadge(t.status)}</td>
    <td title="${stamp(t.created)}">${age(t.created)}</td><td>${icon('right')}</td></tr>`;
}
function render() {
  $('#summary').innerHTML = states.map((name,i) => {
    const count = i ? tickets.filter(t=>t.status===name).length : tickets.length;
    return `<button class="stat s${i}" aria-pressed="${filter===i}" data-filter="${i}">
      <span class="stat-icon">${icon(symbols[i])}</span><span>${name}<strong>${count}</strong></span></button>`;
  }).join('');
  const term = $('#search').value.toLowerCase().trim(), level = $('#priority').value;
  const results = tickets.filter(t=>(!filter || t.status===states[filter]) && (!level || level===t.priority)
    && [t.subject,t.description,t.id,t.requester,t.category].some(v=>v.toLowerCase().includes(term)));
  const sort = $('#sort').selectedIndex;
  if (sort===1) results.reverse();
  if (sort===2) results.sort((a,b)=>levels.indexOf(a.priority)-levels.indexOf(b.priority));
  if (sort===3) results.sort((a,b)=>b.updated.localeCompare(a.updated));
  const count = results.length, pages = Math.max(1, Math.ceil(count/perPage));
  page = Math.min(Math.max(page,1),pages);
  const start = (page-1)*perPage;
  $('#rows').innerHTML = results.slice(start,start+perPage).map(row).join('');
  $('#range').textContent = count ? `Showing ${start+1}–${Math.min(start+perPage,count)} of ${count} ticket${count===1?'':'s'}` : '0 tickets';
  $('#empty').hidden = !!count;
  $('#page').textContent = page + ' / ' + pages;
  $('#prev').disabled = page===1;
  $('#next').disabled = page===pages;
  const events = tickets.flatMap(t=>t.history.map((h,index)=>({...h,t,index}))).sort((a,b)=>b.time.localeCompare(a.time));
  $('#events').innerHTML = events.map(({t,index,status,time})=>`
    <button class="event" data-id="${escapeText(t.id)}"><span class="category">${icon(t.category)}</span>
    <span class="subject"><strong>${escapeText(t.subject)}</strong><small>${escapeText(t.id)} · ${index?'Status changed':'Ticket created'}</small></span>
    ${statusBadge(status)}<time>${stamp(time)}</time></button>`).join('') || '<p>No ticket activity yet.</p>';
}
async function load() {
  try {
    tickets = (await api('list')).tickets;
    $('#error').hidden = true;
    render();
    return true;
  } catch {
    $('#error').textContent = 'Could not refresh tickets. Check the local server and try again.';
    $('#error').hidden = false;
    return false;
  }
}
async function showActivity(active) {
  $('#events').hidden = !active;
  $('#desk').hidden = active;
  $('#heading').textContent = active ? 'Ticket activity' : 'Incident queue';
  $('#activity').setAttribute('aria-current',active?'page':'false');
  $('#queue').setAttribute('aria-current',active?'false':'page');
  await load();
}
function clearFilters() {
  filter = 0; page = 1;
  $('#search').value=''; $('#priority').value=''; $('#sort').selectedIndex=0;
  render();
}
$('#queue').onclick = ()=>showActivity(false);
$('#activity').onclick = ()=>showActivity(true);
$('#refresh').onclick = async ()=>{ if(await load()) toast('Queue refreshed'); };
$('#reset').onclick = clearFilters;
$('#prev').onclick = ()=>{page--;render();};
$('#next').onclick = ()=>{page++;render();};
for (const id of ['#search','#priority','#sort']) $(id).oninput = ()=>{page=1;render();};
$('#summary').onclick = event=>{
  const btn=event.target.closest('button');
  if (btn) { filter=Number(btn.dataset.filter);page=1;render(); }
};
function showTicket(event) {
  const target = event.target.closest('[data-id]');
  if (!target) return;
  current = tickets.find(t=>t.id===target.dataset.id);
  const t=current;
  $('#number').textContent=t.id;
  $('#information').innerHTML=`
    <h2 id="subject">${escapeText(t.subject)}</h2>
    <div class="tags">${statusBadge(t.status)} ${priority(t)}</div>
    <p class="description">${escapeText(t.description)}</p>
    <dl><dt>Requester</dt><dd>${escapeText(t.requester)}</dd>
    <dt>Category</dt><dd>${escapeText(t.category)}</dd>
    <dt>Impact</dt><dd>${escapeText(t.impact)}</dd></dl>
    <h3>History</h3>${t.history.map(h=>'<div class="history">'+escapeText(h.status)+'<time>'+stamp(h.time)+'</time></div>').join('')}
    <div class="preview"><strong>Support alert preview</strong><p>${escapeText([t.id,t.priority+' priority',t.category,t.impact].join(' · '))}</p><small>Demo only. No email sent.</small></div>`;
  $('#update').elements.status.value=t.status;
  $('#update .warning').textContent='';
  $('#detail').showModal();
}
$('#rows').onclick = $('#events').onclick = showTicket;
$('#new').onclick = ()=>{
  $('#form').reset();
  $('#form .warning').textContent='';
  $('#create').showModal();
  $('#form').elements.requester.focus();
};
document.querySelectorAll('.close').forEach(btn=>btn.onclick=()=>btn.closest('dialog').close());
async function submit(event) {
  event.preventDefault();
  const form=event.currentTarget, add=form.id==='form';
  const data=Object.fromEntries(new FormData(form));
  if (!add) data.id=current.id;
  const submitButton=form.querySelector('[type=submit]');
  if (submitButton.disabled) return;
  submitButton.disabled=true;
  try {
    const {ticket}=await api(add?'create':'update', data);
    form.closest('dialog').close();
    if (add) {clearFilters(); await showActivity(false);}
    else await load();
    toast(ticket.id + (add?' created · '+ticket.priority+' priority':' · '+ticket.status));
  } catch (e) {
    form.querySelector('.warning').textContent=e.message;
  } finally {submitButton.disabled=false;}
}
$('#form').onsubmit=$('#update').onsubmit=submit;
load();
