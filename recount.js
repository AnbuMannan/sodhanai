// Counts our main results again from the raw files, for the "Check our numbers" page.
// The page downloads the files from GitHub. test_recount.py runs the same code on the files in this folder.
const RAW_FILES = ["results/flash.jsonl", "results/v3.jsonl", "labels.csv", "results/blind.jsonl", "results/ordinary.jsonl", "results/ordinary-v3.jsonl", "results/languages.jsonl", "results/text_tasks_main.jsonl", "ear_set/clips.csv"];

function csvRows(text) {
  const rows = [[""]]; let quoted = false;
  for (const c of text.replace(/^\ufeff/, "").replace(/\r\n/g, "\n").match(/""|[^]/gu) || []) {
    const row = rows.at(-1);
    if (c === '""') row[row.length - 1] += quoted ? '"' : "";
    else if (c === '"') quoted = !quoted;
    else if (c === "," && !quoted) row.push("");
    else if (c === "\n" && !quoted) rows.push([""]);
    else row[row.length - 1] += c;
  }
  const names = rows.shift();
  return rows.filter(row => row.length === names.length).map(row => Object.fromEntries(names.map((name, i) => [name, row[i]])));
}

// Each claim: what we say, what the files say, the file, and whether the texts were scored again here or saved marks were counted.
function recount(files, words) {
  const rows = name => files[name].trim().split("\n").map(line => JSON.parse(line)), checker = numberChecker(words);
  const flash = rows("results/flash.jsonl"), v3 = rows("results/v3.jsonl"), blind = rows("results/blind.jsonl"), languages = rows("results/languages.jsonl"), main = rows("results/text_tasks_main.jsonl");
  const labels = csvRows(files["labels.csv"]).filter(row => ["flash", "v3"].includes(row.model)), ears = csvRows(files["ear_set/clips.csv"]);
  const saved = list => [list.filter(row => row.result === "pass").length, list.length], again = list => [list.filter(row => checker.compare(row.text, row.heard).result === "pass").length, list.length];
  const heard = helper => { const list = blind.filter(row => row.clip.startsWith("safe|") === helper); return [list.filter(row => row.heard === "right").length, list.length]; };
  const cause = name => labels.filter(row => row.label === name).length;
  return [
    ["Tamil sentences right on Bulbul v4 Flash", [109, 150], saved(flash), "results/flash.jsonl", false],
    ["Tamil sentences right on Bulbul v3", [116, 150], saved(v3), "results/v3.jsonl", false],
    ["Failures where the voice slipped, by ear", [37, 67], [cause("speech"), labels.length], "labels.csv", false],
    ["Failures where Saaras slipped, by ear", [14, 67], [cause("transcript"), labels.length], "labels.csv", false],
    ["Hard numbers right with our helper, blind", [20, 20], heard(true), "results/blind.jsonl", false],
    ["Hard numbers right without it, blind", [14, 20], heard(false), "results/blind.jsonl", false],
    ["Ordinary numbers right on v4 Flash", [20, 20], again(rows("results/ordinary.jsonl")), "results/ordinary.jsonl", true],
    ["Ordinary numbers right on v3", [20, 20], again(rows("results/ordinary-v3.jsonl")), "results/ordinary-v3.jsonl", true],
    ["Dates and ₹25,50,000 right, in ten languages", [40, 40], saved(languages.filter(row => ["date", "loan"].includes(row.kind))), "results/languages.jsonl", false],
    ["Tamil questions Sarvam 105B answered exactly", [29, 30], saved(main), "results/text_tasks_main.jsonl", false],
    ["Clips in our open test set, checked by ear", [122, 122], [ears.filter(row => ["right", "wrong", "unsure"].includes(row.voice)).length, ears.length], "ear_set/clips.csv", false],
  ].map(([claim, ours, counted, file, scored]) => ({ claim, ours, counted, file, scored, same: ours[0] === counted[0] && ours[1] === counted[1] }));
}
