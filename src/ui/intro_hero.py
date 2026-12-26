from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components

def render_intro_hero_gate() -> bool:
    if st.session_state.get('jueshen_entered', False):
        return True

    st.markdown('''
    <style>
      html, body, .stApp, [data-testid='stAppViewContainer'] {
        background: #0c0c0d !important;
        color: #e2e8f0 !important;
      }
      [data-testid='stHeader'] { background: transparent !important; }
      div.st-key-hero_enter_wrap {
        width: 100% !important;
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        margin-top: -332px !important;
        margin-bottom: 260px !important;
        position: relative !important;
        z-index: 999 !important;
      }
      div.st-key-hero_enter_wrap > div {
        display: flex !important;
        justify-content: center !important;
        width: auto !important;
      }
      /* Nút tròn thủy tinh tối giản đồng tâm (không dùng dấu tam giác) */
      div.st-key-hero_enter_wrap button {
        width: 72px !important;
        height: 72px !important;
        min-height: 72px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        margin: 0 auto !important;
        background: radial-gradient(circle at 38% 35%, rgba(255,255,255,0.22), rgba(95,95,100,0.16)) !important;
        border: 1px solid rgba(255, 255, 255, 0.24) !important;
        color: rgba(255, 255, 255, 0.85) !important;
        font-size: 18px !important;
        box-shadow: 0 6px 26px rgba(0, 0, 0, 0.78), inset 0 1px 1px rgba(255,255,255,0.3) !important;
        transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.09) !important;
        background: radial-gradient(circle at 38% 35%, rgba(255,255,255,0.36), rgba(225,112,88,0.28)) !important;
        border-color: rgba(255, 165, 140, 0.7) !important;
        box-shadow: 0 0 36px rgba(225, 112, 88, 0.42) !important;
      }
    </style>
    ''', unsafe_allow_html=True)

    canvas_html = '''
    <div style='position:relative;width:100%;height:560px;overflow:hidden;background:#0c0c0d;'>
      <canvas id='heroHandCanvas' style='width:100%;height:100%;display:block;'></canvas>
      <div style='position:absolute;top:16px;right:20px;border:1px solid rgba(255,255,255,0.24);border-radius:4px;padding:5px 12px;font-family:monospace;font-size:11px;color:#d1d5db;'>
        PAPER_ONLY &nbsp;→
      </div>
      <div style='position:absolute;left:50%;top:60%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;'>
        <div style='font-size:13px;color:#d1d5db;letter-spacing:0.06em;'>jueshenOS 6.0.0</div>
        <div style='font-size:11px;color:#9ca3af;margin-top:8px;'>by</div>
        <div style='font-size:13px;color:#e5e7eb;margin-top:6px;letter-spacing:0.04em;'>JueshenBrain</div>
      </div>
      <div style='position:absolute;left:50%;bottom:18px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;'>
        <div style='font-size:11px;color:#d1d5db;'>protocol@jueshen.ai</div>
        <div style='font-size:9px;color:#6b7280;margin-top:3px;'>copyright JueshenBrain, Inc 2026</div>
      </div>
    </div>
    <script>
      const c = document.getElementById('heroHandCanvas');
      const ctx = c.getContext('2d');
      let mx = 0, my = 0;
      window.addEventListener('mousemove', e => {
        const r = c.getBoundingClientRect();
        mx = ((e.clientX - r.left) / Math.max(1, r.width) - 0.5) * 26;
        my = ((e.clientY - r.top) / Math.max(1, r.height) - 0.5) * 20;
      });
      function resize() { c.width = c.offsetWidth; c.height = c.offsetHeight; }
      resize(); window.addEventListener('resize', resize);
      const stars = Array.from({length: 240}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.15 + 0.2, a: Math.random() * 0.7 + 0.15, vy: Math.random() * 0.00022 + 0.00004
      }));
      // Nội suy đường cong Catmull-Rom mượt mà cho từng đốt ngón tay 3D
      function catmullRom(pts, samplesPerSeg) {
        const out = [];
        for (let i = 0; i < pts.length - 1; i++) {
          const p0 = pts[Math.max(0, i - 1)];
          const p1 = pts[i];
          const p2 = pts[i + 1];
          const p3 = pts[Math.min(pts.length - 1, i + 2)];
          for (let k = 0; k < samplesPerSeg; k++) {
            const t = k / samplesPerSeg;
            const t2 = t * t, t3 = t2 * t;
            const x = 0.5 * ((2*p1[0]) + (-p0[0]+p2[0])*t + (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2 + (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3);
            const y = 0.5 * ((2*p1[1]) + (-p0[1]+p2[1])*t + (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2 + (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3);
            const r = p1[2] + (p2[2] - p1[2]) * t;
            out.push([x, y, r]);
          }
        }
        out.push(pts[pts.length - 1]);
        return out;
      }
      function drawSmoothWireMesh(ctrlPts, samplesPerSeg, radialSegs) {
        const samples = catmullRom(ctrlPts, samplesPerSeg);
        const rings = [];
        for (let i = 0; i < samples.length; i++) {
          const [jx, jy, rad] = samples[i];
          const prev = samples[Math.max(0, i - 1)];
          const next = samples[Math.min(samples.length - 1, i + 1)];
          const ang = Math.atan2(next[1] - prev[1], next[0] - prev[0]) + Math.PI / 2;
          const ring = [];
          for (let s = 0; s <= radialSegs; s++) {
            const phi = (s / radialSegs) * Math.PI;
            const off = Math.cos(phi) * rad;
            const depth = Math.sin(phi) * rad * 0.45;
            ring.push([jx + Math.cos(ang) * off - Math.sin(ang) * depth, jy + Math.sin(ang) * off + Math.cos(ang) * depth]);
          }
          rings.push(ring);
        }
        rings.forEach(ring => {
          ctx.beginPath();
          ring.forEach(([x, y], idx) => idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
          ctx.stroke();
        });
        for (let s = 0; s <= radialSegs; s++) {
          ctx.beginPath();
          for (let i = 0; i < rings.length; i++) {
            const [x, y] = rings[i][s];
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
          }
          ctx.stroke();
        }
      }
      let t = 0;
      function render() {
        t += 0.016;
        const W = c.width, H = c.height;
        ctx.clearRect(0, 0, W, H);
        stars.forEach(st => {
          st.y -= st.vy; if (st.y < 0) st.y = 1;
          ctx.fillStyle = `rgba(255,255,255,${st.a})`;
          ctx.fillRect(st.x * W, st.y * H, st.r, st.r);
        });
        const ox = Math.sin(t) * 6 + mx * 0.55;
        const oy = Math.cos(t * 0.85) * 5 + my * 0.55;
        ctx.strokeStyle = 'rgba(218, 108, 86, 0.48)';
        ctx.lineWidth = 0.68;
        // Cổ tay & mu bàn tay uốn cong mềm mại theo đường cong Catmull-Rom
        drawSmoothWireMesh([[-0.04*W+ox, 0.01*H+oy, 50], [0.05*W+ox, 0.11*H+oy, 46], [0.14*W+ox, 0.21*H+oy, 52], [0.22*W+ox, 0.30*H+oy, 44]], 9, 14);
        // Ngón trỏ vươn mượt chạm gần nút tròn trung tâm
        drawSmoothWireMesh([[0.21*W+ox, 0.24*H+oy, 14], [0.28*W+ox, 0.23*H+oy, 12], [0.35*W+ox, 0.26*H+oy, 10], [0.41*W+ox, 0.32*H+oy, 8], [0.458*W+ox, 0.402*H+oy, 6]], 8, 10);
        // Ngón giữa
        drawSmoothWireMesh([[0.23*W+ox, 0.29*H+oy, 13], [0.30*W+ox, 0.31*H+oy, 11], [0.36*W+ox, 0.36*H+oy, 9], [0.39*W+ox, 0.43*H+oy, 7], [0.37*W+ox, 0.49*H+oy, 5]], 8, 10);
        // Ngón áp út
        drawSmoothWireMesh([[0.21*W+ox, 0.34*H+oy, 12], [0.27*W+ox, 0.39*H+oy, 10], [0.31*W+ox, 0.45*H+oy, 8], [0.30*W+ox, 0.51*H+oy, 6]], 7, 9);
        // Ngón út
        drawSmoothWireMesh([[0.18*W+ox, 0.39*H+oy, 10], [0.23*W+ox, 0.45*H+oy, 8], [0.25*W+ox, 0.50*H+oy, 7], [0.23*W+ox, 0.55*H+oy, 5]], 7, 9);
        // Ngón cái cong đối diện tạo thế chạm
        drawSmoothWireMesh([[0.14*W+ox, 0.32*H+oy, 15], [0.20*W+ox, 0.41*H+oy, 13], [0.27*W+ox, 0.47*H+oy, 10], [0.345*W+ox, 0.465*H+oy, 8]], 7, 10);
        requestAnimationFrame(render);
      }
      render();
    </script>
    '''
    components.html(canvas_html, height=565)
    with st.container(key='hero_enter_wrap'):
        if st.button('○', help='Nhấn để vào hệ thống JUESHEN_OS', key='hero_enter_btn'):
            st.session_state['jueshen_entered'] = True
            st.rerun()
    return False
