import SignalsmithStretch from './vendor/stretch.mjs';

const $ = id => document.getElementById(id);
const names = {rasa: 'Rasa', meera: 'Meera', arjun: 'Arjun'};
let mode = 'text';
let state = 'idle';
let voices = {};
let take = null;
let outputUrl = null;
let previewVersion = 0;
let showingSample = true;
const pitchByVoice = {meera: 3.5, arjun: 4.5};

function selectedVoice() {
  return mode === 'mic' ? $('micVoice').value : $('voice').value;
}

function update() {
  const microphone = mode === 'mic';
  const voice = selectedVoice();
  const hasReference = Boolean(voices[voice]?.reference);
  if (!hasReference) $('reference').checked = false;
  const reference = $('reference').checked;
  const live = !reference && microphone && $('monitor').checked;
  $('refBox').hidden = !hasReference;
  $('ttsVoiceRow').hidden = microphone;
  $('micVoiceRow').hidden = !microphone;
  $('textPane').hidden = microphone;
  $('micPane').hidden = !microphone;
  $('textMode').setAttribute('aria-pressed', String(!microphone));
  $('micMode').setAttribute('aria-pressed', String(microphone));
  $('textMode').disabled = $('micMode').disabled = state !== 'idle';
  $('controls').disabled = state !== 'idle';
  $('shift').disabled = $('monitor').disabled = reference;
  $('shiftValue').textContent = (voice === 'meera' ? '+' : '−') + $('shift').value + ' semitones';
  $('micHint').textContent = reference ? 'Record up to 60 seconds. The local reference model renders the voice after you stop.' :
    live ? 'Routes your changed voice to the browser’s audio output until you stop. Use headphones to avoid feedback.' :
    'Speak in your usual accent. Record up to 60 seconds.';
  $('count').textContent = $('script').value.length + ' / 600';
  const labels = {opening: 'Opening microphone…', recording: live ? 'Stop live session' : 'Stop recording', rendering: 'Rendering…'};
  $('action').textContent = labels[state] || (microphone ? (live ? 'Start live session' : 'Start recording') : 'Generate voice');
  $('action').disabled = ['opening', 'rendering'].includes(state) || (!microphone && !$('script').value.trim());
}

function drawWave(samples) {
  const canvas = $('wave');
  const ctx = canvas.getContext('2d');
  const {width, height} = canvas;
  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = '#f0a680';
  for (let x = 0; x < width; x += 6) {
    const start = Math.floor(x / width * samples.length);
    const end = Math.floor((x + 6) / width * samples.length);
    let peak = 0;
    for (let i = start; i < end; i++) peak = Math.max(peak, Math.abs(samples[i]));
    const h = Math.max(2, Math.min(height, peak * height * 1.5));
    ctx.fillRect(x, (height - h) / 2, 3, h);
  }
}

async function preview(blob, title, kind, version, sample = false) {
  if (version !== previewVersion) return;
  const old = outputUrl;
  outputUrl = URL.createObjectURL(blob);
  $('player').src = $('download').href = outputUrl;
  $('download').download = 'friendly-' + title.toLowerCase().replace(/\s+/g, '-') + '.wav';
  $('previewTitle').textContent = title;
  $('kind').textContent = kind;
  showingSample = sample;
  if (old) URL.revokeObjectURL(old);
  const display = new OfflineAudioContext(1, 1, 24000);
  const audio = await display.decodeAudioData(await blob.arrayBuffer());
  if (version === previewVersion) {
    drawWave(audio.getChannelData(0));
    $('duration').textContent = '0:' + String(Math.ceil(audio.duration)).padStart(2, '0');
  }
}

async function sample() {
  const voice = selectedVoice();
  const version = ++previewVersion;
  try {
    const response = await fetch('/examples/' + voice + '.wav');
    if (!response.ok) throw Error('Sample unavailable.');
    await preview(await response.blob(), names[voice], 'VOICE SAMPLE', version, true);
  } catch (error) {
    if (version === previewVersion) $('message').textContent = error.message;
  }
}

async function render(path, options) {
  const response = await fetch(path, {method: 'POST', ...options});
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw Error(error.error || 'The studio could not render this clip.');
  }
  return response.blob();
}

function wav(chunks, rate) {
  const length = chunks.reduce((n, chunk) => n + chunk.length, 0);
  if (length < rate * 0.15) throw Error('That clip was too short. Try speaking for a full sentence.');
  const buffer = new ArrayBuffer(44 + length * 2);
  const view = new DataView(buffer);
  function tag(offset, text) {
    for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i));
  }
  tag(0, 'RIFF'); view.setUint32(4, 36 + length * 2, true); tag(8, 'WAVE'); tag(12, 'fmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  tag(36, 'data'); view.setUint32(40, length * 2, true);
  let offset = 44;
  for (const chunk of chunks) {
    for (const value of chunk) {
      const sample = Math.max(-1, Math.min(value, 1));
      view.setInt16(offset, Math.round(sample * (sample < 0 ? 32768 : 32767)), true);
      offset += 2;
    }
  }
  return new Blob([buffer], {type: 'audio/wav'});
}

function dispose(session) {
  if (!session) return;
  clearInterval(session.timer);
  session.stream?.getTracks().forEach(track => track.stop());
  if (session.ctx && session.ctx.state !== 'closed') session.ctx.close().catch(() => {});
}

async function startMic() {
  if (!navigator.mediaDevices?.getUserMedia) throw Error('Open the studio on localhost in a browser with microphone access.');
  state = 'opening';
  update();
  $('player').pause();
  const session = {chunks: [], reference: $('reference').checked, voice: selectedVoice()};
  take = session;
  session.ctx = new AudioContext({latencyHint: 'interactive'});
  session.live = !session.reference && $('monitor').checked;
  const ctx = session.ctx;
  await ctx.resume();
  session.stream = await navigator.mediaDevices.getUserMedia({audio: {
    channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false
  }});
  const mic = ctx.createMediaStreamSource(session.stream);
  session.mic = mic;
  let output = mic;
  if (!session.reference) {
    const effect = await SignalsmithStretch(ctx, {numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1]});
    const direction = session.voice === 'meera' ? 1 : -1;
    const semitones = direction * Number($('shift').value);
    await effect.schedule({active: true, semitones, formantSemitones: semitones * 0.4, formantCompensation: true});
    session.tail = Math.min(0.4, await effect.latency());
    mic.connect(effect);
    output = effect;

  }
  if (session.live) {
    output.connect(ctx.destination);
  } else {
    await ctx.audioWorklet.addModule('/capture.js');
    const capture = new AudioWorkletNode(ctx, 'mono-capture', {outputChannelCount: [1]});
    session.capture = capture;
    session.done = new Promise(resolve => {
      capture.port.onmessage = ({data}) => data === null ? resolve() : session.chunks.push(data);
    });
    const muted = ctx.createGain();
    muted.gain.value = 0;
    output.connect(capture).connect(muted).connect(ctx.destination);
  }
  state = 'recording';
  update();
  const started = performance.now();
  const tick = () => {
    const seconds = Math.floor((performance.now() - started) / 1000);
    $('message').textContent = session.live ? 'Live · ' + seconds + ' s' : 'Recording · ' + seconds + ' s / 60 s';
    if (!session.live && seconds >= 60 && state === 'recording') act();
  };
  tick();
  session.timer = setInterval(tick, 250);
  session.stream.getTracks()[0].onended = () => { if (state === 'recording') act(); };
}

async function finishMic() {
  const session = take;
  state = 'rendering';
  update();
  clearInterval(session.timer);
  if (session.live) {
    dispose(session);
    take = null;
    return;
  }
  session.stream.getTracks().forEach(track => track.stop());
  if (session.tail) await new Promise(resolve => setTimeout(resolve, session.tail * 1000));
  session.capture.port.postMessage('finish');
  await session.done;
  const rate = session.ctx.sampleRate;
  dispose(session);
  take = null;
  const recorded = wav(session.chunks, rate);
  const result = session.reference ? await render('/api/convert', {
    headers: {'Content-Type': 'audio/wav', 'X-Voice': session.voice}, body: recorded
  }) : recorded;
  const title = session.reference ? names[session.voice] + ' reference' :
    (session.voice === 'meera' ? 'Feminine voice' : 'Masculine voice');
  await preview(result, title, 'MICROPHONE TAKE', ++previewVersion);
}

async function act() {
  $('message').textContent = '';
  try {
    const wasLive = state === 'recording' && take.live;
    if (state === 'recording') await finishMic();
    else if (state !== 'idle') return;
    else if (mode === 'mic') { await startMic(); return; }
    else {
      state = 'rendering';
      update();
      const voice = selectedVoice();
      const reference = $('reference').checked;
      const result = await render('/api/speak', {headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({voice, text: $('script').value, reference})});
      await preview(result, names[voice] + (reference ? ' reference' : ''), 'GENERATED SPEECH', ++previewVersion);
    }
    $('message').textContent = wasLive ? 'Live session ended.' : 'Your clip is ready to play or download.';
  } catch (error) {
    dispose(take);
    take = null;
    $('message').textContent = error.name === 'NotAllowedError' ? 'Allow microphone access in your browser and try again.' : error.message;
  }
  state = 'idle';
  update();
}

function changeMode(next) {
  mode = next;
  $('message').textContent = '';
  $('shift').value = pitchByVoice[$('micVoice').value];
  if (showingSample) sample();
  update();
}

$('action').onclick = act;
$('textMode').onclick = () => changeMode('text');
$('micMode').onclick = () => changeMode('mic');
$('voice').onchange = $('micVoice').onchange = () => { $('shift').value = pitchByVoice[$('micVoice').value]; update(); if (showingSample) sample(); };
$('shift').oninput = () => { pitchByVoice[$('micVoice').value] = Number($('shift').value); update(); };
$('script').oninput = $('monitor').onchange = $('reference').onchange = update;
window.addEventListener('pagehide', () => dispose(take));
update();
sample();
fetch('/api/voices').then(r => r.json()).then(data => { voices = data; update(); })
  .catch(() => { $('message').textContent = 'Local engine unavailable. Start studio.py to generate speech.'; });
