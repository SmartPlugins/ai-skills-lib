/* Measure a song while it plays in a browser tab. Stores numbers only, never audio.

   1. Load the video page fresh, then run this whole file with the browser's JavaScript tool.
   2. Run:  await songProbe.start({from: 0})        Resets old data and starts playback.
      Check status().ad. An ad holds measuring back, so allow extra waiting time.
   3. Wait in real time (a 6 minute song takes 6 minutes). The tab's sound is silent meanwhile;
      reloading the page brings it back. Tell the user this before starting.
   4. Run:  songProbe.report()                      Stops playback and returns the results.
      Check "covered" before calling the result the whole song. For another passage, run
      start({from, to}) and report() again; compare a sparse passage for the vocal range.

   Collection stops at the end, at "to", or when the page autoplays into another video.
   If every level is 0, the site protects its audio: ask the user for a file instead. */
window.songProbe = (() => {
  const N = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
  const name = m => N[((Math.round(m) % 12) + 12) % 12] + (Math.floor(Math.round(m) / 12) - 1);
  let ctx, v, big, small, B, S, prev, prevA, tick, rows, wide, key, stopAt, done;
  const buf = new Float32Array(1024);
  const pageKey = () => location.hostname + location.pathname + (new URLSearchParams(location.search).get('v') || '');
  const ad = () => !!document.querySelector('.ad-showing');

  function wire() {
    v = [...document.querySelectorAll('video,audio')].sort((a, b) => (b.duration || 0) - (a.duration || 0))[0];
    if (!v) throw new Error('No video or audio element on this page');
    ctx = new AudioContext();
    const src = ctx.createMediaElementSource(v);
    big = ctx.createAnalyser(); big.fftSize = 16384; big.smoothingTimeConstant = 0;
    small = ctx.createAnalyser(); small.fftSize = 2048; small.smoothingTimeConstant = 0;
    B = new Float32Array(big.frequencyBinCount); S = new Float32Array(small.frequencyBinCount);
    const sp = ctx.createScriptProcessor(1024, 2, 1);
    src.connect(big); src.connect(small); src.connect(sp); sp.connect(ctx.destination);
    api._keep = sp;
    let hx = 0, hy = 0; const a = Math.exp(-2 * Math.PI * 140 / ctx.sampleRate);
    sp.onaudioprocess = e => {
      if (done || !rows || v.paused || ad()) return;
      if (pageKey() !== key || v.currentTime >= stopAt) { done = true; v.pause(); return; }
      const L = e.inputBuffer.getChannelData(0), R = e.inputBuffer.getChannelData(1), n = 256;
      buf.copyWithin(0, n); let e2 = 0;
      for (let i = 0; i < n; i++) { let s = 0;
        for (let k = 0; k < 4; k++) { const x = (L[i*4+k] + R[i*4+k]) / 2; hy = a * (hy + x - hx); hx = x; s += hy; e2 += x * x; }
        buf[1024 - n + i] = s / 4; }
      small.getFloatFrequencyData(S); let flux = 0, acc = 0; const cur = new Float32Array(S.length), curA = new Float32Array(S.length);
      for (let i = 1; i < S.length; i++) { const m = 10 ** (Math.max(S[i], -100) / 20); cur[i] = Math.log1p(1000 * m); curA[i] = Math.sqrt(m); if (prev) { flux += Math.max(0, cur[i] - prev[i]); acc += Math.max(0, curA[i] - prevA[i]); } }
      prev = cur; prevA = curA;
      rows.push([v.currentTime, flux, Math.sqrt(e2 / 1024), pitch(), acc]);
      if (tick++ % 4 === 0) { big.getFloatFrequencyData(B); wide.push(semitones()); }
    };
  }
  function pitch() {
    const fs = ctx.sampleRate / 4, lo = Math.floor(fs / 700), hi = Math.ceil(fs / 90), W = 512, o = 1024 - W, c = [];
    for (let l = lo; l <= hi; l++) { let x = 0, p = 0, q = 0;
      for (let i = 0; i < W; i++) { const g = buf[o+i], h = buf[o+i-l]; x += g*h; p += g*g; q += h*h; }
      c.push(x / Math.sqrt(p * q + 1e-12)); }
    const top = Math.max(...c); if (top < 0.82) return 0;
    for (let i = 1; i < c.length - 1; i++) if (c[i] > 0.9 * top && c[i] > c[i-1] && c[i] >= c[i+1]) return 69 + 12 * Math.log2(fs / (i + lo) / 440);
    return 0;
  }
  function semitones() {
    const bw = ctx.sampleRate / 16384, r = [];
    for (let m = 33; m <= 84; m++) { const k = Math.round(440 * 2 ** ((m - 69) / 12) / bw); r.push(10 ** (Math.max(B[k-1], B[k], B[k+1], -100) / 10)); }
    return r;
  }
  function chroma(lo, hi) {
    const c = Array(12).fill(0);
    for (const s of wide) { const part = s.slice(lo - 33, hi - 32), t = part.reduce((x, y) => x + y, 0); if (t > 1e-7) part.forEach((x, i) => c[(i + lo) % 12] += x / t); }
    const t = Math.max(...c) || 1;
    return c.map((x, i) => [N[i], +(x / t).toFixed(2)]).filter(x => x[1] >= 0.08).sort((x, y) => y[1] - x[1]);
  }
  // Same idea as pulse_grouping() in analyze_audio.py: is a fast steady pulse grouped in 3, 4, 5 or 7?
  function grouping() {
    const fps = 100, t0 = rows[0][0], n = Math.floor((rows.at(-1)[0] - t0) * fps); if (n < 1500) return null;
    let g = new Float32Array(n), j = 0;
    for (let i = 0; i < n; i++) { const t = t0 + i / fps; while (j < rows.length - 2 && rows[j+1][0] < t) j++; const a = rows[j], b = rows[j+1], w = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0] || 1))); g[i] = a[4] * (1-w) + b[4] * w; }
    const cum = new Float64Array(n + 1); g.forEach((x, i) => cum[i+1] = cum[i] + x);
    g = g.map((x, i) => { const a = Math.max(0, i-50), b = Math.min(n, i+50); return Math.max(0, x - (cum[b] - cum[a]) / (b - a)); });
    g = g.map((x, i) => (g[i-2]||0) * .15 + (g[i-1]||0) * .5 + x + (g[i+1]||0) * .5 + (g[i+2]||0) * .15);
    const size = 2000, power = [], sum = g.reduce((a, b) => a + b, 0) || 1;
    for (let r = 170; r < 430; r += 0.5) { let tot = 0;
      for (let s = 0; s < n; s += size) { let c = 0, d = 0; for (let i = s; i < Math.min(n, s + size); i++) { const a = 2 * Math.PI * r / 60 * i / fps; c += g[i] * Math.cos(a); d += g[i] * Math.sin(a); } tot += Math.hypot(c, d); }
      power.push([r, tot / sum]); }
    const peaks = power.filter((p, i) => i && i < power.length - 1 && p[1] >= power[i-1][1] && p[1] >= power[i+1][1]).sort((a, b) => b[1] - a[1]).slice(0, 6);
    const e = g.reduce((a, x) => a + x * x, 0) || 1, at = (arr, x) => { const f = Math.floor(x), q = x - f; return (arr[f] || 0) * (1-q) + (arr[f+1] || 0) * q; };
    const ac = l => { const f = Math.floor(l), q = l - f; let s = 0; for (let i = 0; i < n - f - 1; i++) s += g[i] * (g[i+f] * (1-q) + g[i+f+1] * q); return s / e; };
    const gcd = (a, b) => b ? gcd(b, a % b) : a, mean = a => a.reduce((x, y) => x + y, 0) / a.length, found = [];
    for (const [rate, pw] of peaks) { if (pw < 0.12 || pw < 0.6 * peaks[0][1]) continue;
      const lag = 60 / rate * fps, c = Array.from({ length: 24 }, (_, i) => ac((i + 1) * lag));
      for (const k of [3, 4, 5, 6, 7, 8]) { const fold = Array(k).fill(0);
        for (let s = 0; s < n; s += size) { const m = Math.floor(Math.min(size, n - s) / lag / k) * k; if (!m) continue; let best = null, top = -1;
          for (let d = 0; d < lag; d++) { const row = Array(k).fill(0); for (let i = 0; i < m; i++) row[i % k] += at(g, s + d + i * lag); const t = row.reduce((x, y) => x + y, 0); if (t > top) { top = t; best = row; } }
          const h = best.indexOf(Math.max(...best)); fold.forEach((_, i) => fold[i] += best[(i + h) % k]); }
        const top = Math.max(...fold), div = fold.reduce((d, x, i) => x > 0.25 * top ? gcd(d, i) : d, k);
        if (div === 1) found.push([mean(c.filter((_, i) => (i + 1) % k === 0)) - mean(c.filter((_, i) => (i + 1) % k)), k, rate]); } }
    found.sort((a, b) => b[0] - a[0]); if (!found.length || found[0][0] < 0.06) return { grouping: null, note: 'no clear grouping; count the bar by ear' };
    let [score, k, rate] = found[0]; for (const [s, k2, r2] of found) if (k2 * 2 === k && r2 === rate && s > 0.7 * score) { score = s; k = k2; }
    const setting = k === 5 || k === 7 ? `${k}/8 at ${Math.round(rate / 2)} BPM` : k % 3 === 0 ? `6/8 or 3/4 family, main beat ${Math.round(rate / 3)} BPM` : `4/4 at ${Math.round(rate / 2 <= 145 ? rate / 2 : rate / 4)} BPM`;
    return { grouping: k, fast_pulse_per_minute: rate, project_setting: setting, strength: score > 0.12 ? 'clear' : 'weak' };
  }
  function tempo() {
    const fps = 50, t0 = rows[0][0], n = Math.floor((rows.at(-1)[0] - t0) * fps); if (n < 500) return null;
    const g = new Float32Array(n); let j = 0;
    for (let i = 0; i < n; i++) { while (j < rows.length - 1 && rows[j+1][0] - t0 < i / fps) j++; g[i] = rows[j][1]; }
    const y = g.map((x, i) => { let s = 0, c = 0; for (let k = Math.max(0, i-25); k < Math.min(n, i+25); k++) { s += g[k]; c++; } return Math.max(0, x - s / c); });
    const e = y.reduce((s, x) => s + x * x, 0) || 1, res = [];
    for (let b = 45; b <= 200; b += 0.5) { let s = 0;
      for (let h = 1; h <= 4; h++) { const l = 60 / b * fps * h, f = Math.floor(l), q = l - f; for (let i = 0; i < n - f - 1; i++) s += y[i] * ((1-q) * y[i+f] + q * y[i+f+1]); }
      res.push([b, +(s / e / 4).toFixed(3)]); }
    return res.filter((p, i) => i && i < res.length - 1 && p[1] > res[i-1][1] && p[1] >= res[i+1][1]).sort((a, b) => b[1] - a[1]).slice(0, 5);
  }
  const api = {
    async start({ from = 0, to = Infinity } = {}) {
      if (!ctx) wire();
      await Promise.race([ctx.resume(), new Promise(r => setTimeout(r, 1500))]);
      key = pageKey(); stopAt = to; done = false; tick = 0; prev = null; rows = null;
      for (let i = 0; i < 20 && ad(); i++) await new Promise(r => setTimeout(r, 1000));
      v.playbackRate = 1; v.currentTime = from; await v.play(); rows = []; wide = [];
      await new Promise(r => setTimeout(r, 2500));
      return api.status();
    },
    status: () => ({ audio: ctx && ctx.state, ad: ad(), at: v && +v.currentTime.toFixed(1), length: v && v.duration, frames: rows ? rows.length : 0, level: rows && rows.length ? +rows.at(-1)[2].toFixed(4) : 0, done }),
    report() {
      done = true; v.pause();
      if (!rows || !rows.length) return { error: 'Nothing measured yet', status: api.status() };
      const p = rows.map(r => r[3]).filter(Boolean).sort((a, b) => a - b), q = f => name(p[Math.floor(f * (p.length - 1))]);
      const energy = []; for (let t = Math.floor(rows[0][0] / 10) * 10; t < rows.at(-1)[0]; t += 10) { const x = rows.filter(r => r[0] >= t && r[0] < t + 10); if (x.length) energy.push(`${Math.floor(t/60)}:${String(t%60).padStart(2,'0')} ${Math.round(10 * Math.log10(x.reduce((s, r) => s + r[2] ** 2, 0) / x.length + 1e-9))}dB`); }
      return { covered: [+rows[0][0].toFixed(1), +rows.at(-1)[0].toFixed(1)], length: v.duration, tempo_candidates: tempo(), pulse_grouping: grouping(),
        melody_notes: chroma(55, 84), low_notes: chroma(33, 47).slice(0, 3),
        lead_pitch_estimate: p.length > 50 ? { low: q(.05), middle: q(.5), high: q(.95), pitched_share: +(p.length / rows.length).toFixed(2) } : null, energy,
        next: 'Pass the strong melody_notes to analyze_audio.py --notes for key and raga candidates' };
    }
  };
  return api;
})();
'ready';
