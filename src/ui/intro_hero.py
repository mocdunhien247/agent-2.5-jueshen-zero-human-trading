from __future__ import annotations
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components


def render_intro_hero_gate() -> bool:
    if st.session_state.get("jueshen_entered", False):
        return True

    st.markdown(
        """
    <style>
      html, body, .stApp, [data-testid='stAppViewContainer'] {
        background: #0d0d0f !important;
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
    """,
        unsafe_allow_html=True,
    )

    vendor_file = Path(__file__).resolve().parent / "vendor" / "three.min.js"
    three_code = vendor_file.read_text(encoding="utf-8") if vendor_file.exists() else ""

    canvas_html = (
        """
    <div id="threeWrap" style="position:relative;width:100%;height:580px;overflow:hidden;background:#0d0d0f;">
      <div style="position:absolute;top:18px;right:22px;border:1px solid rgba(255,255,255,0.24);border-radius:4px;padding:5px 12px;font-family:monospace;font-size:11px;color:#d1d5db;z-index:10;">
        PAPER_ONLY &nbsp;&rarr;
      </div>
      <div style="position:absolute;left:50%;top:64%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;">
        <div style="font-size:13px;color:#d1d5db;letter-spacing:0.06em;">jueshenOS 6.0.0</div>
        <div style="font-size:11px;color:#9ca3af;margin-top:8px;">by</div>
        <div style="font-size:13px;color:#e5e7eb;margin-top:6px;letter-spacing:0.04em;">JueshenBrain</div>
      </div>
      <div style="position:absolute;left:50%;bottom:18px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;">
        <div style="font-size:11px;color:#d1d5db;">protocol@jueshen.ai</div>
        <div style="font-size:9px;color:#6b7280;margin-top:3px;">copyright JueshenBrain, Inc 2026</div>
      </div>
    </div>
    <script>
    """
        + three_code
        + """
    </script>
    <script>
      (function initJueshen3D() {
        const wrap = document.getElementById('threeWrap');
        if (!wrap || typeof THREE === 'undefined' || wrap.clientWidth === 0) {
          requestAnimationFrame(initJueshen3D);
          return;
        }
        const W0 = wrap.clientWidth;
        const H0 = wrap.clientHeight || 580;

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(36, W0 / H0, 0.1, 100);
        camera.position.set(0, 0, 6.2);

        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(W0, H0);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.18;
        wrap.appendChild(renderer.domElement);

        const starGeo = new THREE.BufferGeometry();
        const starPos = new Float32Array(320 * 3);
        for (let i = 0; i < 320 * 3; i++) starPos[i] = (Math.random() - 0.5) * 14;
        starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
        const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.028, transparent: true, opacity: 0.72 });
        const stars = new THREE.Points(starGeo, starMat);
        scene.add(stars);

        const keyLight = new THREE.PointLight(0xffe6d5, 2.5, 14);
        keyLight.position.set(0.25, 0.20, 2.2);
        scene.add(keyLight);
        const rimLight = new THREE.DirectionalLight(0xffb890, 1.15);
        rimLight.position.set(2.5, 2.0, -1.2);
        scene.add(rimLight);
        const ambLight = new THREE.AmbientLight(0x3a2a24, 0.95);
        scene.add(ambLight);

        function createOrganicLimb(points, radii, tubularSegs, radialSegs, material, roundStart, roundEnd) {
          const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(p[0], p[1], p[2])));
          const geom = new THREE.TubeGeometry(curve, tubularSegs, 1.0, radialSegs, false);
          const pos = geom.attributes.position;
          const v = new THREE.Vector3();
          const c = new THREE.Vector3();
          for (let i = 0; i <= tubularSegs; i++) {
            const u = i / tubularSegs;
            curve.getPointAt(u, c);
            const f = u * (radii.length - 1);
            const idx = Math.min(radii.length - 2, Math.floor(f));
            const lt = f - idx;
            let r = radii[idx] + (radii[idx + 1] - radii[idx]) * lt;
            if (roundStart && u < 0.14) {
              const sCap = (0.14 - u) / 0.14;
              r *= Math.sqrt(Math.max(0.02, 1 - sCap * sCap));
            }
            if (roundEnd && u > 0.86) {
              const eCap = (u - 0.86) / 0.14;
              r *= Math.sqrt(Math.max(0.02, 1 - eCap * eCap));
            }
            for (let j = 0; j <= radialSegs; j++) {
              const vIdx = i * (radialSegs + 1) + j;
              v.fromBufferAttribute(pos, vIdx).sub(c).multiplyScalar(r).add(c);
              pos.setXYZ(vIdx, v.x, v.y, v.z);
            }
          }
          geom.computeVertexNormals();
          return new THREE.Mesh(geom, material);
        }

        // === 1. BÀN TAY AI WIREFRAME 3D LIỀN KHỐI (GÓC TRÊN TRÁI) ===
        const aiGroup = new THREE.Group();
        const wireMat = new THREE.MeshBasicMaterial({ color: 0xe07056, wireframe: true, transparent: true, opacity: 0.40 });
        const occludeMat = new THREE.MeshBasicMaterial({ color: 0x0d0d0f });
        function addWirePart(pts, rads, uSeg, vSeg, sx, sy, rStart, rEnd) {
          const m1 = createOrganicLimb(pts, rads, uSeg, vSeg, occludeMat, rStart, rEnd);
          const m2 = createOrganicLimb(pts, rads, uSeg, vSeg, wireMat, rStart, rEnd);
          m1.scale.set(sx, sy, 1); m2.scale.set(sx, sy, 1);
          aiGroup.add(m1, m2);
        }
        // Cổ tay -> lòng bàn tay liền mạch
        addWirePart([[-3.5, 2.35, -0.45], [-2.55, 1.65, -0.25], [-1.75, 1.05, -0.05], [-1.22, 0.68, 0.10]], [0.38, 0.37, 0.44, 0.39], 22, 18, 1.25, 0.56, false, true);
        // Ngón trỏ (cắm sâu từ -1.35, 0.78 trong mu bàn tay)
        addWirePart([[-1.35, 0.78, 0.12], [-0.90, 0.74, 0.26], [-0.52, 0.56, 0.38], [-0.24, 0.34, 0.46], [-0.08, 0.18, 0.50]], [0.14, 0.12, 0.10, 0.085, 0.068], 20, 14, 1, 1, true, true);
        // Ngón cái
        addWirePart([[-1.70, 0.85, -0.04], [-1.35, 0.42, 0.12], [-1.02, 0.12, 0.26], [-0.68, 0.00, 0.36], [-0.46, 0.02, 0.40]], [0.16, 0.135, 0.115, 0.095, 0.078], 18, 14, 1, 1, true, true);
        // Ngón giữa
        addWirePart([[-1.28, 0.62, 0.04], [-0.82, 0.52, 0.16], [-0.52, 0.30, 0.22], [-0.42, 0.08, 0.16], [-0.52, -0.08, 0.08]], [0.135, 0.115, 0.098, 0.082, 0.066], 18, 14, 1, 1, true, true);
        // Ngón áp út
        addWirePart([[-1.32, 0.46, -0.06], [-0.92, 0.34, 0.02], [-0.66, 0.12, 0.04], [-0.64, -0.08, -0.04]], [0.125, 0.105, 0.088, 0.072], 16, 12, 1, 1, true, true);
        scene.add(aiGroup);

        // === 2. BÀN TAY NGƯỜI 3D LIỀN KHỐI KHÔNG HỞ KHỚP (GÓC DƯỚI PHẢI) ===
        const humanGroup = new THREE.Group();
        const skinMat = new THREE.MeshStandardMaterial({
          color: 0xe3a789,
          roughness: 0.60,
          metalness: 0.02
        });
        function addSkinPart(pts, rads, sx, sy, rStart, rEnd) {
          const mesh = createOrganicLimb(pts, rads, 48, 30, skinMat, rStart, rEnd);
          mesh.scale.set(sx, sy, 1);
          humanGroup.add(mesh);
        }
        // Cổ tay & lòng bàn tay liền mạch nối thẳng tới gốc các ngón (x=1.18, y=-0.62)
        addSkinPart([
          [3.65, -2.35, -0.45],
          [2.70, -1.68, -0.25],
          [1.92, -1.12, -0.05],
          [1.36, -0.74,  0.10],
          [1.14, -0.60,  0.16]
        ], [0.36, 0.35, 0.41, 0.37, 0.26], 1.24, 0.56, false, true);

        // Khối nối khớp gốc ngón tay (Metacarpal bridge) làm đầy mu bàn tay
        addSkinPart([
          [1.32, -0.54, 0.16],
          [1.24, -0.68, 0.12],
          [1.22, -0.84, 0.02],
          [1.26, -0.96, -0.08]
        ], [0.15, 0.17, 0.16, 0.13], 1.15, 0.85, true, true);

        // Ngón trỏ cắm sâu từ bên trong mu bàn tay (1.38, -0.66) vươn chạm nhẹ mép dưới nút START (0.24, -0.06)
        addSkinPart([
          [1.38, -0.66, 0.12],
          [1.04, -0.48, 0.24],
          [0.72, -0.31, 0.36],
          [0.44, -0.17, 0.46],
          [0.24, -0.06, 0.52]
        ], [0.145, 0.125, 0.106, 0.090, 0.072], 1, 1, true, true);

        // Ngón giữa cắm sâu từ mu bàn tay (1.32, -0.76) uốn cong mềm mại phía dưới
        addSkinPart([
          [1.32, -0.76, 0.06],
          [0.94, -0.66, 0.18],
          [0.64, -0.74, 0.22],
          [0.54, -0.92, 0.14]
        ], [0.135, 0.112, 0.094, 0.076], 1, 1, true, true);

        // Ngón áp út cắm sâu từ mu bàn tay (1.34, -0.88)
        addSkinPart([
          [1.34, -0.88, -0.04],
          [0.98, -0.84,  0.06],
          [0.74, -0.96,  0.08],
          [0.66, -1.14,  0.00]
        ], [0.122, 0.102, 0.085, 0.070], 1, 1, true, true);

        // Ngón cái cắm sâu từ cổ tay/lòng bàn tay (1.66, -0.98)
        addSkinPart([
          [1.66, -0.98, 0.02],
          [1.28, -0.98, 0.18],
          [0.96, -0.88, 0.30],
          [0.74, -0.74, 0.36]
        ], [0.155, 0.128, 0.105, 0.085], 1, 1, true, true);

        scene.add(humanGroup);

        let mx = 0, my = 0;
        window.addEventListener('mousemove', e => {
          const r = wrap.getBoundingClientRect();
          mx = ((e.clientX - r.left) / Math.max(1, r.width) - 0.5) * 0.35;
          my = ((e.clientY - r.top) / Math.max(1, r.height) - 0.5) * 0.28;
        });
        window.addEventListener('resize', () => {
          if (wrap.clientWidth > 0) {
            camera.aspect = wrap.clientWidth / (wrap.clientHeight || 580);
            camera.updateProjectionMatrix();
            renderer.setSize(wrap.clientWidth, wrap.clientHeight || 580);
          }
        });

        let t = 0;
        function animate() {
          requestAnimationFrame(animate);
          t += 0.015;
          stars.rotation.y += 0.0004;
          aiGroup.position.y = Math.sin(t) * 0.035;
          humanGroup.position.y = -Math.sin(t) * 0.035;
          scene.rotation.y += (mx - scene.rotation.y) * 0.05;
          scene.rotation.x += (my - scene.rotation.x) * 0.05;
          renderer.render(scene, camera);
        }
        animate();
      })();
    </script>
    """
    )
    components.html(canvas_html, height=585)
    with st.container(key="hero_enter_wrap"):
        if st.button("START", help="Nhấn để vào hệ thống JUESHEN_OS", key="hero_enter_btn"):
            st.session_state["jueshen_entered"] = True
            st.rerun()
    return False
