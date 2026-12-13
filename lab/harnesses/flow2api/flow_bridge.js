'use strict'
/**
 * flow_bridge.js - Zero-UI Headless Electron/Node CLI Bridge into Automated Lunch Free's
 * pre-configured local flow2api installation & encrypted settings store.
 *
 * Usage:
 *   electron.exe flow_bridge.js --cmd-file cmd.json --result-file res.json
 *
 * Runs without an Electron window. Flow Chromium runs headlessly by default.
 */
const fs = require('fs')
const path = require('path')
const { app } = require('electron')

function parseArg(name) {
  const key = '--' + name
  for (let i = 2; i < process.argv.length; i++) {
    if (process.argv[i] === key && i + 1 < process.argv.length) return process.argv[i + 1]
    if (process.argv[i].startsWith(key + '=')) return process.argv[i].slice(key.length + 1)
  }
  return ''
}

if (process.env.FL_USER_DATA) app.setPath('userData', path.resolve(process.env.FL_USER_DATA))
else app.setPath('userData', path.join(app.getPath('appData'), 'Free Lunch'))

const APP_DIR = path.resolve(process.env.REVA_APP || path.join(__dirname, '..', '..', '..', '..', 'Automated Lunch Free'))
const M = f => require(path.join(APP_DIR, 'src', 'main', f))

const sleep = ms => new Promise(r => setTimeout(r, ms))
const TAB_NOT_READY = /page_not_ready|request_timeout|Flow studio is not ready|Flow tab request timed out/i

function writeResult(file, obj) {
  if (!file) return
  fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true })
  fs.writeFileSync(file, JSON.stringify(obj, null, 2), 'utf8')
}

function sanitizeAccounts(accounts) {
  return (accounts || []).map(a => ({
    id: a.id,
    enabled: Boolean(a.enabled),
    connected: Boolean(a.connected),
    ready: Boolean(a.ready),
    credits: a.credits ?? null,
    profileId: a.profileId || 'flow1',
    problem: a.problem || ''
  }))
}

async function isFlowServerRunning(flowSetup, settings) {
  const key = settings.getSecret('flowLocalKey')
  if (!key) return false
  try {
    const res = await fetch(`${flowSetup.localFlowUrl()}/v1/models`, {
      headers: { Authorization: `Bearer ${key}` },
      signal: AbortSignal.timeout(3000)
    })
    return Boolean(res.ok)
  } catch {
    return false
  }
}

async function reuseRunningFlow(flowSetup, settings) {
  if (!await isFlowServerRunning(flowSetup, settings)) return false
  const realStatus = flowSetup.status
  flowSetup.status = () => ({ ...realStatus(), state: 'running' })
  return true
}

async function adminSummary(flowSetup, settings) {
  try {
    const base = flowSetup.localFlowUrl()
    const password = settings.getSecret('flowAdmin')
    if (!password) return null
    const login = await fetch(`${base}/api/admin/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: 'admin', password }),
      signal: AbortSignal.timeout(5000)
    })
    if (!login.ok) return null
    const { token } = await login.json()
    if (!token) return null
    const res = await fetch(`${base}/api/tokens`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: AbortSignal.timeout(8000)
    })
    if (!res.ok) return null
    const tokens = await res.json()
    if (!Array.isArray(tokens)) return null
    const ok = t => Boolean(t.is_active) && !t.at_expired && (t.browser_bridge
      ? Boolean(t.browser_connected) && Boolean(t.credits_updated_at) && !/failed|error|not ready|timeout/i.test(t.last_st_refresh_result || '')
      : Boolean(t.at))
    const mapped = tokens.map(t => ({
      id: t.id,
      enabled: Boolean(t.is_active),
      connected: t.browser_bridge ? Boolean(t.browser_connected) : Boolean(t.at),
      ready: ok(t),
      credits: t.credits ?? t.remaining_credits ?? null,
      profileId: settings.getSettings().flowAccountProfiles?.[t.id] || 'flow1',
      problem: ok(t) ? '' : (t.last_st_refresh_result || 'inactive/not ready')
    }))
    return { activeAccounts: mapped.filter(x => x.ready).length, accounts: mapped }
  } catch {
    return null
  }
}

app.on('window-all-closed', () => {})

app.whenReady().then(async () => {
  const cmdFile = parseArg('cmd-file')
  const resultFile = parseArg('result-file')
  const flowSetup = M('flowSetup')
  const flow = M('flow')
  const settings = M('settings')
  let flowBrowser = null
  try { flowBrowser = M('flowBrowser') } catch { /* optional */ }
  const { safeError } = M('providers')

  let ownFlow = false
  let exitCode = 0
  let secretsToRedact = []
  const logs = []
  const log = msg => {
    let s = String(msg || '')
    try {
      if (secretsToRedact.length) s = safeError(s, secretsToRedact)
    } catch { /* fallback */ }
    logs.push(s)
    console.log(`[flow-bridge] ${s}`)
  }

  async function ensureServerOnly() {
    if (await reuseRunningFlow(flowSetup, settings)) {
      return false
    }
    const st = flowSetup.status()
    if (!st.installed) throw new Error('flow2api is not installed inside Automated Lunch Free yet.')
    log('Starting local flow2api server...')
    await flowSetup.start()
    const after = flowSetup.status()
    if (after.state !== 'running') {
      throw new Error(after.error || after.message || 'flow2api failed to start.')
    }
    return true
  }

  async function ensureConnected({ headless = true, requireReady = true, allowConnect = true } = {}) {
    if (!allowConnect || typeof flowSetup.connectCli !== 'function') {
      const started = await ensureServerOnly()
      return { started, usedConnectCli: false }
    }
    const cfgNow = settings.getSettings()
    if (!cfgNow.flowLocalEnabled) throw new Error('flowLocalEnabled is disabled in Automated Lunch Free settings.')
    if (!flowSetup.status().installed) throw new Error('flow2api is not installed inside Automated Lunch Free yet.')

    const preRunning = await isFlowServerRunning(flowSetup, settings)
    if (!preRunning) ownFlow = true
    try {
      const conn = await flowSetup.connectCli({
        headless,
        log,
        signal: AbortSignal.timeout(240000)
      })
      ownFlow = Boolean(conn?.ownFlow)
      return { started: ownFlow, usedConnectCli: true }
    } catch (err) {
      if (!requireReady && flowSetup.status().state === 'running') {
        log(err?.message || String(err))
        return { started: ownFlow, usedConnectCli: true, connectError: err }
      }
      throw err
    }
  }

  try {
    const cmd = cmdFile ? JSON.parse(fs.readFileSync(cmdFile, 'utf8')) : { action: 'status' }
    const action = String(cmd.action || 'status')
    const cfg = settings.getSettings()
    secretsToRedact = [settings.getSecret('flowLocalKey'), settings.getSecret('flowAdmin'), settings.getSecret('flowKey')].filter(Boolean)
    const useHeadless = !cmd.visible && cmd.headless !== false
    const connectBrowser = action === 'generate' || action === 'batch' || (action === 'accounts' && cmd.connect !== false)
    process.env.FL_FLOW_HEADLESS = connectBrowser && useHeadless ? '1' : '0'

    if (action === 'status') {
      const running = await reuseRunningFlow(flowSetup, settings)
      const st = flowSetup.status()
      const acct = running ? await adminSummary(flowSetup, settings) : null
      writeResult(resultFile, {
        ok: true,
        backend: 'alf',
        appDir: APP_DIR,
        url: flowSetup.localFlowUrl(),
        flowLocalEnabled: Boolean(cfg.flowLocalEnabled),
        flowHeadless: useHeadless,
        headlessSupported: typeof flowSetup.connectCli === 'function',
        installed: Boolean(st.installed),
        state: running ? 'running' : st.state,
        videoModel: cfg.videoModel || 'omni-1.2-flash',
        accountReady: acct ? acct.activeAccounts > 0 : Boolean(st.accountReady),
        activeAccounts: acct ? acct.activeAccounts : st.activeAccounts,
        accounts: acct ? acct.accounts : [],
        message: running
          ? 'Connected to running flow2api service.'
          : (st.installed && st.message === 'Not installed'
            ? 'Installed in Automated Lunch Free (stopped; auto-starts and connects headlessly on demand).'
            : st.message)
      })
    } else if (action === 'accounts') {
      const allowConnect = cmd.connect !== false
      const { usedConnectCli, connectError } = await ensureConnected({
        headless: useHeadless,
        requireReady: false,
        allowConnect
      })
      if (cmd.verify && (!usedConnectCli || connectError || !useHeadless)) {
        await flowSetup.checkAccounts(AbortSignal.timeout(120000), log)
      }
      const cur = flowSetup.status()
      const st = (Array.isArray(cur.accounts) && cur.accounts.length)
        ? cur
        : ((ownFlow ? await flowSetup.check(10000) : (await adminSummary(flowSetup, settings)) || await flowSetup.check(10000)))
      const accounts = sanitizeAccounts(st.accounts)
      writeResult(resultFile, {
        ok: true,
        backend: 'alf',
        url: flowSetup.localFlowUrl(),
        headless: useHeadless,
        activeAccounts: accounts.filter(a => a.ready).length,
        accounts,
        logs
      })
    } else if (action === 'models') {
      // Models endpoint is served directly by flow2api HTTP server; avoid launching Chrome just to list models.
      const origHasProfile = flowBrowser && typeof flowBrowser.hasProfile === 'function' ? flowBrowser.hasProfile : null
      if (origHasProfile) flowBrowser.hasProfile = () => false
      try {
        ownFlow = await ensureServerOnly()
        const models = await flow.listModels(AbortSignal.timeout(30000))
        writeResult(resultFile, {
          ok: true,
          backend: 'alf',
          url: flowSetup.localFlowUrl(),
          kind: cmd.kind || 'all',
          models,
          logs
        })
      } finally {
        if (origHasProfile) flowBrowser.hasProfile = origHasProfile
      }
    } else if (action === 'generate') {
      const kind = cmd.kind === 'video' ? 'video' : 'image'
      let model = String(cmd.model || '').trim()
      if (kind === 'image' && !model) throw new Error('Missing resolved Nano Banana 3 model. Run generation through reva flow.')
      const { usedConnectCli } = await ensureConnected({
        headless: useHeadless,
        requireReady: true,
        allowConnect: true
      })
      if (!usedConnectCli) {
        const acct = ownFlow ? await flowSetup.check(10000) : (await adminSummary(flowSetup, settings)) || { activeAccounts: 1, accounts: [] }
        if (cmd.verify) {
          if (ownFlow) {
            await flowSetup.prepareGeneration(AbortSignal.timeout(120000), log)
          } else {
            const base = flowSetup.localFlowUrl()
            const login = await fetch(`${base}/api/admin/login`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ username: 'admin', password: settings.getSecret('flowAdmin') }),
              signal: AbortSignal.timeout(10000)
            })
            const { token } = await login.json()
            const toks = await (await fetch(`${base}/api/tokens`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(10000) })).json()
            const cands = toks.filter(t => t.is_active && t.browser_bridge && t.browser_connected)
            await Promise.all(cands.map(t => fetch(`${base}/api/tokens/${t.id}/refresh-credits`, { method: 'POST', headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(60000) })))
          }
        } else if (acct.activeAccounts === 0) {
          if (typeof flowSetup.wakeFlow === 'function') {
            await flowSetup.wakeFlow({ log, signal: AbortSignal.timeout(120000) })
          }
          throw new Error('No ready Google Flow account connected in flow2api. Open Settings -> Google Flow once to sign in and retry.')
        }
      } else if (!useHeadless && cmd.verify) {
        await flowSetup.checkAccounts(AbortSignal.timeout(120000), log)
      }

      if (kind === 'video') {
        const aspect = cmd.aspect === '9:16' || cmd.aspect === 'portrait' ? '9:16' : '16:9'
        const seconds = Number(cmd.seconds || 6)
        if (!model) {
          model = flow.videoModel(aspect, seconds)
        } else if (!model.startsWith('veo_3_1_') && !/-\d+s-(?:landscape|portrait)$/.test(model)) {
          model = `${model}-${flow.clipSeconds(seconds, aspect)}s-${flow.orientation(aspect)}`
        }
      }

      const outFile = path.resolve(String(cmd.outFile))
      const signal = AbortSignal.timeout(30 * 60 * 1000)
      const retryWaitMs = Math.max(0, Number(cmd.retryWaitMs ?? 12000))
      const maxAttempts = 2
      let lastErr = null
      for (let attempt = 1; attempt <= maxAttempts; attempt++) {
        try {
          await flow.generate({
            model,
            prompt: String(cmd.prompt || ''),
            images: Array.isArray(cmd.refs) ? cmd.refs : [],
            kind,
            outFile,
            signal,
            log
          })
          lastErr = null
          break
        } catch (err) {
          lastErr = err
          const msg = err?.message || String(err)
          if (attempt < maxAttempts && TAB_NOT_READY.test(msg)) {
            log(`Flow tab unready on attempt ${attempt} (${msg.slice(0, 120)}); waking Flow${useHeadless ? ' headlessly' : ''} and retrying...`)
            if (!useHeadless && typeof flowSetup.openProfiles === 'function') {
              await flowSetup.openProfiles({ headless: false, log, signal }).catch(() => {})
            } else if (typeof flowSetup.wakeFlow === 'function') {
              await flowSetup.wakeFlow({ log, signal }).catch(() => {})
            }
            if (retryWaitMs > 0) await sleep(retryWaitMs)
            continue
          }
          throw err
        }
      }
      if (lastErr) throw lastErr

      const sz = fs.existsSync(outFile) ? fs.statSync(outFile).size : 0
      writeResult(resultFile, {
        ok: true,
        backend: 'alf',
        headless: useHeadless,
        kind,
        model,
        out_file: outFile,
        bytes: sz,
        logs
      })
    } else if (action === 'batch') {
      const jobs = Array.isArray(cmd.jobs) ? cmd.jobs : []
      if (!jobs.length) throw new Error('Batch request contains no jobs.')
      const continueOnError = cmd.continueOnError !== false
      const retryWaitMs = Math.max(0, Number(cmd.retryWaitMs ?? 12000))

      const { usedConnectCli } = await ensureConnected({
        headless: useHeadless,
        requireReady: true,
        allowConnect: true
      })
      if (!usedConnectCli) {
        const acct = ownFlow ? await flowSetup.check(10000) : (await adminSummary(flowSetup, settings)) || { activeAccounts: 1, accounts: [] }
        if (cmd.verify) {
          if (ownFlow) {
            await flowSetup.prepareGeneration(AbortSignal.timeout(120000), log)
          } else {
            const base = flowSetup.localFlowUrl()
            const login = await fetch(`${base}/api/admin/login`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ username: 'admin', password: settings.getSecret('flowAdmin') }),
              signal: AbortSignal.timeout(10000)
            })
            const { token } = await login.json()
            const toks = await (await fetch(`${base}/api/tokens`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(10000) })).json()
            const cands = toks.filter(t => t.is_active && t.browser_bridge && t.browser_connected)
            await Promise.all(cands.map(t => fetch(`${base}/api/tokens/${t.id}/refresh-credits`, { method: 'POST', headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(60000) })))
          }
        } else if (acct.activeAccounts === 0) {
          if (typeof flowSetup.wakeFlow === 'function') {
            await flowSetup.wakeFlow({ log, signal: AbortSignal.timeout(120000) })
          }
          throw new Error('No ready Google Flow account connected in flow2api. Open Settings -> Google Flow once to sign in and retry.')
        }
      } else if (!useHeadless && cmd.verify) {
        await flowSetup.checkAccounts(AbortSignal.timeout(120000), log)
      }

      const results = []
      for (let i = 0; i < jobs.length; i++) {
        const j = jobs[i] || {}
        const jKind = j.kind === 'video' ? 'video' : 'image'
        let jModel = String(j.model || '').trim()
        if (jKind === 'image' && !jModel) {
          results.push({ index: i, id: j.id || `job_${i}`, ok: false, error: 'Missing resolved Nano Banana 3 model.' })
          if (!continueOnError) break
          continue
        }
        if (jKind === 'video') {
          const aspect = j.aspect === '9:16' || j.aspect === 'portrait' ? '9:16' : '16:9'
          const seconds = Number(j.seconds || 6)
          if (!jModel) {
            jModel = flow.videoModel(aspect, seconds)
          } else if (!jModel.startsWith('veo_3_1_') && !/-\d+s-(?:landscape|portrait)$/.test(jModel)) {
            jModel = `${jModel}-${flow.clipSeconds(seconds, aspect)}s-${flow.orientation(aspect)}`
          }
        }
        const outFile = path.resolve(String(j.outFile))
        const refs = Array.isArray(j.refs) ? j.refs : []
        const missingRef = refs.find(r => !fs.existsSync(r))
        if (missingRef) {
          results.push({ index: i, id: j.id || `job_${i}`, ok: false, out_file: outFile, error: `reference image not found: ${missingRef}` })
          if (!continueOnError) break
          continue
        }
        log(`Batch [${i + 1}/${jobs.length}] ${j.id || path.basename(outFile)} (${jKind}, ${jModel})`)
        const signal = AbortSignal.timeout(30 * 60 * 1000)
        const maxAttempts = 2
        let lastErr = null
        for (let attempt = 1; attempt <= maxAttempts; attempt++) {
          try {
            await flow.generate({
              model: jModel,
              prompt: String(j.prompt || ''),
              images: refs,
              kind: jKind,
              outFile,
              signal,
              log
            })
            lastErr = null
            break
          } catch (err) {
            lastErr = err
            const msg = err?.message || String(err)
            if (attempt < maxAttempts && TAB_NOT_READY.test(msg)) {
              log(`Flow tab unready on batch item ${i + 1} attempt ${attempt}; waking Flow and retrying...`)
              if (!useHeadless && typeof flowSetup.openProfiles === 'function') {
                await flowSetup.openProfiles({ headless: false, log, signal }).catch(() => {})
              } else if (typeof flowSetup.wakeFlow === 'function') {
                await flowSetup.wakeFlow({ log, signal }).catch(() => {})
              }
              if (retryWaitMs > 0) await sleep(retryWaitMs)
              continue
            }
            break
          }
        }
        if (lastErr) {
          let emsg = lastErr?.message || String(lastErr)
          try { if (secretsToRedact.length) emsg = safeError(emsg, secretsToRedact) } catch { /* fallback */ }
          results.push({ index: i, id: j.id || `job_${i}`, ok: false, kind: jKind, model: jModel, out_file: outFile, error: emsg })
          if (!continueOnError) break
        } else {
          const sz = fs.existsSync(outFile) ? fs.statSync(outFile).size : 0
          results.push({ index: i, id: j.id || `job_${i}`, ok: true, kind: jKind, model: jModel, out_file: outFile, bytes: sz })
        }
      }
      const failedCount = results.filter(r => !r.ok).length
      writeResult(resultFile, {
        ok: failedCount === 0,
        backend: 'alf',
        headless: useHeadless,
        total: jobs.length,
        succeeded: results.filter(r => r.ok).length,
        failed: failedCount,
        results,
        logs
      })
      if (failedCount > 0 && !continueOnError) exitCode = 1
    } else {
      throw new Error(`Unknown action: ${action}`)
    }
  } catch (err) {
    exitCode = 1
    let msg = err?.message || String(err)
    try {
      const secrets = [settings.getSecret('flowLocalKey'), settings.getSecret('flowAdmin'), settings.getSecret('flowKey')].filter(Boolean)
      msg = safeError(err, secrets)
    } catch { /* fallback below */ }
    writeResult(resultFile, { ok: false, error: msg, logs })
  } finally {
    try {
      if (ownFlow) {
        if (typeof flowSetup.shutdown === 'function') flowSetup.shutdown()
        else flowSetup.stop()
      }
    } catch { /* clean teardown */ }
    setTimeout(() => app.exit(exitCode), 250)
  }
})
