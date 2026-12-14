const $=q=>document.querySelector(q), mode=document.documentElement.dataset.mode,
    esc=s=>String(s??'').replace(/[<>"'&]/g,c=>({'<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;','&':'&amp;'}[c])),
    num=(n,d=0)=>Number(n).toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d}),
    euro=n=>num(n)+' €',signed=(n,d=0)=>(n>0?'+':'')+num(n,d),tag=(s,cl='')=>`<span class="tag ${cl}">${s}</span>`,
    issues=c=>c.checks.filter(t=>t.issue),doc=id=>c.docs.find(x=>x.id===id),
    cite=id=>`<button class="cite" onclick="see('${id}')" title="${esc(doc(id).title)}">${id} ↗</button>`,
    status=c=>issues(c).length?tag(`${issues(c).length} à vérifier`,'warn'):tag('4 contrôles passés'),
    trace=(a)=>`<details><summary>Voir le détail du traitement</summary>
    <p class="sub">Similarité lexicale sur les fiches du dossier. Les scores ne sont pas des probabilités.</p>
    ${a.hits.map((h,i)=>`<p>${i+1}. ${cite(h.id)} &nbsp; ${num(h.score,3)} · ${esc(doc(h.id).title)}</p>`).join('')||'Aucune fiche sélectionnée.'}
    <pre>${esc(JSON.stringify({mode:a.mode,source:a.source,question:a.question,prompt:a.prompt_id,duree_ms:a.elapsed_ms,motif:a.reason},null,2))}</pre></details>`,
    views={overview,sources,eval:evaluation}, modal=$('#modal'), actions=new Map()
let c=data.cases[0],view='overview',filter='all',turn=0
function state(){if(!actions.has(c.id))actions.set(c.id,{done:false,notes:'',saved:null});return actions.get(c.id)}
const down='<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M10 2v10m-4-4 4 4 4-4M3 13v4h14v-4"/></svg>'
function render(page=view){
 view=page
 if(modal.open)modal.close()
 document.querySelectorAll('nav button').forEach(b=>{b.classList.toggle('on',b.dataset.go===view);b.setAttribute('aria-pressed',String(b.dataset.go===view))})
 $('#app').innerHTML=views[view]()
}
function jump(page){render(page);window.scrollTo(0,0)}
function choose(i){c=data.cases[i];render()}
function pop(title,body,section=c.name+' · '+c.id){
 ++turn
 modal.innerHTML=`<div class="dtop between"><div><div class="kicker">${esc(section)}</div><h2 id="modal_title">${esc(title)}</h2></div><button class="close" onclick="modal.close()" aria-label="Fermer">×</button></div><div class="dbody">${body}</div>`
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
 modal.querySelector('.close').focus({preventScroll:true})
}
modal.addEventListener('click',e=>{if(e.target===modal&&e.clientX<modal.getBoundingClientRect().left)modal.close()})
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>jump(b.dataset.go))
function guide(){
 pop("Découvrir Folio en 90 secondes",`<p>Le conseiller prépare une demande de crédit professionnel. Les quatre sociétés et leurs justificatifs sont fictifs. L’Insee, la Banque de France et l’EBA fournissent les repères publics.</p>
 <div class="item"><h3>01 &nbsp; Refaire le calcul</h3><p>Ouvrez Atelier Orbe, puis « Vérifier les pièces ». Comparez le devis au prêt et à l’apport. Retrouvez l’origine des 15 000 € d’écart.</p></div>
 <div class="item"><h3>02 &nbsp; Préparer le rendez-vous</h3><p>Dans l’assistant, passez des pièces aux délais clients. Le délai s’allonge de 18 jours. Relisez la question proposée. Essayez ensuite la demande de décision.</p></div>
 <div class="item"><h3>03 &nbsp; Vérifier et partager</h3><p>Relisez la note et téléchargez-la. Les alertes restent visibles. Comparez avec Studio Azurine, puis consultez les quatre erreurs dans Évaluation.</p></div>
 <div class="note">${mode==='replay'?'Vous consultez les résultats enregistrés d’exécutions locales. Les questions guidées sont disponibles sans connexion. Le serveur Python du dépôt permet de poser ses propres questions.':mode==='local'?'Génération locale activée pour les questions libres.':'Recherche documentaire locale sans génération pour les questions libres.'} Votre relecture reste en mémoire jusqu’au rechargement de la page.</div>
 <div class="actions"><button class="primary" onclick="c=data.cases[0];jump('overview')">Explorer le premier dossier →</button></div>`,'Dossier crédit augmenté')
}
function side(){
 return `<aside><div class="kicker">Portefeuille &nbsp; / &nbsp; 04</div>
 <div class="caseList">${data.cases.map((d,i)=>`<button class="case ${c===d?'on':''}" aria-pressed="${c===d}" onclick="choose(${i})"><strong>${esc(d.name)}</strong><small>${d.sectorName}</small><span class="row"><span>${euro(d.amount)}</span><span aria-label="${issues(d).length} alertes"><i class="dot ${issues(d).length?'':'ok'}"></i>${issues(d).length||'✓'}</span></span></button>`).join('')}</div>
 <div class="sidefoot"><strong>Arrêté au 31 octobre 2026</strong><p>Les données publiques sont figées à cette date.</p><p><span class="dot"></span> Point à vérifier</p><p><span class="dot ok"></span> Contrôles passés</p></div></aside>`
}
function metric(label,value,detail,id,cl=''){
 return `<button class="metric" onclick="see('${id}')"><span>${label} ↗</span><strong>${value}</strong><small class="${cl}">${detail}</small></button>`
}
function chart(d){
 const series=d.series,vals=series.map(x=>x[1]),last=vals.at(-1),delta=last-vals.at(-2)
 const lo=Math.floor(Math.min(100,...vals))-1,hi=Math.ceil(Math.max(100,...vals))+1
 const X=i=>12+367*i/11,Y=v=>18+96*(hi-v)/(hi-lo)
 const points=vals.map((v,i)=>`${X(i)},${Y(v)}`).join(' ')
 return `<section class="panel"><div class="between"><h2>Climat des affaires</h2>${tag('Insee · '+c.sectorName,'gray')}</div>
 <div class="row" style="margin:15px 0 4px"><strong class="large">${num(last,1)}</strong>${tag(signed(delta,1)+' pt'+(Math.abs(delta)>=2?'s':'')+' sur un mois',delta<0?'warn':'')}</div>
 <p class="explain">Octobre 2026 · Moyenne de longue période = 100</p>
 <div class="chart"><svg viewBox="0 0 395 143" role="img" aria-label="Évolution du climat des affaires sur douze mois, indice Insee">
 <defs><linearGradient id="shade" x2="0" y2="1"><stop stop-color="#278c78" stop-opacity=".19"/><stop offset="1" stop-color="#278c78" stop-opacity=".015"/></linearGradient></defs>
 <path d="M12 116 L${points.split(' ').join(' L')} L379 116Z" fill="url(#shade)"/>
 <line x1="12" x2="382" y1="${Y(100)}" y2="${Y(100)}" stroke="#90a5a2" stroke-dasharray="4 4"/>
 <polyline points="${points}" fill="none" stroke="#147663" stroke-width="2.7" stroke-linejoin="round"/>
 ${series.map(([m,v],i)=>`<circle cx="${X(i)}" cy="${Y(v)}" r="${i===11?5.5:3.2}" fill="#126757" stroke="white" stroke-width="1.5"><title>${m} · ${num(v,1)}</title></circle>`).join('')}
 <text x="12" y="136">Nov. 25</text><text x="110" y="136">Févr.</text><text x="213" y="136">Mai</text><text x="302" y="136">Août</text><text x="382" text-anchor="end" y="136">Oct.</text>
 </svg></div>
 <div class="bottom"><button class="text" onclick="see('${d.id}')">Consulter les 12 observations →</button></div></section>`
}
function compare(){
 const m=c.metrics, max=Math.max(m.total,c.quote), has=issues(c),gap=m.gap
 const heading=gap?`${euro(Math.abs(gap))} à justifier`:has.length===2?'Deux pièces à revoir':has.length?'Relevés à demander':'Montants concordants'
 const tip=gap?'Le prêt et l’apport dépassent le montant du devis.':has.length?has.map(x=>x.detail).join(' '):'Les pièces prévues sont présentes. Le conseiller doit encore les relire.'
 return `<section class="panel"><div class="between"><h2>Contrôle du dossier</h2>${status(c)}</div>
 <div class="lead">${heading}</div><p class="explain">${tip}</p>
 <div class="plot">
 <div class="between"><span>Plan de financement HT</span><b>${euro(m.total)}</b></div>
 <div class="track"><i style="width:${100*c.amount/max}%"></i><i style="width:${100*c.equity/max}%"></i></div>
 <div class="legend"><span><i class="key"></i>Prêt ${euro(c.amount)}</span><span><i class="key light"></i>Apport ${euro(c.equity)}</span></div>
 <div class="between" style="margin-top:13px"><span>Devis HT</span><b>${euro(c.quote)}</b></div>
 <div class="track"><i class="one" style="width:${100*c.quote/max}%"></i>${gap>0?`<i class="striped" style="width:${100*gap/max}%"></i>`:''}</div>
 </div><div class="bottom between"><button class="text" onclick="inspect()">Vérifier les pièces →</button><div class="mini">${cite('DEM')}${cite('PIECES')}</div></div></section>`
}
function overview(){
 const m=c.metrics,a=c.traces[0],s=state()
 return `<div class="work">${side()}<main><div class="mast between"><div>
 <div class="kicker">Crédit pro &nbsp; / &nbsp; ${c.id} &nbsp; · &nbsp; Entreprise fictive</div>
 <h1>${esc(c.name)}</h1><p>${esc(c.project)} · ${c.months} mois</p></div>
 <div class="actions"><button class="secondary" onclick="assistant()">Assistant IA</button><button class="primary" onclick="review()">${down} ${s.done?'Note relue':'Relire et exporter'}</button></div></div>
 <section class="kpis panel">
 ${metric('Prêt demandé',euro(c.amount),'Apport de '+euro(c.equity),'DEM')}
 ${metric('CA 2025',euro(c.sales[1]),signed(m.growth,1)+' % sur un an','CPT',m.growth<0?'amber':'green')}
 ${metric('Trésorerie 2025',euro(c.cash[1]),signed(m.delta_cash)+' € sur un an','FLUX',m.delta_cash<0?'amber':'green')}
 ${metric('Délai client 2025',c.days[1]+' jours',signed(m.delta_days)+' jours sur un an','FLUX',m.delta_days>0?'amber':'green')}</section>
 <div class="split">${compare()}${chart(doc('CL-'+c.sector))}</div>
 <section class="panel prompt"><div class="between"><div><div class="kicker">Préparer l’entretien &nbsp; / &nbsp; ${a.question?'Question générée par Qwen':'Relecture requise'}</div>
 <p class="speech">${esc(s.saved||a.question||'Aucune relance validée automatiquement. Consultez le justificatif.')}</p>
 <div class="row">${cite(s.ref||a.source)}<span class="sub">${s.saved?'Relance retenue pour la note':'Sortie enregistrée · à relire avant utilisation'}</span></div>
 </div><button class="secondary" onclick="assistant()">Explorer les questions →</button></div></section>
 <section class="panel" style="margin-top:17px"><div class="between"><h2>Analyse économique</h2><div class="mini">${cite('CPT')}${cite('FLUX')}</div></div>
 <div class="wrap list"><table><thead><tr><th>Indicateur</th><th>2024</th><th>2025</th><th>Évolution</th></tr></thead><tbody>
 ${[['Chiffre d’affaires',c.sales],['Résultat d’exploitation',c.profit],['Marge d’exploitation',m.margins],['Trésorerie à la clôture',c.cash],['Délai de paiement client',c.days]].map(([k,v],i)=>`<tr><td>${k}</td>${v.map(n=>`<td>${i===2?num(n,1)+' %':i===4?n+' j':euro(n)}</td>`).join('')}<td>${signed(v[1]-v[0],i===2?1:0)} ${i===2?'pt':i===4?'j':'€'}</td></tr>`).join('')}
 </tbody></table></div><div class="note">${analysisText()}</div>
 <div class="between"><button class="text" onclick="jump('sources')">Repères de crédit et règles de vérification →</button>${cite('BDF-TAUX')}</div></section>
 </main></div>`
}
function analysisText(){
 const m=c.metrics
 return `Entre 2024 et 2025, les ventes ${m.growth>0?'progressent':'reculent'} de ${num(Math.abs(m.growth),1)} %. La trésorerie ${m.delta_cash<0?'diminue':'augmente'} de ${euro(Math.abs(m.delta_cash))} et les clients paient en moyenne ${Math.abs(m.delta_days)} jours plus ${m.delta_days>0?'tard':'tôt'}. Les comptes seuls ne permettent pas d’en établir la cause.`
}
function inspect(){
 pop('Vérifier les pièces',`<p>${euro(c.amount)} de prêt + ${euro(c.equity)} d’apport = <b>${euro(c.metrics.total)}</b>. Le devis est de <b>${euro(c.quote)} HT</b>.</p>
 ${c.checks.map(x=>`<div class="item"><div class="between"><strong>${esc(x.title)}</strong>${x.issue?tag('À vérifier','warn'):tag('Contrôle passé')}</div><p style="margin-top:8px">${esc(x.detail)}</p>${x.issue?`<p class="amber">${esc(x.action)}</p>`:''}<div class="mini">${x.refs.map(cite).join('')}</div></div>`).join('')}
 <p class="note">Règles fictives appliquées le 31/10/2026. La présence d’une pièce ne permet pas de confirmer son authenticité.</p>
 <div class="actions"><button class="secondary" onclick="assistant()">Voir les questions</button><button class="primary" onclick="review()">Relire la note →</button></div>`)
}
function evidence(d){
 return `<div class="mini">${tag(d.url?'Publication publique':'Simulation',d.url?'':'gray')}<span class="sub">${esc(d.source)} · ${esc(d.period)}</span></div>
 <p style="margin:14px 0">${esc(d.text)}</p>
 ${d.url?`<a href="${esc(d.url)}" target="_blank" rel="noopener">Ouvrir la publication du ${d.date.split('-').reverse().join('/')} ↗</a>`:''}
 ${d.series.length?`<details open><summary>Indice mensuel · moyenne 100</summary><table>${d.series.map(([t,y])=>`<tr><td>${t}</td><td>${num(y,1)}</td></tr>`).join('')}</table></details>`:''}`
}
function see(id){
 const d=doc(id)
 pop(d.title,`${evidence(d)}<div class="actions"><button class="secondary" onclick="modal.close()">Retour</button><button class="primary" onclick="jump('sources')">Toutes les sources →</button></div>`,c.name+' / '+d.id)
}
function sources(){
 return `<main class="full"><div class="between"><div><div class="kicker">Corpus au 31 octobre 2026</div><h1>Pièces et références</h1></div>
 <select aria-label="Dossier" onchange="choose(this.selectedIndex)">${data.cases.map(x=>`<option ${c===x?'selected':''}>${x.id} · ${esc(x.name)}</option>`).join('')}</select></div>
 <p class="explain">Le conseiller consulte les pièces de son dossier et les références publiques disponibles à cette date. Les statistiques agrégées ne prédisent ni le taux proposé ni la décision de la banque.</p>
 <div style="margin-top:20px"><label for="find">Rechercher dans les neuf fiches du dossier</label><input id="find" type="search" oninput="findDocs(this.value)" placeholder="Ex. devis, trésorerie, Banque de France…" maxlength="120"><span class="sub" id="matches" aria-live="polite"></span></div>
 ${[['Documents de l’entreprise',d=>d.kind==='client'],['Conjoncture et crédit',d=>['climat','credit','acces'].includes(d.kind)],['Règles et guide de vérification',d=>['policy','guide'].includes(d.kind)]].map(([label,filter])=>`<section class="panel"><h2>${label}</h2>${c.docs.filter(filter).map(d=>`<details><summary><span class="cite">${d.id}</span> &nbsp;${esc(d.title)}</summary><div style="padding-top:12px">${evidence(d)}</div></details>`).join('')}</section>`).join('')}
 <div class="actions" style="margin-top:16px"><button class="secondary" onclick="jump('overview')">← Dossier</button><button class="primary" onclick="assistant()">Interroger les fiches</button></div></main>`
}


function findDocs(q){
 const normalize=v=>v.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
 const tokens=normalize(q.trim()).split(/\s+/)
 let matches=0
 document.querySelectorAll('section>details').forEach(el=>{
  const text=normalize(el.textContent)
  el.hidden=!tokens.every(t=>text.includes(t))
  if(!el.hidden)matches++
  el.open=!!q.trim()&&!el.hidden
 })
 document.querySelectorAll('section.panel').forEach(s=>s.hidden=!s.querySelector(':scope>details:not([hidden])'))
 $('#matches').textContent=q.trim()?matches+' fiche(s) sur 9. Recherche par mots, sans génération.':''
}
let currentAnswer
function assistant(i=0){
 const names=['Pièces','Délais clients','Activité','Conjoncture','Décision']
 const top=mode==='replay'?'Parcours enregistré · Qwen local':mode==='local'?'Questions libres · Qwen local':'Questions libres · recherche seule'
 const free=mode==='replay'?`<details><summary>Comment poser une question libre ?</summary><p>Cette version légère rejoue les traces du modèle. Pour lancer la recherche sur d’autres questions, ouvrez le <a href="https://github.com/tchatchoualionel30/dossier-credit-augmente" target="_blank" rel="noopener">projet Python</a> et exécutez <code>python app.py</code>. L’option <code>--llm</code> utilise Qwen après installation.</p></details>`:
 `<form id="free"><label for="query">Question libre sur le dossier fictif</label><div class="row"><input id="query" placeholder="Quel est le montant du prêt demandé ?" required minlength="3" maxlength="260"><button class="primary">Chercher</button></div><p class="sub">Aucune donnée personnelle. Mode ${mode==='local'?'modèle local':'recherche sans modèle'}.</p></form>`
 pop('Assistant du conseiller',`
 ${mode==='replay'?'':free}<p class="sub">Questions guidées · résultats enregistrés</p>
 <div class="mini">${names.map((n,j)=>`<button class="chip ${i===j?'on':''}" onclick="assistant(${j})">${n}</button>`).join('')}</div>
 <div id="reply" aria-live="polite"></div>${mode==='replay'?free:''}`,c.name+' / '+top)
 showAnswer(c.traces[i])
 if(mode!=='replay')$('#free').onsubmit=async e=>{
   e.preventDefault()
   const handle=++turn
   const query=$('#query').value.trim()
   $('#reply').innerHTML='<p class="note">Recherche en cours… Le premier chargement du modèle peut prendre quelques instants.</p>'
   document.querySelectorAll('#modal .chip').forEach(x=>x.classList.remove('on'))
   try{
    const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:c.id,query})})
    if(!r.ok)throw Error()
    const result=await r.json()
    if(handle===turn)showAnswer(result)
   }catch{if(handle===turn)$('#reply').innerHTML='<p class="note warn">Requête indisponible. Vérifiez le serveur ou attendez la fin de la recherche précédente.</p>'}
 }
}
function showAnswer(a){
 currentAnswer=a
 $('#reply').innerHTML=`<h3>${esc(a.query)}</h3>
 ${a.source?`<div class="between"><span class="kicker">Extrait de la fiche</span>${cite(a.source)}</div><p style="margin-top:7px">${esc(a.answer)}</p>`:`<div class="note warn"><strong>Abstention</strong><br>${esc(a.answer)} La décision appartient à l’établissement et à ses équipes.</div>`}
 ${a.question?`<div class="note"><div class="kicker">Relance générée · à relire</div><h3 style="margin:8px 0">${esc(a.question)}</h3>
 <button class="text" onclick="saveQuestion()">Retenir pour ma note →</button></div>`:a.source?`<div class="note warn">${esc(a.reason)}. Seul l’extrait est proposé.</div>`:''}
 ${trace(a)}`
}
function saveQuestion(){
 const s=state()
 s.saved=currentAnswer.question;s.ref=currentAnswer.source;s.done=false
 render('overview')
 review()
}
function sheet(){
 const s=state(),m=c.metrics
 return {dossier:c.id,entreprise:c.name,arrete:'2026-10-31',simulation:true,
  statut:issues(c).length?'À compléter':s.done?'Note relue':'Brouillon',
  relecture:s.done,objet:c.project,duree_mois:c.months,pret_eur:c.amount,apport_eur:c.equity,
  devis_ht_eur:c.quote,ecart_eur:m.gap,analyse:analysisText(),controles:c.checks.map(x=>({...x,action:x.issue?x.action:null})),
  relance_retenue:s.saved,source_relance:s.ref||null,annotation:s.notes,
  references:c.docs.map(({id,title,source,period,text,url})=>({id,title,source,period,text,url})),
  avertissement:"Exemple fictif, aucune décision d’octroi. Règle interne simulée."}
}
function report(n){
 return [`FOLIO   /   NOTE DE PRÉPARATION   /   ${n.dossier}`,`${n.entreprise}  ·  31 octobre 2026  ·  ${n.statut}`,
  n.avertissement,`Relecture confirmée : ${n.relecture?'oui':'non'}`,
  `\nPROJET  [DEM]  ${n.objet} sur ${n.duree_mois} mois`,
  `Prêt ${euro(n.pret_eur)} + apport ${euro(n.apport_eur)}. Devis HT ${euro(n.devis_ht_eur)} [PIECES]. Écart ${euro(n.ecart_eur)}.`,
  '\nACTIVITÉ  [CPT, FLUX]',n.analyse,
  '\nCONJONCTURE  [CL-'+c.sector+']',doc('CL-'+c.sector).text,
  '\nCONTRÔLES DE PRÉPARATION  [POL, DEM, PIECES]',
  ...n.controles.map(t=>`${t.issue?'À VÉRIFIER':'Contrôle passé'} · ${t.title} — ${t.detail} ${t.action||''}`),
  '\nENTRETIEN',n.relance_retenue?`${n.relance_retenue} [${n.source_relance}, suggestion IA retenue]`:'Aucune suggestion sélectionnée.',
  'Annotation du conseiller : '+(n.annotation||'—'),
  '\nFICHES ET SOURCES',...n.references.map(d=>`[${d.id}] ${d.title} · ${d.source}, ${d.period}\n${d.text}${d.url?'\n'+d.url:''}`)].join('\n')
}
function review(){
 const s=state(),g=issues(c)
 pop('Note de préparation',`${g.length?`<div class="note warn"><b>Dossier à compléter</b><br>${g.map(x=>esc(x.action)).join('<br>')}<br>Les réserves resteront sur l’export, même après relecture.</div>`:tag('Aucune anomalie sur les quatre contrôles')}
 <h3>${esc(c.project)} · ${euro(c.amount)} sur ${c.months} mois</h3>
 <p>${analysisText()}</p><div class="mini">${cite('CPT')}${cite('FLUX')}</div>
 <h3>Conjoncture</h3><p>${esc(doc('CL-'+c.sector).text)}</p>
 <h3>Question retenue</h3><p>${s.saved?esc(s.saved):'Aucune relance ajoutée à la note.'}</p>
 <button class="text" onclick="assistant()">Choisir une relance →</button>
 ${s.saved?'<button class="text" style="margin-left:20px" onclick="state().saved=null;state().ref=null;state().done=false;render();review()">Retirer</button>':''}
 <div style="margin-top:18px"><label for="notes">Annotation du conseiller · données fictives uniquement</label>
 <textarea id="notes" maxlength="600" placeholder="Point à aborder en rendez-vous…">${esc(s.notes)}</textarea></div>
 <label class="check"><input id="check" type="checkbox" ${s.done?'checked':''}>J’ai relu cette note et les points en suspens.</label>
 <p class="sub">Export de travail uniquement. La relecture ne vaut pas accord de crédit. Aucun commentaire n’est envoyé.</p>
 <div class="actions"><button class="secondary" onclick="download('json')">${down} JSON</button>
 <button class="primary" onclick="download('txt')">${down} Note texte</button></div>`)
 $('#notes').oninput=e=>{s.notes=e.target.value;s.done=false;$('#check').checked=false}
 $('#check').onchange=e=>{s.done=e.target.checked}
 modal.addEventListener('close',()=>{if(!modal.open)render()},{once:true})
}
function download(ext){
 const n=sheet()
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([ext==='txt'?report(n):JSON.stringify(n,null,2)],{type:ext==='txt'?'text/plain;charset=utf-8':'application/json'}))
 a.download='Folio-'+c.id+'-'+(issues(c).length?'a-completer':state().done?'relu':'brouillon')+'.'+ext
 modal.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function evaluation(){
 const e=data.evaluation
 const labels=[['top1','Bonne fiche en tête'],['top3','Dans les trois premières'],['abstention','Abstentions hors sujet']]
 const traces=data.cases.flatMap(x=>x.traces)
 const summarize=(t,k,n)=>`${Math.round(t[k]*n)}/${n} · ${num(100*t[k],1)} %`
 const bad=x=>x.expected?x.hybrid.rank!==1:!!x.hybrid.hits.length
 const shown=e.details.filter(x=>filter==='all'||filter==='errors'&&bad(x)||x.case_id===filter)
 return `<main class="full"><div class="kicker">Banc de test / ${e.n_cases} dossiers fictifs</div><h1>La bonne fiche en premier ?</h1>
 <p>Sur ${e.n_answerable} questions documentées, la recherche enrichie retrouve la source attendue en tête <strong>${Math.round(e.hybrid.top1*e.n_answerable)} fois</strong>, contre ${Math.round(e.baseline.top1*e.n_answerable)} pour les mots seuls. Les ${e.n_out_of_scope} questions hors sujet sont évaluées séparément.</p>
 <div class="split">${[['baseline','Mots seuls'],['hybrid','Mots, fragments et synonymes']].map(([key,title])=>`<div class="panel bars"><h2>${title}</h2>${labels.map(([k,label])=>`<div class="between"><span>${label}</span><b>${summarize(e[key],k,k==='abstention'?e.n_out_of_scope:e.n_answerable)}</b></div><div class="track"><i class="${key==='baseline'?'one':''}" style="width:${100*e[key][k]}%"></i></div>`).join('')}</div>`).join('')}</div>
 <div class="note warn">Ce test porte sur la recherche de sources, sans évaluer la véracité des textes générés. Les questions ont été conçues avec le corpus. Une réponse sur le chiffre d’affaires à l’étranger a révélé une limite du moteur. Le graphe bloque désormais cette demande avant la recherche.</div>
 <section class="panel"><div class="between"><h2>Relances du modèle local</h2>${tag('Qwen2.5 · 1,5 Md')}</div>
 <p style="margin-top:10px">Sur ${traces.filter(a=>a.source).length} générations, ${traces.filter(a=>a.mode==='llm').length} relances passent les contrôles automatiques. Les ${traces.filter(a=>!a.source).length} demandes de décision sont écartées avant l’appel du modèle. Le conseiller doit encore vérifier que chaque formulation est utile et fidèle à la pièce.</p>
 <details><summary>Voir les sorties par dossier</summary><div class="wrap"><table><thead><tr><th>Dossier</th><th>Fiche</th><th>Proposition ou motif</th><th>Durée locale</th></tr></thead><tbody>${traces.map(a=>`<tr><td>${a.case_id}</td><td>${a.source||'—'}</td><td>${esc(a.question||a.reason||'Abstention')}</td><td>${num(a.elapsed_ms/1000,2)} s</td></tr>`).join('')}</tbody></table></div><p class="sub">Temps du graphe sur le poste de test, chargement initial inclus au premier appel. Aucun temps humain de référence n’a été mesuré.</p></details></section>
 <section class="panel"><div class="between tools"><h2>${shown.length} questions affichées</h2><select aria-label="Filtrer les résultats" onchange="filter=this.value;render()">${[['all','Toutes les questions'],['errors','Erreurs de la recherche enrichie'],...data.cases.map(x=>[x.id,x.name])].map(([k,l])=>`<option value="${k}" ${filter===k?'selected':''}>${esc(l)}</option>`).join('')}</select></div>
 <div class="wrap list"><table><thead><tr><th>Cas</th><th>Question</th><th>Attendu</th><th>Mots seuls</th><th>Enrichie</th></tr></thead><tbody>${shown.map(x=>`<tr class="${bad(x)?'miss':''}"><td>${x.case_id}</td><td>${esc(x.query)}</td><td>${x.expected||'Abstention'}</td><td>${x.baseline.hits[0]?.id||'Abstention'}</td><td>${x.hybrid.hits[0]?.id||'Abstention'}</td></tr>`).join('')}</tbody></table></div>
 </section></main>`
}
render()
