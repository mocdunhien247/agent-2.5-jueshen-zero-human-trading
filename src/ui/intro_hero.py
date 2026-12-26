from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components

def render_intro_hero_gate() -> bool:
    if st.session_state.get('jueshen_entered', False):
        return True

    st.markdown('''
    <style>
      html, body, .stApp, [data-testid='stAppViewContainer'] {
        background: #0c0c0e !important;
        color: #e2e8f0 !important;
      }
      [data-testid='stHeader'] { background: transparent !important; }
      /* Đặt nút tròn tối giản vào đúng tâm khung hình (thay dấu tam giác) */
      div.st-key-hero_enter_wrap {
        display: flex;
        justify-content: center;
        margin-top: -338px;
        margin-bottom: 266px;
        position: relative;
        z-index: 999;
      }
      div.st-key-hero_enter_wrap button {
        width: 74px !important;
        height: 74px !important;
        min-height: 74px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        background: radial-gradient(circle at 35% 35%, rgba(255,255,255,0.26), rgba(140,140,145,0.14)) !important;
        border: 1px solid rgba(255, 255, 255, 0.25) !important;
        color: #f8fafc !important;
        font-size: 22px !important;
        box-shadow: 0 0 28px rgba(0, 0, 0, 0.65), inset 0 1px 2px rgba(255,255,255,0.3) !important;
        transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.09) !important;
        background: radial-gradient(circle at 35% 35%, rgba(255,255,255,0.38), rgba(235,120,95,0.26)) !important;
        border-color: rgba(255, 160, 135, 0.7) !important;
        box-shadow: 0 0 36px rgba(235, 120, 95, 0.4) !important;
      }
    </style>
    ''', unsafe_allow_html=True)

    canvas_html = '''
    <div style='position:relative;width:100%;height:560px;border-radius:16px;overflow:hidden;background:#0c0c0e;'>
      <canvas id='heroHandCanvas' style='width:100%;height:100%;display:block;'></canvas>
      <div style='position:absolute;top:20px;right:22px;border:1px solid rgba(255,255,255,0.22);border-radius:4px;padding:5px 12px;font-family:monospace;font-size:11px;color:#cbd5e1;letter-spacing:0.05em;'>
        PAPER_ONLY &nbsp;→
      </div>
      <div style='position:absolute;left:50%;top:58%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;'>
        <div style='font-size:13px;color:#d1d5db;letter-spacing:0.08em;'>jueshenOS 6.0.0</div>
        <div style='font-size:11px;color:#9ca3af;margin-top:8px;'>by</div>
        <div style='font-size:13px;color:#e5e7eb;margin-top:6px;letter-spacing:0.06em;'>JueshenBrain</div>
      </div>
      <div style='position:absolute;left:50%;bottom:22px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;'>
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
      const stars = Array.from({length: 190}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.15 + 0.25, a: Math.random() * 0.65 + 0.2, vy: Math.random() * 0.00022 + 0.00005
      }));
      function drawFingerTube(joints, baseRadius, segs) {
        const rings = [];
        for (let i = 0; i < joints.length; i++) {
          const [jx, jy] = joints[i];
          const t = i / (joints.length - 1);
          const rad = baseRadius * (1 - t * 0.48);
          const prev = joints[Math.max(0, i - 1)];
          const next = joints[Math.min(joints.length - 1, i + 1)];
          const ang = Math.atan2(next[1] - prev[1], next[0] - prev[0]) + Math.PI / 2;
          const ring = [];
          for (let s = 0; s <= segs; s++) {
            const phi = (s / segs) * Math.PI;
            const off = Math.cos(phi) * rad;
            const depth = Math.sin(phi) * rad * 0.45;
            ring.push([jx + Math.cos(ang) * off - Math.sin(ang) * depth, jy + Math.sin(ang) * off + Math.cos(ang) * depth]);
          }
          rings.push(ring);
        }
        // Vẽ các đường lưới ngang (circumferential)
        rings.forEach(ring => {
          ctx.beginPath();
          ring.forEach(([x, y], idx) => idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
          ctx.stroke();
        });
        // Vẽ các đường lưới dọc (longitudinal)
        for (let s = 0; s <= segs; s++) {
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
        t += 0.018;
        const W = c.width, H = c.height;
        ctx.clearRect(0, 0, W, H);
        stars.forEach(st => {
          st.y -= st.vy; if (st.y < 0) st.y = 1;
          ctx.fillStyle = `rgba(255,255,255,${st.a})`;
          ctx.fillRect(st.x * W, st.y * H, st.r, st.r);
        });
        const ox = Math.sin(t) * 6 + mx * 0.55;
        const oy = Math.cos(t * 0.85) * 5 + my * 0.55;
        ctx.strokeStyle = 'rgba(218, 108, 86, 0.52)';
        ctx.lineWidth = 0.85;
        // Cổ tay & mu bàn tay lưới 3D vươn từ góc trên trái
        drawFingerTube([[-0.06*W+ox, 0.04*H+oy], [0.06*W+ox, 0.14*H+oy], [0.16*W+ox, 0.24*H+oy], [0.24*W+ox, 0.34*H+oy]], 54, 7);
        // Ngón trỏ vươn dài hướng thẳng tới nút tròn trung tâm
        drawFingerTube([[0.21*W+ox, 0.25*H+oy], [0.29*W+ox, 0.27*H+oy], [0.36*W+ox, 0.31*H+oy], [0.42*W+ox, 0.36*H+oy], [0.465*W+ox, 0.425*H+oy]], 16, 5);
        // Ngón giữa cong nhẹ phía dưới
        drawFingerTube([[0.23*W+ox, 0.31*H+oy], [0.31*W+ox, 0.35*H+oy], [0.37*W+ox, 0.41*H+oy], [0.39*W+ox, 0.47*H+oy], [0.37*W+ox, 0.51*H+oy]], 15, 5);
        // Ngón áp út & ngón út co tự nhiên
        drawFingerTube([[0.21*W+ox, 0.36*H+oy], [0.28*W+ox, 0.42*H+oy], [0.32*W+ox, 0.48*H+oy], [0.31*W+ox, 0.53*H+oy]], 14, 5);
        drawFingerTube([[0.18*W+ox, 0.41*H+oy], [0.24*W+ox, 0.47*H+oy], [0.26*W+ox, 0.52*H+oy], [0.24*W+ox, 0.56*H+oy]], 12, 4);
        // Ngón cái đối diện tạo dáng chạm
        drawFingerTube([[0.15*W+ox, 0.35*H+oy], [0.22*W+ox, 0.44*H+oy], [0.30*W+ox, 0.49*H+oy], [0.36*W+ox, 0.48*H+oy]], 16, 5);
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
