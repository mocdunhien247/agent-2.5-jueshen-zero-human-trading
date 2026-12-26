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
      /* Căn nút tròn vào ĐÚNG CHÍNH GIỮA màn hình, ngay trên dòng chữ jueshenOS 6.0.0 */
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
      div.st-key-hero_enter_wrap button {
        width: 72px !important;
        height: 72px !important;
        min-height: 72px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        margin: 0 auto !important;
        background: radial-gradient(circle at 38% 35%, rgba(255,255,255,0.22), rgba(110,110,115,0.14)) !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
        color: #f8fafc !important;
        font-size: 20px !important;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.75), inset 0 1px 1px rgba(255,255,255,0.28) !important;
        transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.08) !important;
        background: radial-gradient(circle at 38% 35%, rgba(255,255,255,0.34), rgba(220,110,85,0.25)) !important;
        border-color: rgba(255, 160, 135, 0.65) !important;
        box-shadow: 0 0 34px rgba(220, 110, 85, 0.35) !important;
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
        mx = ((e.clientX - r.left) / Math.max(1, r.width) - 0.5) * 24;
        my = ((e.clientY - r.top) / Math.max(1, r.height) - 0.5) * 18;
      });
      function resize() { c.width = c.offsetWidth; c.height = c.offsetHeight; }
      resize(); window.addEventListener('resize', resize);
      const stars = Array.from({length: 220}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.1 + 0.2, a: Math.random() * 0.7 + 0.15, vy: Math.random() * 0.0002 + 0.00004
      }));
      function sampleSpline(pts, stepsPerSeg) {
        const out = [];
        for (let i = 0; i < pts.length - 1; i++) {
          const [x0, y0, r0] = pts[i];
          const [x1, y1, r1] = pts[i + 1];
          for (let k = 0; k < stepsPerSeg; k++) {
            const t = k / stepsPerSeg;
            out.push([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t]);
          }
        }
        out.push(pts[pts.length - 1]);
        return out;
      }
      function drawDenseWireMesh(ctrlPts, stepsPerSeg, radialSegs) {
        const samples = sampleSpline(ctrlPts, stepsPerSeg);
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
            const depth = Math.sin(phi) * rad * 0.42;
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
        const ox = Math.sin(t) * 5 + mx * 0.5;
        const oy = Math.cos(t * 0.85) * 4 + my * 0.5;
        ctx.strokeStyle = 'rgba(214, 104, 82, 0.46)';
        ctx.lineWidth = 0.72;
        // Cổ tay & lòng bàn tay lưới dày đặc vươn từ góc trên trái màn hình
        drawDenseWireMesh([[-0.03*W+ox, 0.02*H+oy, 52], [0.06*W+ox, 0.11*H+oy, 48], [0.15*W+ox, 0.21*H+oy, 54], [0.22*W+ox, 0.30*H+oy, 46]], 7, 11);
        // Ngón trỏ vươn cong tinh tế chạm gần nút tròn trung tâm
        drawDenseWireMesh([[0.21*W+ox, 0.24*H+oy, 15], [0.28*W+ox, 0.23*H+oy, 13], [0.35*W+ox, 0.26*H+oy, 11], [0.41*W+ox, 0.32*H+oy, 9], [0.455*W+ox, 0.395*H+oy, 7]], 6, 8);
        // Ngón giữa
        drawDenseWireMesh([[0.23*W+ox, 0.29*H+oy, 14], [0.30*W+ox, 0.31*H+oy, 12], [0.36*W+ox, 0.36*H+oy, 10], [0.39*W+ox, 0.43*H+oy, 8], [0.37*W+ox, 0.48*H+oy, 6]], 6, 8);
        // Ngón áp út
        drawDenseWireMesh([[0.21*W+ox, 0.34*H+oy, 13], [0.27*W+ox, 0.39*H+oy, 11], [0.31*W+ox, 0.45*H+oy, 9], [0.30*W+ox, 0.51*H+oy, 7]], 5, 7);
        // Ngón út
        drawDenseWireMesh([[0.18*W+ox, 0.39*H+oy, 11], [0.23*W+ox, 0.45*H+oy, 9], [0.25*W+ox, 0.50*H+oy, 8], [0.23*W+ox, 0.54*H+oy, 6]], 5, 7);
        // Ngón cái hướng vào trong tạo thế gọng kìm
        drawDenseWireMesh([[0.14*W+ox, 0.32*H+oy, 16], [0.20*W+ox, 0.41*H+oy, 14], [0.27*W+ox, 0.47*H+oy, 11], [0.34*W+ox, 0.46*H+oy, 9]], 5, 8);
        requestAnimationFrame(render);
      }
      render();
    </script>
    '''
    components.html(canvas_html, height=565)
    with st.container(key='hero_enter_wrap'):
        if st.button('◉', help='Nhấn để khởi động JUESHEN_OS', key='hero_enter_btn'):
            st.session_state['jueshen_entered'] = True
            st.rerun()
    return False
