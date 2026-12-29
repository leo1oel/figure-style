// Every kind of solid in one scene, in centimetres. Made for the tests, so it holds more than a real figure should.
function draw(k) {
  const g = k.ease("gap", k.value), r = k.scene("scene", { box: [[-9, 12], [-6, 6], [-4, 7]] }, (s) => {
    s.floor(-4, { key: "ground", area: [[-10, 14], [-7, 7]], step: 2 });
    s.prism("bracket", [[-8, -4], [2, -4], [2, -3], [-7, -3], [-7, 4], [-8, 4]], -2, 2, { axis: "y", fill: "s1" });
    for (let i = 0; i < 4; i++) s.ring("coil", [-6 + i * 1.1, 0, 0], 2.4, 1.7, 0.8, { axis: "x", fill: "s4", sides: 24 });
    s.cyl("magnet", [-2 + g, 0, 0], 1, 3, { axis: "x", fill: "s2" });
    s.cyl("magnet:tip", [1 + g, 0, 0], 1, 1.4, { axis: "x", fill: "paper" });
    s.arrow("pull", [-2 + g, 0, 2], [-2 + g - 1.8, 0, 2], { stroke: "accent" });
    s.dim("gap", [-1.9, 0, -2.4], [-2 + g, 0, -2.4], `${k.value} cm`, { off: [0, -3, 0], side: "below" });
    s.place({ at: [10, 0, 5], rx: 90 }, () => s.ring("wheel", [0, 0, -0.4], 1.5, 0.3, 0.8, { fill: "s3", sides: 24 }));
    s.line("rope", [[8.5, 0, 5], [8.5, 0, 1]]);
    s.ball("weight", [8.5, 0, 0], 1, { fill: "s2" });
    s.surface("dish", (u, v) => [4 + u * 6, 3 + v * 3, -3.4 + 1.2 * ((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2], { n: [8, 4], fill: "s1", mesh: true });
    s.face("plate:a", [[4, -6, -4], [8, -6, -4], [8, -6, -1], [4, -6, -1]], { fill: "s2" });
    s.face("plate:b", [[6, -7.5, -3.8], [6, -4.5, -3.8], [6, -4.5, -1.2], [6, -7.5, -1.2]], { fill: "s3" });
    s.label("coil", [-5, 0, 2.4], k.t("coil"), { note: k.t("turns") });
    s.label("magnet", [g + 1.7, 0, 1], k.t("magnet"));
    s.label("wheel", [10, 0, 6.5], k.t("wheel"));
  });
  return r.h + 8;
}
