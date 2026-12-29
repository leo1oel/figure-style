// Runs in the page only while a figure is checked. Remembers every option figure.js gives the kit and which of them anything read, so a misspelt one is named instead of passing in silence.
(() => {
  const seen = (window.fgsOptions = { given: {}, read: {} }), free = ["t", "say", "memo", "faults", "pictures", "data", "values", "pointer", "turn"];
  const plain = (v) => v && typeof v === "object" && Object.getPrototypeOf(v) === Object.prototype;
  const holds = (v) => plain(v) || (Array.isArray(v) && v.some(plain));
  let call = null;

  const give = (fn, v, name) => {
    if (Array.isArray(v)) v.forEach((e) => plain(e) && give(fn, e, name));
    else for (const n of Object.keys(v)) if (v[n] !== undefined) {
      seen.given[`${fn} ${n}`] = true;
      if (n !== "data" && holds(v[n])) give(fn, v[n], n);
    }
  };
  // Copying an object with ... looks at each name and then takes it; that is no reading, and what is copied is watched again where it goes.
  const watched = (fn, target, path) => {
    let copied = null;
    return new Proxy(target, {
      getOwnPropertyDescriptor: (o, n) => { copied = n; return Reflect.getOwnPropertyDescriptor(o, n); },
      has: (o, n) => { note(fn, n, path); return n in o; },
      get: (o, n) => {
        const v = o[n];
        if (typeof n === "symbol") return v;
        if (copied === n) copied = null; else note(fn, n, path);
        return n !== "data" && holds(v) ? watched(fn, v, [...path, n]) : v;
      },
    });
  };
  const note = (fn, n, path) => { for (const name of [n, ...path]) seen.read[`${fn} ${name}`] = true; };

  // What the kit hands back, such as a chart's axes, is not a set of options when it is given to the next call.
  const wrapped = new WeakSet(), made = new WeakSet();
  const wrap = (it, prefix) => {
    wrapped.add(it);
    for (const name of Object.keys(it)) if (typeof it[name] === "function" && !free.includes(name)) {
      const real = it[name];
      it[name] = (...args) => {
        const outer = call === null, fn = outer ? `${prefix}${name}` : call;
        const given = args.map((a) => {
          if (typeof a === "function" && outer) return (...inner) => {
            const was = call;
            call = null;
            for (const i of inner) if (plain(i) && !wrapped.has(i)) wrap(i, "s.");
            try { return a(...inner); } finally { call = was; }
          };
          if (!holds(a) || made.has(a)) return a;
          if (outer) give(fn, a);
          return watched(fn, a, []);
        });
        call = fn;
        try { const out = real(...given); if (plain(out)) made.add(out); return out; } finally { if (outer) call = null; }
      };
    }
  };
  window.fgsWatch = (k) => { call = null; wrap(k, "k."); };
})();
