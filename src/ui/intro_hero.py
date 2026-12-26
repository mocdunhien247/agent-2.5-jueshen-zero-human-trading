from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components

def render_intro_hero_gate() -> bool:
    if st.session_state.get('jueshen_entered', False):
        return True

    st.markdown('''
    <style>
      html, body, .stApp, [data-testid='stAppViewContainer'] {
        background: #0e0e10 !important;
        color: #e2e8f0 !important;
      }
      [data-testid='stHeader'] { background: transparent !important; }
      div.st-key-hero_enter_wrap {
        width: 100% !important;
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        margin-top: -348px !important;
        margin-bottom: 274px !important;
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
        background: radial-gradient(circle at 38% 32%, rgba(255,255,255,0.24), rgba(95,95,100,0.22)) !important;
        border: 1px solid rgba(255, 255, 255, 0.26) !important;
        color: rgba(255, 255, 255, 0.92) !important;
        font-size: 13px !important;
        font-family: monospace !important;
        letter-spacing: 0.08em !important;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.82), inset 0 1px 1px rgba(255,255,255,0.28) !important;
        transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.08) !important;
        background: radial-gradient(circle at 38% 32%, rgba(255,255,255,0.38), rgba(215,105,80,0.32)) !important;
        border-color: rgba(255, 165, 140, 0.75) !important;
        box-shadow: 0 0 38px rgba(215, 105, 80, 0.48) !important;
      }
    </style>
    ''', unsafe_allow_html=True)

    canvas_html = '''
    <div style='position:relative;width:100%;height:580px;overflow:hidden;background:#0e0e10;'>
      <canvas id='glDualHandCanvas' style='width:100%;height:100%;display:block;'></canvas>
      <div style='position:absolute;top:18px;right:22px;border:1px solid rgba(255,255,255,0.24);border-radius:4px;padding:5px 12px;font-family:monospace;font-size:11px;color:#d1d5db;'>
        PAPER_ONLY &nbsp;→
      </div>
      <div style='position:absolute;left:50%;top:59%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;'>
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
      const canvas = document.getElementById('glDualHandCanvas');
      const ctx = canvas.getContext('2d');
      let targetRx = 0, targetRy = 0, rx = 0, ry = 0;
      window.addEventListener('mousemove', e => {
        const rect = canvas.getBoundingClientRect();
        targetRy = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 0.36;
        targetRx = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * -0.28;
      });
      function resize() { canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight; }
      resize(); window.addEventListener('resize', resize);

      const stars = Array.from({length: 250}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.1 + 0.25, a: Math.random() * 0.65 + 0.15, vy: Math.random() * 0.00018 + 0.00004
      }));

      // Bàn tay AI khung lưới 3D mảnh mai bên trái
      const quads = [];
      function addTube3D(spine, uSteps, vSteps, scaleW, scaleH, handKind, roundTip) {
        const rings = [];
        for (let i = 0; i <= uSteps; i++) {
          const u = i / uSteps;
          const f = u * (spine.length - 1);
          const idx = Math.min(spine.length - 2, Math.floor(f));
          const lt = f - idx;
          const p0 = spine[idx], p1 = spine[idx + 1];
          const cx = p0[0] + (p1[0] - p0[0]) * lt;
          const cy = p0[1] + (p1[1] - p0[1]) * lt;
          const cz = p0[2] + (p1[2] - p0[2]) * lt;
          let rad = p0[3] + (p1[3] - p0[3]) * lt;
          if (roundTip && u > 0.86) {
            const capT = (u - 0.86) / 0.14;
            rad *= Math.sqrt(Math.max(0.02, 1 - capT * capT));
          }
          const tx = p1[0] - p0[0], ty = p1[1] - p0[1], tz = p1[2] - p0[2];
          const tLen = Math.hypot(tx, ty, tz) || 1;
          const ux = tx / tLen, uy = ty / tLen, uz = tz / tLen;
          let nx = -uy, ny = ux, nz = 0;
          const nLen = Math.hypot(nx, ny, nz) || 1;
          nx /= nLen; ny /= nLen;
          const bx = uy * nz - uz * ny;
          const by = uz * nx - ux * nz;
          const bz = ux * ny - uy * nx;
          const ring = [];
          for (let j = 0; j < vSteps; j++) {
            const theta = (j / vSteps) * Math.PI * 2;
            const cosT = Math.cos(theta) * rad * scaleW;
            const sinT = Math.sin(theta) * rad * scaleH;
            ring.push([
              cx + nx * cosT + bx * sinT,
              cy + ny * cosT + by * sinT,
              cz + nz * cosT + bz * sinT,
              Math.cos(theta) * 0.45 + Math.sin(theta) * 0.85
            ]);
          }
          rings.push(ring);
        }
        for (let i = 0; i < uSteps; i++) {
          for (let j = 0; j < vSteps; j++) {
            const jn = (j + 1) % vSteps;
            quads.push({
              verts: [rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]],
              kind: handKind,
              uNorm: i / uSteps
            });
          }
        }
      }

      // === BÀN TAY TRÁI: AI WIREFRAME HAND ===
      addTube3D([[-2.75, -1.95, -0.50, 0.34], [-2.05, -1.38, -0.30, 0.33], [-1.42, -0.88, -0.10, 0.41], [-0.92, -0.52, 0.06, 0.38]], 16, 18, 1.38, 0.50, 'AI', false);
      addTube3D([[-0.95, -0.66, 0.14, 0.115], [-0.56, -0.62, 0.30, 0.098], [-0.22, -0.46, 0.42, 0.084], [0.04, -0.25, 0.50, 0.070], [0.18, -0.10, 0.52, 0.056]], 15, 12, 1.0, 0.95, 'AI', true);
      addTube3D([[-1.38, -0.66, -0.06, 0.145], [-1.08, -0.26, 0.12, 0.118], [-0.78, 0.04, 0.28, 0.098], [-0.46, 0.16, 0.38, 0.080], [-0.24, 0.14, 0.42, 0.066]], 14, 12, 1.05, 0.92, 'AI', true);
      addTube3D([[-0.88, -0.50, 0.04, 0.112], [-0.48, -0.42, 0.16, 0.096], [-0.20, -0.20, 0.22, 0.082], [-0.14, 0.04, 0.16, 0.068], [-0.26, 0.18, 0.08, 0.056]], 15, 12, 1.0, 0.95, 'AI', true);
      addTube3D([[-0.94, -0.36, -0.08, 0.105], [-0.60, -0.24, 0.02, 0.090], [-0.36, -0.02, 0.04, 0.075], [-0.36, 0.18, -0.04, 0.062]], 13, 11, 1.0, 0.95, 'AI', true);
      addTube3D([[-1.02, -0.22, -0.18, 0.092], [-0.74, -0.08, -0.10, 0.078], [-0.56, 0.10, -0.10, 0.065], [-0.58, 0.24, -0.16, 0.052]], 12, 10, 1.0, 0.95, 'AI', true);

      // === BÀN TAY PHẢI: SMOOTH 3D PORCELAIN HAND (MỊN TỰ NHIÊN, ĐẦU NGÓN BO TRÒN BÁN CẦU) ===
      addTube3D([[2.85, 1.92, -0.45, 0.32], [2.15, 1.38, -0.25, 0.31], [1.55, 0.92, -0.05, 0.37], [1.06, 0.58, 0.12, 0.34]], 28, 24, 1.32, 0.52, 'HUMAN', false);
      // Ngón trỏ thon thả vươn chạm nhẹ vào nút START ở giữa
      addTube3D([[1.12, 0.52, 0.18, 0.102], [0.78, 0.36, 0.34, 0.090], [0.48, 0.22, 0.46, 0.078], [0.24, 0.11, 0.54, 0.066], [0.11, 0.05, 0.58, 0.056]], 32, 22, 1.0, 0.96, 'HUMAN', true);
      // Ngón cái cong nhẹ tự nhiên
      addTube3D([[1.36, 0.82, 0.04, 0.120], [1.04, 0.82, 0.22, 0.102], [0.76, 0.72, 0.36, 0.086], [0.56, 0.58, 0.42, 0.072]], 24, 20, 1.05, 0.92, 'HUMAN', true);
      // Ngón giữa uốn mềm mại
      addTube3D([[1.02, 0.64, 0.08, 0.100], [0.68, 0.56, 0.22, 0.088], [0.44, 0.65, 0.26, 0.076], [0.36, 0.82, 0.18, 0.064]], 26, 20, 1.0, 0.95, 'HUMAN', true);
      // Ngón áp út
      addTube3D([[1.08, 0.78, -0.04, 0.092], [0.76, 0.76, 0.08, 0.080], [0.55, 0.88, 0.10, 0.068], [0.50, 1.03, 0.02, 0.058]], 22, 18, 1.0, 0.95, 'HUMAN', true);
      // Ngón út
      addTube3D([[1.16, 0.92, -0.14, 0.082], [0.88, 0.94, -0.04, 0.070], [0.72, 1.06, -0.04, 0.058]], 20, 18, 1.0, 0.95, 'HUMAN', true);

      function project(pt, rotX, rotY, timePhase, kind) {
        let [x, y, z, shade] = pt;
        const dir = kind === 'AI' ? 1 : -1;
        y += Math.sin(timePhase) * 0.020 * dir;
        x += Math.cos(timePhase * 0.85) * 0.016 * dir;
        const cosY = Math.cos(rotY), sinY = Math.sin(rotY);
        const x1 = x * cosY - z * sinY;
        const z1 = x * sinY + z * cosY;
        const cosX = Math.cos(rotX), sinX = Math.sin(rotX);
        const y2 = y * cosX - z1 * sinX;
        const z2 = y * sinX + z1 * cosX;
        const fov = 3.2;
        const scale = fov / (fov - z2);
        const unit = Math.min(canvas.width, canvas.height) * 0.35;
        return [canvas.width * 0.48 + x1 * scale * unit, canvas.height * 0.45 + y2 * scale * unit, z2, shade];
      }

      let t = 0;
      function animate() {
        t += 0.015;
        rx += (targetRx - rx) * 0.06;
        ry += (targetRy - ry) * 0.06;
        const W = canvas.width, H = canvas.height;
        ctx.clearRect(0, 0, W, H);

        stars.forEach(st => {
          st.y -= st.vy; if (st.y < 0) st.y = 1;
          ctx.fillStyle = `rgba(255,255,255,${st.a})`;
          ctx.fillRect(st.x * W, st.y * H, st.r, st.r);
        });

        const projected = quads.map(q => {
          const pts = q.verts.map(p => project(p, rx, ry, t, q.kind));
          const avgZ = (pts[0][2] + pts[1][2] + pts[2][2] + pts[3][2]) * 0.25;
          const avgShade = (pts[0][3] + pts[1][3] + pts[2][3] + pts[3][3]) * 0.25;
          return { pts, avgZ, avgShade, kind: q.kind, uNorm: q.uNorm };
        });
        projected.sort((a, b) => a.avgZ - b.avgZ);

        for (let i = 0; i < projected.length; i++) {
          const { pts, avgZ, avgShade, kind, uNorm } = projected[i];
          ctx.beginPath();
          ctx.moveTo(pts[0][0], pts[0][1]);
          ctx.lineTo(pts[1][0], pts[1][1]);
          ctx.lineTo(pts[2][0], pts[2][1]);
          ctx.lineTo(pts[3][0], pts[3][1]);
          ctx.closePath();
          if (kind === 'AI') {
            ctx.lineWidth = 0.70;
            ctx.fillStyle = 'rgba(14, 14, 16, 0.90)';
            ctx.fill();
            const alpha = Math.max(0.20, Math.min(0.68, 0.38 + avgZ * 0.30));
            ctx.strokeStyle = `rgba(218, 108, 84, ${alpha.toFixed(2)})`;
            ctx.stroke();
          } else {
            // Đổ bóng Phong 3D mịn màng tông trắng ngà hồng (porcelain skin tone)
            const light = Math.max(0.15, Math.min(1.0, 0.56 - avgShade * 0.36 + uNorm * 0.28));
            const rCol = Math.round(115 + light * 136);
            const gCol = Math.round(92 + light * 134);
            const bCol = Math.round(88 + light * 132);
            const col = `rgb(${rCol},${gCol},${bCol})`;
            ctx.fillStyle = col;
            ctx.fill();
            ctx.lineWidth = 0.9;
            ctx.strokeStyle = col;
            ctx.stroke();
          }
        }
        requestAnimationFrame(animate);
      }
      animate();
    </script>
    '''
    components.html(canvas_html, height=585)
    with st.container(key='hero_enter_wrap'):
        if st.button('START', help='Nhấn để vào hệ thống JUESHEN_OS', key='hero_enter_btn'):
            st.session_state['jueshen_entered'] = True
            st.rerun()
    return False
