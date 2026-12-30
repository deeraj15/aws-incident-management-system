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
})({"samples": [{"id": "INC-1010", "requester": "Aisha Patel", "subject": "VPN connection keeps dropping", "description": "The support team loses the VPN connection every few minutes.", "category": "Network", "impact": "Several people", "priority": "Medium", "status": "Open", "history": [{"status": "Open", "secondsAgo": 360}]}, {"id": "INC-1009", "requester": "Rohan Mehta", "subject": "Unable to sign in to payroll", "description": "The payroll portal returns to the sign-in page after I log in.", "category": "Access", "impact": "One person", "priority": "Low", "status": "In progress", "history": [{"status": "Open", "secondsAgo": 1440}, {"status": "In progress", "secondsAgo": 960}]}, {"id": "INC-1008", "requester": "Sara Thomas", "subject": "Suspicious email requesting credentials", "description": "I received a message asking me to verify my password. I did not click the link.", "category": "Security", "impact": "One person", "priority": "High", "status": "Open", "history": [{"status": "Open", "secondsAgo": 2880}]}, {"id": "INC-1007", "requester": "Arjun Nair", "subject": "Laptop screen flickers on startup", "description": "The screen flickers for a few minutes after I start my laptop.", "category": "Hardware", "impact": "One person", "priority": "Low", "status": "Resolved", "history": [{"status": "Open", "secondsAgo": 5580}, {"status": "In progress", "secondsAgo": 5100}, {"status": "Resolved", "secondsAgo": 4620}]}, {"id": "INC-1006", "requester": "Neha Shah", "subject": "Shared drive unavailable", "description": "Employees across all departments cannot reach the shared drive.", "category": "Network", "impact": "Entire company", "priority": "High", "status": "In progress", "history": [{"status": "Open", "secondsAgo": 8700}, {"status": "In progress", "secondsAgo": 8220}]}, {"id": "INC-1005", "requester": "Karan Rao", "subject": "Outlook freezes when opening attachments", "description": "Opening a PDF attachment causes Outlook to stop responding.", "category": "Software", "impact": "One person", "priority": "Low", "status": "Open", "history": [{"status": "Open", "secondsAgo": 13200}]}, {"id": "INC-1004", "requester": "Maya Das", "subject": "Printer offline on the second floor", "description": "The second floor printer shows as offline for the accounts team.", "category": "Hardware", "impact": "Several people", "priority": "Medium", "status": "Resolved", "history": [{"status": "Open", "secondsAgo": 18600}, {"status": "In progress", "secondsAgo": 18120}, {"status": "Resolved", "secondsAgo": 17640}]}, {"id": "INC-1003", "requester": "Dev Singh", "subject": "Unable to update the desktop app", "description": "Three colleagues get the same error during the update.", "category": "Software", "impact": "Several people", "priority": "Medium", "status": "In progress", "history": [{"status": "Open", "secondsAgo": 27000}, {"status": "In progress", "secondsAgo": 26520}]}, {"id": "INC-1002", "requester": "Priya Roy", "subject": "New headset microphone not detected", "description": "The laptop only offers the built-in microphone during calls.", "category": "Hardware", "impact": "One person", "priority": "Low", "status": "Resolved", "history": [{"status": "Open", "secondsAgo": 90600}, {"status": "In progress", "secondsAgo": 90120}, {"status": "Resolved", "secondsAgo": 89640}]}, {"id": "INC-1001", "requester": "Anil Verma", "subject": "Project folder permission denied", "description": "I can open the team drive but cannot access the project folder.", "category": "Access", "impact": "One person", "priority": "Low", "status": "Resolved", "history": [{"status": "Open", "secondsAgo": 100800}, {"status": "In progress", "secondsAgo": 100320}, {"status": "Resolved", "secondsAgo": 99840}]}], "priorities": {"Hardware": {"One person": "Low", "Several people": "Medium", "Entire company": "High"}, "Software": {"One person": "Low", "Several people": "Medium", "Entire company": "High"}, "Network": {"One person": "Low", "Several people": "Medium", "Entire company": "High"}, "Access": {"One person": "Low", "Several people": "Medium", "Entire company": "High"}, "Security": {"One person": "High", "Several people": "High", "Entire company": "High"}, "Other": {"One person": "Low", "Several people": "Medium", "Entire company": "High"}}, "statuses": ["Open", "In progress", "Resolved"]});
