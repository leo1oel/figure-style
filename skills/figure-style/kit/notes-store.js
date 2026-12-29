// The list of notes on one figure, apart from anything drawn. A record is never rewritten except for its words,
// and a number is never handed out twice, so an agent can hold on to "note 5" across deletes and reopenings.
function makeStore(saved) {
  const copy = (v) => JSON.parse(JSON.stringify(v));
  const notes = copy(saved?.notes || []);
  let next = Math.max(saved?.next || 1, ...notes.map((n) => n.n + 1)), gone = null;
  const at = (n) => notes.findIndex((m) => m.n === n), order = () => notes.sort((a, b) => a.n - b.n);
  order();
  return {
    get notes() { return notes; },
    get gone() { return gone; },
    add(record) {
      const note = { n: next++, ...copy(record) };
      notes.push(note);
      gone = null;
      return note;
    },
    say(n, words) { if (at(n) >= 0) notes[at(n)].say = words; },
    remove(n) { if (at(n) >= 0) gone = notes.splice(at(n), 1)[0]; },
    restore() {
      if (!gone) return;
      notes.push(gone);
      gone = null;
      order();
    },
    pack: (figure, layout) => ({ figure, layout, next, notes: copy(notes) }),
  };
}
