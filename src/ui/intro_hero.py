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
        overflow: hidden !important;
      }
      [data-testid='stHeader'] { background: transparent !important; }
      /* Ép khung chứa Streamlit tràn FULL MÀN HÌNH 100% không viền hai bên */
      [data-testid='stAppViewBlockContainer'],
      .block-container {
        max-width: 100% !important;
        width: 100vw !important;
        padding: 0 !important;
        margin: 0 !important;
      }
      iframe[title="streamlit_components_v1.html"] {
        width: 100vw !important;
        height: 100vh !important;
        display: block !important;
      }
      div.st-key-hero_enter_wrap {
        position: fixed !important;
        top: 46% !important;
        left: 50% !important;
        transform: translate(-50%, -50%) !important;
        width: auto !important;
        z-index: 9999 !important;
        margin: 0 !important;
      }
      div.st-key-hero_enter_wrap button {
        width: 74px !important;
        height: 74px !important;
        min-height: 74px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        background: radial-gradient(circle at 38% 32%, rgba(255,255,255,0.24), rgba(95,95,100,0.22)) !important;
        border: 1px solid rgba(255, 255, 255, 0.28) !important;
        color: rgba(255, 255, 255, 0.94) !important;
        font-size: 13px !important;
        font-family: monospace !important;
        letter-spacing: 0.08em !important;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.85), inset 0 1px 1px rgba(255,255,255,0.3) !important;
        transition: transform 0.22s ease, background 0.22s ease, box-shadow 0.22s ease !important;
      }
      div.st-key-hero_enter_wrap button:hover {
        transform: scale(1.09) !important;
        background: radial-gradient(circle at 38% 32%, rgba(255,255,255,0.38), rgba(215,105,80,0.34)) !important;
        border-color: rgba(255, 165, 140, 0.8) !important;
        box-shadow: 0 0 40px rgba(215, 105, 80, 0.52) !important;
      }
    </style>
    """,
        unsafe_allow_html=True,
    )

    vendor_file = Path(__file__).resolve().parent / "vendor" / "three.min.js"
    three_code = vendor_file.read_text(encoding="utf-8") if vendor_file.exists() else ""

    canvas_html = (
        """
    <div id="threeWrap" style="position:fixed;inset:0;width:100vw;height:100vh;overflow:hidden;background:#0d0d0f;">
      <div style="position:fixed;top:24px;right:28px;border:1px solid rgba(255,255,255,0.26);border-radius:4px;padding:6px 14px;font-family:monospace;font-size:12px;color:#d1d5db;z-index:10;">
        PAPER_ONLY &nbsp;&rarr;
      </div>
      <div style="position:fixed;left:50%;top:58%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;">
        <div style="font-size:14px;color:#e5e7eb;letter-spacing:0.06em;">jueshenOS 100.0.0</div>
        <div style="font-size:11px;color:#9ca3af;margin-top:8px;">by</div>
        <div style="font-size:14px;color:#f3f4f6;margin-top:6px;letter-spacing:0.04em;">JueshenBrain</div>
      </div>
      <div style="position:fixed;left:50%;bottom:24px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;">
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
        const W0 = window.innerWidth || wrap.clientWidth;
        const H0 = window.innerHeight || wrap.clientHeight;

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(35, W0 / H0, 0.1, 100);
        camera.position.set(0, 0, 6.2);

        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(W0, H0);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.18;
        wrap.appendChild(renderer.domElement);

        const starGeo = new THREE.BufferGeometry();
        const starPos = new Float32Array(360 * 3);
        for (let i = 0; i < 360 * 3; i++) starPos[i] = (Math.random() - 0.5) * 16;
        starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
        const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.026, transparent: true, opacity: 0.7 });
        const stars = new THREE.Points(starGeo, starMat);
        scene.add(stars);

        const keyLight = new THREE.PointLight(0xffe6d5, 2.4, 15);
        keyLight.position.set(0.20, 0.25, 2.4);
        scene.add(keyLight);
        const rimLight = new THREE.DirectionalLight(0xffb890, 1.1);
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
            if (roundStart && u < 0.12) {
              const sCap = (0.12 - u) / 0.12;
              r *= Math.sqrt(Math.max(0.02, 1 - sCap * sCap));
            }
            if (roundEnd && u > 0.88) {
              const eCap = (u - 0.88) / 0.12;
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

        // === 1. BÀN TAY AI WIREFRAME TRÀN TỪ MÉP TRÁI MÀN HÌNH ===
        const aiGroup = new THREE.Group();
        const wireMat = new THREE.MeshBasicMaterial({ color: 0xe07056, wireframe: true, transparent: true, opacity: 0.38 });
        const occludeMat = new THREE.MeshBasicMaterial({ color: 0x0d0d0f });
        function addWirePart(pts, rads, uSeg, vSeg, sx, sy, rStart, rEnd) {
          const m1 = createOrganicLimb(pts, rads, uSeg, vSeg, occludeMat, rStart, rEnd);
          const m2 = createOrganicLimb(pts, rads, uSeg, vSeg, wireMat, rStart, rEnd);
          m1.scale.set(sx, sy, 1); m2.scale.set(sx, sy, 1);
          aiGroup.add(m1, m2);
        }
        addWirePart([[-4.8, 2.8, -0.5], [-3.2, 1.9, -0.3], [-2.0, 1.15, -0.1], [-1.25, 0.70, 0.08]], [0.36, 0.35, 0.42, 0.36], 24, 18, 1.25, 0.54, false, true);
        addWirePart([[-1.38, 0.78, 0.12], [-0.90, 0.74, 0.26], [-0.52, 0.56, 0.38], [-0.24, 0.34, 0.46], [-0.08, 0.18, 0.50]], [0.13, 0.11, 0.095, 0.08, 0.065], 20, 14, 1, 1, true, true);
        addWirePart([[-1.72, 0.85, -0.04], [-1.35, 0.42, 0.12], [-1.02, 0.12, 0.26], [-0.68, 0.00, 0.36], [-0.46, 0.02, 0.40]], [0.15, 0.125, 0.105, 0.088, 0.072], 18, 14, 1, 1, true, true);
        addWirePart([[-1.30, 0.62, 0.04], [-0.82, 0.52, 0.16], [-0.52, 0.30, 0.22], [-0.42, 0.08, 0.16], [-0.52, -0.08, 0.08]], [0.125, 0.105, 0.09, 0.076, 0.062], 18, 14, 1, 1, true, true);
        addWirePart([[-1.34, 0.46, -0.06], [-0.92, 0.34, 0.02], [-0.66, 0.12, 0.04], [-0.64, -0.08, -0.04]], [0.115, 0.096, 0.08, 0.066], 16, 12, 1, 1, true, true);
        scene.add(aiGroup);

        // === 2. BÀN TAY NGƯỜI THON GỌN LIỀN MẠCH TỪ MÉP PHẢI MÀN HÌNH ===
        const humanGroup = new THREE.Group();
        const skinMat = new THREE.MeshStandardMaterial({
          color: 0xe3a789,
          roughness: 0.62,
          metalness: 0.02
        });
        function addSkinPart(pts, rads, sx, sy, rStart, rEnd) {
          const mesh = createOrganicLimb(pts, rads, 52, 32, skinMat, rStart, rEnd);
          mesh.scale.set(sx, sy, 1);
          humanGroup.add(mesh);
        }
        // Cổ tay & mu bàn tay thuôn mảnh kéo dài tới tận mép phải màn hình (x=4.8)
        addSkinPart([
          [4.80, -2.65, -0.50],
          [3.10, -1.78, -0.28],
          [1.95, -1.12, -0.08],
          [1.34, -0.74,  0.08],
          [1.04, -0.56,  0.16]
        ], [0.28, 0.27, 0.31, 0.28, 0.18], 1.18, 0.58, false, true);

        // Ngón trỏ nối thẳng mượt từ cổ tay/mu bàn tay vươn tới mép dưới nút START
        addSkinPart([
          [1.42, -0.76, 0.08],
          [1.06, -0.56, 0.22],
          [0.74, -0.37, 0.34],
          [0.45, -0.21, 0.44],
          [0.23, -0.08, 0.50]
        ], [0.125, 0.105, 0.090, 0.076, 0.062], 1, 1, false, true);

        // Ngón giữa thon gọn uốn nhẹ phía dưới
        addSkinPart([
          [1.36, -0.84, 0.02],
          [0.98, -0.74, 0.14],
          [0.70, -0.80, 0.18],
          [0.58, -0.94, 0.12]
        ], [0.110, 0.092, 0.078, 0.064], 1, 1, true, true);

        // Ngón áp út thon gọn
        addSkinPart([
          [1.38, -0.94, -0.06],
          [1.04, -0.90,  0.04],
          [0.80, -1.00,  0.06],
          [0.72, -1.14, -0.02]
        ], [0.100, 0.084, 0.070, 0.058], 1, 1, true, true);

        // Ngón cái thanh mảnh phía trong
        addSkinPart([
          [1.68, -1.02, 0.00],
          [1.32, -0.98, 0.14],
          [1.02, -0.88, 0.24],
          [0.82, -0.76, 0.30]
        ], [0.125, 0.102, 0.084, 0.068], 1, 1, true, true);

        scene.add(humanGroup);

        let mx = 0, my = 0;
        window.addEventListener('mousemove', e => {
          mx = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 0.35;
          my = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 0.28;
        });
        window.addEventListener('resize', () => {
          const nw = window.innerWidth || wrap.clientWidth;
          const nh = window.innerHeight || wrap.clientHeight;
          if (nw > 0) {
            camera.aspect = nw / nh;
            camera.updateProjectionMatrix();
            renderer.setSize(nw, nh);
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
    components.html(canvas_html, height=800)
    with st.container(key="hero_enter_wrap"):
        if st.button("START", help="Nhấn để vào hệ thống JUESHEN_OS", key="hero_enter_btn"):
            st.session_state["jueshen_entered"] = True
            st.rerun()
    return False
