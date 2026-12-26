// The cast of the games, drawn as SVG so they are sharp, small and need no picture files. All of them are made up.
// character("meena", "calm") returns one drawing. Moods: calm, happy, puzzled. A calm one talks while an element around it has the class "talking".
const DARK = "#2a1a1f";
const stroke = (d, width = 4, color = DARK) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const shape = (d, color) => `<path d="${d}" fill="${color}"/>`;
const dot = (x, y, rx, color, ry = rx) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${color}"/>`;

const SKIN = { meena:["#b9764a", "#9a5c36"], kumar:["#94592f", "#784522"], selvi:["#a96a40", "#8b522d"] };
function face(skin, shade, mood, low = 0) {  // low: moves the mouth down, under a moustache
  const eye = x => mood === "happy" ? stroke(`M${x - 8} 107q8-11 16 0`, 4.5) : `<g class="blink">${dot(x, 105, 5.5, DARK, 7)}${dot(x + 2, 102, 1.8, "#fff")}</g>`;
  const brows = mood === "puzzled" ? stroke("M91 90q11-6 21 0") + stroke("M129 82q11-7 21 1") : stroke("M91 89q11-8 21-2") + stroke("M128 87q10-6 21 2");
  const mouth = mood === "happy" ? `<g transform="translate(0 ${low / 2})">${shape("M100 126q20 7 40 0q-3 23-20 23t-20-23z", "#5b1620")}${shape("M103 127q17 5 34 0l-2 7q-15 4-30 0z", "#fff")}</g>`
    : mood === "puzzled" ? `<g transform="translate(0 ${low})">${stroke("M107 136q7-7 13-1t13-2")}</g>`
    : `<g transform="translate(0 ${low})"><g class="shut">${stroke("M106 130q14 13 28 0")}</g><g class="open">${dot(120, 134, 11, "#5b1620", 8)}${dot(120, 138, 6, "#d9626b", 3)}</g></g>`;
  return dot(77, 107, 8, shade, 11) + dot(163, 107, 8, shade, 11) + shape("M78 92C78 54 162 54 162 92C162 132 144 157 120 157S78 132 78 92z", skin)
    + dot(92, 122, 9, "#e0705f55", 6) + dot(148, 122, 9, "#e0705f55", 6) + eye(102) + eye(139) + brows + stroke("M121 104q6 12-3 14", 3, shade) + mouth;
}
const neck = shade => shape("M102 138h36v34q-18 18-36 0z", shade);

const CHARACTERS = {
  meena(mood) {  // the loan company: headset, blazer and jasmine in her hair
    const [skin, shade] = SKIN.meena;
    return shape("M64 104C54 34 186 34 176 104L180 160Q160 184 148 158H92Q80 184 60 160z", "#1c1320")
      + neck(shade) + shape("M22 244C24 194 66 180 100 168L120 200L140 168C174 180 216 194 218 244z", "#c23a5e") + shape("M100 168L120 214L140 168Q120 186 100 168z", "#fff4e4")
      + shape("M100 168L84 182L112 226L120 206zM140 168L156 182L128 226L120 206z", "#8f2443") + face(skin, shade, mood)
      + shape("M76 104C70 58 96 46 124 49C154 46 170 68 164 104C160 86 150 74 126 68C110 82 88 82 76 104z", "#1c1320") + dot(120, 78, 3.6, "#c8202f")
      + dot(77, 122, 3.5, "#f3c04b") + dot(163, 122, 3.5, "#f3c04b") + [[173, 128], [181, 134], [172, 139], [181, 145], [173, 150], [181, 156]].map(([x, y]) => dot(x, y, 6, "#fff") + dot(x, y, 2, "#f3e3a0")).join("")
      + stroke("M72 102C62 26 178 26 168 102", 6, "#dfe5ff") + `<rect x="62" y="94" width="17" height="30" rx="8" fill="#dfe5ff"/>` + stroke("M70 122Q72 146 98 145", 4, "#dfe5ff") + dot(100, 145, 5, "#dfe5ff");
  },
  kumar(mood) {  // the online shop: a delivery rider with a helmet and a parcel
    const [skin, shade] = SKIN.kumar;
    return neck(shade) + shape("M20 244C22 194 66 182 100 170Q120 190 140 170C174 182 218 194 220 244z", "#0d6b66") + shape("M100 168L88 182L116 204L120 190zM140 168L152 182L124 204L120 190z", "#fff")
      + shape("M52 188L70 180L150 244H122z", "#12353a") + face(skin, shade, mood, 7) + stroke("M78 112Q88 160 120 163Q152 160 162 112", 5, "#23262f")
      + shape("M99 126Q108 114 120 121Q132 114 141 126Q130 131 120 127Q110 131 99 126z", DARK)
      + `<g transform="translate(0 -13)">` + shape("M62 96C56 22 184 22 178 96Q120 66 62 96z", "#f4a927") + shape("M108 33Q120 31 132 33L134 74Q120 72 106 74z", "#fff") + shape("M60 97Q120 62 180 97L178 106Q120 76 62 106z", "#c97a0c") + "</g>"
      + `<g><rect x="140" y="186" width="82" height="62" rx="5" fill="#d79a5b"/><path d="M174 186h14v24l-7-5-7 5z" fill="#fff1dc"/><path d="M140 200h82" stroke="#b67a3f" stroke-width="3"/></g>` + dot(146, 222, 12, skin, 14);
  },
  selvi(mood) {  // the electricity office: glasses, a cotton saree and an ID card
    const [skin, shade] = SKIN.selvi;
    return shape("M66 108C56 38 184 38 174 108Q172 140 150 146H90Q68 140 66 108z", "#241a22") + dot(120, 40, 22, "#241a22", 18)
      + neck(shade) + shape("M22 244C24 196 68 182 100 170Q120 196 140 170C172 182 216 196 218 244z", "#f0b93a") + shape("M92 174L140 170C176 184 216 196 218 244H60Q64 206 92 174z", "#11756b") + shape("M92 174L104 171Q82 206 80 244H60Q64 206 92 174z", "#fff1c9")
      + stroke("M150 176Q146 214 176 244", 3, "#0b544d") + stroke("M170 182Q172 214 200 244", 3, "#0b544d") + face(skin, shade, mood)
      + shape("M76 106C72 58 96 48 120 50C146 48 168 58 164 106C160 84 146 70 120 62C94 70 80 84 76 106z", "#241a22") + stroke("M122 56Q146 62 157 84", 3, "#9a919c") + stroke("M128 53Q152 60 161 80", 2.5, "#9a919c") + dot(120, 79, 4, "#c8202f")
      + stroke("M88 105a14 14 0 1 0 28 0a14 14 0 1 0-28 0M125 105a14 14 0 1 0 28 0a14 14 0 1 0-28 0M116 102q4-4 9 0", 3.2, "#f3e7d3")
      + dot(77, 122, 4, "#f3c04b") + dot(163, 122, 4, "#f3c04b") + stroke("M103 176Q104 200 120 212Q136 200 137 176", 3.5, "#fff") + `<rect x="102" y="210" width="36" height="34" rx="5" fill="#fff"/>` + shape("M122 214l-10 14h8l-3 12 12-16h-8l4-10z", "#e29a12");
  },
  chittu(mood) {  // a red-whiskered bulbul, Sodhanai's own little bird
    const eye = x => mood === "happy" ? stroke(`M${x - 12} 104q12-16 24 0`, 6, "#fff") : `<g class="blink">${dot(x, 100, 15, "#fff")}${dot(x + (mood === "puzzled" ? 3 : 0), mood === "puzzled" ? 95 : 101, 8.5, "#17191f")}${dot(x + 3, 97, 3, "#fff")}</g>`;
    return `<g ${mood === "puzzled" ? 'transform="rotate(-7 120 150)"' : ""}>` + shape("M40 270C34 170 74 142 120 142S206 170 200 270z", "#7b4d3a") + shape("M70 270C68 190 92 166 120 166S172 190 170 270z", "#fbefdf")
      + `<g class="wing">${shape("M52 182C22 176 10 196 14 224C34 230 56 218 66 200z", "#5f3828")}</g>` + shape("M188 182C216 184 226 206 218 232C200 234 182 220 176 202z", "#5f3828")
      + shape("M98 58C98 30 122 14 150 8C140 24 140 42 146 58z", "#2b2230") + dot(120, 104, 60, "#2b2230", 56) + shape("M62 118C66 104 92 110 98 126C104 148 92 158 82 154C70 148 60 134 62 118zM178 118C174 104 148 110 142 126C136 148 148 158 158 154C170 148 180 134 178 118z", "#fff")
      + dot(76, 120, 9, "#e02f3a", 7) + dot(164, 120, 9, "#e02f3a", 7) + eye(96) + eye(144)
      + (mood === "puzzled" ? stroke("M82 76q12-7 24-1", 5, "#fff") + stroke("M133 70q13-7 25 3", 5, "#fff") : "")
      + `<g class="${mood === "happy" ? "" : "open"}">${shape("M108 120H132L120 141z", "#c97a0c")}${shape("M113 121H127L120 133z", "#7d1a24")}</g>` + shape("M104 119Q120 102 136 119Q128 125 120 129Q112 125 104 119z", "#f4a927") + "</g>";
  },
  saaras(mood) {  // the other player in You vs Saaras: a crane, because that is what the word means in Hindi. Our own drawing
    const eye = mood === "happy" ? stroke("M92 82q11-14 22 0", 5) : `<g class="blink">${dot(103, 80, 12, "#fff")}${dot(mood === "puzzled" ? 104 : 100, mood === "puzzled" ? 75 : 81, 6.5, DARK)}${dot(103, 77, 2.2, "#fff")}</g>`;
    return shape("M58 244C50 196 96 172 142 176C190 180 220 208 226 244z", "#8fa3bd") + shape("M112 244C120 204 172 196 204 216Q220 228 226 244z", "#6d829e") + stroke("M138 226q34-14 66 2", 4, "#566a86")
      + `<g ${mood === "puzzled" ? 'transform="rotate(6 124 150)"' : ""}>` + stroke("M124 96C150 128 98 150 122 200", 38, "#e6ebf4") + stroke("M124 92C140 112 132 124 124 134", 38, "#d23a40") + dot(116, 82, 37, "#d23a40", 34) + shape("M82 68C90 38 142 38 151 72Q118 54 82 68z", "#e6ebf4")
      + (mood === "happy" ? shape("M86 98L26 122Q60 124 92 108z", "#c9962f") : "") + shape("M82 80L16 100Q56 108 90 102z", "#f0c25a") + stroke("M30 100L84 95", 2.5, "#b9852a") + eye + (mood === "puzzled" ? stroke("M90 60q12-9 24-1", 4.5) : "")
      + stroke("M106 50C132 34 158 56 150 84", 8, "#fff") + `<rect x="132" y="70" width="26" height="38" rx="12" fill="#1f3fd6"/><rect x="138" y="77" width="9" height="24" rx="4.5" fill="#a9b8ff"/>` + "</g>";
  },
};
const character = (name, mood = "calm") => `<svg xmlns="http://www.w3.org/2000/svg" class="character" viewBox="0 0 240 244" aria-hidden="true">${CHARACTERS[name](mood)}</svg>`;
