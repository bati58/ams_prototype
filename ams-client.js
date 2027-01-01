// ams-client.js  |  Load before app.js or use require() in Node.
class AMSClient {
  constructor(actor, dataset = 'sample', options = {}) {
    if (!/^[A-Z][A-Z0-9]{2,19}$/.test(actor) ||
        !['sample', 'example'].includes(dataset)) throw new TypeError('Unknown role or sample');
    this.actor = actor;
    this.dataset = dataset;
    this.people = options.people;
    this.transport = options.fetch || parent.amsPortable.api;
    this.makeID = options.id || (() => parent.amsPortable.uid());
    this.version = null;
    this.series = null;
    this.busy = false;
    this.pending = null;
  }

  refresh(desk) {
    return this.send({actor: this.actor, dataset: this.dataset, action: 'view',
      ...(desk?{desk,...(this.series?{series:this.series}:{})}:{})});
  }

  change(action, data) {
    if (this.busy) throw new Error('Save in progress');
    if (!this.version) throw new Error('Refresh this screen before saving');
    if (this.pending) throw new Error('Retry the previous save or refresh to check its outcome');
    if (!action || action === 'view') throw new Error('A change is required');
    // Use the generation the form opened against, including for support and reset.
    data = {...data, series: data?.series ?? this.series};
    const json = JSON.stringify({actor: this.actor, dataset: this.dataset,
      action, data, version: this.version, requestId: this.makeID()});
    this.pending = json;
    return this.send(null, json);
  }

  retry() {
    if (!this.pending) throw new Error('No pending save');
    return this.send(null, this.pending);
  }

  async send(read, save) {
    if (this.busy) throw new Error('Request in progress');
    this.busy = true;
    try {
      const response = await this.transport('/api', {
        method: 'POST', cache: 'no-store',
        headers: {'Content-Type': 'application/json'},
        body: save || JSON.stringify(read)
      });
      const result = await response.json();
      if (!response.ok) {
        if (response.status >= 400 && response.status < 500 && save) this.pending = null;
        if ([403, 409].includes(response.status)) this.version = null;
        const error = new Error(result.error || 'Request failed');
        error.status = response.status;
        error.kind = result.kind;
        throw error;
      }
      if (result.actor !== this.actor || result.dataset !== this.dataset ||
          typeof result.version !== 'string' || !result.version ||
          typeof result.series !== 'string' || !result.series) {
        this.version = null;
        throw new Error('Unexpected response. Reload this sample');
      }
      if (this.people && result.people) Object.assign(this.people, result.people);
      this.version = result.version;
      this.series = result.series;
      this.pending = null;
      return result;
    } finally {
      this.busy = false;
    }
  }
}
if (typeof module !== 'undefined') module.exports = AMSClient;
else globalThis.AMSClient = AMSClient;
