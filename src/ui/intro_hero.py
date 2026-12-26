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
        targetRy = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 0.42;
        targetRx = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * -0.32;
      });
      function resize() { canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight; }
      resize(); window.addEventListener('resize', resize);

      const stars = Array.from({length: 250}, () => ({
        x: Math.random(), y: Math.random(), r: Math.random() * 1.1 + 0.25, a: Math.random() * 0.65 + 0.15, vy: Math.random() * 0.00018 + 0.00004
      }));

      const quads = [];
      function addTube3D(spine, uSteps, vSteps, scaleW, scaleH, handKind) {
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
          const rad = p0[3] + (p1[3] - p0[3]) * lt;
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
              Math.sin(theta)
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

      // === BÀN TAY 1 (GÓC TRÊN TRÁI): AI WIREFRAME HAND ===
      addTube3D([[-2.75, -1.95, -0.50, 0.36], [-2.05, -1.38, -0.30, 0.35], [-1.42, -0.88, -0.10, 0.43], [-0.92, -0.52, 0.06, 0.40]], 16, 18, 1.40, 0.52, 'AI');
      addTube3D([[-0.95, -0.66, 0.14, 0.125], [-0.56, -0.62, 0.30, 0.108], [-0.22, -0.46, 0.42, 0.092], [0.04, -0.25, 0.50, 0.078], [0.18, -0.10, 0.52, 0.062]], 15, 12, 1.0, 0.95, 'AI');
      addTube3D([[-1.38, -0.66, -0.06, 0.155], [-1.08, -0.26, 0.12, 0.128], [-0.78, 0.04, 0.28, 0.106], [-0.46, 0.16, 0.38, 0.086], [-0.24, 0.14, 0.42, 0.072]], 14, 12, 1.05, 0.92, 'AI');
      addTube3D([[-0.88, -0.50, 0.04, 0.122], [-0.48, -0.42, 0.16, 0.106], [-0.20, -0.20, 0.22, 0.090], [-0.14, 0.04, 0.16, 0.076], [-0.26, 0.18, 0.08, 0.062]], 15, 12, 1.0, 0.95, 'AI');
      addTube3D([[-0.94, -0.36, -0.08, 0.115], [-0.60, -0.24, 0.02, 0.098], [-0.36, -0.02, 0.04, 0.082], [-0.36, 0.18, -0.04, 0.068]], 13, 11, 1.0, 0.95, 'AI');
      addTube3D([[-1.02, -0.22, -0.18, 0.100], [-0.74, -0.08, -0.10, 0.085], [-0.56, 0.10, -0.10, 0.072], [-0.58, 0.24, -0.16, 0.058]], 12, 10, 1.0, 0.95, 'AI');

      // === BÀN TAY 2 (GÓC DƯỚI PHẢI): HUMAN 3D SHADED HAND VƯƠN TỚI NÚT TRÒN ===
      addTube3D([[2.85, 1.85, -0.45, 0.38], [2.15, 1.32, -0.25, 0.36], [1.55, 0.88, -0.05, 0.42], [1.08, 0.56, 0.12, 0.38]], 16, 18, 1.35, 0.54, 'HUMAN');
      // Ngón trỏ bàn tay phải vươn thẳng chạm vào cạnh dưới nút tròn ở tâm
      addTube3D([[1.12, 0.52, 0.18, 0.125], [0.78, 0.36, 0.34, 0.110], [0.48, 0.22, 0.46, 0.096], [0.24, 0.11, 0.54, 0.082], [0.10, 0.04, 0.58, 0.068]], 16, 14, 1.0, 0.96, 'HUMAN');
      // Ngón giữa bàn tay phải uốn cong mềm mại phía dưới
      addTube3D([[1.02, 0.64, 0.08, 0.122], [0.68, 0.56, 0.22, 0.106], [0.42, 0.64, 0.26, 0.090], [0.34, 0.82, 0.18, 0.076]], 14, 12, 1.0, 0.95, 'HUMAN');
      // Ngón áp út bàn tay phải
      addTube3D([[1.08, 0.78, -0.04, 0.112], [0.76, 0.76, 0.08, 0.096], [0.54, 0.88, 0.10, 0.082], [0.48, 1.04, 0.02, 0.068]], 12, 12, 1.0, 0.95, 'HUMAN');
      // Ngón út bàn tay phải
      addTube3D([[1.16, 0.92, -0.14, 0.098], [0.88, 0.94, -0.04, 0.084], [0.70, 1.06, -0.04, 0.070]], 10, 10, 1.0, 0.95, 'HUMAN');

      function project(pt, rotX, rotY, timePhase, kind) {
        let [x, y, z, shade] = pt;
        const dir = kind === 'AI' ? 1 : -1;
        y += Math.sin(timePhase) * 0.022 * dir;
        x += Math.cos(timePhase * 0.85) * 0.018 * dir;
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
            ctx.lineWidth = 0.72;
            ctx.fillStyle = 'rgba(14, 14, 16, 0.90)';
            ctx.fill();
            const alpha = Math.max(0.20, Math.min(0.68, 0.38 + avgZ * 0.30));
            ctx.strokeStyle = `rgba(218, 108, 84, ${alpha.toFixed(2)})`;
            ctx.stroke();
          } else {
            // Đổ bóng bề mặt 3D mềm mịn ấm áp cho bàn tay người bên phải (sáng dần về đầu ngón tay chạm nút)
            const light = Math.max(0.18, Math.min(1.0, 0.52 - avgShade * 0.38 + uNorm * 0.34));
            const rCol = Math.round(78 + light * 155);
            const gCol = Math.round(46 + light * 108);
            const bCol = Math.round(34 + light * 84);
            const col = `rgb(${rCol},${gCol},${bCol})`;
            ctx.fillStyle = col;
            ctx.fill();
            ctx.lineWidth = 0.6;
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
