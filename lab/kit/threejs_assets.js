/**
 * threejs_assets.js - REVA Lab One-Line Three.js Asset Loader & Kitbashing Kit.
 *
 * Works with BOTH Three.js WebGPU (`three/webgpu` r187+) and standard WebGL ESM (`three`).
 * Reads `<lab>/assets/catalog.json` via REVA's `/@assets/` mount (served by `reva_render.py`)
 * or any custom `baseUrl` (e.g. `../../../lab/assets`).
 *
 * Quick usage:
 *   import * as THREE from 'three';
 *   import { createAssetLoader } from '/@kit/threejs_assets.js';
 *
 *   const assets = await createAssetLoader({ THREE, scene, renderer });
 *   await assets.loadHDRI('daylight_clear_1k', { intensity: 0.55 });
 *   const crate = await assets.loadModel('wooden_crate_01', { height: 1.1, groundY: 0 });
 *   scene.add(crate);
 *   const woodMat = await assets.loadPBR('wood_planks', { repeat: [4, 4] });
 *   // Deterministic animation scrubbing for video rendering:
 *   assets.playClip(fox, 'Run');
 *   window.render = (t) => { assets.setTime(t); renderer.render(scene, camera); };
 */

async function _importAddon(paths) {
  let lastErr = null;
  for (const p of paths) {
    try {
      return await import(p);
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr || new Error(`Failed to import addon from: ${paths.join(', ')}`);
}

export class RevaAssets {
  constructor({ THREE, scene = null, renderer = null, baseUrl = '/@assets', catalogUrl = null } = {}) {
    if (!THREE) throw new Error('RevaAssets requires { THREE }');
    this.THREE = THREE;
    this.scene = scene;
    this.renderer = renderer;
    this.baseUrl = String(baseUrl || '/@assets').replace(/\/+$/, '');
    this.catalogUrl = catalogUrl || `${this.baseUrl}/catalog.json`;
    this.catalog = null;
    this._byId = new Map();
    this._gltfCache = new Map();
    this._texCache = new Map();
    this._hdrCache = new Map();
    this._mixers = [];
    this._gltfLoader = null;
    this._texLoader = new THREE.TextureLoader();
    this._hdrLoader = null;
    this._exrLoader = null;
    this._skeletonClone = null;
  }

  async loadCatalog(force = false) {
    if (this.catalog && !force) return this.catalog;
    const candidates = [this.catalogUrl, `${this.baseUrl}/catalog.json`, '/@reva/lab/assets/catalog.json'];
    for (const url of candidates) {
      try {
        const res = await fetch(url, { cache: 'no-store' });
        if (!res.ok) continue;
        const data = await res.json();
        if (data && Array.isArray(data.assets)) {
          this.catalog = data;
          if (url.startsWith('/@reva/lab/assets/')) {
            this.baseUrl = '/@reva/lab/assets';
          }
          this._byId.clear();
          for (const a of data.assets) {
            if (a && a.id) this._byId.set(String(a.id).toLowerCase(), a);
          }
          return this.catalog;
        }
      } catch (_err) {
        // try next fallback
      }
    }
    this.catalog = { schema: 'reva-threejs-assets', version: 1, assets: [] };
    return this.catalog;
  }

  getEntry(id) {
    if (!id) return null;
    const key = String(id).trim().toLowerCase();
    return this._byId.get(key) || null;
  }

  find(query = '', kind = 'all') {
    const assets = (this.catalog && this.catalog.assets) || [];
    const toks = String(query || '').toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
    return assets.filter((a) => {
      if (kind && kind !== 'all' && a.kind !== kind) return false;
      if (!toks.length) return true;
      const hay = `${a.id} ${a.name || ''} ${(a.tags || []).join(' ')}`.toLowerCase();
      return toks.every((t) => hay.includes(t));
    });
  }

  resolveUrl(relOrUrl) {
    const s = String(relOrUrl || '').trim();
    if (!s) return '';
    if (/^(https?:|blob:|data:|\/)/i.test(s)) return s;
    return `${this.baseUrl}/${s.replace(/^\/+/, '')}`;
  }

  async _getGLTFLoader() {
    if (this._gltfLoader) return this._gltfLoader;
    const mod = await _importAddon([
      'three/addons/loaders/GLTFLoader.js',
      'three/examples/jsm/loaders/GLTFLoader.js',
    ]);
    this._gltfLoader = new mod.GLTFLoader();
    return this._gltfLoader;
  }

  async _getSkeletonClone() {
    if (this._skeletonClone) return this._skeletonClone;
    try {
      const mod = await _importAddon([
        'three/addons/utils/SkeletonUtils.js',
        'three/examples/jsm/utils/SkeletonUtils.js',
      ]);
      this._skeletonClone = mod.clone;
    } catch (_err) {
      this._skeletonClone = (src) => src.clone(true);
    }
    return this._skeletonClone;
  }

  async _getHDRLoader(ext) {
    if (ext === 'exr') {
      if (this._exrLoader) return this._exrLoader;
      const mod = await _importAddon([
        'three/addons/loaders/EXRLoader.js',
        'three/examples/jsm/loaders/EXRLoader.js',
      ]);
      this._exrLoader = new mod.EXRLoader();
      return this._exrLoader;
    }
    if (this._hdrLoader) return this._hdrLoader;
    const rev = parseInt(this.THREE.REVISION, 10) || 170;
    const paths = rev >= 179
      ? ['three/addons/loaders/HDRLoader.js', 'three/addons/loaders/RGBELoader.js', 'three/examples/jsm/loaders/RGBELoader.js']
      : ['three/addons/loaders/RGBELoader.js', 'three/examples/jsm/loaders/RGBELoader.js', 'three/addons/loaders/HDRLoader.js'];
    const mod = await _importAddon(paths);
    const Ctor = mod.HDRLoader || mod.RGBELoader;
    this._hdrLoader = new Ctor();
    return this._hdrLoader;
  }

  async _loadRawGLTF(idOrUrl) {
    await this.loadCatalog();
    const entry = this.getEntry(idOrUrl);
    const url = entry ? this.resolveUrl(entry.path) : this.resolveUrl(idOrUrl);
    if (!this._gltfCache.has(url)) {
      const loader = await this._getGLTFLoader();
      const promise = new Promise((resolve, reject) => {
        loader.load(url, (gltf) => resolve({ gltf, entry, url }), undefined, reject);
      });
      this._gltfCache.set(url, promise);
    }
    return this._gltfCache.get(url);
  }

  /**
   * Load a .glb/.gltf model from local catalog ID or URL with automatic normalization.
   */
  async loadModel(idOrUrl, opts = {}) {
    const {
      height = null,
      maxDim = null,
      scale = null,
      centerXZ = true,
      groundY = 0,
      position = null,
      rotationY = 0,
      rotation = null,
      castShadow = true,
      receiveShadow = true,
      fixAlphaCutout = false,
      alphaTest = 0.42,
      envMapIntensity = null,
      materialOverride = null,
      name = null,
    } = opts;

    const THREE = this.THREE;
    const { gltf, entry, url } = await this._loadRawGLTF(idOrUrl);

    let hasSkinned = false;
    gltf.scene.traverse((ch) => {
      if (ch.isSkinnedMesh) hasSkinned = true;
    });

    const cloneFn = hasSkinned ? await this._getSkeletonClone() : (s) => s.clone(true);
    const model = cloneFn(gltf.scene);

    model.traverse((ch) => {
      if (!ch.isMesh) return;
      ch.castShadow = Boolean(castShadow);
      ch.receiveShadow = Boolean(receiveShadow);
      if (materialOverride) {
        ch.material = materialOverride;
        return;
      }
      const mats = Array.isArray(ch.material) ? ch.material : [ch.material];
      for (const m of mats) {
        if (!m) continue;
        if (envMapIntensity !== null && 'envMapIntensity' in m) {
          m.envMapIntensity = envMapIntensity;
        }
        if (fixAlphaCutout && m.transparent && m.map) {
          m.transparent = false;
          m.alphaTest = alphaTest;
          m.depthWrite = true;
          m.side = THREE.DoubleSide;
          m.needsUpdate = true;
        }
      }
    });

    // Measure unscaled bounds
    model.updateMatrixWorld(true);
    const rawBox = new THREE.Box3().setFromObject(model);
    const rawSize = new THREE.Vector3();
    rawBox.getSize(rawSize);

    let s = 1.0;
    if (typeof scale === 'number' && scale > 0) {
      s = scale;
    } else if (typeof height === 'number' && height > 0 && rawSize.y > 1e-5) {
      s = height / rawSize.y;
    } else if (typeof maxDim === 'number' && maxDim > 0) {
      const m = Math.max(rawSize.x, rawSize.y, rawSize.z);
      if (m > 1e-5) s = maxDim / m;
    }
    model.scale.multiplyScalar(s);
    model.updateMatrixWorld(true);

    // Re-measure after scaling and pivot-align into a clean wrapper Group
    const box = new THREE.Box3().setFromObject(model);
    const center = new THREE.Vector3();
    const size = new THREE.Vector3();
    box.getCenter(center);
    box.getSize(size);

    if (centerXZ) {
      model.position.x -= center.x;
      model.position.z -= center.z;
    }
    if (groundY !== null && groundY !== undefined) {
      model.position.y += groundY - box.min.y;
    }

    const wrapper = new THREE.Group();
    wrapper.name = name || (entry ? entry.id : String(idOrUrl));
    wrapper.add(model);

    if (Array.isArray(position) && position.length >= 3) {
      wrapper.position.set(position[0], position[1], position[2]);
    }
    if (Array.isArray(rotation) && rotation.length >= 3) {
      wrapper.rotation.set(rotation[0], rotation[1], rotation[2]);
    } else if (rotationY) {
      wrapper.rotation.y = rotationY;
    }

    wrapper.userData.revaAsset = {
      id: entry ? entry.id : String(idOrUrl),
      url,
      clips: gltf.animations || [],
      clipNames: (gltf.animations || []).map((c) => c.name),
      size: [size.x, size.y, size.z],
      inner: model,
    };
    return wrapper;
  }

  /**
   * Batch many instances of one prop/rock/tree model into fast InstancedMeshes.
   * placements: Array<{ position:[x,y,z], rotationY?:number, rotation?:[rx,ry,rz], scale?:number|[sx,sy,sz] }>
   */
  async scatterModel(idOrUrl, placements = [], opts = {}) {
    const THREE = this.THREE;
    const proto = await this.loadModel(idOrUrl, Object.assign({ centerXZ: true, groundY: 0 }, opts));
    proto.updateMatrixWorld(true);

    const group = new THREE.Group();
    group.name = `${proto.name}_scatter`;
    if (!placements.length) return group;

    const meshes = [];
    proto.traverse((ch) => {
      if (ch.isMesh && ch.geometry) {
        meshes.push({
          geometry: ch.geometry,
          material: ch.material,
          localMatrix: ch.matrixWorld.clone(),
          castShadow: ch.castShadow,
          receiveShadow: ch.receiveShadow,
        });
      }
    });

    const dummy = new THREE.Object3D();
    const mat = new THREE.Matrix4();

    for (const part of meshes) {
      const im = new THREE.InstancedMesh(part.geometry, part.material, placements.length);
      im.castShadow = part.castShadow;
      im.receiveShadow = part.receiveShadow;
      for (let i = 0; i < placements.length; i++) {
        const p = placements[i] || {};
        const pos = p.position || [0, 0, 0];
        dummy.position.set(pos[0] || 0, pos[1] || 0, pos[2] || 0);
        if (Array.isArray(p.rotation) && p.rotation.length >= 3) {
          dummy.rotation.set(p.rotation[0], p.rotation[1], p.rotation[2]);
        } else {
          dummy.rotation.set(0, p.rotationY || 0, 0);
        }
        if (Array.isArray(p.scale)) {
          dummy.scale.set(p.scale[0] ?? 1, p.scale[1] ?? 1, p.scale[2] ?? 1);
        } else {
          const sc = p.scale ?? 1;
          dummy.scale.set(sc, sc, sc);
        }
        dummy.updateMatrix();
        mat.multiplyMatrices(dummy.matrix, part.localMatrix);
        im.setMatrixAt(i, mat);
      }
      im.instanceMatrix.needsUpdate = true;
      group.add(im);
    }
    return group;
  }

  _loadTex(url, { isColor = false, repeat = [1, 1], anisotropy = 8 } = {}) {
    const THREE = this.THREE;
    const key = `${url}|${isColor ? 'srgb' : 'lin'}|${repeat[0]}x${repeat[1]}`;
    if (this._texCache.has(key)) return this._texCache.get(key);
    const p = new Promise((resolve, reject) => {
      this._texLoader.load(
        url,
        (tex) => {
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
          tex.repeat.set(repeat[0] || 1, repeat[1] || 1);
          tex.anisotropy = anisotropy;
          if (isColor) {
            if ('colorSpace' in tex && THREE.SRGBColorSpace) {
              tex.colorSpace = THREE.SRGBColorSpace;
            } else if ('encoding' in tex && THREE.sRGBEncoding) {
              tex.encoding = THREE.sRGBEncoding;
            }
          }
          resolve(tex);
        },
        undefined,
        reject
      );
    });
    this._texCache.set(key, p);
    return p;
  }

  /**
   * Load a local CC0 PBR texture folder (`diffuse.jpg`, `nor_gl.jpg`, `rough.jpg`, ...) as a MeshStandardMaterial.
   */
  async loadPBR(idOrDir, opts = {}) {
    await this.loadCatalog();
    const THREE = this.THREE;
    const {
      repeat = [1, 1],
      anisotropy = 8,
      roughness = 1.0,
      metalness = 0.0,
      normalScale = 1.0,
      color = 0xffffff,
      envMapIntensity = 0.55,
      side = THREE.FrontSide,
    } = opts;

    const entry = this.getEntry(idOrDir);
    let maps = entry && entry.maps ? entry.maps : null;
    if (!maps) {
      const base = String(idOrDir).replace(/\/+$/, '');
      const dir = base.startsWith('textures/') ? base : `textures/${base}`;
      maps = {
        map: `${dir}/diffuse.jpg`,
        normalMap: `${dir}/nor_gl.jpg`,
        roughnessMap: `${dir}/rough.jpg`,
      };
    }

    const matOpts = {
      color,
      roughness,
      metalness,
      envMapIntensity,
      side,
    };

    const tasks = [];
    if (maps.map) {
      tasks.push(this._loadTex(this.resolveUrl(maps.map), { isColor: true, repeat, anisotropy }).then((t) => { matOpts.map = t; }).catch(() => {}));
    }
    if (maps.normalMap) {
      tasks.push(this._loadTex(this.resolveUrl(maps.normalMap), { isColor: false, repeat, anisotropy }).then((t) => {
        matOpts.normalMap = t;
        matOpts.normalScale = new THREE.Vector2(normalScale, normalScale);
      }).catch(() => {}));
    }
    if (maps.roughnessMap) {
      tasks.push(this._loadTex(this.resolveUrl(maps.roughnessMap), { isColor: false, repeat, anisotropy }).then((t) => { matOpts.roughnessMap = t; }).catch(() => {}));
    }
    if (maps.metalnessMap) {
      tasks.push(this._loadTex(this.resolveUrl(maps.metalnessMap), { isColor: false, repeat, anisotropy }).then((t) => {
        matOpts.metalnessMap = t;
        matOpts.metalness = Math.max(metalness, 1.0);
      }).catch(() => {}));
    }
    if (maps.aoMap) {
      tasks.push(this._loadTex(this.resolveUrl(maps.aoMap), { isColor: false, repeat, anisotropy }).then((t) => { matOpts.aoMap = t; }).catch(() => {}));
    }

    await Promise.all(tasks);
    return new THREE.MeshStandardMaterial(matOpts);
  }

  /**
   * Load an HDRI (.hdr or .exr) from local catalog ID or URL and optionally bind it to `scene.environment`.
   */
  async loadHDRI(idOrUrl, opts = {}) {
    await this.loadCatalog();
    const THREE = this.THREE;
    const {
      scene = this.scene,
      intensity = 0.6,
      background = false,
      backgroundBlurriness = 0.0,
    } = opts;

    const entry = this.getEntry(idOrUrl);
    const url = entry ? this.resolveUrl(entry.path) : this.resolveUrl(idOrUrl);
    const ext = url.toLowerCase().endsWith('.exr') ? 'exr' : 'hdr';

    if (!this._hdrCache.has(url)) {
      const loader = await this._getHDRLoader(ext);
      const p = new Promise((resolve, reject) => {
        loader.load(
          url,
          (tex) => {
            tex.mapping = THREE.EquirectangularReflectionMapping;
            resolve(tex);
          },
          undefined,
          reject
        );
      });
      this._hdrCache.set(url, p);
    }

    const envTex = await this._hdrCache.get(url);
    if (scene) {
      scene.environment = envTex;
      if ('environmentIntensity' in scene) scene.environmentIntensity = intensity;
      if (background) {
        scene.background = envTex;
        if ('backgroundBlurriness' in scene) scene.backgroundBlurriness = backgroundBlurriness;
      }
    }
    return envTex;
  }

  /**
   * Attach an AnimationMixer to a loaded model and play an embedded glTF animation clip.
   * Supports deterministic scrubbing via `assets.setTime(t)` for video exports.
   */
  playClip(wrapper, clipNameOrIndex = 0, opts = {}) {
    const THREE = this.THREE;
    const info = wrapper && wrapper.userData && wrapper.userData.revaAsset;
    if (!info || !info.clips || !info.clips.length) return null;

    let clip = null;
    if (typeof clipNameOrIndex === 'number') {
      clip = info.clips[clipNameOrIndex] || info.clips[0];
    } else {
      const target = String(clipNameOrIndex).toLowerCase();
      clip = info.clips.find((c) => c.name.toLowerCase() === target)
        || info.clips.find((c) => c.name.toLowerCase().includes(target))
        || info.clips[0];
    }
    if (!clip) return null;

    const mixer = new THREE.AnimationMixer(info.inner || wrapper);
    const action = mixer.clipAction(clip);
    if (opts.timeScale !== undefined) action.timeScale = opts.timeScale;
    if (opts.loop !== undefined) action.setLoop(opts.loop);
    action.play();
    const rec = { mixer, action, clip, timeOffset: opts.timeOffset || 0 };
    this._mixers.push(rec);
    return rec;
  }

  /** Deterministically set all playing glTF animations to exact timeline second `t` (for reva_render.py). */
  setTime(t) {
    const sec = Math.max(0, Number(t) || 0);
    for (const rec of this._mixers) {
      rec.mixer.setTime(sec + rec.timeOffset);
    }
  }

  /** Advance all playing glTF animations by delta seconds `dt` (for live interactive viewers). */
  update(dt) {
    const d = Math.max(0, Number(dt) || 0);
    for (const rec of this._mixers) {
      rec.mixer.update(d);
    }
  }
}

export async function createAssetLoader(opts = {}) {
  const loader = new RevaAssets(opts);
  await loader.loadCatalog();
  return loader;
}

export default RevaAssets;
