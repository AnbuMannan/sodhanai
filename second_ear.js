// The second ear: reads a long number out of a recording by matching its sound, with no AI model and no API call.
// It knows a few examples of each Tamil digit in one voice (Bulbul v4 Flash), and finds the run of digits that fits best.
// This is dynamic time warping, a method from the 1970s. The same file runs in the browser and in second_ear.py.
const secondEar = (() => {
  const RATE = 16000, HOP = 160, WINDOW = 400, BANDS = 28, SIZE = 24;
  // Chosen on 28 ordinary numbers, then left alone: the cost of starting a digit, of the opening words, and of silence.
  const START = 15, OPENING = 3.6, QUIET = -5.5, SILENCE = 1.5, LOUD = 14, STRETCH = 0.35;

  const mel = f => 2595 * Math.log10(1 + f / 700);
  const edges = Array.from({ length:BANDS + 2 }, (_, i) => Math.floor(513 * 700 * (10 ** ((mel(80) + (mel(7000) - mel(80)) * i / (BANDS + 1)) / 2595) - 1) / RATE));
  const hamming = Float64Array.from({ length:WINDOW }, (_, i) => 0.54 - 0.46 * Math.cos(2 * Math.PI * i / (WINDOW - 1)));

  function power(re) {  // the strength of each frequency in one window of 512 samples
    const n = 512, im = new Float64Array(n);
    for (let i = 1, j = 0; i < n; i++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) [re[i], re[j]] = [re[j], re[i]]; }
    for (let len = 2; len <= n; len <<= 1) for (let k = 0; k < len / 2; k++) {
      const c = Math.cos(-2 * Math.PI * k / len), s = Math.sin(-2 * Math.PI * k / len);
      for (let i = k; i < n; i += len) { const j = i + len / 2, x = re[j] * c - im[j] * s, y = re[j] * s + im[j] * c; re[j] = re[i] - x; im[j] = im[i] - y; re[i] += x; im[i] += y; }
    }
    return re.map((x, i) => x * x + im[i] * im[i]);
  }

  // samples: one channel at 16,000 a second, from -1 to 1. Returns 24 numbers and a loudness for every hundredth of a second.
  function features(samples) {
    const x = new Float64Array(samples.length + RATE / 4);
    for (let i = 0; i < samples.length; i++) x[i] = 32768 * (samples[i] - (i ? 0.97 * samples[i - 1] : 0));
    const n = 1 + Math.floor((x.length - WINDOW) / HOP), cep = [], loud = new Float64Array(n);
    for (let t = 0; t < n; t++) {
      const frame = new Float64Array(512); let sum = 1;
      for (let i = 0; i < WINDOW; i++) { frame[i] = x[t * HOP + i] * hamming[i]; sum += frame[i] ** 2; }
      loud[t] = Math.log(sum);
      const p = power(frame), bands = new Float64Array(BANDS), c = new Float64Array(12);
      for (let b = 0; b < BANDS; b++) {
        const [lo, mid, hi] = [edges[b], edges[b + 1], edges[b + 2]]; let v = 1000;
        for (let k = lo; k < mid; k++) v += p[k] * (k - lo) / (mid - lo);
        for (let k = mid; k < hi; k++) v += p[k] * (hi - k) / (hi - mid);
        bands[b] = Math.log(v);
      }
      for (let q = 1; q <= 12; q++) for (let b = 0; b < BANDS; b++) c[q - 1] += Math.sqrt(2 / BANDS) * bands[b] * Math.cos(Math.PI * q * (2 * b + 1) / (2 * BANDS));
      cep.push(c);
    }
    const top = [...loud].sort((a, b) => a - b)[Math.round((n - 1) * 0.95)];
    for (let t = 0; t < n; t++) loud[t] = Math.max(loud[t] - top, -8);
    for (let q = 0; q < 12; q++) {  // take away the average, so loudness and tone matter less
      let m = 0, s = 0, k = 0;
      for (let t = 0; t < n; t++) if (loud[t] > -5) { m += cep[t][q]; k++; } m /= k;
      for (let t = 0; t < n; t++) if (loud[t] > -5) s += (cep[t][q] - m) ** 2; s = Math.sqrt(s / k) + 1e-6;
      for (let t = 0; t < n; t++) cep[t][q] = (cep[t][q] - m) / s;
    }
    const out = new Float32Array(n * SIZE);
    for (let t = 0; t < n; t++) { const a = cep[Math.max(0, t - 1)], b = cep[Math.min(n - 1, t + 1)], w = t && t < n - 1 ? 2 : 1;
      for (let q = 0; q < 12; q++) { out[t * SIZE + q] = cep[t][q]; out[t * SIZE + 12 + q] = 1.5 * (b[q] - a[q]) / w; } }
    return { n, out, loud };
  }

  // sounds: [["7", Float32Array], ...]. An empty name is the word before the number. Returns [{ digit, from, to }] in seconds.
  function decode({ n, out, loud }, sounds) {
    const first = [], last = []; let m = 0;
    for (const [, s] of sounds) { first.push(m); m += s.length / SIZE; last.push(m - 1); }
    const all = new Float32Array(m * SIZE); sounds.forEach(([, s], k) => all.set(s, first[k] * SIZE));
    const place = new Uint8Array(m); for (const f of first) { place[f] = 2; if (f + 1 < m) place[f + 1] = 1; }
    const FAR = 1e9; let cost = new Float64Array(m).fill(FAR), next = new Float64Array(m), from = new Int32Array(m), fromNext = new Int32Array(m), began = new Int32Array(m), beganNext = new Int32Array(m);
    const found = [null]; let between = 0, betweenAt = 0, opening = 0;
    for (let t = 0; t < n; t++) {
      const enter = Math.min(between, opening) + START, enterAt = between <= opening ? betweenAt : 0;
      for (let j = 0; j < m; j++) {
        let c = cost[j] + STRETCH, at = from[j], start = began[j];
        if (place[j] < 2 && cost[j - 1] <= c) { c = cost[j - 1]; at = from[j - 1]; start = began[j - 1]; }
        if (!place[j] && cost[j - 2] + STRETCH < c) { c = cost[j - 2] + STRETCH; at = from[j - 2]; start = began[j - 2]; }
        if (place[j] === 2 && enter < c) { c = enter; at = enterAt; start = t; }
        let d = 0; for (let q = 0, a = t * SIZE, b = j * SIZE; q < SIZE; q++) { const e = out[a + q] - all[b + q]; d += e * e; }
        next[j] = c + Math.sqrt(d); fromNext[j] = at; beganNext[j] = start;
      }
      [cost, next, from, fromNext, began, beganNext] = [next, cost, fromNext, from, beganNext, began];
      let k = 0; for (let i = 1; i < last.length; i++) if (cost[last[i]] < cost[last[k]]) k = i;
      const done = cost[last[k]], wait = between + (loud[t] < QUIET ? SILENCE : LOUD);
      if (done < wait) { found.push({ before:from[last[k]], digit:sounds[k][0], from:began[last[k]] / 100, to:(t + 1) / 100 }); between = done; betweenAt = found.length - 1; } else between = wait;
      if (!t) between = FAR;
      opening += OPENING;
    }
    const digits = []; for (let i = betweenAt; i; i = found[i].before) if (found[i].digit) digits.unshift({ digit:found[i].digit, from:found[i].from, to:found[i].to });
    return digits;
  }

  // The examples are kept as whole numbers: a value of 1 is stored as 24.
  const unpack = ({ names, lengths, data }) => { const bytes = Int8Array.from(atob(data), c => c.charCodeAt(0)); let at = 0; return names.map((name, i) => { const part = Float32Array.from(bytes.subarray(at, at += lengths[i] * SIZE), v => v / 24); return [name, part]; }); };
  return { RATE, SIZE, features, decode, unpack };
})();
if (typeof module !== "undefined") module.exports = secondEar;
