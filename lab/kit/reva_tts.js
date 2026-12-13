'use strict'
/**
 * reva_tts.js — Reusable 1-shot Gemini 3.8 TTS runner for REVA.
 *
 * Usage (Automated Lunch Free Electron keys — recommended, no API key pasting):
 *   "<ALF>\node_modules\.bin\electron.cmd" lab/kit/reva_tts.js <script.json> <out.wav>
 *
 * Usage (Plain Node with GEMINI_API_KEY env var):
 *   node lab/kit/reva_tts.js <script.json> <out.wav>
 *
 * Script JSON schema:
 * {
 *   "model": "gemini-3.8-flash-tts",
 *   "speakers": [
 *     { "speaker": "Narator", "voice": "Sadaltager" },
 *     { "speaker": "Raka", "voice": "Puck" }
 *   ],
 *   "turns": [
 *     { "speaker": "Narator", "style": "curious, speaking briskly", "text": "..." }
 *   ]
 * }
 *
 * For single-speaker scripts, omit "speakers" and pass "voice": "Sadaltager" at top level.
 */

const fs = require('fs')
const path = require('path')
const { spawnSync } = require('child_process')

const DEFAULT_ALF_ROOT = process.env.REVA_APP ||
  'C:\\Users\\Ahmad\\OneDrive\\Documents\\A AGENTIC AI WORKS\\Agentic AI\\Automated Lunch Free'

const isElectron = Boolean(process.versions && process.versions.electron)

function parseArgs(argv) {
  const idx = argv.findIndex(a => a && a.endsWith('reva_tts.js'))
  const raw = idx >= 0 ? argv.slice(idx + 1) : argv.slice(2)
  let scriptPath = ''
  let outWav = ''
  const positional = []
  let companion = ''
  let chapterPause = 1.8
  for (let i = 0; i < raw.length; i++) {
    const tok = raw[i]
    if ((tok === '--input' || tok === '-i') && i + 1 < raw.length) {
      scriptPath = raw[++i]
    } else if ((tok === '--out' || tok === '-o') && i + 1 < raw.length) {
      outWav = raw[++i]
    } else if (tok === '--allow-companion' && i + 1 < raw.length) {
      companion = raw[++i]
    } else if (tok === '--chapter-pause' && i + 1 < raw.length) {
      chapterPause = Math.max(0, Number(raw[++i]) || 0)
    } else if (!tok.startsWith('--')) {
      positional.push(tok)
    }
  }
  if (!scriptPath) scriptPath = positional[0] || ''
  if (!outWav) outWav = positional[1] || ''
  return {
    scriptPath,
    companion,
    outWav,
    byChapter: raw.includes('--by-chapter'),
    chapterPause,
    dryRun: raw.includes('--dry-run'),
    strictLint: raw.includes('--strict-lint'),
    skipPreflight: raw.includes('--skip-preflight'),
    audition: raw.includes('--audition')
  }
}

function runPreflightCheck(scriptPath, strictLint, companion) {
  // Use the same rules and memory as the script gate, without rewriting its report.
  const project = path.basename(path.dirname(path.resolve(scriptPath))).toLowerCase() === 'audio'
  const linter = path.join(__dirname, 'reva_script_lint.py')
  const args = [linter, scriptPath, '--no-write', '--allow-companion', companion]
  const result = spawnSync('python', args, {
    encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' }
  })
  for (const line of (result.stdout || '').split(/\r?\n/)) {
    if (/SCRIPT ANTI-SLOP|est_runtime|scores|slop_tics|\[FAIL\]|\[WARN\]/.test(line)) {
      console.log('  [LINT] ' + line.trim())
    }
  }
  if (result.status !== 0) {
    if (result.error || result.stderr) console.error(result.error || result.stderr)
    if (strictLint || project) throw new Error('Script preflight failed. Resolve the findings before TTS.')
    console.warn('Standalone script did not pass preflight.')
  }
}

function wrapWav(pcm, rate = 24000) {
  const h = Buffer.alloc(44)
  h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVE', 8)
  h.write('fmt ', 12); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22)
  h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34)
  h.write('data', 36); h.writeUInt32LE(pcm.length, 40)
  return Buffer.concat([h, pcm])
}

function findAudioBlobs(node, out = []) {
  if (!node || typeof node !== 'object') return out
  if (Array.isArray(node)) { for (const item of node) findAudioBlobs(item, out); return out }
  const mime = node.mime_type || node.mimeType || ''
  if (typeof node.data === 'string' && node.data.length > 200 && (node.type === 'audio' || /^audio\//i.test(mime))) {
    out.push({ data: node.data, mime }); return out
  }
  if (node.inlineData && typeof node.inlineData.data === 'string') {
    out.push({ data: node.inlineData.data, mime: node.inlineData.mimeType || '' }); return out
  }
  for (const val of Object.values(node)) { if (val && typeof val === 'object') findAudioBlobs(val, out) }
  return out
}

function buildPayload(spec) {
  const model = spec.model || 'gemini-3.8-flash-tts'
  const turns = Array.isArray(spec.turns) ? spec.turns : []
  if (!turns.length) throw new Error('Script JSON must contain a non-empty "turns" array.')

  const isMulti = Array.isArray(spec.speakers) && spec.speakers.length > 0
  const content = turns.map(t => {
    const ann = { type: 'speech_metadata' }
    if (isMulti && t.speaker) ann.speaker = t.speaker
    if (t.style) ann.style = t.style
    return {
      type: 'text',
      text: String(t.text || '').trim(),
      annotations: [ann]
    }
  })

  const speechConfig = isMulti
    ? { speakers: spec.speakers.map(s => ({ speaker: s.speaker, voice: s.voice })) }
    : [{ voice: spec.voice || 'Sadaltager' }]

  return {
    model,
    input: [{ type: 'user_input', content }],
    response_format: spec.response_format || { type: 'audio' },
    generation_config: { speech_config: speechConfig }
  }
}

function loadKeys() {
  const envKeys = [process.env.GEMINI_API_KEY, process.env.GOOGLE_API_KEY]
    .concat(String(process.env.GEMINI_EXTRA_KEYS || '').split(/[\s,;]+/))
    .map(k => (k || '').trim())
    .filter(Boolean)
  if (envKeys.length) return [...new Set(envKeys)]

  if (isElectron) {
    const ttsPath = path.join(DEFAULT_ALF_ROOT, 'src', 'main', 'tts.js')
    if (fs.existsSync(ttsPath)) {
      const { voiceKeys } = require(ttsPath)
      const k = voiceKeys()
      if (k.length) return k
    }
  }
  throw new Error('No Gemini API key found. Set GEMINI_API_KEY or run via Automated Lunch Free Electron.')
}

function countSpokenWords(turns) {
  return (turns || [])
    .map(t => String(t.text || '').replace(/<[^>]+>/g, ' '))
    .join(' ')
    .match(/[A-Za-z0-9$%'-]+/g)?.length || 0
}

function splitChunksByChapter(spec, defaultPauseSec) {
  const turns = Array.isArray(spec.turns) ? spec.turns : []
  const chunks = []
  let cur = []
  let curKey = null
  for (let i = 0; i < turns.length; i++) {
    const t = turns[i]
    const chKey = t.chapter != null ? String(t.chapter) : '1'
    if (cur.length > 0 && chKey !== curKey) {
      const prevTurn = cur[cur.length - 1]
      const pauseSec = prevTurn.pause_after_sec != null ? Number(prevTurn.pause_after_sec) : defaultPauseSec
      chunks.push({ label: `ch${curKey}`, turns: cur, pauseAfterSec: Math.max(0, pauseSec) })
      cur = []
    }
    curKey = chKey
    cur.push(t)
    if (t.pause_after_sec != null && Number(t.pause_after_sec) > 0 && i < turns.length - 1) {
      const nextKey = turns[i + 1].chapter != null ? String(turns[i + 1].chapter) : '1'
      if (nextKey === chKey) {
        chunks.push({ label: `ch${curKey}_part`, turns: cur, pauseAfterSec: Math.max(0, Number(t.pause_after_sec)) })
        cur = []
      }
    }
  }
  if (cur.length) {
    const lastTurn = cur[cur.length - 1]
    const tailPause = lastTurn.pause_after_sec != null ? Math.max(0, Number(lastTurn.pause_after_sec)) : 0
    chunks.push({ label: `ch${curKey}`, turns: cur, pauseAfterSec: tailPause })
  }
  return chunks
}

async function callGeminiTts(payload, keyPool, label) {
  const url = 'https://generativelanguage.googleapis.com/v1beta/interactions'
  const spokenWords = countSpokenWords(payload.input[0].content)
  const planWpm = spokenWords <= 360 ? 165 : 150
  const estMin = (spokenWords / planWpm).toFixed(2)
  let json = null
  let usedKey = -1

  for (let i = 0; i < keyPool.length; i++) {
    for (let attempt = 1; attempt <= 4; attempt++) {
      console.log(`REVA TTS [${label}]: ${payload.model} (${payload.input[0].content.length} turns, ~${spokenWords} words, est ~${estMin} min @ natural 1.00x, key #${i + 1}/${keyPool.length}, try ${attempt}/4)...`)
      const res = await fetch(url, {
        method: 'POST',
        signal: AbortSignal.timeout(5 * 60 * 1000),
        headers: { 'Content-Type': 'application/json', 'x-goog-api-key': keyPool[i] },
        body: JSON.stringify(payload)
      })
      const body = await res.json().catch(() => ({}))
      if (res.status === 503 || res.status === 500) {
        if (attempt < 4) {
          const waitSec = attempt * 10
          console.log(`REVA TTS: transient HTTP ${res.status}, waiting ${waitSec}s before retry...`)
          await new Promise(r => setTimeout(r, waitSec * 1000))
          continue
        }
        throw new Error(`HTTP ${res.status}: ${JSON.stringify(body).slice(0, 600)}`)
      }
      if (res.status === 429) {
        console.log(`REVA TTS: key #${i + 1} hit 429, rotating...`)
        break
      }
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${JSON.stringify(body).slice(0, 600)}`)
      }
      json = body
      usedKey = i + 1
      break
    }
    if (json) break
  }

  if (!json) throw new Error('All configured Gemini keys hit 429 rate limit.')
  const blobs = findAudioBlobs(json)
  if (!blobs.length) throw new Error('No audio blob returned in Gemini TTS response.')
  const rate = Number(/rate=(\d+)/.exec(blobs[0].mime)?.[1] || 24000)
  const rawPcm = Buffer.concat(blobs.map(b => {
    const buf = Buffer.from(b.data, 'base64')
    return buf.slice(0, 4).toString() === 'RIFF' ? buf.slice(44) : buf
  }))
  const pcm = stripTrailingEosBurst(rawPcm, rate)
  return { pcm, rate, usedKey }
}

/**
 * Gemini 3.8 Flash TTS (`v1beta/interactions`) frequently appends a ~168ms full-scale
 * (0 dBFS / +/-32767) end-of-stream digital static burst after the final spoken word.
 * Detect that trailing burst in the last 0.45s, slice it off cleanly back to the quiet
 * gap right before it, and apply a smooth 18ms cosine fade-out so chapter joins stay silent.
 */
function stripTrailingEosBurst(pcmBuf, rate = 24000) {
  const nSamp = Math.floor(pcmBuf.length / 2)
  if (nSamp < rate * 0.5) return pcmBuf
  const win = Math.max(1, Math.floor(rate * 0.01)) // 10ms window
  const scanStart = Math.max(0, nSamp - Math.floor(rate * 0.45))
  let firstBurstSamp = -1
  for (let i = scanStart; i < nSamp; i++) {
    const v = Math.abs(pcmBuf.readInt16LE(i * 2))
    if (v >= 31200) { // >= 0.952 full-scale clipping
      firstBurstSamp = i
      break
    }
  }
  let endSamp = nSamp
  if (firstBurstSamp >= 0 && (nSamp - firstBurstSamp) <= Math.floor(rate * 0.35)) {
    // Walk backward in 10ms steps to the quiet gap right before the static burst
    let cutSamp = firstBurstSamp
    const backLimit = Math.max(0, firstBurstSamp - Math.floor(rate * 0.12))
    for (let pos = firstBurstSamp; pos >= backLimit; pos -= win) {
      let pk = 0
      const w0 = Math.max(0, pos - win)
      for (let j = w0; j < pos; j++) {
        const a = Math.abs(pcmBuf.readInt16LE(j * 2))
        if (a > pk) pk = a
      }
      if (pk < 2400) {
        cutSamp = pos
        break
      }
    }
    endSamp = Math.max(Math.floor(rate * 0.2), cutSamp)
    const strippedMs = Math.round(((nSamp - endSamp) / rate) * 1000)
    console.log(`REVA TTS: stripped ${strippedMs}ms Gemini EOS static burst at tail`)
  }
  const out = Buffer.from(pcmBuf.subarray(0, endSamp * 2))
  // Smooth 18ms cosine fade-out + 6ms fade-in to prevent any DC click at chapter seams
  const fadeOutN = Math.min(Math.floor(rate * 0.018), endSamp)
  for (let k = 0; k < fadeOutN; k++) {
    const idx = endSamp - fadeOutN + k
    const gain = 0.5 * (1 + Math.cos(Math.PI * (k / Math.max(1, fadeOutN - 1))))
    const s = Math.round(out.readInt16LE(idx * 2) * gain)
    out.writeInt16LE(Math.max(-32768, Math.min(32767, s)), idx * 2)
  }
  const fadeInN = Math.min(Math.floor(rate * 0.006), endSamp)
  for (let k = 0; k < fadeInN; k++) {
    const gain = 0.5 * (1 - Math.cos(Math.PI * (k / Math.max(1, fadeInN - 1))))
    const s = Math.round(out.readInt16LE(k * 2) * gain)
    out.writeInt16LE(Math.max(-32768, Math.min(32767, s)), k * 2)
  }
  return out
}

async function run() {
  const { scriptPath, outWav, byChapter, chapterPause, dryRun, strictLint, skipPreflight, audition, companion } = parseArgs(process.argv)
  if (!scriptPath || !outWav) {
    console.error('Usage: reva_tts.js <script.json> <out.wav> [--by-chapter] [--chapter-pause 1.8] [--dry-run] [--strict-lint] [--audition]')
    process.exitCode = 2
    return
  }

  const spec = JSON.parse(fs.readFileSync(scriptPath, 'utf8'))
  if (!skipPreflight) {
    runPreflightCheck(scriptPath, strictLint, companion)
  }

  const chunks = byChapter
    ? splitChunksByChapter(spec, chapterPause)
    : [{ label: '1-shot', turns: spec.turns || [], pauseAfterSec: 0 }]

  if (dryRun) {
    if (byChapter) {
      console.log(JSON.stringify({
        mode: 'by-chapter',
        chunks: chunks.map(c => ({
          label: c.label,
          turns: c.turns.length,
          words: countSpokenWords(c.turns),
          pause_after_sec: c.pauseAfterSec,
          payload: buildPayload({ ...spec, turns: c.turns })
        }))
      }, null, 2))
    } else {
      console.log(JSON.stringify(buildPayload(spec), null, 2))
    }
    return
  }

  const keys = loadKeys()
  const probePayload = buildPayload({ ...spec, turns: chunks[0].turns })
  const isCustomVoice = JSON.stringify(probePayload.generation_config || {}).includes('voice_')
  const keyPool = isCustomVoice ? [keys[0]] : keys

  const pcmParts = []
  const chapterOffsets = []
  let rate = 24000
  let usedKey = -1
  let cursorSec = 0

  for (let idx = 0; idx < chunks.length; idx++) {
    const ch = chunks[idx]
    const payload = buildPayload({ ...spec, turns: ch.turns })
    if (idx > 0) await new Promise(r => setTimeout(r, 2500))
    const res = await callGeminiTts(payload, keyPool, ch.label)
    rate = res.rate
    usedKey = res.usedKey
    const chDur = res.pcm.length / (rate * 2)
    chapterOffsets.push({
      label: ch.label,
      start_sec: Number(cursorSec.toFixed(3)),
      speech_dur_sec: Number(chDur.toFixed(3)),
      pause_after_sec: Number(ch.pauseAfterSec.toFixed(3))
    })
    pcmParts.push(res.pcm)
    cursorSec += chDur
    if (ch.pauseAfterSec > 0) {
      const silBytes = Math.round(ch.pauseAfterSec * rate) * 2
      pcmParts.push(Buffer.alloc(silBytes))
      cursorSec += ch.pauseAfterSec
    }
  }

  const fullPcm = Buffer.concat(pcmParts)
  const wavBytes = wrapWav(fullPcm, rate)
  const spokenWords = countSpokenWords(spec.turns)

  fs.mkdirSync(path.dirname(path.resolve(outWav)), { recursive: true })
  fs.writeFileSync(outWav, wavBytes)

  const durationSec = Number((fullPcm.length / (rate * 2)).toFixed(3))
  const metaPath = outWav.replace(/\.wav$/i, '.meta.json')
  fs.writeFileSync(metaPath, JSON.stringify({
    model: spec.model || 'gemini-3.8-flash-tts',
    endpoint: 'v1beta/interactions',
    mode: byChapter ? 'by-chapter' : '1-shot',
    requests_used: chunks.length,
    used_key_index: usedKey,
    turns_count: (spec.turns || []).length,
    spoken_words_approx: spokenWords,
    speakers: spec.speakers || [{ speaker: 'Narrator', voice: spec.voice || 'Sadaltager' }],
    chapter_offsets_sec: byChapter ? chapterOffsets : undefined,
    wav_bytes: wavBytes.length,
    sample_rate: rate,
    duration_sec: durationSec,
    tempo_policy: 'natural_1.00x_no_timestretch',
    out_wav: path.resolve(outWav)
  }, null, 2))

  console.log(`REVA TTS SUCCESS: ${outWav} (${durationSec.toFixed(2)}s / ${(durationSec / 60).toFixed(2)} min, ${chunks.length} req(s), ${wavBytes.length} bytes — keep natural 1.00x speed; never apply atempo speedup/slowdown)`)

  if (audition) {
    const outDir = path.dirname(path.resolve(outWav))
    const qcDir = path.basename(outDir) === 'audio' ? path.join(path.dirname(outDir), 'qc') : outDir
    fs.mkdirSync(qcDir, { recursive: true })
    const hookMp3 = path.join(qcDir, 'audition_hook.mp3')
    spawnSync('ffmpeg', ['-y', '-hide_banner', '-loglevel', 'error', '-i', outWav, '-ss', '0', '-t', '30', '-b:a', '128k', hookMp3])
    if (fs.existsSync(hookMp3)) console.log(`REVA TTS AUDITION: ${hookMp3}`)
  }
}

if (isElectron) {
  const { app } = require('electron')
  app.setName('Free Lunch')
  app.whenReady().then(() => run().catch(err => {
    console.error('REVA TTS FAILED:', err.message)
    process.exitCode = 1
  }).finally(() => app.quit()))
} else {
  run().catch(err => {
    console.error('REVA TTS FAILED:', err.message)
    process.exitCode = 1
  })
}
