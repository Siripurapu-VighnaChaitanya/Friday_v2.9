import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';

// ============================================================================
// State & Configuration
// ============================================================================
let scene, camera, renderer, controls, composer;
let avatarGroup, morphMeshes = [], morphTargetNames = [];
const currentMorphInfluences = {};
const targetMorphInfluences = {};

const HOLOGRAPHIC_CONFIG = {
  glowIntensity: 0.35,
  rimStrength: 0.35,
  rimColor: '#00e5ff',
  eyeGlow: 1.2,
  bloomStrength: 0.8,
  bloomRadius: 0.4,
  bloomThreshold: 0.6
};

const holographicUniforms = {
  uTime: { value: 0 },
  uRimColor: { value: new THREE.Color(HOLOGRAPHIC_CONFIG.rimColor) },
  uRimStrength: { value: HOLOGRAPHIC_CONFIG.rimStrength },
  uGlowIntensity: { value: HOLOGRAPHIC_CONFIG.glowIntensity }
};

let currentLanguage = 'en';
let currentState = 'offline';
let isSpeaking = false;
let speechStartTime = 0;
let estimatedDuration = 2.0;

// Emotion Presets
const EMOTIONS = {
  neutral: {},
  happy: {
    mouthSmile_L: 0.75, mouthSmile_R: 0.75,
    cheekSquint_L: 0.35, cheekSquint_R: 0.35,
    eyeSquint_L: 0.2, eyeSquint_R: 0.2,
    browOuterUp_L: 0.1, browOuterUp_R: 0.1
  },
  sad: {
    mouthFrown_L: 0.65, mouthFrown_R: 0.65,
    browDown_L: 0.3, browDown_R: 0.3,
    browInnerUp: 0.45, mouthShrugLower: 0.4
  },
  surprised: {
    browInnerUp: 0.65,
    eyeWide_L: 0.75, eyeWide_R: 0.75,
    jawOpen: 0.38, mouthFunnel: 0.2
  },
  angry: {
    browDown_L: 0.8, browDown_R: 0.8,
    noseSneer_L: 0.65, noseSneer_R: 0.65,
    mouthFrown_L: 0.45, mouthFrown_R: 0.45
  },
  thinking: {
    browOuterUp_L: 0.6, browDown_R: 0.2,
    eyeLookUp_L: 0.3, eyeLookUp_R: 0.3,
    mouthPress_L: 0.2, mouthPress_R: 0.2
  }
};
let currentEmotion = 'neutral';

// Camera Framing State
let savedCameraZ = 6.15;
let savedCenterY = 0.0;

// Eye Blinking & Idle Saccades
let blinkTimer = 3.0;
let isBlinking = false;
let blinkDuration = 0.18;
let blinkElapsed = 0;
let targetEyeX = 0, targetEyeY = 0;
let curEyeX = 0, curEyeY = 0;

// WebSocket, Heartbeat & Hands-Free Speech Recognition
let socket = null;
let heartbeatTimer = null;
let reconnectTimer = null;
let recognition = null;
let handsFreeMode = false;
let isListening = false;
let recognitionBusy = false;
let committedTranscript = '';
let interimTranscript = '';
let speechCommitTimer = null;
let micRestartTimer = null;
let subtitleHideTimer = null;

// Real Audio-Driven Lip Sync (Web Audio API)
const speechAudio = new Audio();
let audioCtx = null;
let audioAnalyser = null;
let audioSourceNode = null;
let audioTimeDomainData = null;

// Latest generated code & PDF for modal viewer
let latestPdfData = null;
let latestCodeData = null;

// 5-Second Rotating Left-HUD Notifications (Desktop Tips + Visitor Test Prompts)
const HUD_TICKER_INTERVAL_MS = 5000;
const DESKTOP_SUGGESTIONS = [
  'Try Desktop Edition for automatic WhatsApp messages & calls!',
  'Switch to Desktop v2.9 to open & close Windows apps hands-free.',
  'Unlock voice Alarms, System Volume, Wi-Fi & Screenshots on Desktop!',
  'Get local Screen Vision AI & Desktop Code PDFs in Desktop Edition.',
  'Enjoy the "Hello Friday" wake word & PIN lock — try Desktop v2.9!',
  'Access full OS features in EN, TE & HI with Friday Desktop on GitHub!'
];
const SAMPLE_PROMPTS = [
  { query: 'Explain how Friday v2.9 works', display: 'Ask: "Explain how Friday v2.9 works"' },
  { query: 'Tell me about Chaitanya and his skills', display: 'Ask: "Tell me about Chaitanya and his skills"' },
  { query: "Open Chaitanya's portfolio", display: 'Try: "Open Chaitanya\'s portfolio"' },
  { query: 'Open YouTube', display: 'Try: "Open YouTube" or "Close YouTube"' },
  { query: 'Weather in Hyderabad', display: 'Try: "Weather in Hyderabad"' },
  { query: 'Write Python code for binary search', display: 'Try: "Write Python code for binary search"' },
  { query: 'Technology news headlines', display: 'Try: "Technology news headlines"' },
  { query: 'Convert 100 USD to INR', display: 'Try: "Convert 100 USD to INR"' }
];

// Track tabs explicitly opened by Friday so only those can be closed safely
let openedTabs = [];
let contactSaveMode = false;

// Private browser-local contacts store (never leaves user's browser storage permanently)
const CONTACTS_STORAGE_KEY = 'friday_web_contacts_v1';

function loadWebContacts() {
  try {
    const raw = localStorage.getItem(CONTACTS_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveWebContact(name, phone) {
  const cleanName = String(name || '').trim();
  const cleanPhone = String(phone || '').replace(/\D/g, '');
  if (!cleanName || cleanPhone.length < 10) return false;
  const list = loadWebContacts();
  const idx = list.findIndex((c) => String(c.name || '').toLowerCase() === cleanName.toLowerCase());
  const entry = { name: cleanName, phone: cleanPhone };
  if (idx >= 0) {
    list[idx] = entry;
  } else {
    list.push(entry);
  }
  try {
    localStorage.setItem(CONTACTS_STORAGE_KEY, JSON.stringify(list));
    return true;
  } catch {
    return false;
  }
}

// ============================================================================
// Initialization
// ============================================================================
window.addEventListener('DOMContentLoaded', () => {
  initThree();
  initWebSpeech();
  initWebSocket();
  setupUI();
  initOrientationDetector();
  loadAvatar('assets/facecap.bin');
});

let orientationDismissed = false;

function initOrientationDetector() {
  const overlay = document.getElementById('orientation-overlay');
  const btnDismiss = document.getElementById('btn-dismiss-orientation');
  if (!overlay) return;

  if (btnDismiss) {
    btnDismiss.addEventListener('click', () => {
      orientationDismissed = true;
      overlay.classList.add('hidden');
    });
  }

  function checkOrientation() {
    const isTouchDevice = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0) || window.innerWidth <= 900;
    const isPortrait = window.innerHeight > window.innerWidth;

    if (isTouchDevice && isPortrait && !orientationDismissed) {
      overlay.classList.remove('hidden');
    } else {
      overlay.classList.add('hidden');
    }
  }

  window.addEventListener('resize', checkOrientation);
  window.addEventListener('orientationchange', checkOrientation);
  if (screen.orientation) {
    screen.orientation.addEventListener('change', checkOrientation);
  }

  setTimeout(checkOrientation, 350);
}

// ============================================================================
// Three.js Scene, Lighting & Avatar Loader
// ============================================================================
function initThree() {
  const container = document.getElementById('canvas-container');
  const canvas = document.getElementById('avatar-canvas');

  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x050a12, 0.01);

  camera = new THREE.PerspectiveCamera(30, container.clientWidth / container.clientHeight, 0.1, 100);
  camera.position.set(0, savedCenterY, savedCameraZ);

  renderer = new THREE.WebGLRenderer({
    canvas: canvas,
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance'
  });
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  avatarGroup = new THREE.Group();
  scene.add(avatarGroup);

  const ambientLight = new THREE.AmbientLight(0x004466, 0.55);
  scene.add(ambientLight);

  const keyLight = new THREE.DirectionalLight(0xddffff, 0.55);
  keyLight.position.set(1, 1.5, 2.5);
  camera.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x88bbff, 0.25);
  fillLight.position.set(-1.5, 0.5, 1);
  camera.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0x0088cc, 0.4);
  rimLight.position.set(0, 0.5, -2);
  scene.add(rimLight);

  scene.add(camera);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.05;
  controls.target.set(0, 0, 0);
  controls.minDistance = savedCameraZ * 0.4;
  controls.maxDistance = savedCameraZ * 3.0;

  composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));

  const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(container.clientWidth, container.clientHeight),
    HOLOGRAPHIC_CONFIG.bloomStrength,
    HOLOGRAPHIC_CONFIG.bloomRadius,
    HOLOGRAPHIC_CONFIG.bloomThreshold
  );
  composer.addPass(bloomPass);

  const fxaaPass = new ShaderPass(FXAAShader);
  const pr = renderer.getPixelRatio();
  fxaaPass.material.uniforms['resolution'].value.x = 1 / (container.clientWidth * pr);
  fxaaPass.material.uniforms['resolution'].value.y = 1 / (container.clientHeight * pr);
  composer.addPass(fxaaPass);

  window.addEventListener('mousemove', (e) => {
    targetEyeX = (e.clientX / window.innerWidth) * 2 - 1;
    targetEyeY = -((e.clientY / window.innerHeight) * 2 - 1);
  });

  window.addEventListener('resize', onWindowResize);
  updateCameraFraming();
  requestAnimationFrame(animate);
}

function updateCameraFraming() {
  const container = document.getElementById('canvas-container');
  if (!container || !camera) return;
  const aspect = container.clientWidth / container.clientHeight;
  camera.aspect = aspect;

  if (aspect < 1.0) {
    const responsiveZ = savedCameraZ / Math.min(1.0, aspect * 1.15);
    camera.position.set(0, savedCenterY, responsiveZ);
  } else {
    camera.position.set(0, savedCenterY, savedCameraZ);
  }
  camera.updateProjectionMatrix();

  if (controls) {
    controls.minDistance = savedCameraZ * 0.4;
    controls.maxDistance = savedCameraZ * 3.0;
    controls.target.set(0, 0, 0);
    controls.update();
  }
}

function onWindowResize() {
  const container = document.getElementById('canvas-container');
  if (!container) return;
  updateCameraFraming();
  renderer.setSize(container.clientWidth, container.clientHeight);
  composer.setSize(container.clientWidth, container.clientHeight);
}

function loadAvatar(url) {
  const loader = new GLTFLoader();
  const loadingOverlay = document.getElementById('loading-overlay');
  const progressBar = document.getElementById('progress-bar');
  const loadingStatus = document.getElementById('loading-status');

  try {
    const ktx2Loader = new KTX2Loader()
      .setTranscoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/basis/')
      .detectSupport(renderer);
    loader.setKTX2Loader(ktx2Loader);
  } catch (e) {
    console.warn('KTX2 init error:', e);
  }

  loader.setMeshoptDecoder(MeshoptDecoder);

  const applyMaterialsAndCenter = (gltf) => {
    avatarGroup.add(gltf.scene);

    morphMeshes = [];
    const namesSet = new Set();

    gltf.scene.traverse((child) => {
      if (child.isMesh) {
        child.castShadow = true;
        child.receiveShadow = true;

        if (child.geometry && child.geometry.attributes.position) {
          const vertCount = child.geometry.attributes.position.count;

          if (vertCount > 2000) {
            const origMat = Array.isArray(child.material) ? child.material[0] : child.material;
            const holoSkin = origMat ? origMat.clone() : new THREE.MeshStandardMaterial();

            holoSkin.color = new THREE.Color(0x004466);
            holoSkin.emissive = new THREE.Color(0x001122);
            holoSkin.emissiveIntensity = HOLOGRAPHIC_CONFIG.glowIntensity;
            holoSkin.metalness = 0.1;
            holoSkin.roughness = 0.6;
            holoSkin.transparent = false;
            holoSkin.opacity = 1.0;
            holoSkin.side = THREE.DoubleSide;

            holoSkin.onBeforeCompile = (shader) => {
              shader.uniforms.uTime = holographicUniforms.uTime;
              shader.uniforms.uRimColor = holographicUniforms.uRimColor;
              shader.uniforms.uRimStrength = holographicUniforms.uRimStrength;

              shader.fragmentShader = `
                uniform float uTime;
                uniform vec3 uRimColor;
                uniform float uRimStrength;
                ${shader.fragmentShader}
              `;

              shader.fragmentShader = shader.fragmentShader.replace(
                '#include <emissivemap_fragment>',
                `
                #include <emissivemap_fragment>
                vec3 viewDir = normalize(vViewPosition);
                vec3 nNormal = normalize(vNormal);
                float fresnel = pow(1.0 - clamp(dot(nNormal, viewDir), 0.0, 1.0), 3.0);
                totalEmissiveRadiance += uRimColor * fresnel * uRimStrength;
                `
              );
            };

            child.material = holoSkin;
          } else if (vertCount === 530) {
            const origMat = Array.isArray(child.material) ? child.material[0] : child.material;
            const eyeMat = origMat ? origMat.clone() : new THREE.MeshStandardMaterial();

            eyeMat.color = new THREE.Color(0xddeeff);
            eyeMat.emissive = new THREE.Color(0x00ffff);
            eyeMat.emissiveIntensity = HOLOGRAPHIC_CONFIG.eyeGlow;
            eyeMat.metalness = 0.2;
            eyeMat.roughness = 0.1;
            eyeMat.envMapIntensity = 1.5;
            child.material = eyeMat;
          } else {
            const origMat = Array.isArray(child.material) ? child.material[0] : child.material;
            const teethMat = origMat ? origMat.clone() : new THREE.MeshStandardMaterial();
            teethMat.color = new THREE.Color(0x000a11);
            teethMat.emissive = new THREE.Color(0x000000);
            teethMat.emissiveIntensity = 0.0;
            child.material = teethMat;
          }
        }

        if (child.morphTargetDictionary && child.morphTargetInfluences) {
          morphMeshes.push(child);
          Object.keys(child.morphTargetDictionary).forEach((name) => namesSet.add(name));
        }
      }
    });

    morphTargetNames = Array.from(namesSet);
    morphTargetNames.forEach((name) => {
      currentMorphInfluences[name] = 0;
      targetMorphInfluences[name] = 0;
    });

    const box = new THREE.Box3().setFromObject(gltf.scene);
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());

    gltf.scene.position.x = -center.x;
    gltf.scene.position.y = -center.y;
    gltf.scene.position.z = -center.z;

    const maxDim = Math.max(size.x, size.y, size.z);
    const fov = camera.fov * (Math.PI / 180);
    savedCameraZ = Math.abs(maxDim / 2 / Math.tan(fov / 2)) * 1.4;
    savedCenterY = size.y * 0.05;

    updateCameraFraming();

    if (progressBar) progressBar.style.width = '100%';
    if (loadingStatus) loadingStatus.textContent = 'Engine Ready.';
    if (loadingOverlay) {
      loadingOverlay.classList.add('hidden');
    }
  };

  const parseArrayBuffer = (buffer) => {
    if (progressBar) progressBar.style.width = '80%';
    if (loadingStatus) loadingStatus.textContent = 'Compiling 3D Shaders...';
    loader.parse(
      buffer,
      '',
      (gltf) => applyMaterialsAndCenter(gltf),
      (err) => {
        console.error('GLTF parse error:', err);
        if (loadingOverlay) loadingOverlay.classList.add('hidden');
      }
    );
  };

  if (progressBar) progressBar.style.width = '30%';
  fetch(url || 'assets/facecap.bin')
    .then((res) => {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.arrayBuffer();
    })
    .then((buffer) => parseArrayBuffer(buffer))
    .catch((err) => {
      console.warn('Network fetch blocked, falling back to embedded base64:', err);
      if (window.FACECAP_BASE64) {
        try {
          const binaryString = atob(window.FACECAP_BASE64);
          const len = binaryString.length;
          const bytes = new Uint8Array(len);
          for (let i = 0; i < len; i++) {
            bytes[i] = binaryString.charCodeAt(i);
          }
          parseArrayBuffer(bytes.buffer);
        } catch (b64Err) {
          console.error('Base64 decode error:', b64Err);
          if (loadingOverlay) loadingOverlay.classList.add('hidden');
        }
      } else {
        if (loadingOverlay) loadingOverlay.classList.add('hidden');
      }
    });
}

// ============================================================================
// Web Audio API Analyser (Real Audio-Driven Lip Sync)
// ============================================================================
function ensureAudioAnalyser() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;

    if (!audioCtx) {
      audioCtx = new AudioCtx();
    }
    if (!audioSourceNode) {
      audioSourceNode = audioCtx.createMediaElementSource(speechAudio);
      audioAnalyser = audioCtx.createAnalyser();
      audioAnalyser.fftSize = 512;
      audioAnalyser.smoothingTimeConstant = 0.45;
      audioSourceNode.connect(audioAnalyser);
      audioAnalyser.connect(audioCtx.destination);
      audioTimeDomainData = new Uint8Array(audioAnalyser.frequencyBinCount);
    }
    if (audioCtx.state === 'suspended') {
      audioCtx.resume().catch(() => {});
    }
  } catch (e) {
    console.warn('Web Audio Analyser unavailable, using procedural fallback:', e);
  }
}

function getLiveSpeechAmplitude() {
  if (!audioAnalyser || !audioTimeDomainData || speechAudio.paused) {
    return null;
  }
  audioAnalyser.getByteTimeDomainData(audioTimeDomainData);
  let sumSq = 0;
  for (let i = 0; i < audioTimeDomainData.length; i++) {
    const v = (audioTimeDomainData[i] - 128) / 128.0;
    sumSq += v * v;
  }
  return Math.sqrt(sumSq / audioTimeDomainData.length);
}

// ============================================================================
// Animation Loop & Real/Fallback Lip-Sync
// ============================================================================
const clock = new THREE.Clock();

function resetMouthMorphs() {
  if (currentEmotion !== 'surprised') {
    targetMorphInfluences['jawOpen'] = 0;
    targetMorphInfluences['mouthFunnel'] = 0;
    targetMorphInfluences['mouthPucker'] = 0;
  }
  if (currentEmotion !== 'happy') {
    targetMorphInfluences['mouthSmile_L'] = 0;
    targetMorphInfluences['mouthSmile_R'] = 0;
  }
  targetMorphInfluences['mouthStretch_L'] = 0;
  targetMorphInfluences['mouthStretch_R'] = 0;
  targetMorphInfluences['mouthLowerDown_L'] = 0;
  targetMorphInfluences['mouthLowerDown_R'] = 0;
}

function animate() {
  requestAnimationFrame(animate);
  const delta = clock.getDelta();
  const elapsed = clock.getElapsedTime();

  // 1. Natural Head Sway + Mouse Look
  if (avatarGroup) {
    const headSwayX = Math.sin(elapsed * 0.5) * 0.02;
    const headSwayY = Math.cos(elapsed * 0.35) * 0.025;
    const maxHeadTurn = 0.15;
    const maxHeadTilt = 0.08;
    avatarGroup.rotation.y = (curEyeX * maxHeadTurn) + headSwayY;
    avatarGroup.rotation.x = (-curEyeY * maxHeadTilt) + headSwayX;
  }

  // 2. Natural Auto-Blink
  blinkTimer -= delta;
  if (blinkTimer <= 0 && !isBlinking) {
    isBlinking = true;
    blinkElapsed = 0;
    blinkTimer = Math.random() * 4 + 2.5;
  }

  if (isBlinking) {
    blinkElapsed += delta;
    const progress = blinkElapsed / blinkDuration;
    if (progress >= 1.0) {
      isBlinking = false;
      targetMorphInfluences['eyeBlink_L'] = 0;
      targetMorphInfluences['eyeBlink_R'] = 0;
    } else {
      const blinkVal = Math.sin(progress * Math.PI);
      targetMorphInfluences['eyeBlink_L'] = blinkVal;
      targetMorphInfluences['eyeBlink_R'] = blinkVal;
    }
  }

  // 3. Eye Movement & Mouse Following
  curEyeX += (targetEyeX - curEyeX) * 0.15;
  curEyeY += (targetEyeY - curEyeY) * 0.15;
  targetMorphInfluences['eyeLookOut_L'] = curEyeX > 0 ? curEyeX : 0;
  targetMorphInfluences['eyeLookIn_L'] = curEyeX < 0 ? -curEyeX : 0;
  targetMorphInfluences['eyeLookUp_L'] = curEyeY > 0 ? curEyeY : 0;
  targetMorphInfluences['eyeLookDown_L'] = curEyeY < 0 ? -curEyeY : 0;

  targetMorphInfluences['eyeLookIn_R'] = curEyeX > 0 ? curEyeX : 0;
  targetMorphInfluences['eyeLookOut_R'] = curEyeX < 0 ? -curEyeX : 0;
  targetMorphInfluences['eyeLookUp_R'] = curEyeY > 0 ? curEyeY : 0;
  targetMorphInfluences['eyeLookDown_R'] = curEyeY < 0 ? -curEyeY : 0;

  // 4. Audio-Driven Lip-Sync (Real AnalyserNode with Procedural Fallback)
  if (isSpeaking) {
    const rms = getLiveSpeechAmplitude();
    const speakTime = (performance.now() - speechStartTime) / 1000;

    if (rms !== null) {
      // Real MP3 waveform amplitude drives jaw and mouth articulators
      const gated = rms > 0.015 ? Math.min(1.0, rms * 4.2) : 0.0;
      const jawVal = gated * 0.72;
      targetMorphInfluences['jawOpen'] = jawVal;
      targetMorphInfluences['mouthFunnel'] = gated * (0.14 + Math.max(0, Math.sin(speakTime * 11.0)) * 0.12);
      targetMorphInfluences['mouthPucker'] = gated * Math.max(0, Math.cos(speakTime * 9.5)) * 0.16;
      targetMorphInfluences['mouthStretch_L'] = gated * Math.max(0, Math.sin(speakTime * 7.2)) * 0.12;
      targetMorphInfluences['mouthStretch_R'] = gated * Math.max(0, Math.sin(speakTime * 7.2)) * 0.12;
      targetMorphInfluences['mouthLowerDown_L'] = jawVal * 0.35;
      targetMorphInfluences['mouthLowerDown_R'] = jawVal * 0.35;
    } else {
      // Procedural fallback if AudioContext wasn't unlocked yet
      let fader = 1.0;
      if (speakTime > estimatedDuration) {
        fader = Math.max(0, 1.0 - (speakTime - estimatedDuration) * 3.0);
      }

      if (fader <= 0.01) {
        resetMouthMorphs();
        isSpeaking = false;
      } else {
        const jaw1 = Math.sin(speakTime * 12.0) * 0.3;
        const jaw2 = Math.sin(speakTime * 7.5 + 0.7) * 0.2;
        const jaw3 = Math.cos(speakTime * 18.0) * 0.1;
        const jawVal = Math.max(0, Math.min(0.6, (jaw1 + jaw2 + jaw3 + 0.25))) * fader;

        targetMorphInfluences['jawOpen'] = jawVal;
        targetMorphInfluences['mouthFunnel'] = Math.max(0, Math.sin(speakTime * 9.0 + 1.2) * 0.2) * fader;
        targetMorphInfluences['mouthPucker'] = Math.max(0, Math.cos(speakTime * 11.0 + 0.5) * 0.15) * fader;
        targetMorphInfluences['mouthStretch_L'] = Math.max(0, Math.cos(speakTime * 8.0 + 3.0) * 0.1) * fader;
        targetMorphInfluences['mouthStretch_R'] = Math.max(0, Math.cos(speakTime * 8.0 + 3.0) * 0.1) * fader;
      }
    }
  } else {
    resetMouthMorphs();
  }

  // 5. State-Reactive Holographic Glow Pulsing
  holographicUniforms.uTime.value = elapsed;
  let targetGlow = HOLOGRAPHIC_CONFIG.glowIntensity;
  let targetRim = HOLOGRAPHIC_CONFIG.rimStrength;

  if (currentState === 'listening' || isListening) {
    const pulse = Math.sin(elapsed * 6.0) * 0.15 + 0.15;
    targetGlow += pulse;
    targetRim += pulse * 0.5;
  } else if (currentState === 'thinking' || currentEmotion === 'thinking') {
    const wave = Math.sin(elapsed * 2.5) * 0.25 + 0.25;
    targetGlow += wave;
    targetRim += wave * 0.8;
  } else if (currentState === 'speaking' || isSpeaking) {
    const speakPulse = Math.cos(elapsed * 10.0) * 0.2 + 0.25;
    targetGlow += speakPulse;
  }

  holographicUniforms.uGlowIntensity.value += (targetGlow - holographicUniforms.uGlowIntensity.value) * 0.1;
  holographicUniforms.uRimStrength.value += (targetRim - holographicUniforms.uRimStrength.value) * 0.1;

  // 6. Smooth Morph Interpolation
  morphTargetNames.forEach((name) => {
    currentMorphInfluences[name] += (targetMorphInfluences[name] - currentMorphInfluences[name]) * 0.22;
  });

  morphMeshes.forEach((mesh) => {
    morphTargetNames.forEach((name) => {
      const idx = mesh.morphTargetDictionary[name];
      if (idx !== undefined) {
        mesh.morphTargetInfluences[idx] = currentMorphInfluences[name];
      }
    });
  });

  if (controls) controls.update();
  if (composer) composer.render();
}

// ============================================================================
// Web Speech API (Hands-Free Browser Microphone + Live Transcript)
// ============================================================================
function initWebSpeech() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    console.warn('Speech Recognition not supported in this browser.');
    return;
  }

  recognition = new SpeechRec();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  const langMap = { en: 'en-US', te: 'te-IN', hi: 'hi-IN' };
  recognition.lang = langMap[currentLanguage] || 'en-US';

  recognition.onstart = () => {
    recognitionBusy = false;
    isListening = true;
    committedTranscript = '';
    interimTranscript = '';
    updateMicUI(true);
    updateState('listening');
    showSubtitle('Listening... speak naturally', 0, 'YOU · MIC ON');
  };

  recognition.onresult = (event) => {
    if (!handsFreeMode || isSpeaking) return;

    let finalText = '';
    let interim = '';
    for (let i = 0; i < event.results.length; i++) {
      const res = event.results[i];
      const part = res[0]?.transcript || '';
      if (res.isFinal) {
        finalText += part + ' ';
      } else {
        interim += part;
      }
    }

    committedTranscript = finalText.trim();
    interimTranscript = interim.trim();
    const combined = `${committedTranscript} ${interimTranscript}`.trim();

    if (combined) {
      showSubtitle(combined, 0, 'YOU · MIC ON');
      // Wait 1.3s after user stops speaking before sending, so natural pauses don't cut off mid-sentence
      if (speechCommitTimer) clearTimeout(speechCommitTimer);
      speechCommitTimer = setTimeout(() => {
        commitSpokenQuery();
      }, 1300);
    }
  };

  recognition.onerror = (err) => {
    const code = err.error || err;
    console.warn('Speech recognition event:', code);
    recognitionBusy = false;
    isListening = false;

    if (code === 'not-allowed' || code === 'service-not-allowed' || code === 'audio-capture') {
      handsFreeMode = false;
      updateMicUI(false);
      updateState('idle');
      const msg = 'Microphone access was blocked or unavailable. Please allow mic permission or type below, sir.';
      showSubtitle(msg, 6000, 'SYSTEM');
      addSessionLog('system', msg);
    }
    // For 'no-speech' or 'aborted', let onend handle smooth hands-free restart silently
  };

  recognition.onend = () => {
    recognitionBusy = false;
    isListening = false;
    if (speechCommitTimer) {
      clearTimeout(speechCommitTimer);
      speechCommitTimer = null;
    }

    const leftover = `${committedTranscript} ${interimTranscript}`.trim();
    committedTranscript = '';
    interimTranscript = '';

    if (handsFreeMode && !isSpeaking && currentState !== 'thinking') {
      if (leftover.length >= 2) {
        handleUserQuery(leftover);
        return;
      }
      scheduleMicResume(350);
    } else if (!handsFreeMode) {
      updateMicUI(false);
      if (currentState === 'listening') {
        updateState('idle');
      }
    }
  };
}

function clearMicTimers() {
  if (speechCommitTimer) {
    clearTimeout(speechCommitTimer);
    speechCommitTimer = null;
  }
  if (micRestartTimer) {
    clearTimeout(micRestartTimer);
    micRestartTimer = null;
  }
}

function pauseListeningForTurn() {
  clearMicTimers();
  committedTranscript = '';
  interimTranscript = '';
  if (recognition && (isListening || recognitionBusy)) {
    try {
      recognition.abort();
    } catch {}
    isListening = false;
    recognitionBusy = false;
  }
}

function startListeningSession() {
  if (!recognition || !handsFreeMode || isSpeaking || currentState === 'thinking' || isListening || recognitionBusy) {
    return;
  }
  const langMap = { en: contactSaveMode ? 'en-IN' : 'en-US', te: 'te-IN', hi: 'hi-IN' };
  recognition.lang = langMap[currentLanguage] || 'en-US';
  try {
    recognitionBusy = true;
    recognition.start();
  } catch (e) {
    recognitionBusy = false;
    console.warn('Recognition start error:', e);
  }
}

function scheduleMicResume(delayMs = 450) {
  if (!handsFreeMode || !recognition) return;
  if (micRestartTimer) clearTimeout(micRestartTimer);
  micRestartTimer = setTimeout(() => {
    micRestartTimer = null;
    if (handsFreeMode && !isSpeaking && currentState !== 'thinking') {
      startListeningSession();
    }
  }, delayMs);
}

function commitSpokenQuery() {
  if (speechCommitTimer) {
    clearTimeout(speechCommitTimer);
    speechCommitTimer = null;
  }
  const fullText = `${committedTranscript} ${interimTranscript}`.trim();
  committedTranscript = '';
  interimTranscript = '';

  pauseListeningForTurn();
  if (fullText.length >= 2) {
    handleUserQuery(fullText);
  } else if (handsFreeMode) {
    scheduleMicResume(300);
  }
}

function toggleListening() {
  if (!recognition) {
    const msg = 'Voice mic requires Chrome or Edge. You can type your query in the box below, sir.';
    showSubtitle(msg, 5000, 'SYSTEM');
    addSessionLog('system', msg);
    document.getElementById('query-input')?.focus();
    return;
  }

  if (handsFreeMode) {
    // Turn Hands-Free Voice Mode OFF
    handsFreeMode = false;
    pauseListeningForTurn();
    updateMicUI(false);
    if (!isSpeaking) {
      updateState('idle');
      showSubtitle('Microphone muted. Tap mic anytime to talk again.', 2200, 'SYSTEM');
    }
  } else {
    // Turn Hands-Free Voice Mode ON (stop any current Friday speech first)
    stopCurrentSpeech(false);
    handsFreeMode = true;
    updateMicUI(true);
    startListeningSession();
  }
}

function updateMicUI(listening) {
  const btnMic = document.getElementById('btn-mic');
  if (!btnMic) return;
  btnMic.classList.toggle('listening', listening || handsFreeMode);
  btnMic.title = handsFreeMode ? 'Hands-Free Mic ON (Click to Mute)' : 'Click Once for Hands-Free Voice';
}

// ============================================================================
// WebSocket Client + Heartbeat
// ============================================================================
function resolveBackendWsUrl() {
  const isLocal = window.location.protocol === 'file:'
    || window.location.hostname === 'localhost'
    || window.location.hostname === '127.0.0.1';

  const host = isLocal
    ? 'localhost:8000'
    : (window.FRIDAY_BACKEND_HOST || 'friday-v2-9.onrender.com');

  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${host}/ws`;
}

function initWebSocket() {
  if (reconnectTimer) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }
  if (heartbeatTimer) {
    clearInterval(heartbeatTimer);
    heartbeatTimer = null;
  }

  const wsUrl = resolveBackendWsUrl();
  console.log(`Connecting to Friday Backend: ${wsUrl}`);

  try {
    socket = new WebSocket(wsUrl);
  } catch (e) {
    console.warn('WebSocket connection attempt error:', e);
    reconnectTimer = setTimeout(initWebSocket, 3000);
    return;
  }

  const statusPill = document.getElementById('backend-status');

  socket.onopen = () => {
    console.log('[WebSocket] Connected to Friday Cloud Engine');
    updateState('idle');
    if (statusPill) {
      statusPill.className = 'status-pill online';
      statusPill.querySelector('.status-text').innerText = 'ONLINE';
    }
    heartbeatTimer = setInterval(() => {
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ type: 'ping' }));
      }
    }, 25000);
  };

  socket.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (data.type === 'pong') return;
      handleServerMessage(data);
    } catch (e) {
      console.warn('Failed to parse socket message:', e);
    }
  };

  socket.onclose = () => {
    console.log('[WebSocket] Disconnected. Retrying in 3s...');
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer);
      heartbeatTimer = null;
    }
    updateState('offline');
    if (statusPill) {
      statusPill.className = 'status-pill offline';
      statusPill.querySelector('.status-text').innerText = 'RECONNECTING';
    }
    reconnectTimer = setTimeout(initWebSocket, 3000);
  };

  socket.onerror = (err) => {
    console.warn('[WebSocket] Error occurred:', err);
  };
}

function handleServerMessage(data) {
  if (data.type === 'state') {
    updateState(data.state);
    if (data.text && data.state !== 'thinking') {
      showSubtitle(data.text, 5500);
    }
  } else if (data.type === 'response') {
    updateState(data.state || 'idle');
    addSessionLog('friday', data.text);
    showSubtitle(data.text, data.audio ? 0 : 5000);

    if (data.audio) {
      playSpeechAudio(data.audio, data.text);
    } else if ('speechSynthesis' in window && data.text) {
      speakWithBrowserFallback(data.text);
    } else {
      isSpeaking = false;
      toggleStopButton(false);
      if (handsFreeMode) scheduleMicResume(400);
    }

    if (data.pdf && data.pdf.base64) {
      handleCodeAndPdfResult(data.pdf, data.code);
    }

    if (data.action) {
      handleServerAction(data.action);
    }
  }
}

function toggleStopButton(visible) {
  const stopBtn = document.getElementById('btn-stop-speech');
  if (stopBtn) {
    stopBtn.classList.toggle('hidden', !visible);
  }
}

function stopCurrentSpeech(resumeMic = true) {
  if (!speechAudio.paused) {
    speechAudio.pause();
    speechAudio.currentTime = 0;
  }
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
  isSpeaking = false;
  toggleStopButton(false);
  resetMouthMorphs();
  if (currentState === 'speaking') {
    updateState('idle');
  }
  if (resumeMic && handsFreeMode) {
    scheduleMicResume(350);
  }
}

function speakWithBrowserFallback(text) {
  stopCurrentSpeech(false);
  const clean = text.replace(/https?:\/\/\S+/g, '').trim();
  if (!clean) {
    if (handsFreeMode) scheduleMicResume(350);
    return;
  }

  const utter = new SpeechSynthesisUtterance(clean);
  const langMap = { en: 'en-US', te: 'te-IN', hi: 'hi-IN' };
  utter.lang = langMap[currentLanguage] || 'en-US';
  utter.rate = 1.02;

  speechStartTime = performance.now();
  estimatedDuration = (clean.length * 0.065) + 0.4;
  isSpeaking = true;
  updateState('speaking');
  toggleStopButton(true);

  utter.onend = () => {
    isSpeaking = false;
    toggleStopButton(false);
    updateState('idle');
    if (handsFreeMode) {
      scheduleMicResume(450);
    } else {
      subtitleHideTimer = setTimeout(() => {
        const overlay = document.getElementById('speech-overlay');
        if (overlay && !isSpeaking) overlay.classList.add('hidden');
      }, 2800);
    }
  };
  utter.onerror = () => {
    isSpeaking = false;
    toggleStopButton(false);
    updateState('idle');
    if (handsFreeMode) scheduleMicResume(450);
  };
  window.speechSynthesis.speak(utter);
}

function playSpeechAudio(audioSrc, text) {
  stopCurrentSpeech(false);
  ensureAudioAnalyser();

  speechAudio.src = audioSrc;
  speechStartTime = performance.now();
  estimatedDuration = (text.length * 0.065) + 0.5;
  isSpeaking = true;
  updateState('speaking');
  toggleStopButton(true);

  speechAudio.play().catch((e) => {
    console.warn('Browser auto-play blocked audio:', e);
    isSpeaking = false;
    toggleStopButton(false);
    updateState('idle');
    showSubtitle(text, 5500);
    if (handsFreeMode) scheduleMicResume(450);
  });

  speechAudio.onended = () => {
    isSpeaking = false;
    toggleStopButton(false);
    updateState('idle');
    if (handsFreeMode) {
      scheduleMicResume(450);
    } else {
      subtitleHideTimer = setTimeout(() => {
        const overlay = document.getElementById('speech-overlay');
        if (overlay && !isSpeaking) overlay.classList.add('hidden');
      }, 2800);
    }
  };
}

function pruneClosedTabs() {
  openedTabs = openedTabs.filter((entry) => {
    try {
      return entry && entry.win && entry.win !== window && entry.win !== window.top && !entry.win.closed;
    } catch {
      return false;
    }
  });
}

function getOpenTabSummaries() {
  pruneClosedTabs();
  return openedTabs.map((entry) => ({ label: entry.label, url: entry.url }));
}

function openManagedTab(url, label) {
  if (!url || !/^https?:\/\//i.test(url)) return false;
  let win = null;
  try {
    // Do NOT pass 'noopener' here so browsers return the Window handle needed for safe .close()
    win = window.open(url, '_blank');
  } catch (e) {
    console.warn('Popup open error:', e);
  }
  if (win && win !== window && win !== window.top) {
    pruneClosedTabs();
    const cleanLabel = (label || '').replace(/^Open\s+/i, '').trim() || url;
    openedTabs.push({ label: cleanLabel, url, win });
    return true;
  }
  return false;
}

function closeManagedTabs(action) {
  pruneClosedTabs();
  const mode = action.mode || 'last';
  const toast = document.getElementById('action-toast');
  const linkEl = document.getElementById('action-link');

  const safeClose = (entry) => {
    try {
      if (entry?.win && entry.win !== window && entry.win !== window.top && !entry.win.closed) {
        entry.win.close();
      }
    } catch (e) {
      console.warn('Could not close tab:', e);
    }
  };

  if (mode === 'all') {
    const copy = [...openedTabs];
    openedTabs = [];
    copy.forEach(safeClose);
    if (toast) toast.classList.add('hidden');
    return;
  }

  let idx = -1;
  if (mode === 'match') {
    const targetUrl = (action.url || '').toLowerCase().replace(/\/+$/, '');
    const targetLabel = (action.label || '').toLowerCase();
    for (let i = openedTabs.length - 1; i >= 0; i--) {
      const eUrl = (openedTabs[i].url || '').toLowerCase().replace(/\/+$/, '');
      const eLabel = (openedTabs[i].label || '').toLowerCase();
      if ((targetUrl && eUrl === targetUrl) || (targetLabel && (eLabel.includes(targetLabel) || targetLabel.includes(eLabel)))) {
        idx = i;
        break;
      }
    }
  } else if (openedTabs.length > 0) {
    idx = openedTabs.length - 1;
  }

  if (idx >= 0) {
    const [removed] = openedTabs.splice(idx, 1);
    safeClose(removed);
    if (toast && linkEl && removed?.url && linkEl.href.replace(/\/+$/, '') === removed.url.replace(/\/+$/, '')) {
      toast.classList.add('hidden');
    }
  }
}

function handleServerAction(action) {
  if (!action) return;

  if (action.type === 'close_url') {
    closeManagedTabs(action);
    return;
  }

  if (action.type === 'save_contact') {
    contactSaveMode = false;
    const ok = saveWebContact(action.name, action.phone);
    addSessionLog('system', ok
      ? `Saved contact "${action.name}" privately in this browser.`
      : `Could not save contact "${action.name}".`);
    const toast = document.getElementById('action-toast');
    if (toast) toast.classList.add('hidden');
    return;
  }

  const toast = document.getElementById('action-toast');
  const titleEl = document.getElementById('action-toast-title');
  const descEl = document.getElementById('action-toast-desc');
  const linkEl = document.getElementById('action-link');
  const linkTextEl = document.getElementById('action-link-text');
  const secLinkEl = document.getElementById('action-secondary-link');
  const secTextEl = document.getElementById('action-secondary-text');

  if (action.type === 'whatsapp_contact_done') {
    contactSaveMode = false;
    if (toast) toast.classList.add('hidden');
    return;
  }

  if (action.type === 'whatsapp_contact_status') {
    contactSaveMode = true;
    if (toast) {
      if (titleEl) titleEl.textContent = action.label || 'Saving Contact';
      if (descEl) descEl.textContent = action.preview || '';
      if (linkEl) linkEl.style.display = 'none';
      if (secLinkEl) secLinkEl.style.display = 'none';
      toast.classList.remove('hidden');
    }
    return;
  }

  if (action.type === 'whatsapp_draft_status') {
    if (toast) {
      if (titleEl) titleEl.textContent = action.label || 'WhatsApp Draft';
      if (descEl) descEl.textContent = action.preview || "Speak your message and say 'send message' when done.";
      if (linkEl) linkEl.style.display = 'none';
      if (secLinkEl) secLinkEl.style.display = 'none';
      toast.classList.remove('hidden');
    }
    return;
  }

  if (action.type !== 'open_url' || !action.url) return;
  // Security: allow only http/https links
  if (!/^https?:\/\//i.test(action.url)) return;

  let opened = false;
  if (action.auto_open) {
    opened = openManagedTab(action.url, action.label);
  }

  if (toast && linkEl) {
    linkEl.style.display = 'inline-flex';
    if (titleEl) titleEl.textContent = action.label || 'Website Ready';
    if (descEl) {
      if (action.desc) {
        descEl.textContent = opened ? action.desc : `${action.desc} (Pop-up blocked — click below.)`;
      } else {
        descEl.textContent = opened
          ? 'Opened in a new tab. You can also ask Friday to close it.'
          : (action.auto_open
            ? 'Browser blocked pop-up. Click below to open.'
            : 'Click below to view in a new tab.');
      }
    }
    linkEl.href = action.url;
    linkEl.dataset.label = action.label || 'Website';
    if (linkTextEl) linkTextEl.textContent = action.label || 'Open Link';

    // Optional safe secondary link (tel:+... or whatsapp://send?phone=... or https://...)
    const secUrl = String(action.secondary_url || '');
    const isSafeSecondary = /^(https:\/\/|tel:\+?\d{7,15}$|whatsapp:\/\/send\?phone=\d+)/i.test(secUrl);
    if (secLinkEl && secUrl && isSafeSecondary) {
      secLinkEl.href = secUrl;
      if (/^https:\/\//i.test(secUrl)) {
        secLinkEl.target = '_blank';
        secLinkEl.rel = 'noopener noreferrer';
      } else {
        secLinkEl.removeAttribute('target');
        secLinkEl.removeAttribute('rel');
      }
      if (secTextEl) secTextEl.textContent = action.secondary_label || 'Open';
      secLinkEl.style.display = 'inline-flex';
    } else if (secLinkEl) {
      secLinkEl.style.display = 'none';
    }

    toast.classList.remove('hidden');
  }
}

function handleCodeAndPdfResult(pdfData, codeData) {
  latestPdfData = pdfData;
  latestCodeData = codeData || null;

  const toast = document.getElementById('pdf-toast');
  const link = document.getElementById('pdf-download-link');
  const viewBtn = document.getElementById('btn-view-code');
  const titleEl = document.getElementById('pdf-toast-title');
  const descEl = document.getElementById('pdf-toast-desc');

  if (!toast || !link) return;

  const pdfHref = `data:application/pdf;base64,${pdfData.base64}`;
  const filename = pdfData.filename || 'FridayCode.pdf';
  link.href = pdfHref;
  link.download = filename;

  if (titleEl) {
    titleEl.textContent = codeData?.language
      ? `${codeData.language.toUpperCase()} Code PDF Ready`
      : 'Code PDF Ready';
  }
  if (descEl) {
    descEl.textContent = filename;
  }
  if (viewBtn) {
    viewBtn.style.display = codeData?.content ? 'inline-flex' : 'none';
  }

  toast.classList.remove('hidden');
  link.click();
}

function openCodePreviewModal() {
  if (!latestCodeData?.content) return;
  const modal = document.getElementById('code-modal');
  const langBadge = document.getElementById('code-modal-lang');
  const taskEl = document.getElementById('code-modal-task');
  const codeEl = document.getElementById('code-preview-content');
  const pdfBtn = document.getElementById('btn-modal-download-pdf');

  if (langBadge) langBadge.textContent = (latestCodeData.language || 'code').toUpperCase();
  if (taskEl) taskEl.textContent = latestCodeData.task || '';
  if (codeEl) codeEl.textContent = latestCodeData.content;
  if (pdfBtn && latestPdfData) {
    pdfBtn.href = `data:application/pdf;base64,${latestPdfData.base64}`;
    pdfBtn.download = latestPdfData.filename || 'FridayCode.pdf';
  }
  if (modal) modal.classList.add('active');
}

function handleUserQuery(text) {
  pauseListeningForTurn();
  stopCurrentSpeech(false);
  addSessionLog('user', text);
  updateState('thinking');
  showSubtitle('Thinking...', 0);

  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify({
      type: 'query',
      text: text,
      lang: currentLanguage,
      open_tabs: getOpenTabSummaries(),
      contacts: loadWebContacts()
    }));
  } else {
    updateState('offline');
    showSubtitle('Backend server is currently reconnecting. Please wait a moment, sir.', 4500);
  }
}

/**
 * Creates an animated rotating notification ticker with hover pause and dismiss support.
 */
function createHudNoticeTicker({
  bannerId,
  textId,
  progressId,
  dismissBtnId,
  items,
  getText,
  intervalMs = HUD_TICKER_INTERVAL_MS,
  initialDelayMs = 0,
  onSelect
}) {
  const banner = document.getElementById(bannerId);
  const textEl = document.getElementById(textId);
  const progressEl = document.getElementById(progressId);
  const dismissBtn = document.getElementById(dismissBtnId);

  if (!banner || !textEl || !items.length) return null;

  let index = 0;
  let isDismissed = false;
  let isPaused = false;
  let cycleStartedAt = 0;
  let remainingMs = intervalMs;
  let timerId = null;
  let swapTimerId = null;
  let updateAnimTimerId = null;

  const restartProgressBar = (durationMs = intervalMs) => {
    if (!progressEl) return;
    if (progressEl.style?.setProperty) {
      progressEl.style.setProperty('--ticker-duration', `${durationMs}ms`);
    }
    progressEl.classList.remove('animating');
    void progressEl.offsetWidth;
    progressEl.classList.add('animating');
  };

  const renderCurrent = (animate = false) => {
    const item = items[index];
    textEl.textContent = getText ? getText(item) : String(item);
    if (animate) {
      textEl.classList.remove('just-updated');
      void textEl.offsetWidth;
      textEl.classList.add('just-updated');
      if (updateAnimTimerId) clearTimeout(updateAnimTimerId);
      updateAnimTimerId = setTimeout(() => {
        textEl.classList.remove('just-updated');
      }, 400);
    }
  };

  const advance = () => {
    if (isDismissed || isPaused) return;
    textEl.classList.add('is-changing');
    if (swapTimerId) clearTimeout(swapTimerId);

    swapTimerId = setTimeout(() => {
      swapTimerId = null;
      index = (index + 1) % items.length;
      textEl.classList.remove('is-changing');
      renderCurrent(true);
      restartProgressBar();
      remainingMs = intervalMs;
      scheduleNext(intervalMs);
    }, 240);
  };

  const scheduleNext = (delayMs) => {
    if (timerId) {
      clearTimeout(timerId);
      timerId = null;
    }
    if (isDismissed || isPaused) return;
    remainingMs = delayMs;
    cycleStartedAt = performance.now();
    timerId = setTimeout(advance, delayMs);
  };

  banner.addEventListener('mouseenter', () => {
    if (isDismissed || isPaused) return;
    isPaused = true;
    banner.classList.add('paused');
    const elapsed = performance.now() - cycleStartedAt;
    remainingMs = Math.max(400, remainingMs - elapsed);
    if (timerId) {
      clearTimeout(timerId);
      timerId = null;
    }
  });

  banner.addEventListener('mouseleave', () => {
    if (isDismissed || !isPaused) return;
    isPaused = false;
    banner.classList.remove('paused');
    scheduleNext(remainingMs);
  });

  if (dismissBtn) {
    dismissBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      isDismissed = true;
      if (timerId) clearTimeout(timerId);
      if (swapTimerId) clearTimeout(swapTimerId);
      if (updateAnimTimerId) clearTimeout(updateAnimTimerId);
      timerId = null;
      swapTimerId = null;
      banner.classList.add('hidden');
    });
  }

  if (onSelect) {
    textEl.addEventListener('click', () => onSelect(items[index]));
  }

  renderCurrent(false);
  const firstCycleMs = Math.max(1000, intervalMs + initialDelayMs);
  restartProgressBar(firstCycleMs);
  // Support optional initial stagger so stacked notifications alternate smoothly
  scheduleNext(firstCycleMs);

  return {
    getCurrent: () => items[index]
  };
}

function initHudNotifications() {
  createHudNoticeTicker({
    bannerId: 'desktop-suggestion-banner',
    textId: 'desktop-suggestion-text',
    progressId: 'desktop-tip-progress',
    dismissBtnId: 'btn-dismiss-desktop-tip',
    items: DESKTOP_SUGGESTIONS
  });

  const sampleTicker = createHudNoticeTicker({
    bannerId: 'sample-prompt-banner',
    textId: 'sample-prompt-text',
    progressId: 'sample-tip-progress',
    dismissBtnId: 'btn-dismiss-sample-tip',
    items: SAMPLE_PROMPTS,
    getText: (item) => item.display,
    initialDelayMs: 2500,
    onSelect: (item) => {
      if (item?.query) handleUserQuery(item.query);
    }
  });

  const tryBtn = document.getElementById('btn-try-sample-prompt');
  if (tryBtn && sampleTicker) {
    tryBtn.addEventListener('click', () => {
      const current = sampleTicker.getCurrent();
      if (current?.query) handleUserQuery(current.query);
    });
  }
}

// ============================================================================
// UI Handlers & Session Log
// ============================================================================
function setupUI() {
  initHudNotifications();
  const btnMic = document.getElementById('btn-mic');
  if (btnMic) btnMic.addEventListener('click', toggleListening);

  const btnStop = document.getElementById('btn-stop-speech');
  if (btnStop) btnStop.addEventListener('click', () => stopCurrentSpeech(true));

  const input = document.getElementById('query-input');
  const btnSend = document.getElementById('btn-send');
  if (btnSend && input) {
    const send = () => {
      const q = input.value.trim();
      if (q) {
        handleUserQuery(q);
        input.value = '';
      }
    };
    btnSend.addEventListener('click', send);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') send();
    });
  }

  const langBtns = document.querySelectorAll('.lang-btn');
  langBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      langBtns.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      currentLanguage = btn.getAttribute('data-lang');
      const langNames = { en: 'English', te: 'Telugu', hi: 'Hindi' };
      addSessionLog('system', `Voice language set to ${langNames[currentLanguage]}.`);
    });
  });

  const emotionBtns = document.querySelectorAll('.btn-emotion');
  emotionBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      const emo = btn.getAttribute('data-emotion');
      emotionBtns.forEach((b) => b.classList.toggle('active', b.getAttribute('data-emotion') === emo));
      setEmotion(emo);
    });
  });

  const guideBtn = document.getElementById('guide-btn');
  const guideModal = document.getElementById('guide-modal');
  const closeModal = document.getElementById('btn-close-modal');
  if (guideBtn && guideModal) {
    guideBtn.addEventListener('click', () => guideModal.classList.add('active'));
  }
  if (closeModal && guideModal) {
    closeModal.addEventListener('click', () => guideModal.classList.remove('active'));
    guideModal.addEventListener('click', (e) => {
      if (e.target === guideModal) guideModal.classList.remove('active');
    });
  }

  const clearBtn = document.getElementById('btn-clear-log');
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      const terminal = document.getElementById('session-log');
      if (terminal) {
        terminal.innerHTML = '';
        addSessionLog('system', 'BUFFER FLUSHED :: TERMINAL READY FOR INPUT');
      }
    });
  }

  const btnHudMenu = document.getElementById('btn-mobile-hud');
  const expressionsPopover = document.getElementById('expressions-popover');
  const closeExpressionsBtn = document.getElementById('btn-close-expressions');
  const sidebar = document.getElementById('app-sidebar');
  const backdrop = document.getElementById('sidebar-backdrop');
  const sidebarClose = document.getElementById('sidebar-close-btn');

  const isPortraitMobileViewport = () => (
    window.innerWidth <= 768 && !(window.matchMedia('(orientation: landscape) and (max-height: 560px)').matches)
  );

  const setExpressionsOpen = (open) => {
    if (!expressionsPopover || !btnHudMenu) return;
    expressionsPopover.classList.toggle('open', open);
    btnHudMenu.classList.toggle('active', open);
    btnHudMenu.setAttribute('aria-expanded', open ? 'true' : 'false');
  };

  if (btnHudMenu) {
    btnHudMenu.addEventListener('click', (e) => {
      e.stopPropagation();
      if (isPortraitMobileViewport() && sidebar && backdrop) {
        const willOpen = !sidebar.classList.contains('open');
        sidebar.classList.toggle('open', willOpen);
        backdrop.classList.toggle('active', willOpen);
      } else if (expressionsPopover) {
        setExpressionsOpen(!expressionsPopover.classList.contains('open'));
      }
    });
  }

  if (closeExpressionsBtn) {
    closeExpressionsBtn.addEventListener('click', () => setExpressionsOpen(false));
  }

  document.addEventListener('click', (e) => {
    if (expressionsPopover?.classList.contains('open')
      && !expressionsPopover.contains(e.target)
      && !btnHudMenu?.contains(e.target)) {
      setExpressionsOpen(false);
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') setExpressionsOpen(false);
  });

  if (sidebar && backdrop) {
    const closeDrawer = () => {
      sidebar.classList.remove('open');
      backdrop.classList.remove('active');
    };

    if (sidebarClose) sidebarClose.addEventListener('click', closeDrawer);
    backdrop.addEventListener('click', closeDrawer);
  }

  const pdfClose = document.getElementById('pdf-close-btn');
  if (pdfClose) {
    pdfClose.addEventListener('click', () => {
      document.getElementById('pdf-toast')?.classList.add('hidden');
    });
  }

  const actionClose = document.getElementById('action-close-btn');
  if (actionClose) {
    actionClose.addEventListener('click', () => {
      document.getElementById('action-toast')?.classList.add('hidden');
    });
  }

  const actionLink = document.getElementById('action-link');
  if (actionLink) {
    actionLink.addEventListener('click', (e) => {
      const url = actionLink.href;
      if (url && /^https?:\/\//i.test(url)) {
        e.preventDefault();
        openManagedTab(url, actionLink.dataset.label || actionLink.textContent);
      }
    });
  }

  const viewCodeBtn = document.getElementById('btn-view-code');
  if (viewCodeBtn) {
    viewCodeBtn.addEventListener('click', openCodePreviewModal);
  }

  const codeModal = document.getElementById('code-modal');
  const closeCodeModal = document.getElementById('btn-close-code-modal');
  if (closeCodeModal && codeModal) {
    closeCodeModal.addEventListener('click', () => codeModal.classList.remove('active'));
    codeModal.addEventListener('click', (e) => {
      if (e.target === codeModal) codeModal.classList.remove('active');
    });
  }

  const copyCodeBtn = document.getElementById('btn-copy-code');
  if (copyCodeBtn) {
    copyCodeBtn.addEventListener('click', async () => {
      if (!latestCodeData?.content) return;
      try {
        await navigator.clipboard.writeText(latestCodeData.content);
        copyCodeBtn.innerHTML = '<i class="fa-solid fa-check"></i> Copied';
        setTimeout(() => {
          copyCodeBtn.innerHTML = '<i class="fa-regular fa-copy"></i> Copy';
        }, 1800);
      } catch (e) {
        console.warn('Clipboard copy failed:', e);
      }
    });
  }

  // Unlock AudioContext on first user interaction
  const unlockAudio = () => {
    ensureAudioAnalyser();
  };
  window.addEventListener('click', unlockAudio, { once: true });
  window.addEventListener('touchstart', unlockAudio, { once: true });

  // Listen for "Test ▶" commands sent from friday_commands.html
  if ('BroadcastChannel' in window) {
    try {
      const cmdChannel = new BroadcastChannel('friday_cmd_channel');
      cmdChannel.onmessage = (event) => {
        const msg = event.data;
        if (msg && msg.type === 'run_command' && msg.text) {
          handleUserQuery(String(msg.text));
        }
      };
    } catch (e) {
      console.warn('BroadcastChannel unavailable:', e);
    }
  }
}

function setEmotion(emotionKey) {
  currentEmotion = emotionKey;
  const preset = EMOTIONS[emotionKey] || {};
  morphTargetNames.forEach((name) => {
    targetMorphInfluences[name] = preset[name] || 0;
  });
}

function updateState(newState) {
  currentState = newState;
  if (window.setUiState) {
    window.setUiState(newState);
  }
}

function showSubtitle(text, autoHideMs = 0, speakerLabel = 'FRIDAY') {
  const overlay = document.getElementById('speech-overlay');
  const speechText = document.getElementById('speech-text');
  const speakerTag = overlay?.querySelector('.speaker-tag');
  if (!overlay || !speechText) return;

  if (subtitleHideTimer) {
    clearTimeout(subtitleHideTimer);
    subtitleHideTimer = null;
  }

  if (speakerTag) speakerTag.textContent = speakerLabel;
  speechText.textContent = text;
  overlay.classList.remove('hidden');

  if (autoHideMs > 0) {
    subtitleHideTimer = setTimeout(() => {
      if (!isSpeaking && !isListening) overlay.classList.add('hidden');
    }, autoHideMs);
  }
}

function addSessionLog(who, text) {
  const terminal = document.getElementById('session-log');
  if (!terminal) return;

  const now = new Date();
  const time = now.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' });

  const entry = document.createElement('div');
  entry.className = who === 'system' ? 'log-entry system-entry' : `log-entry ${who}`;

  const timeSpan = document.createElement('span');
  timeSpan.className = 'log-time';
  timeSpan.textContent = `[${time}] `;

  const tagSpan = document.createElement('span');
  if (who === 'user') {
    tagSpan.className = 'log-tag user-tag';
    tagSpan.textContent = 'root@user:~$ ';
  } else if (who === 'friday') {
    tagSpan.className = 'log-tag friday-tag';
    tagSpan.textContent = '[FRIDAY::AI] ';
  } else {
    tagSpan.className = 'log-tag sys';
    tagSpan.textContent = '[SYS::CORE] ';
  }

  const msgSpan = document.createElement('span');
  msgSpan.className = 'log-msg';
  msgSpan.textContent = text || '';

  entry.appendChild(timeSpan);
  entry.appendChild(tagSpan);
  entry.appendChild(msgSpan);

  terminal.appendChild(entry);
  terminal.scrollTop = terminal.scrollHeight;
}
