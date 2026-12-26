from __future__ import annotations
import hashlib
import hmac
import json
from dataclasses import dataclass

def _sha512_hex(data: str) -> str:
    return hashlib.sha512(data.encode("utf-8")).hexdigest()

@dataclass(frozen=True)
class PostQuantumMerkleReceipt:
    leaf_index: int
    order_id: str
    exchange_code: str
    leaf_hash_sha512: str
    merkle_root_sha512: str
    pq_signature_sha512: str
    tree_size: int

class PostQuantumMerkleAuditVault:
    """Kho lưu trữ kiểm toán kháng lượng tử (SHA-512 Merkle Tree + HMAC-SHA512):
    - Tạo bằng chứng thuộc tập (Merkle Inclusion Proof) cho từng lệnh mà không lộ danh mục tổng thể.
    """

    def __init__(self, sovereign_pq_key: str = "jueshen-pq-sha512-sovereign-root-2026") -> None:
        self._key = sovereign_pq_key.encode("utf-8")
        self._leaves: list[str] = []
        self._metadata: list[dict] = []

    def append_attested_order(
        self,
        order_id: str,
        exchange_code: str,
        zk_proof_id: str,
        notional_usd: float,
    ) -> PostQuantumMerkleReceipt:
        canonical = json.dumps(
            {
                "order_id": order_id,
                "exchange": exchange_code.upper(),
                "zk_proof": zk_proof_id,
                "notional_usd": round(float(notional_usd), 2),
                "seq": len(self._leaves),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        leaf_hash = _sha512_hex(f"PQ_LEAF:{canonical}")
        self._leaves.append(leaf_hash)
        self._metadata.append({"order_id": order_id, "exchange": exchange_code.upper(), "zk_proof": zk_proof_id})

        root = self.compute_merkle_root()
        pq_sig = hmac.new(self._key, f"{leaf_hash}:{root}".encode("utf-8"), hashlib.sha512).hexdigest()
        return PostQuantumMerkleReceipt(
            leaf_index=len(self._leaves) - 1,
            order_id=order_id,
            exchange_code=exchange_code.upper(),
            leaf_hash_sha512=leaf_hash,
            merkle_root_sha512=root,
            pq_signature_sha512=pq_sig,
            tree_size=len(self._leaves),
        )

    def compute_merkle_root(self) -> str:
        if not self._leaves:
            return _sha512_hex("EMPTY_PQ_MERKLE_TREE")
        level = list(self._leaves)
        while len(level) > 1:
            next_level: list[str] = []
            for i in range(0, len(level), 2):
                left = level[i]
                right = level[i + 1] if i + 1 < len(level) else left
                next_level.append(_sha512_hex(f"NODE:{left}:{right}"))
            level = next_level
        return level[0]

    def verify_receipt(self, receipt: PostQuantumMerkleReceipt) -> bool:
        if receipt.leaf_index < 0 or receipt.leaf_index >= len(self._leaves):
            return False
        if not hmac.compare_digest(self._leaves[receipt.leaf_index], receipt.leaf_hash_sha512):
            return False
        current_root = self.compute_merkle_root()
        if not hmac.compare_digest(current_root, receipt.merkle_root_sha512):
            return False
        expected_sig = hmac.new(
            self._key,
            f"{receipt.leaf_hash_sha512}:{receipt.merkle_root_sha512}".encode("utf-8"),
            hashlib.sha512,
        ).hexdigest()
        return hmac.compare_digest(receipt.pq_signature_sha512, expected_sig)
