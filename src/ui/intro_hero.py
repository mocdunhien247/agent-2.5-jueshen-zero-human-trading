from __future__ import annotations
import streamlit as st
import streamlit.components.v1 as components

def render_intro_hero_gate() -> bool:
    if st.session_state.get('jueshen_entered', False):
        return True

    st.markdown('''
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
    ''', unsafe_allow_html=True)

    three_url = 'https://cloudflare.com'
    canvas_html = f'''
    <div id='threeWrap' style='position:relative;width:100%;height:580px;overflow:hidden;background:#0d0d0f;'>
      <div style='position:absolute;top:18px;right:22px;border:1px solid rgba(255,255,255,0.24);border-radius:4px;padding:5px 12px;font-family:monospace;font-size:11px;color:#d1d5db;z-index:10;'>
        PAPER_ONLY &nbsp;→
      </div>
      <div style='position:absolute;left:50%;top:59%;transform:translate(-50%,-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;'>
        <div style='font-size:13px;color:#d1d5db;letter-spacing:0.06em;'>jueshenOS 6.0.0</div>
        <div style='font-size:11px;color:#9ca3af;margin-top:8px;'>by</div>
        <div style='font-size:13px;color:#e5e7eb;margin-top:6px;letter-spacing:0.04em;'>JueshenBrain</div>
      </div>
      <div style='position:absolute;left:50%;bottom:18px;transform:translateX(-50%);text-align:center;font-family:monospace;pointer-events:none;z-index:10;'>
        <div style='font-size:11px;color:#d1d5db;'>protocol@jueshen.ai</div>
        <div style='font-size:9px;color:#6b7280;margin-top:3px;'>copyright JueshenBrain, Inc 2026</div>
      </div>
    </div>
    <script src='{three_url}'></script>
    <script>
      const wrap = document.getElementById('threeWrap');
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(36, wrap.offsetWidth / wrap.offsetHeight, 0.1, 100);
      camera.position.set(0, 0, 6.2);

      const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setSize(wrap.offsetWidth, wrap.offsetHeight);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;
      wrap.appendChild(renderer.domElement);

      // Bụi sao không gian
      const starGeo = new THREE.BufferGeometry();
      const starPos = new Float32Array(300 * 3);
      for (let i = 0; i < 300 * 3; i++) starPos[i] = (Math.random() - 0.5) * 14;
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.025, transparent: true, opacity: 0.65 });
      const stars = new THREE.Points(starGeo, starMat);
      scene.add(stars);

      // Ánh sáng studio ấm áp tạo khối da thật chân thực cho bàn tay phải
      const keyLight = new THREE.PointLight(0xffe4d2, 2.6, 12);
      keyLight.position.set(0.15, 0.25, 1.8);
      scene.add(keyLight);
      const rimLight = new THREE.DirectionalLight(0xffb48a, 1.1);
      rimLight.position.set(2.5, 2.0, -1.5);
      scene.add(rimLight);
      const ambLight = new THREE.AmbientLight(0x2e221e, 0.75);
      scene.add(ambLight);

      // Hàm tạo ống giải phẫu 3D mịn không đường cắt (CatmullRomCurve3 + bán kính thuôn đều + bo cầu đầu ngón)
      function createOrganicLimb(points, radii, tubularSegs, radialSegs, material) {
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
          if (u > 0.88) {
            const cap = (u - 0.88) / 0.12;
            r *= Math.sqrt(Math.max(0.01, 1 - cap * cap));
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

      // 1. Bàn tay AI Wireframe 3D bên trái
      const aiGroup = new THREE.Group();
      const wireMat = new THREE.MeshBasicMaterial({ color: 0xd96b52, wireframe: true, transparent: true, opacity: 0.36 });
      const occludeMat = new THREE.MeshBasicMaterial({ color: 0x0d0d0f });
      function addWirePart(pts, rads, uSeg, vSeg, sx, sy) {
        const m1 = createOrganicLimb(pts, rads, uSeg, vSeg, occludeMat);
        const m2 = createOrganicLimb(pts, rads, uSeg, vSeg, wireMat);
        m1.scale.set(sx, sy, 1); m2.scale.set(sx, sy, 1);
        aiGroup.add(m1, m2);
      }
      addWirePart([[-3.3, 2.2, -0.5], [-2.3, 1.5, -0.3], [-1.5, 0.9, -0.1], [-0.95, 0.52, 0.05]], [0.42, 0.40, 0.46, 0.42], 20, 18, 1.3, 0.55);
      addWirePart([[-1.0, 0.65, 0.12], [-0.55, 0.60, 0.28], [-0.20, 0.42, 0.40], [0.05, 0.20, 0.48], [0.18, 0.05, 0.50]], [0.13, 0.11, 0.095, 0.08, 0.065], 18, 12, 1, 1);
      addWirePart([[-1.45, 0.65, -0.05], [-1.10, 0.22, 0.12], [-0.78, -0.08, 0.26], [-0.45, -0.18, 0.36], [-0.24, -0.14, 0.40]], [0.16, 0.13, 0.11, 0.09, 0.075], 16, 12, 1, 1);
      addWirePart([[-0.92, 0.48, 0.02], [-0.50, 0.38, 0.16], [-0.22, 0.15, 0.22], [-0.16, -0.08, 0.16], [-0.28, -0.22, 0.08]], [0.13, 0.11, 0.095, 0.08, 0.065], 16, 12, 1, 1);
      addWirePart([[-0.98, 0.32, -0.10], [-0.62, 0.20, 0.0], [-0.38, -0.04, 0.02], [-0.38, -0.22, -0.05]], [0.12, 0.10, 0.085, 0.07], 14, 11, 1, 1);
      scene.add(aiGroup);

      // 2. Bàn tay người 3D PBR Smooth Shading (đổ bóng ánh sáng vật lý, không góc nhọn)
      const humanGroup = new THREE.Group();
      const skinMat = new THREE.MeshStandardMaterial({
        color: 0xd99b7b,
        roughness: 0.62,
        metalness: 0.04
      });
      function addSkinPart(pts, rads, sx, sy) {
        const mesh = createOrganicLimb(pts, rads, 44, 28, skinMat);
        mesh.scale.set(sx, sy, 1);
        humanGroup.add(mesh);
      }
      // Cổ tay & mu bàn tay thuôn mượt liên tục vào ngón trỏ
      addSkinPart([[3.4, -2.1, -0.5], [2.4, -1.45, -0.3], [1.65, -0.95, -0.1], [1.10, -0.56, 0.10]], [0.36, 0.35, 0.40, 0.34], 1.25, 0.56);
      // Ngón trỏ vươn mượt chạm nút START ở tâm
      addSkinPart([[1.22, -0.60, 0.08], [0.85, -0.40, 0.26], [0.52, -0.23, 0.40], [0.26, -0.10, 0.50], [0.11, -0.02, 0.54]], [0.135, 0.115, 0.098, 0.084, 0.070], 1, 1);
      // Ngón giữa uốn cong mềm mại
      addSkinPart([[1.12, -0.72, 0.0], [0.74, -0.62, 0.16], [0.46, -0.72, 0.20], [0.38, -0.90, 0.12]], [0.125, 0.105, 0.090, 0.074], 1, 1);
      // Ngón áp út
      addSkinPart([[1.18, -0.86, -0.10], [0.82, -0.82, 0.04], [0.58, -0.95, 0.06], [0.52, -1.12, -0.02]], [0.115, 0.096, 0.082, 0.068], 1, 1);
      // Ngón cái
      addSkinPart([[1.48, -0.90, -0.04], [1.12, -0.92, 0.16], [0.82, -0.82, 0.30], [0.60, -0.68, 0.36]], [0.145, 0.120, 0.100, 0.082], 1, 1);
      scene.add(humanGroup);

      let mx = 0, my = 0;
      window.addEventListener('mousemove', e => {
        const r = wrap.getBoundingClientRect();
        mx = ((e.clientX - r.left) / Math.max(1, r.width) - 0.5) * 0.35;
        my = ((e.clientY - r.top) / Math.max(1, r.height) - 0.5) * 0.28;
      });
      window.addEventListener('resize', () => {
        camera.aspect = wrap.offsetWidth / wrap.offsetHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(wrap.offsetWidth, wrap.offsetHeight);
      });

      let t = 0;
      function animate() {
        requestAnimationFrame(animate);
        t += 0.015;
        stars.rotation.y += 0.0004;
        aiGroup.position.y = Math.sin(t) * 0.04;
        humanGroup.position.y = -Math.sin(t) * 0.04;
        scene.rotation.y += (mx - scene.rotation.y) * 0.05;
        scene.rotation.x += (my - scene.rotation.x) * 0.05;
        renderer.render(scene, camera);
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
