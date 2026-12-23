from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

_BG_CSS = """
<style>
.stApp {
  background: radial-gradient(circle at 72% 56%, rgba(16, 185, 129, 0.14), rgba(4, 7, 6, 0.96) 58%) !important;
}
[data-testid="stHeader"] {
  background: rgba(4, 7, 6, 0.45) !important;
  backdrop-filter: blur(6px);
}
[data-testid="stSidebar"] {
  background: rgba(6, 11, 9, 0.82) !important;
  backdrop-filter: blur(10px);
}
.block-container {
  position: relative;
  z-index: 1;
}
</style>
"""

_PARTICLE_JS = """
<script>
(() => {
  const doc = window.parent ? window.parent.document : document;
  let canvas = doc.getElementById("jueshen-particles");
  if (!canvas) {
    canvas = doc.createElement("canvas");
    canvas.id = "jueshen-particles";
    canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:0;opacity:0.55;";
    doc.body.prepend(canvas);
  }
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0, angle = 0;
  const resize = () => {
    w = canvas.width = (window.parent || window).innerWidth;
    h = canvas.height = (window.parent || window).innerHeight;
  };
  resize();
  (window.parent || window).addEventListener("resize", resize);

  const count = 360;
  const nodes = Array.from({ length: count }, (_, i) => {
    const t = i * 2.39996;
    const r = Math.sqrt(i / count);
    return {
      bx: Math.cos(t) * r,
      by: Math.sin(t) * r * 0.65,
      z: Math.sin(i * 1.7) * 0.5 + 0.5,
      size: i % 5 === 0 ? 2.0 : 1.1,
      alpha: 0.14 + (i % 7) * 0.07,
    };
  });

  const render = () => {
    angle += 0.0016;
    ctx.clearRect(0, 0, w, h);
    const cx = w * 0.72, cy = h * 0.58, scale = Math.min(w, h) * 0.45;
    for (const n of nodes) {
      const cA = Math.cos(angle + n.z * 0.4), sA = Math.sin(angle + n.z * 0.4);
      const x = cx + (n.bx * cA - n.by * sA) * scale;
      const y = cy + (n.bx * sA + n.by * cA) * scale * 0.72;
      ctx.beginPath();
      ctx.arc(x, y, n.size, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(52, 211, 153, " + n.alpha + ")";
      ctx.fill();
    }
    requestAnimationFrame(render);
  };
  render();
})();
</script>
"""

def apply_jueshen_background() -> None:
    st.markdown(_BG_CSS, unsafe_allow_html=True)
    components.html(_PARTICLE_JS, height=0, width=0)
