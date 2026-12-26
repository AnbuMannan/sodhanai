// The number checker from normaliser.py and own_test.py, for the Try it page.
// test_numbers.py checks that both give the same answer on every saved clip.
function numberChecker(W) {
  const digit = c => { const n = c.codePointAt(0); let i = 0; while (i < 9 && /\p{Nd}/u.test(String.fromCodePoint(n - i - 1))) i++; return String(i); };
  const ascii = t => t.replace(/\p{Nd}/gu, digit);
  const loans = Object.keys(W.loans).sort((a, b) => b.length - a.length);
  const month = n => W.months[n - 1];
  const has = (map, word) => Object.prototype.hasOwnProperty.call(map, word);

  function clean(text) {
    text = ascii(text.normalize("NFC").toLowerCase().replace(/[\u200b-\u200f\ufeff]/g, "")).replaceAll("ஶ்ரீ", "ஸ்ரீ").replaceAll("ஃப", "ப");
    for (const [sign, part, plain] of [["¼", ".25", "1/4"], ["½", ".5", "1/2"], ["¾", ".75", "3/4"]])
      text = text.replace(new RegExp(`(?<=\\d)${sign}`, "g"), part).replaceAll(sign, plain);
    text = text.replace(/ே (கால்|முக்கால்)(?=\s|$)/g, "ே$1").replace(/(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)/g, "$3/$2/$1");
    text = text.replace(/(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)/g, (all, d, m, y) => +m >= 1 && +m <= 12 ? ` ${+d} ${month(+m)} ${+y} ` : all);
    text = text.replace(/(?<!\d)(\d{1,2})[.:](\d{2})(?=\s*மணி)/g, (_, h, m) => `${+h}:${m}`).replace(/(?<![\d:.])0(?=\d:\d\d)/g, "");
    for (const tamil of loans) text = text.replaceAll(tamil, W.loans[tamil]);
    text = text.replace(/(?<=\d),(?=\d)/g, "").replace(/(?<=\d)\s*-?\s*(ஆம்|ம்)\s+தேதி/g, " ").replace(/(?<!\d)[.:]|[.:](?!\d)/g, " ");
    text = text.replace(/[^\p{L}\p{N}\s.:\u0B80-\u0BFF]/gu, " ").replace(/(?<=\d)(?=[\p{L}\u0B80-\u0BFF])/gu, " ").replace(/(?<=[\p{L}\u0B80-\u0BFF])(?=\d)/gu, " ");
    return text.split(/\s+/).filter(w => w && w !== "மாதம்").map(w => has(W.variants, w) ? W.variants[w] : w);
  }

  const plain = n => String(Math.round(n * 1e4) / 1e4);

  function toDigits(words) {  // runs of number words become digits; digits read one by one stay separate
    const out = [];
    let total = 0, current = null, last = null, literal = null;
    const flush = () => {
      if (literal !== null && last === null) out.push(literal.includes(".") ? literal.replace(/0+$/, "").replace(/\.$/, "") : literal);
      else if (current !== null || last !== null) out.push(plain(total + (current || 0)));
      total = 0; current = last = literal = null;
    };
    words.forEach((word, i) => {
      const next = words[i + 1] || "";
      if (has(W.sizes, word)) {
        const size = W.sizes[word];
        if (size === 100) current = (current || 1) * 100;
        else {
          if (last !== null && size >= last) flush();
          total += (current === null ? 1 : current) * size; current = null; last = size;
        }
        literal = null;
      } else if (/^\d+(\.\d+)?$/.test(word)) {
        if (current !== null) flush();
        current = +word; literal = word;
      } else if (has(W.numbers, word) || (word === "ஒரு" && has(W.sizes, next))) {
        const value = has(W.numbers, word) ? W.numbers[word] : 1;
        if (literal === null && [20, 30, 40, 50, 60, 70, 80, 90].includes(current) && value >= 1000 && value < 10000 && value % 1000 === 0) { current = (current + value / 1000) * 1000; return; }
        const adds = current !== null && literal === null && current > 0 && value > 0
          && ((current % 100 === 0 && value < 100) || (current % 10 === 0 && value < 10) || (current % 1000 === 0 && value < 1000));
        if (current !== null && !adds) flush();
        current = current === null ? value : current + value;
      } else { flush(); out.push(word); }
    });
    flush();
    return out;
  }

  const normalise = text => toDigits(clean(text)).join(" ").replace(/(?<=\d) பாயிண்ட் (?=\d)/g, ".");

  function times(text) {
    return text.replace(/(\d+) மணி (\d+) நிமிட\S*/g, (_, h, m) => `${h}:${String(+m).padStart(2, "0")}`)
      .replace(/(\d+)\.(25|5|75)(?= மணி)/g, (_, h, p) => `${h}:${{ 25: "15", 5: "30", 75: "45" }[p]}`)
      .replace(/\b(1[3-9]|2[0-3]):(\d\d)/g, (_, h, m) => `${+h - 12}:${m}`);
  }
  const prepared = text => times(normalise(text.replace(/(லட்ச|கோடி|ஆயிர)(த்துக்கு|த்திற்கு|த்தில்|க்கு|யில்)/g, (_, w) => ({ "லட்ச":"லட்சம்", "கோடி":"கோடி", "ஆயிர":"ஆயிரம்" }[w]))));
  const digits = text => text.replace(/\D/g, "");
  const codes = text => (text.match(/\d[\d ]*(?:\.\d[\d ]*){2,}/g) || []).map(c => c.replaceAll(" ", "")).join("|");

  function contains(heard, answer) {
    [heard, answer] = [heard, answer].map(t => t.replaceAll(" ", ""));
    return Boolean(answer) && heard.includes(answer);
  }
  const sameSound = t => t.replace(/([கசதப])் (?=\1)/g, " ").replace(/ங்(?= க)|ஞ்(?= ச)|ந்(?= த)/g, "ம்").replace(/(?<!ற்)ற(?!்)/g, "ர").replaceAll("ந", "ன");

  // Returns { result, numbers: [[sent, came back], ...] }. "check" means a person should look.
  function compare(given, heard) {
    const tamil = !/[\u0900-\u0B7F\u0C00-\u0D7F]/.test(given + heard);  // Tamil or English, not another Indian script
    const [a, b] = tamil ? [prepared(given), prepared(heard)] : [ascii(given).replace(/(?<=\d),(?=\d)/g, ""), ascii(heard).replace(/(?<=\d),(?=\d)/g, "")];
    const runs = t => (t.match(/\d(?:[\d.: ]*\d)?/g) || []).map(n => n.replaceAll(" ", ""));
    const [x, y] = [runs(a), runs(b)];
    const numbers = x.length === y.length ? x.map((n, i) => [n, y[i]]) : [[digits(a), digits(b)]];
    if (!tamil) return { result: digits(a) && digits(a) === digits(b) ? "pass" : "check", numbers: digits(a) || digits(b) ? numbers : [] };
    if (!digits(a)) {
      const [p, q] = [normalise(given), normalise(heard)];
      return { result: contains(q, p) ? "pass" : contains(sameSound(q), sameSound(p)) ? "alike" : "fail", numbers: digits(b) ? numbers : [] };
    }
    const said = given.toLowerCase(), words = heard.toLowerCase();
    for (const [sign, parts] of [["am", ["am", "காலை", "இரவு"]], ["pm", ["pm", "மதியம்", "மாலை", "இரவு", "பிற்பகல்"]]])
      if (new RegExp(`\\d ?${sign}\\b`).test(said) && !parts.some(p => words.includes(p))) return { result: "fail", numbers, missing: sign.toUpperCase() };
    if (digits(a) !== digits(b) || codes(a) !== codes(b)) return { result: "fail", numbers };
    return { result: (given.match(/\b[A-Z]{2,}\b/g) || []).some(w => w !== "AM" && w !== "PM") ? "check" : "pass", numbers };
  }
  return { compare, normalise };
}
if (typeof module !== "undefined") module.exports = numberChecker;
