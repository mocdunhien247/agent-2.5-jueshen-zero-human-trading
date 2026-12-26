import os
os.environ['JUESHEN_SKIP_INTRO'] = '1'
from pathlib import Path
from streamlit.testing.v1 import AppTest
from src.safety_gate.circuit_breaker import SystemCircuitBreaker

def run_circuit_breaker_tests():
    # 1. Đặt lại bộ đếm khi có lệnh APPROVED xen kẽ
    cb1 = SystemCircuitBreaker(max_consecutive_blocks=3, max_session_allocation_usd=50_000.0)
    cb1.record_outcome("BLOCKED_PRE_ACTION", 0.0)
    cb1.record_outcome("BLOCKED_PRE_ACTION", 0.0)
    st_mid = cb1.record_outcome("APPROVED", 5_000.0)
    assert not st_mid.tripped and st_mid.consecutive_blocks == 0

    # 2. Ngắt mạch khi chạm ngưỡng chuỗi lệnh bị chặn liên tiếp
    cb1.record_outcome("BLOCKED_PRE_ACTION", 0.0)
    cb1.record_outcome("BLOCKED_PRE_ACTION", 0.0)
    st_halt = cb1.record_outcome("BLOCKED_PRE_ACTION", 0.0)
    assert st_halt.tripped and "TOXIC_STREAK_HALT(3_CONSECUTIVE_BLOCKS)" in st_halt.trip_reason

    # 3. Ngắt mạch khi vượt trần ngân sách phân bổ phiên
    cb2 = SystemCircuitBreaker(max_consecutive_blocks=5, max_session_allocation_usd=10_000.0)
    cb2.record_outcome("APPROVED", 6_000.0)
    st_cap = cb2.record_outcome("APPROVED", 5_000.0)
    assert st_cap.tripped and "SESSION_BUDGET_CAP_BREACH" in st_cap.trip_reason

    # 4. Kiểm thử hiển thị trên giao diện app.py qua Streamlit AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=15).run()
    assert len(at.exception) == 0, f"AppTest exception: {at.exception}"
    banners = [s.value for s in at.success] + [w.value for w in at.warning]
    if "breaker" in at.session_state:
        assert not at.session_state["breaker"].state.tripped, f"Unexpected breaker trip in banners: {banners}"
    else:
        joined_banners = " ".join(str(b) for b in banners).upper()
        assert "TRIPPED" not in joined_banners and "TOXIC_STREAK_HALT" not in joined_banners, (
            f"Unexpected breaker trip in banners: {banners}"
        )

    at.button[0].click().run()
    assert len(at.exception) == 0
    assert not any("DeltaGenerator" in str(m.value) for m in at.markdown)
    print("=== ALL SYSTEM CIRCUIT BREAKER & STREAMLIT UI TESTS PASSED ===")

if __name__ == "__main__":
    run_circuit_breaker_tests()
