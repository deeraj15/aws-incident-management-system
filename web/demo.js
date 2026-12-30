// build_demo.py bundles these rules and examples into the Pages version only.
"use strict";
(function startDemo(config) {
  const key = 'relay.incidents.v1';
  const start = Date.now();

  function examples() {
    return config.samples.map(t => {
      const history = t.history.map(h => ({
        status: h.status,
        time: new Date(start - h.secondsAgo * 1000).toISOString()
      }));
      return {...t, history, created: history[0].time, updated: history[history.length - 1].time};
    });
  }

  function restore() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(key));
      if (Array.isArray(saved)) return saved;
    } catch { /* Storage can be disabled in private browsing. */ }
    return examples();
  }

  const records = restore();
  function persist() {
    try { sessionStorage.setItem(key, JSON.stringify(records)); }
    catch { /* Keep the in-memory queue usable. */ }
  }
  persist();

  function create(data) {
    const fields = {};
    for (const [name, limit] of Object.entries({requester:60, subject:100, description:1000})) {
      const text = data[name].trim();
      if (!text || text.length > limit) throw new Error('Please enter a valid ' + name + '.');
      fields[name] = text;
    }
    const {category, impact} = data;
    const priority = config.priorities[category]?.[impact];
    if (!priority) throw new Error('Choose a valid category and impact.');
    let id;
    do {
      const n = crypto.getRandomValues(new Uint32Array(1))[0];
      id = 'INC-' + n.toString(16).toUpperCase().padStart(8, '0');
    } while (records.some(t => t.id === id));
    const created = new Date().toISOString();
    const status = config.statuses[0];
    const ticket = {...fields, id, category, impact, priority, status, created, updated:created,
      history:[{status, time:created}]};
    records.unshift(ticket);
    return ticket;
  }

  window.relayDemo = function(action, data) {
    if (action === 'list') return {tickets:[...records]};
    let ticket;
    if (action === 'create') {
      ticket = create(data);
    } else if (action === 'update') {
      ticket = records.find(t => t.id === data.id);
      if (!ticket || !config.statuses.includes(data.status)) throw new Error('Invalid ticket or status.');
      if (ticket.status !== data.status) {
        ticket.status = data.status;
        ticket.updated = new Date().toISOString();
        ticket.history.push({status:ticket.status, time:ticket.updated});
      }
    } else throw new Error('Unknown ticket action.');
    persist();
    return {ticket};
  };
})(/* FIXTURES */);
