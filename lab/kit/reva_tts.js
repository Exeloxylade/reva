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

const DEFAULT_ALF_ROOT = process.env.REVA_APP ||
  'C:\\Users\\Ahmad\\OneDrive\\Documents\\A AGENTIC AI WORKS\\Agentic AI\\Automated Lunch Free'

const isElectron = Boolean(process.versions && process.versions.electron)

function parseArgs(argv) {
  const args = argv.slice(isElectron ? 2 : 2).filter(a => !a.startsWith('--'))
  // When invoked via electron.cmd <script> <in.json> <out.wav>, argv[0]=electron, argv[1]=reva_tts.js
  const idx = argv.findIndex(a => a && a.endsWith('reva_tts.js'))
  const positional = (idx >= 0 ? argv.slice(idx + 1) : args).filter(a => !a.startsWith('--'))
  return {
    scriptPath: positional[0],
    outWav: positional[1],
    dryRun: argv.includes('--dry-run')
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

async function run() {
  const { scriptPath, outWav, dryRun } = parseArgs(process.argv)
  if (!scriptPath || !outWav) {
    console.error('Usage: reva_tts.js <script.json> <out.wav> [--dry-run]')
    process.exitCode = 2
    return
  }

  const spec = JSON.parse(fs.readFileSync(scriptPath, 'utf8'))
  const payload = buildPayload(spec)

  if (dryRun) {
    console.log(JSON.stringify(payload, null, 2))
    return
  }

  const keys = loadKeys()
  const url = 'https://generativelanguage.googleapis.com/v1beta/interactions'
  let json = null
  let usedKey = -1

  const isCustomVoice = JSON.stringify(payload.generation_config || {}).includes('voice_')
  const keyPool = isCustomVoice ? [keys[0]] : keys

  for (let i = 0; i < keyPool.length; i++) {
    for (let attempt = 1; attempt <= 4; attempt++) {
      console.log(`REVA TTS: 1-shot ${payload.model} (${payload.input[0].content.length} turns, key #${i + 1}/${keyPool.length}, try ${attempt}/4)...`)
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
  let wavBytes
  if (blobs.length === 1) {
    const buf = Buffer.from(blobs[0].data, 'base64')
    wavBytes = buf.slice(0, 4).toString() === 'RIFF' ? buf : wrapWav(buf, rate)
  } else {
    const pcm = Buffer.concat(blobs.map(b => {
      const buf = Buffer.from(b.data, 'base64')
      return buf.slice(0, 4).toString() === 'RIFF' ? buf.slice(44) : buf
    }))
    wavBytes = wrapWav(pcm, rate)
  }

  fs.mkdirSync(path.dirname(path.resolve(outWav)), { recursive: true })
  fs.writeFileSync(outWav, wavBytes)

  const metaPath = outWav.replace(/\.wav$/i, '.meta.json')
  fs.writeFileSync(metaPath, JSON.stringify({
    model: payload.model,
    endpoint: 'v1beta/interactions',
    requests_used: 1,
    used_key_index: usedKey,
    turns_count: payload.input[0].content.length,
    speakers: spec.speakers || [{ speaker: 'Narrator', voice: spec.voice || 'Sadaltager' }],
    wav_bytes: wavBytes.length,
    sample_rate: rate,
    out_wav: path.resolve(outWav)
  }, null, 2))

  console.log(`REVA TTS SUCCESS: ${outWav} (${wavBytes.length} bytes, 1 RPM)`)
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
