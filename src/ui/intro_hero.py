from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components

def render_intro_hero_gate() -> bool:
    '''Hiển thị màn hình chào tương tác vũ trụ & bàn tay wireframe 3D với nút bấm trung tâm.'''
    if st.session_state.get('jueshen_entered', False):
        return True

    st.markdown('''
    <style>
      html, body, .stApp, [data-testid='stAppViewContainer'] {
        background: radial-gradient(circle at 50% 45%, #16181d 0%, #090a0d 100%) !important;
        color: #f8fafc !important;
      }
      [data-testid='stHeader'] { background: transparent !important; }
      div.st-key-hero_enter_wrap {
        display: flex;
        justify-content: center;
        margin-top: -195px;
        position: relative;
        z-index: 999;
      }
      div.st-key-hero_enter_wrap button {
        background: radial-gradient(circle, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.08) 100%) !important;
        border: 1.5px solid rgba(255, 138, 101, 0.75) !important;
        color: #ffffff !important;
        border-radius: 999px !important;
        padding: 14px 34px !important;
        font-size: 14px !important;
        font-weight: 700 !important;
        letter-spacing: 0.14em !important;
        box-shadow: 0 0 32px rgba(255, 112, 67, 0.35), inset 0 0 14px rgba(255,255,255,0.18) !important;
        transition: all 0.25s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.06) !important;
        border-color: #ff8a65 !important;
        box-shadow: 0 0 46px rgba(255, 112, 67, 0.65) !important;
      }
    </style>
    ''', unsafe_allow_html=True)

    canvas_html = '''
    <div style='position:relative;width:100%;height:520px;border-radius:20px;overflow:hidden;background:#0a0b0e;border:1px solid rgba(255,255,255,0.08);'>
      <canvas id='heroCanvas' style='width:100%;height:100%;display:block;'></canvas>
      <div style='position:absolute;top:22px;right:24px;border:1px solid rgba(255,255,255,0.28);border-radius:6px;padding:6px 14px;font-family:monospace;font-size:12px;color:#e2e8f0;background:rgba(255,255,255,0.04);'>
        PAPER_ONLY · &lt;1.0ms SLA
      </div>
      <div style='position:absolute;left:50%;top:62%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;'>
        <div style='font-size:15px;color:#f1f5f9;letter-spacing:0.12em;'>JUESHEN_OS v6.0</div>
        <div style='font-size:11px;color:#94a3b8;margin-top:4px;'>by Autonomous Risk Lab</div>
      </div>
      <div style='position:absolute;left:50%;bottom:24px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;'>
        <div style='font-size:12px;color:#cbd5e1;'>Deterministic Pre-Action Containment</div>
        <div style='font-size:10px;color:#64748b;margin-top:3px;'>copyright Jueshen Risk Engine 2026</div>
      </div>
    </div>
    <script>
      const c = document.getElementById('heroCanvas');
      const ctx = c.getContext('2d');
      function resize() { c.width = c.offsetWidth; c.height = c.offsetHeight; }
      resize(); window.addEventListener('resize', resize);
      const stars = Array.from({length: 130}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.4 + 0.3, s: Math.random() * 0.0004 + 0.0001
      }));
      let t = 0;
      function drawHand(cx, cy, phase) {
        ctx.save();
        ctx.strokeStyle = 'rgba(235, 118, 92, 0.58)';
        ctx.lineWidth = 1.0;
        const swayX = Math.sin(phase) * 8;
        const swayY = Math.cos(phase * 0.8) * 6;
        // Lưới bàn tay 3D vươn từ góc trái tới nút bấm trung tâm
        const fingers = [
          [[0, 0.28], [0.16, 0.25], [0.29, 0.27], [0.41, 0.34], [0.46, 0.44]],
          [[0, 0.34], [0.18, 0.33], [0.33, 0.37], [0.44, 0.45], [0.48, 0.51]],
          [[0, 0.41], [0.17, 0.43], [0.30, 0.48], [0.39, 0.54], [0.42, 0.59]],
          [[0, 0.48], [0.15, 0.52], [0.26, 0.57], [0.33, 0.62], [0.35, 0.66]],
          [[0.02, 0.56], [0.14, 0.62], [0.24, 0.66], [0.31, 0.65]]
        ];
        const pts = fingers.map(f => f.map(([rx, ry]) => [rx * c.width + swayX, ry * c.height + swayY]));
        pts.forEach(chain => {
          ctx.beginPath();
          chain.forEach(([x, y], i) => i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
          ctx.stroke();
          chain.forEach(([x, y]) => { ctx.beginPath(); ctx.arc(x, y, 2, 0, Math.PI*2); ctx.stroke(); });
        });
        for (let j = 0; j < 4; j++) {
          ctx.beginPath();
          for (let i = 0; i < pts.length; i++) {
            if (pts[i][j]) {
              const [x, y] = pts[i][j];
              i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
            }
          }
          ctx.stroke();
        }
        ctx.restore();
      }
      function loop() {
        t += 0.02;
        ctx.clearRect(0, 0, c.width, c.height);
        stars.forEach(st => {
          st.y -= st.s; if (st.y < 0) st.y = 1;
          ctx.fillStyle = 'rgba(255,255,255,0.65)';
          ctx.beginPath(); ctx.arc(st.x * c.width, st.y * c.height, st.r, 0, Math.PI*2); ctx.fill();
        });
        drawHand(c.width * 0.5, c.height * 0.5, t);
        requestAnimationFrame(loop);
      }
      loop();
    </script>
    '''
    components.html(canvas_html, height=530)
    with st.container(key='hero_enter_wrap'):
        if st.button('⚡ KHỞI ĐỘNG JUESHEN_OS', key='hero_enter_btn'):
            st.session_state['jueshen_entered'] = True
            st.rerun()
    return False
