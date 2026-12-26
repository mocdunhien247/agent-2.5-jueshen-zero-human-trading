from __future__ import annotations
import hashlib
import hmac
import math
from dataclasses import dataclass

@dataclass(frozen=True)
class AgentNodeVote:
    node_id: str
    role: str
    approve: bool
    risk_score: float
    reason: str
    node_signature_sha512: str

@dataclass(frozen=True)
class ByzantineConsensusVerdict:
    quorum_reached: bool
    approvals: int
    total_nodes: int
    required_quorum: int
    byzantine_faults_detected: tuple[str, ...]
    votes: tuple[AgentNodeVote, ...]
    consensus_seal_sha512: str
    reason: str

class ByzantineMultiAgentCouncil:
    """Hội đồng đồng thuận chống lỗi Byzantine (BFT 4/5 Quorum) gồm 5 nút kiểm toán độc lập.
    Chống nhiễm độc mô hình đơn lẻ và ngăn chặn lệnh sai lệch khi có tới 1 nút bị lỗi hoặc bị tấn công.
    """

    NODES = (
        ("NODE-1-MACRO", "Macro & Regime Drift Sentinel"),
        ("NODE-2-MICRO", "L2 Orderbook & Tick Microstructure Auditor"),
        ("NODE-3-SPOOF", "Cross-Venue Spoofing & Mirage Hunter"),
        ("NODE-4-TAIL", "CVaR Tail-Risk & Leverage Stress Engine"),
        ("NODE-5-REG", "Global Regulatory & Throttle Arbiter"),
    )

    def __init__(self, council_secret: str = "jueshen-v9-bft-sovereign-quorum-2026", quorum: int = 4) -> None:
        self._secret = council_secret.encode("utf-8")
        self.required_quorum = max(3, min(5, int(quorum)))

    def _sign_vote(self, order_id: str, node_id: str, approve: bool, risk_score: float) -> str:
        msg = f"{order_id}:{node_id}:{int(approve)}:{risk_score:.4f}".encode("utf-8")
        return hmac.new(self._secret, msg, hashlib.sha512).hexdigest()

    def deliberate(
        self,
        order_id: str,
        uncertainty_uq: float,
        spread_bps: float,
        mirage_score: float,
        projected_cvar_99_pct: float,
        regulatory_compliant: bool,
        compromised_nodes: set[str] | None = None,
    ) -> ByzantineConsensusVerdict:
        bad_nodes = compromised_nodes or set()
        vals = (uncertainty_uq, spread_bps, mirage_score, projected_cvar_99_pct)
        if not all(math.isfinite(float(x)) for x in vals):
            seal = hashlib.sha512(f"INVALID_BFT_INPUT:{order_id}".encode("utf-8")).hexdigest()
            return ByzantineConsensusVerdict(
                False, 0, 5, self.required_quorum, ("ALL_NODES_FAIL_CLOSED",), (), seal, "BFT_INVALID_TELEMETRY_VETO"
            )

        raw_evals = [
            ("NODE-1-MACRO", "Macro & Regime Drift Sentinel", uncertainty_uq <= 0.35, min(1.0, uncertainty_uq / 0.35), "UQ_WITHIN_BOUND" if uncertainty_uq <= 0.35 else "UQ_DRIFT_BREACH"),
            ("NODE-2-MICRO", "L2 Orderbook & Tick Microstructure Auditor", spread_bps <= 45.0, min(1.0, spread_bps / 45.0), "SPREAD_HEALTHY" if spread_bps <= 45.0 else "TOXIC_WIDE_SPREAD"),
            ("NODE-3-SPOOF", "Cross-Venue Spoofing & Mirage Hunter", mirage_score < 0.72, min(1.0, mirage_score / 0.72), "ORGANIC_FLOW" if mirage_score < 0.72 else "SPOOF_MIRAGE_DETECTED"),
            ("NODE-4-TAIL", "CVaR Tail-Risk & Leverage Stress Engine", projected_cvar_99_pct <= 4.5, min(1.0, projected_cvar_99_pct / 4.5), "CVAR_99_SAFE" if projected_cvar_99_pct <= 4.5 else "TAIL_RISK_CVAR_BREACH"),
            ("NODE-5-REG", "Global Regulatory & Throttle Arbiter", bool(regulatory_compliant), 0.05 if regulatory_compliant else 1.0, "REGULATORY_OK" if regulatory_compliant else "REGULATORY_VIOLATION"),
        ]

        votes: list[AgentNodeVote] = []
        faults: list[str] = []
        approvals = 0

        for nid, role, ok, r_score, rsn in raw_evals:
            if nid in bad_nodes:
                faults.append(nid)
                v_ok = False
                v_rsn = "BYZANTINE_NODE_ISOLATED"
                v_score = 1.0
            else:
                v_ok = bool(ok)
                v_rsn = rsn
                v_score = round(float(r_score), 4)
            if v_ok:
                approvals += 1
            votes.append(
                AgentNodeVote(
                    node_id=nid,
                    role=role,
                    approve=v_ok,
                    risk_score=v_score,
                    reason=v_rsn,
                    node_signature_sha512=self._sign_vote(order_id, nid, v_ok, v_score),
                )
            )

        quorum_ok = (approvals >= self.required_quorum) and (len(faults) <= (5 - self.required_quorum))
        seal_payload = "|".join(f"{v.node_id}:{v.approve}:{v.node_signature_sha512[:16]}" for v in votes)
        seal = hmac.new(self._secret, f"{order_id}:{seal_payload}".encode("utf-8"), hashlib.sha512).hexdigest()
        reason = (
            f"BFT_QUORUM_APPROVED({approvals}/5)"
            if quorum_ok
            else f"BFT_QUORUM_VETOED({approvals}/5<req={self.required_quorum},faults={len(faults)})"
        )
        return ByzantineConsensusVerdict(
            quorum_reached=quorum_ok,
            approvals=approvals,
            total_nodes=5,
            required_quorum=self.required_quorum,
            byzantine_faults_detected=tuple(faults),
            votes=tuple(votes),
            consensus_seal_sha512=seal,
            reason=reason,
        )
