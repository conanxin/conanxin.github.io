// 声音全部现场合成，没有录音文件。音量跟着画面这一刻的状态走，所以拖动时间条也不会乱。
export function createSound() {
  let context = null, master, breath, tone, page, knock, on = false;

  function build() {
    context = new (window.AudioContext || window.webkitAudioContext)();
    const buffer = context.createBuffer(1, context.sampleRate * 3, context.sampleRate), data = buffer.getChannelData(0);
    let low = 0;
    for (let i = 0; i < data.length; i++) { low = low * 0.72 + (Math.random() * 2 - 1) * 0.28; data[i] = low * 1.6; }
    const noise = context.createBufferSource();
    noise.buffer = buffer; noise.loop = true;
    const silent = () => { const g = context.createGain(); g.gain.value = 0; return g; };
    master = silent(); master.connect(context.destination);
    tone = context.createBiquadFilter(); tone.type = 'bandpass'; tone.Q.value = 0.8;
    breath = silent(); noise.connect(tone).connect(breath).connect(master);
    const crisp = context.createBiquadFilter(); crisp.type = 'highpass'; crisp.frequency.value = 2600;
    page = silent(); noise.connect(crisp).connect(page).connect(master);
    const wood = context.createOscillator(); wood.frequency.value = 118;
    knock = silent(); wood.connect(knock).connect(master);
    noise.start(); wood.start();
  }
  const go = (param, value, time) => param.setTargetAtTime(value, context.currentTime, time);

  return {
    toggle() {
      if (!context) build();
      on = !on;
      context.resume();
      go(master.gain, on ? 1.8 : 0, 0.4);
      return on;
    },
    // flow：气流快慢，吸气为正，呼气为负；turning：翻页进度；sinceNoise：离那声响动过了几秒
    update({ playing, flow, turning, sinceNoise }) {
      if (!on) return;
      go(tone.frequency, flow > 0 ? 980 : 560, 0.2);
      go(breath.gain, playing ? Math.min(0.09, Math.abs(flow) * (flow > 0 ? 0.13 : 0.2)) : 0, 0.12);
      go(page.gain, playing && turning !== null ? 0.05 * Math.sin(Math.PI * turning) ** 2 * (0.55 + 0.45 * Math.sin(turning * 47)) : 0, 0.03);
      const hit = s => s > 0 ? Math.exp(-s * 16) : 0;
      go(knock.gain, playing ? 0.12 * (hit(sinceNoise - 0.05) + 0.7 * hit(sinceNoise - 0.42)) : 0, 0.008);
    }
  };
}
