let run;
function svg(w, h, content) {
  return (
    '<svg width="' +
    w +
    '" height="' +
    h +
    '" viewBox="0 0 ' +
    w +
    " " +
    h +
    '" role="img" aria-label="Circuit with ' +
    h / 42 +
    ' wire positions">' +
    content +
    "</svg>"
  );
}
function diagram(n, ops) {
  const w = Math.max(270, ops.length * 40 + 68),
    h = n * 42;
  const y = (i) => i * 42 + 21;
  let s = Array.from(
    { length: n },
    (_, i) =>
      '<text x="0" y="' +
      (y(i) + 4) +
      '">q' +
      i +
      '</text><path d="M32 ' +
      y(i) +
      " H" +
      w +
      '" stroke="#9eafc9"/>',
  ).join("");
  ops.forEach((op, i) => {
    const x = 54 + i * 40,
      ys = op.wires.map(y);
    s +=
      "<g><title>" +
      esc(op.name) +
      " " +
      esc((op.params || []).map((x) => num(x, 5)).join(", ")) +
      "</title>";
    if (ys.length > 1)
      s +=
        '<path d="M' +
        x +
        " " +
        Math.min(...ys) +
        " V" +
        Math.max(...ys) +
        '" stroke="#226bde" stroke-width="2"/>';
    ys.forEach((v, j) => {
      if (op.name === "cx")
        s +=
          '<circle cx="' +
          x +
          '" cy="' +
          v +
          '" r="' +
          (j ? 12 : 5) +
          '" fill="#226bde"/>' +
          (j
            ? '<text x="' +
              x +
              '" y="' +
              (v + 5) +
              '" style="fill:white;font-size:17px" text-anchor="middle">+</text>'
            : "");
      else
        s +=
          '<rect x="' +
          (x - 16) +
          '" y="' +
          (v - 14) +
          '" width="32" height="28" rx="6" fill="#cae7fd" stroke="#89bbe0"/><text x="' +
          x +
          '" y="' +
          (v + 4) +
          '" text-anchor="middle">' +
          esc(op.name) +
          "</text>";
    });
    s += "</g>";
  });
  return svg(w, h, s);
}
function inspect() {
  const row = run.rows.find(
    (r) =>
      r.id === $("#example").value && r.kind === $("#kind").value && r.topology === $("#net").value,
  );
  if (!row || !row.verified) {
    $("#before").innerHTML = "Unavailable";
    $("#after").innerHTML = "";
    $("#metrics").innerHTML = "";
    $("#audit").textContent = "Check exceptions";
    $("#topology").innerHTML = "";
    return;
  }
  $("#before").innerHTML = diagram(row.qubits, row.original_gates);
  $("#after").innerHTML = diagram(row.qubits, row.gates);
  $("#metrics").innerHTML = [
    ["Depth", row.original_depth + " → " + row.depth],
    ["Two-qubit", row.original_twoq + " → " + row.twoq],
    ["Compile", num(row.ms) + " ms"],
  ]
    .map(([k, v]) => '<div class="stat"><small>' + k + "</small><strong>" + v + "</strong></div>")
    .join("");
  const p = Array.from({ length: row.qubits }, (_, i) => {
    const a = (2 * Math.PI * i) / row.qubits;
    return row.topology === "line"
      ? [22 + i * 40, 36]
      : [64 + 47 * Math.cos(a), 60 + 45 * Math.sin(a)];
  });
  let s = "";
  p.forEach(([x, y], i) => {
    for (let j = i + 1; j < p.length; j++)
      if (row.topology === "full" || j === i + 1)
        s +=
          '<line x1="' +
          x +
          '" y1="' +
          y +
          '" x2="' +
          p[j][0] +
          '" y2="' +
          p[j][1] +
          '" stroke="#6b849e" stroke-width="2"/>';
  });
  $("#topology").innerHTML = svg(
    row.topology === "line" ? row.qubits * 40 + 10 : 132,
    row.topology === "line" ? 84 : 120,
    s +
      p
        .map(
          ([x, y], i) =>
            '<circle cx="' +
            x +
            '" cy="' +
            y +
            '" r="13" fill="#183758"/><text x="' +
            x +
            '" y="' +
            (y + 4) +
            '" text-anchor="middle" style="fill:white">' +
            i +
            "</text>",
        )
        .join(""),
  );
  $("#audit").textContent =
    "Logical → final physical wires  [" +
    row.final_layout +
    "]   ·   Compiled operator verified against its input. " +
    (row.pair_unitary === false
      ? "Generated and reference operators differ despite preparing the same state."
      : "");
}
function render(v, kind) {
  run = v;
  $("#mode").textContent = kind;
  const ok = v.rows.filter((r) => r.verified);
  $("#score").textContent =
    ok.length + " / " + v.rows.length + " outputs verified · " + v.holds + " holds";
  $("#example").innerHTML = [...new Set(ok.map((r) => r.id))]
    .map((k) => "<option>" + esc(k) + "</option>")
    .join("");
  $("#kind").value = "generated";
  $("#kind").disabled = !ok.some((r) => r.kind === "reference");
  const best = ok
    .slice()
    .sort((a, b) => b.depth - a.depth)
    .find((r) => r.kind === "generated" && r.topology === "line");
  if (best) $("#example").value = best.id;
  $("#rows").innerHTML = ok
    .map(
      (r, i) =>
        '<tr><td><button data-row="' +
        i +
        '">' +
        esc(r.id) +
        "</button></td><td>" +
        esc(r.kind) +
        " · " +
        esc(r.topology) +
        "</td><td>" +
        r.depth +
        "</td><td>" +
        r.twoq +
        "</td><td>" +
        num(r.ms) +
        "</td></tr>",
    )
    .join("");
  $("#rows").onclick = (e) => {
    const b = e.target.closest("button");
    if (b) {
      const r = ok[b.dataset.row];
      $("#example").value = r.id;
      $("#kind").value = r.kind;
      $("#net").value = r.topology;
      inspect();
      $("#example").scrollIntoView();
    }
  };
  const groups = {};
  ok.forEach((r) => (groups[r.kind + " · " + r.topology] ??= []).push(r.twoq));
  const means = Object.entries(groups).map(([label, a]) => [
    label,
    a.reduce((x, y) => x + y, 0) / a.length,
  ]);
  $("#bars").innerHTML = means
    .map(
      ([k, a]) =>
        '<div class="between"><span>' +
        esc(k) +
        "</span><b>" +
        num(a) +
        '</b></div><div class="track"><div style="width:' +
        (100 * a) / Math.max(1, ...means.map((x) => x[1])) +
        '%"></div></div>',
    )
    .join("");
  $("#skips").textContent = JSON.stringify(
    { failures: v.failures, skipped: v.skipped, memory: v.memory },
    null,
    2,
  );
  inspect();
}
for (const s of ["#example", "#kind", "#net"]) $(s).onchange = inspect;
$("#custom").onclick = async () =>
  render(await api({ qasm: $("#code").value }, true), "Custom input");
$("#again").onclick = async () => render(await api({}, true), "Live run");
$("#download").onclick = () => save("routing.json", run);
api({ op: "snapshot" }).then((v) => render(v, v.saved ? "Saved run" : "Live run"));
