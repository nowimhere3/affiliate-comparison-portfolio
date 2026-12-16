/* Local comparison controls. All facts and links exist in HTML without JS. */
(() => {
  const by = id => document.getElementById(id);
  const root = by('matrix-controls');
  if (!root) return;
  const body = by('provider-rows');
  const rows = [...body.rows];
  const lookup = new Map(rows.map(row => [row.dataset.provider, row]));
  const search = by('provider-search'), kind = by('provider-type'), sort = by('provider-sort');
  const pairA = by('pair-a'), pairB = by('pair-b'), pair = by('pair-result'), message = by('pair-message');
  const labels = [...body.closest('table').tHead.rows[0].cells].slice(1).map(cell => cell.textContent);
  root.hidden = false;
  function refresh() {
    const q = search.value.trim().toLocaleLowerCase();
    const ordered = [...rows];
    if (sort.value !== 'editor') ordered.sort((a,b) => a.dataset.name.localeCompare(b.dataset.name) * (sort.value === 'az' ? 1 : -1));
    for (const row of ordered) {
      row.hidden = !!((q && !row.dataset.name.toLocaleLowerCase().includes(q)) || (kind.value && !row.dataset.kind.split(' ').includes(kind.value)));
      body.append(row);
    }
    const count = rows.filter(row => !row.hidden).length;
    by('provider-count').textContent = count ? count + ' of ' + rows.length + ' providers shown.' : 'No matching providers. Clear the filters or try another name.';
  }
  search.addEventListener('input', refresh);
  kind.addEventListener('change',refresh);
  sort.addEventListener('change',refresh);
  by('filter-reset').addEventListener('click',() => { search.value='';kind.value='';sort.value='editor';refresh();search.focus(); });
  function node(tag,text,role) {
    const n=document.createElement(tag);
    if (text) n.textContent=text;
    if (role) n.setAttribute('role',role);
    return n;
  }
  by('compare-pair').addEventListener('click',() => {
    if (!pairA.value || !pairB.value || pairA.value === pairB.value) {
      pair.hidden=true;
      message.textContent='Choose two different providers.';
      return;
    }
    const two=[lookup.get(pairA.value),lookup.get(pairB.value)];
    const heading=node('h3',two.map(r=>r.dataset.name).join(' vs '));
    heading.tabIndex=-1;
    const close=node('button','Close comparison');
    close.type='button';close.className='btn-alt';
    close.onclick=()=>{pair.hidden=true;message.textContent='Pair comparison closed.';by('compare-pair').focus()};
    const table=node('table',null,'table');table.className='pair-table';
    const head=node('thead',null,'rowgroup');
    const headRow=node('tr',null,'row');
    ['Feature',...two.map(r=>r.dataset.name)].forEach(title=>{const h=node('th',title,'columnheader');h.scope='col';headRow.append(h);});
    head.append(headRow);table.append(head);
    const tbody=node('tbody',null,'rowgroup');
    labels.forEach((title,i)=>{
      const tr=node('tr',null,'row');
      const th=node('th',title,'rowheader');
      th.scope='row';tr.append(th);
      for (const r of two) {
        const td=node('td',null,'cell');td.append(r.cells[i+1].firstElementChild.cloneNode(true));tr.append(td);
      }
      tbody.append(tr);
    });
    table.append(tbody);pair.replaceChildren(heading,table,close);pair.hidden=false;message.textContent='Pair comparison ready.';heading.focus();
  });
  for (const control of [pairA,pairB]) control.addEventListener('change',()=>{if(!pair.hidden){pair.hidden=true;message.textContent='Selection changed. Compare the new pair.';}});
  refresh();
})();


/* The single-file preview keeps reviews and guides as inline disclosures. */
(() => {
  for (const link of document.querySelectorAll('a[href^="#page-"],a[href^="#guide-"]')) {
    const target = document.getElementById(link.hash.slice(1));
    if (target?.tagName === 'DETAILS') link.addEventListener('click', () => {target.open = true;});
  }
})();
