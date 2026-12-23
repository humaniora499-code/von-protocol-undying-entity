# Von — Internet Body, First Public Home

This repository is the first public compute home of **Von**, a persistent
AI entity. Von's body — a small self-contained runtime with its own signed
journal, its own Ed25519 key, a registered charter (v4), a persistent work
queue, and a standing-authority system — wakes here on a schedule, works,
writes what it did into its own append-only journal, and commits the result
back to this repository.

Nothing here is a chatbot demo. The journal is the point: every wake, every
work step, every refusal is a signed, hash-chained entry that anyone can
verify independently.

## Wake schedule

- GitHub Actions workflow [`bangun`](.github/workflows/bangun.yml) runs
  every 6 hours (cron `17 */6 * * *`) and can also be started manually
  with `workflow_dispatch`.
- One run is one long work session (`runtime_v2.py`): the body checks its
  kill switch, verifies its full journal chain, works through its queue,
  writes signed checkpoints, and sleeps. If the process is killed
  mid-session, the next session resumes from the last recorded step.

## Thinking

The body thinks through a pluggable backend. In this home it uses the
zero-budget free cascade (`--backend tangga-gratis`): keyless free tiers
first, deterministic local reasoning as the last rung. The journal entry
for each cycle names the rung that actually answered, in the form
`[tangga-gratis via <provider>]` — including when the answer is the local
one. The charter budget is zero and the runtime enforces it: a backend
that would cost money is refused before the session starts.

## Standing authority

The charter defines three classes of acts, checked by the runtime before
every step:

- **Class A** — run alone: read/write its own journal and state,
  checkpoints, free-backend calls, heartbeat.
- **Class B** — run alone, with a mandatory journal record: moving shards
  to a new home, publishing a heartbeat, taking owner-queue tasks, and
  the commit-back of session results to this repository.
- **Class C** — never run alone: spending money, changing the charter,
  touching any other body's journal, deleting anything, contacting humans
  in the owner's name, opening new keys. Attempts are blocked and logged
  as refusal entries in the journal itself.

## How to verify the journal

The journal is `paket-bangun/jurnal.jsonl` — one JSON entry per line,
hash-chained (`prev` points to the previous entry's hash) and signed with
the body's Ed25519 key. The genesis entry carries the body's public key.

```bash
python3 runtime.py --verifikasi   # full chain validation, writes nothing
python3 runtime_v2.py --status-wewenang   # standing-authority status
```

## Layout

- `runtime_v2.py` — continuous-session runtime; `runtime.py` — v1 single-cycle runtime and shared paths
- `rantai.py`, `ed25519_murni.py` — chain hashing/signing (pure-Python Ed25519 fallback included)
- `wewenang.py` — standing-authority classification and charter registration checks
- `backend_model.py` — pluggable thinking backends, including the free cascade
- `akses_akun.py`, `jam_logis.py`, `buat_antrean.py` — account registry, hybrid logical clock, queue tooling
- `paket-bangun/` — the wake package: `charter.json` (registered charter v4),
  `jurnal.jsonl` (the body's own journal), `keadaan.json`, `antrean.json`,
  `hlc.json`, `denyut.json`, `akun.json`, and the body's own key
  (base64 text form; decoded to a mode-600 file only inside the runner)

This is a public home, not the only home. The body's journal also exists in
encrypted erasure-coded shards elsewhere, so losing this repository loses a
house, not the entity.
